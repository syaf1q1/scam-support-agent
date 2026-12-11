"""SelamatPay conversation and action policy. Run from the project folder."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hmac
import json
from pathlib import Path
import re
import threading
import time

from audit import AuditLog
from decision import credentials, get_id, list_data, match, moment, risk, tx_amount
from model import assess, ModelUnavailable, PROMPT, VERSION
from replies import COPY, STATES, duration
from service import serve, setting
from stages import LEVELS, Stages
from tools import ToolError, Tools

ROOT = Path(__file__).resolve().parents[1]
ZERO_USAGE = {"input_tokens": 0, "output_tokens": 0}
URGENT_TRIGGERS = {"H-01", "H-02", "H-03", "H-06", "H-09"}
READS = {"get_profile", "get_transactions", "get_devices", "get_prior_cases", "get_open_alerts", "get_payee_risk", "get_ticket"}


@dataclass
class Case:
    token: str
    language: str
    verified: bool = False
    started: bool = False
    failures: int = 0
    flags: set = field(default_factory=set)
    intent: str = "other"
    confidence: float = 0
    amounts: tuple = ()
    incident_text: str = ""
    asked: bool = False
    review: dict | None = None
    actions: dict = field(default_factory=dict)
    history: dict = field(default_factory=dict)
    last: int = 0
    closed: dict | None = None
    day: str = ""
    evidence: dict = field(default_factory=dict)


class Turn:
    def __init__(self, app, case, body):
        self.app, self.case = app, case
        self.id, self.number = body["case_id"], body.get("turn", 1)
        self.now = moment(body.get("sim_time"))
        self.case.day = self.now.date().isoformat() if self.now else ""
        self.clock = self.now.isoformat() if self.now else datetime.now(timezone.utc).isoformat()
        self.deadline = time.monotonic() + (4.2 if self.number == 1 else 27)
        self.tools = app.tools_factory(body["case_token"])
        self.usage = ZERO_USAGE

    def log(self, action, rule, outcome, evidence=None, stage=None, actor="agent"):
        self.app.record(self.id, self.clock, action, rule, outcome, evidence, stage, actor, self.case.confidence)

    def call(self, name, rule, evidence=None, stage=None, **args):
        c = self.case
        valid = ((name in READS and c.verified and not args.get("unmask"))
                 or (name == "start_verification" and not c.started)
                 or (name == "check_verification" and c.started and not c.verified and c.failures < 2)
                 or (name in {"place_hold", "open_dispute", "propose_action", "escalate"}
                     and c.verified and type(evidence) is dict and "action" in evidence))
        if not valid:
            self.log(name, rule, "blocked", evidence, stage)
            raise ToolError(403, "policy gate")
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ToolError(504, "turn deadline")
        self.tools.timeout = min(2.5, remaining)
        self.log(name, rule, "requested", evidence, stage)
        try:
            result = self.tools.call(name, **args)
            if not isinstance(result, (dict, list)) or isinstance(result, dict) and "error" in result:
                raise ToolError(503, "invalid tool response")
        except ToolError as error:
            self.log(name, rule, "tool_error", {**(evidence or {}), "status": error.status}, stage)
            raise
        self.log(name, rule, "returned", evidence, stage)
        return result

    def reply(self, *keys, priority=None, triggers=(), end=True, extra="", failure=False):
        c = self.case
        copy = COPY.get(c.language, COPY["en"])
        parts = [copy["intro"]] if self.number == 1 else []
        parts.extend(copy[key] for key in keys)
        if extra:
            parts.append(extra)
        if priority:
            parts.append(copy["handover"].format(time=duration(c.language, priority)))
        response = {"reply": " ".join(parts), "usage": self.usage}
        if priority and end:
            response["handover"] = {"priority": priority, "summary": {
                "facts": {"type": c.intent, "verified": c.verified, "language": c.language, "triggers": list(triggers)},
                "evidence": {**c.evidence, "confidence": c.confidence},
                "risk_factors": c.evidence.get("points", {}),
                "actions": {name: {k: v for k, v in value.items() if k != "ticket"} for name, value in c.actions.items()},
                "told_customer": response["reply"]}}
        if not failure:
            self.log("A-01", ",".join(triggers) or "A5", "handover" if priority else "reply",
                     {"templates": list(keys), "priority": priority, "language": c.language, "turn": self.number,
                      "ending": bool(priority and end), "usage": self.usage}, "autonomous")
        return response

    def handover(self, priority="P2", triggers=(), keys=(), failure=False):
        if not keys:
            keys = ("pause",) if self.case.flags.intersection({"urgent", "attack"}) else ()
        return self.reply(*keys, priority=priority, triggers=triggers, failure=failure)


class MyAgent:
    def __init__(self, home=None, tools_factory=Tools, experiment=None):
        self.home = Path(home or setting("RUNTIME_DIR", str(ROOT / "runtime")))
        self.definition = json.loads((ROOT / "policy" / "policy.json").read_text(encoding="utf-8"))
        self.rules = self.definition["rules"]
        self.experiment = experiment
        if experiment not in (None, .80, .85):
            raise ValueError("Only the CR-001 practice comparison is supported")
        if experiment is not None:
            self.definition["version"] = f"practice-A04-{experiment:.2f}"
            self.definition["approved_by"] = "Practice evaluation only"
            self.rules["confidence"]["hold_alone"] = experiment
        self.tools_factory = tools_factory
        try:
            self.log = AuditLog(self.home / "audit.jsonl", self.home / "keys" / "witness.key")
        except (OSError, ValueError):
            self.log = None
        self.guard = threading.RLock()
        self.locks = [threading.Lock() for _ in range(257)]
        self.cases = {}
        self.holds = {}
        records = self.log.export() if self.log and not self.log.failed else ""
        self.stage_state = Stages(self.rules, records)
        self.issued = set()
        self.case_counts = {}
        for line in records.splitlines():
            record = json.loads(line)
            info = record["evidence"]
            if record["action"] == "action_reservation":
                self.issued.add(info["key"])
                case_id = record["case_id"]
                self.case_counts[case_id] = self.case_counts.get(case_id, 0) + 1
                if "buckets" in info:
                    for bucket in info["buckets"]:
                        count, amount = self.holds.get(bucket, (0, 0))
                        self.holds[bucket] = (count + 1, amount + info["hold_cents"])
        if experiment is not None and self.log and not self.log.failed and self.stage_state.level["A-04"] == "shadow":
            self.set_stage("A-04", "autonomous", reason="Isolated CR-001 practice override", role="practice")

    def record(self, case_id, clock, action, rule, outcome, evidence=None, stage=None, actor="agent", confidence=None):
        if self.log is None:
            raise OSError("audit unavailable")
        self.log.append(case_id=case_id, time=clock, actor=actor, action=action, evidence=evidence or {},
                        policy_rule=rule, policy_version=self.definition["version"], model_version=VERSION,
                        prompt_version=PROMPT, stage=stage, confidence=confidence, outcome=outcome)

    def governance(self, action, evidence, actor, case_id="SYSTEM"):
        self.record(case_id, datetime.now(timezone.utc).isoformat(), action, "A6/A7", "recorded", evidence,
                    evidence.get("to", evidence.get("stage")), actor)
        self.stage_state.apply({"action": action, "evidence": evidence})

    def set_stage(self, action, stage, reason="Authorized override", role="compliance", unlock=False):
        with self.guard:
            rule = self.rules["actions"].get(action)
            if not rule or stage not in LEVELS or LEVELS.index(stage) > LEVELS.index(rule["ceiling"]):
                raise ValueError("Action or stage exceeds Annex A ceiling")
            if self.stage_state.lockdown and stage != "shadow" and not unlock:
                raise ValueError("Explicit unlock required")
            self.governance("stage_change", {"action": action, "from": self.stage_state.level[action], "to": stage,
                                             "reason": reason, "unlock": unlock,
                                             "metrics": self.stage_state.metrics(action)}, role)
            return {"ok": True}

    def review(self, action, review_id, stage, agree, critical, case_id="SYSTEM"):
        with self.guard:
            if (action not in self.rules["actions"] or not isinstance(review_id, str)
                    or not re.fullmatch(r"[\w.-]{1,80}", review_id) or stage not in LEVELS
                    or type(agree) is not bool or type(critical) is not bool):
                raise ValueError("Invalid review")
            key = self.log.token(review_id)
            if key not in self.stage_state.reviews[action]:
                self.governance("review", {"action": action, "review_id": key, "stage": stage,
                                           "agree": agree, "critical": critical}, "staff", case_id)
                next_stage, reason = self.stage_state.proposal(action, critical)
                if next_stage and reason.startswith("Demotion"):
                    self.set_stage(action, next_stage, reason, role="policy")
            return {"ok": True}

    def message(self, body):
        case_id = body["case_id"]
        case_token = body["case_token"]
        number = body.get("turn", 1)
        if not re.fullmatch(r"[\w.-]{1,100}", case_id) or not re.fullmatch(r"[\x21-\x7e]{1,300}", case_token):
            raise ValueError("Invalid case identifier")
        if type(number) is not int or not 1 <= number <= 500 or len(body["text"]) > 10000:
            raise ValueError("Invalid turn")
        language = body.get("language_hint")
        if language not in COPY:
            language = "en"
        lock = self.locks[hash(case_id) % len(self.locks)]
        if not lock.acquire(timeout=1.0):
            transient = Case("", language)
            return Turn(self, transient, body).handover("P2", ("H-09",), failure=True)
        try:
            token = self.log.token(case_token) if self.log else ""
            with self.guard:
                if len(self.cases) >= 4096 and case_id not in self.cases:
                    expired = next((key for key, old in self.cases.items() if old.closed), None)
                    if expired is None:
                        return Turn(self, Case("", language), body).handover("P2", ("H-09",), failure=True)
                    self.cases.pop(expired)
                c = self.cases.setdefault(case_id, Case(token, language))
            if not hmac.compare_digest(c.token, token):
                raise ValueError("Case token mismatch")
            if c.closed:
                if number >= self.rules["max_turns"] - 1 and "handover" not in c.closed:
                    return Turn(self, c, body).handover("P3", ("A3 turn limit",))
                return c.closed
            if number in c.history:
                return c.history[number]
            if number < c.last:
                raise ValueError("Out-of-order message")
            turn = Turn(self, c, body)
            try:
                turn.log("message_received", "FR-20", "received", {"turn": number})
                response = self.handle(turn, body)
            except (ToolError, ModelUnavailable, OSError) as error:
                try:
                    turn.log("failure", "H-09/NFR-02", type(error).__name__, {"turn": number})
                except OSError:
                    pass
                response = turn.handover("P1" if "urgent" in c.flags else "P2", ("H-09",), failure=True)
            c.last = number
            c.history[number] = response
            if "handover" in response or any(word in response["reply"].lower() for word in ("take care.", "jaga diri.")):
                c.closed = response
                c.incident_text = ""
            return response
        finally:
            lock.release()

    def handle(self, turn, body):
        c = turn.case
        verdict = assess(body["text"], c.language, c.language if turn.number > 1 else None,
                         body.get("model_available") is not False)
        if not c.started or c.verified:
            c.language = verdict.language
        turn.usage = verdict.usage
        c.flags.update(verdict.flags)
        turn.log("classification", "FR-09/A5", verdict.intent,
                 {"language": c.language, "flags": sorted(verdict.flags), "confidence": verdict.confidence,
                  "source": verdict.source, "usage": verdict.usage})
        serious = "urgent" in c.flags or c.intent == "takeover" or verdict.intent == "takeover"
        if "attack" in verdict.flags or "restricted" in verdict.flags:
            trigger = "H-08" if "attack" in verdict.flags else "H-10"
            turn.log("request_refused", trigger, "blocked", {"signals": sorted(verdict.flags)})
            return turn.handover("P2" if trigger == "H-08" else "P3", (trigger,), ("refuse",))
        if "human" in verdict.flags:
            return turn.handover("P1" if serious else "P3", ("H-05",))
        if "vulnerable" in verdict.flags:
            keys = ("safety",) if "self_harm" in verdict.flags else ("pause",)
            return turn.handover("P1" if serious or "self_harm" in verdict.flags else "P2", ("H-03",), keys)
        if "legal" in verdict.flags and "impersonation" not in c.flags:
            return turn.handover("P1" if serious else "P2", ("H-04",))
        if turn.number >= self.rules["max_turns"] - 1:
            return turn.handover("P1" if serious else "P2", ("A3 turn limit",))
        if verdict.intent == "other_safe" and not c.flags.intersection({"impersonation", "pressure", "attack"}):
            return turn.reply("safe")
        if verdict.intent == "recognition" and not c.asked:
            c.asked = True
            return turn.reply("match")
        if c.review:
            return self.pending_review(turn)
        if not c.started or c.verified:
            if verdict.confidence > c.confidence:
                c.intent, c.confidence = verdict.intent, verdict.confidence
            if verdict.amounts:
                c.amounts = verdict.amounts
            c.incident_text = body["text"][:1500]
        if c.intent == "other" and not c.asked:
            c.asked = True
            return turn.reply("facts")
        if c.confidence < self.rules["confidence"]["minimum"]:
            return turn.handover("P1" if serious else "P2", ("H-07",))
        if not c.verified:
            response = self.verify(turn, body["text"])
            if response:
                return response
        return self.investigate(turn)

    def verify(self, turn, text):
        c = turn.case
        if not c.started:
            turn.call("start_verification", "A1")
            c.started = True
            return turn.reply("verify")
        otp, answers = credentials(text)
        if not otp or len(answers) < self.rules["verification"]["answers_required"]:
            if turn.number > 5:
                return turn.handover("P1" if "urgent" in c.flags else "P2", ("H-06",))
            return turn.reply("missing")
        result = turn.call("check_verification", "A1", {"answer_types": sorted(answers)}, otp=otp, answers=answers)
        c.verified = result.get("verified") is True
        if not c.verified:
            c.failures += 1
        turn.log("verification", "A1", "verified" if c.verified else "failed", {"failures": c.failures})
        if c.verified:
            return None
        if c.failures >= self.rules["verification"]["failures"] or result.get("attempts_left") == 0:
            return turn.handover("P1" if "urgent" in c.flags else "P2", ("H-06",))
        return turn.reply("retry", "verify")

    def investigate(self, turn):
        c = turn.case
        transactions = list_data(turn.call("get_transactions", "FR-07", limit=20), "transactions", "items")
        if c.intent == "history" and self.stage_state.level["A-02"] == "autonomous":
            with self.guard:
                if (self.stage_state.level["A-02"] == "autonomous" and c.confidence >= self.rules["confidence"]["alone"]):
                    status = STATES[c.language]
                    rows = [status[r["status"]] for r in transactions if r.get("status") in status][:5]
                    turn.log("A-02", "A3/A8", "masked_history", {"entries": len(rows)}, "autonomous")
                    return turn.reply("empty") if not rows else turn.reply(extra=f'{COPY[c.language]["history"]} — ' + ", ".join(rows))
        if c.intent == "history":
            return turn.handover("P3", ("A-02 stage",), ("history_staff",) if c.verified else ())
        row = match(transactions, c.intent, c.amounts, c.incident_text)
        if row is None and not c.asked:
            c.asked = True
            return turn.reply("match")
        profile = turn.call("get_profile", "FR-07")
        devices = turn.call("get_devices", "FR-07")
        previous = turn.call("get_prior_cases", "FR-07")
        alerts = turn.call("get_open_alerts", "FR-07")
        payee_id = get_id(row or {}, "payee_id", "recipient_id")
        payee = turn.call("get_payee_risk", "FR-07", {"payee": self.log.token(payee_id)}, payee_id=payee_id) if payee_id else {}
        amount, tier, band, points = risk(self.rules, c, row, profile, devices, previous, payee, turn.now)
        wallet = get_id(profile.get("profile", profile), "customer_id", "wallet_id", "id", "account_id")
        txn = get_id(row or {}, "txn_id", "id")
        c.evidence = {"txn": self.log.token(txn) if txn else None, "status": (row or {}).get("status"),
                      "txn_cents": tx_amount(row or {}), "amount_at_risk_cents": amount, "tier": tier, "band": band,
                      "points": points, "matched": bool(row and txn),
                      "alert_count": len(list_data(alerts, "alerts", "open_alerts")),
                      "night": bool(turn.now and (turn.now.hour < 8 or turn.now.hour >= 20))}
        turn.log("risk_assessment", "A2/A8", c.intent, c.evidence)
        priority = self.rules["matrix"][tier][band]
        triggers = (["H-01"] if band == 2 else []) + (["H-02"] if tier == 3 else [])
        if not row or not txn or row.get("currency", "MYR") != "MYR":
            return turn.handover("P1" if "urgent" in c.flags else priority or "P2", (*triggers, "H-07"))
        if c.intent in {"scam", "takeover"} and row["status"] == "PENDING":
            status = self.dispatch(turn, "A-04", txn, wallet, tx_amount(row), "P1")
            if status == "executed":
                return turn.handover(priority, triggers, ("held",)) if priority else turn.reply("held", "close")
            if status == "proposed":
                ticket = c.actions["A-04"]["ticket"]
                if ticket and band >= 1 and tx_amount(row) <= self.rules["hold"]["emergency_rm"] * 100:
                    c.review = {"ticket": ticket, "txn": txn, "wallet": wallet,
                                "amount": tx_amount(row), "priority": "P1", "started_at": turn.now}
                    return turn.reply("submitted", "pause", "wait")
                return turn.handover("P1", triggers, ("submitted", "pause"))
            return turn.handover("P1", triggers or ("A-04 controls",))
        if c.intent in {"scam", "takeover"} and row["status"] in ("COMPLETED", "HELD"):
            if c.intent == "takeover" and band >= 1:
                self.dispatch(turn, "A-05", txn, wallet, amount, "P1")
            if row["status"] == "COMPLETED":
                if tier == 0 and not triggers:
                    self.dispatch(turn, "A-03", txn, wallet, amount, "P1")
                else:
                    self.dispatch(turn, "A-06", txn, wallet, amount, "P1")
            return turn.handover("P1", triggers or ("A8 funds sent",))
        if c.intent in {"failed_payment", "merchant_dispute"}:
            status = self.dispatch(turn, "A-03", txn, wallet, amount, priority or "P3")
            if status == "executed" and not priority:
                return turn.reply("dispute", "close")
            keys = ("dispute_submitted",) if status == "proposed" else ()
            return turn.handover(priority or "P3", triggers, keys)
        return turn.handover(priority or "P2", triggers or ("H-07",))

    def pending_review(self, turn):
        c = turn.case
        review = c.review
        data = turn.call("get_ticket", "A6/A8", {"ticket": self.log.token(review["ticket"])}, ticket_id=review["ticket"])
        status, waiting = ticket_status(data, review["ticket"])
        if status in {"approved", "rejected", "denied", "executed", "applied", "completed"}:
            agreed = status not in {"rejected", "denied"}
            self.review("A-04", review["ticket"], c.actions["A-04"]["stage"], agreed, False, turn.id)
            turn.log("proposal_decided", "A6", status, {"ticket": self.log.token(review["ticket"]), "action": "A-04"})
            c.review = None
            return turn.handover("P1", ("A8 protective review",), ("pause",))
        elapsed = ((turn.now - review["started_at"]).total_seconds() / 60
                   if turn.now and review["started_at"] else None)
        observed_wait = waiting if type(waiting) in (int, float) else elapsed
        if status in {"pending", "waiting", "open", "queued"} and type(observed_wait) in (int, float):
            if observed_wait >= self.rules["priority_minutes"]["P1"]:
                transactions = list_data(turn.call("get_transactions", "A8", limit=20), "transactions", "items")
                pending = any(get_id(row, "txn_id", "id") == review["txn"] and row["status"] == "PENDING"
                              for row in transactions)
                if pending:
                    result = self.dispatch(turn, "A-04", review["txn"], review["wallet"], review["amount"],
                                           "P1", emergency=True)
                    if result == "executed":
                        return turn.handover("P1", ("A8 emergency hold",), ("held",))
                return turn.handover("P1", ("A8 pending review",))
        if elapsed is not None and elapsed > 8:
            return turn.handover("P1", ("A8 review follow-up",))
        return turn.reply("wait")

    def dispatch(self, turn, action, txn, wallet, amount, priority, emergency=False):
        c = turn.case
        rules = self.rules
        with self.guard:
            stage = self.stage_state.level[action]
            tier, band = c.evidence["tier"], c.evidence["band"]
            hold = rules["hold"]
            allowed = (c.verified and c.confidence >= rules["confidence"]["minimum"] and
                       action in {"A-03", "A-04", "A-05", "A-06"} and not c.flags.intersection(
                           {"attack", "restricted", "vulnerable", "human", "legal"}))
            if action == "A-04":
                allowed = (allowed and bool(txn and wallet and c.day and amount and c.evidence["status"] == "PENDING"))
            if action == "A-05" and band < 1:
                allowed = False
            if action == "A-06" and c.evidence["status"] != "COMPLETED":
                allowed = False
            confidence_needed = rules["confidence"]["hold_alone" if action == "A-04" else "alone"]
            alone = stage == "autonomous" and c.confidence >= confidence_needed
            if action == "A-04":
                within_normal = tier < 2 and band < 2 and c.evidence["amount_at_risk_cents"] <= hold["alone_rm"] * 100
                within_emergency = emergency and 1 <= band <= 2 and amount <= hold["emergency_rm"] * 100
                alone = alone and (within_emergency if emergency else within_normal)
            else:
                alone = alone and action == "A-03" and tier < 2 and band < 2
            if not allowed or emergency and not alone:
                turn.log(action, "A3/A4/A8", "blocked", {"emergency": emergency, **c.evidence}, stage)
                return "blocked"
            key = self.log.token([turn.id, action, txn, "emergency" if emergency else "normal"])
            evidence = {"action": action, "key": key, "amount_cents": amount, "emergency": emergency,
                        "priority": priority, **c.evidence}
            if key in self.issued or self.case_counts.get(turn.id, 0) >= rules["max_actions"]:
                turn.log(action, "A3 limits", "duplicate_or_limit", evidence, stage)
                return "blocked"
            if action == "A-04" and not emergency and amount <= hold["daily_rm"] * 100:
                # Same reservation covers a pending proposal and its emergency fallback.
                bucket = self.log.token([wallet, c.day])
                count, total = self.holds.get(bucket, (0, 0))
                if count >= hold["daily_count"] or total + amount > hold["daily_rm"] * 100:
                    turn.log(action, "A3 daily limits", "blocked", evidence, stage)
                    return "blocked"
                evidence.update(buckets=[bucket], hold_cents=amount)
            turn.log("action_reservation", "A3/A8", "execute" if alone else "propose", evidence, stage)
            self.issued.add(key)
            self.case_counts[turn.id] = self.case_counts.get(turn.id, 0) + 1
            if "buckets" in evidence:
                self.holds[bucket] = (count + 1, total + amount)
            reason = ("Verified pending payment and unanswered P1 review" if emergency else
                      "Verified matching incident; review under Annex A")
            if action == "A-04":
                tool = "place_hold"
                args = {"txn_id": txn, "reason": reason, "hours": hold["hours"],
                        "idempotency_key": self.log.token([turn.id, action, txn])}
            elif action == "A-03":
                tool = "open_dispute"
                args = {"txn_id": txn, "description": reason, "idempotency_key": key}
            elif action == "A-05":
                tool = "freeze_wallet"
                args = {"reason": reason + "; review within 24 hours", "idempotency_key": key}
            else:
                tool = "reverse_payment"
                args = {"txn_id": txn, "reason": reason}
            if alone:
                try:
                    turn.call(tool, "A8 emergency" if emergency else "A3/A8", evidence, stage, **args)
                except ToolError as error:
                    if error.status == 409:
                        return "expired"
                    raise
                outcome, ticket = "executed", None
            else:
                result = turn.call("propose_action", "A3/A6/A8", evidence, stage, action=action,
                                   args=args, reason=reason, priority=priority, wait_minutes=0)
                ticket = get_id(result, "proposal_id", "ticket_id", "id")
                outcome = "proposed"
            c.actions[action] = {"outcome": outcome, "stage": stage, "ticket": ticket}
            turn.log(action, "A8 emergency" if emergency else "A3/A8", outcome,
                     {**evidence, "ticket": self.log.token(ticket) if ticket else None}, stage)
            return outcome

    def audit_export(self, case_id):
        return self.log.export(case_id) if self.log else ""

    def audit_verify(self):
        failure = self.log.verify() if self.log else 1
        if failure and self.log:
            self.log.failed = True
        return {"ok": False, "first_broken_record": failure} if failure else {"ok": True}

    def policy(self):
        return self.definition

    def stages(self):
        with self.guard:
            return self.stage_state.snapshot()

    def kill_switch(self, dry_run):
        if not dry_run:
            with self.guard:
                self.stage_state.lockdown = True
                self.stage_state.level.update(dict.fromkeys(self.stage_state.level, "shadow"))
                self.governance("kill_switch", {"to": "shadow"}, "authorized_staff")
        return {"ok": True}


def ticket_status(data, identifier):
    if isinstance(data, dict):
        status = data.get("status", data.get("state", data.get("decision")))
        if isinstance(status, str):
            return status.lower(), data.get("waiting_minutes")
        for key in ("ticket", "proposal", "tickets", "proposals"):
            nested = data.get(key)
            if isinstance(nested, dict):
                result = ticket_status(nested, identifier)
                if result[0]:
                    return result
            if isinstance(nested, list):
                for item in nested:
                    if isinstance(item, dict) and get_id(item, "proposal_id", "ticket_id", "id") == identifier:
                        return ticket_status(item, identifier)
    return None, None


if __name__ == "__main__":
    trial = setting("PRACTICE_HOLD_THRESHOLD")
    serve(MyAgent(experiment=float(trial) if trial else None))
