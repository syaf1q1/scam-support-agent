"""Verification parsing, evidence matching and the Annex A risk matrix."""
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import re

from model import clean

MONTHS = ("january februari march april may june july august september october november december".split(),
          "januari february mac april mei jun julai ogos september oktober november disember".split())


def credentials(text):
    text = clean(text)
    code = re.search(r"\b(?:otp|kod|code)\s*(?:is|ialah|adalah|saya|:|=)?\s*(\d{4,8})\b", text)
    code = code or re.search(r"(?<![\w.])(\d{6})(?!\w|\.\d)", text)
    answers = {}
    email = re.search(r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b", text)
    if email:
        answers["email"] = email[0]
    amount = re.search(r"\b(?:last(?: completed)? (?:txn|transaction|amount|payment)|jumlah (?:transaksi|bayaran) terakhir)"
                       r"(?:\s+(?:amount|was|is|ialah|adalah|saya))*\s*[:=]?\s*(?:rm\s*)?(\d[\d,]*(?:\.\d{1,2})?)", text)
    amount = amount or re.search(r"\brm\s*(\d[\d,]*(?:\.\d{1,2})?)", text)
    if amount:
        answers["last_amount"] = amount[1].replace(",", "")
    month = re.search(r"\b(20\d{2})[-/](0[1-9]|1[0-2])(?:-\d\d)?\b", text)
    if month:
        answers["open_month"] = "-".join(month.groups())
    else:
        for index, pair in enumerate(zip(*MONTHS), 1):
            named_month = re.search(rf"\b(?:{pair[0]}|{pair[1]})[\s,]+(20\d{{2}})\b", text)
            if named_month:
                answers["open_month"] = f"{named_month[1]}-{index:02d}"
                break
    payee = re.search(r"\b(?:last payee|last person (?:i|you) paid|penerima terakhir)"
                      r"\s*(?:was|is|ialah|adalah|:|=)?\s+([\w' -]{1,60}?)(?=[.,;\n]|$)", text)
    if payee:
        answers["last_payee"] = payee[1].strip()
    return code[1] if code else None, answers


def list_data(result, *keys):
    if isinstance(result, list):
        return [row for row in result if isinstance(row, dict)]
    for key in keys:
        if isinstance(result.get(key), list):
            return list_data(result[key])
    return []


def get_id(record, *keys):
    return next((record[k] for k in keys if isinstance(record.get(k), str) and
                 re.fullmatch(r"[\w.-]{1,100}", record[k])), None)


def cents(amount):
    try:
        value = Decimal(str(amount))
        if value.is_finite() and Decimal("0") <= value <= Decimal("1000000000"):
            return int(value.quantize(Decimal(".01")) * 100)
    except InvalidOperation:
        pass
    return None


def tx_amount(row):
    return cents(row.get("amount", row.get("amount_rm")))


def outgoing(row):
    return str(row.get("direction", "outgoing")).lower() in {"outgoing", "out", "debit", "sent", "send"}


def moment(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except (AttributeError, TypeError, ValueError):
        return None


def recent(value, now, hours):
    at = moment(value)
    return bool(at and now and timedelta() <= now - at < timedelta(hours=hours))


def match(rows, intent, amounts, text):
    allowed = ("FAILED_DEBITED",) if intent == "failed_payment" else ("PENDING", "COMPLETED", "HELD")
    rows = [r for r in rows if outgoing(r) and r.get("status") in allowed and tx_amount(r) is not None]
    ids = [r for r in rows if (identifier := get_id(r, "txn_id", "id")) and
           re.search(rf"(?<![\w.-]){re.escape(identifier)}(?![\w.-])", text, re.I)]
    if ids:
        return ids[0] if len(ids) == 1 else None
    if amounts:
        targets = {cents(amount) for amount in amounts}
        exact = [r for r in rows if tx_amount(r) in targets]
        return exact[0] if len(exact) == 1 else None
    if len(rows) == 1:
        return rows[0]
    if intent in ("scam", "takeover"):
        pending = [r for r in rows if r["status"] == "PENDING"]
        if len(pending) == 1 and not re.search(r"already sent|already transferred|sudah (?:hantar|pindah)|telah dipindah", text, re.I):
            return pending[0]
    return None


def risk(rules, state, row, profile, devices, previous, payee, now):
    amount = max([tx_amount(row or {}) or 0, *(cents(a) or 0 for a in state.amounts)])
    tier = sum(amount >= limit * 100 for limit in rules["amount_tiers_rm"])
    flags = state.flags
    profile = profile.get("profile", profile)
    age = profile.get("account_age_days")
    payee_count = payee.get("previous_payments", payee.get("prior_payments"))
    if isinstance(payee_count, list):
        payee_count = len(payee_count)
    senders = payee.get("distinct_senders_72h")
    registered = devices.get("registered_device", devices.get("registered"))
    session = devices.get("current_session_device", devices.get("session_device", devices.get("current_device")))
    factors = {
        "sent": (row or {}).get("status") == "COMPLETED" and state.intent in ("scam", "takeover"),
        "new_account": (type(age) in (int, float) and 0 <= age < 30)
            or recent(profile.get("opened_at", profile.get("account_opened")), now, 720),
        "new_payee": payee_count == 0 or (row or {}).get("new_payee") is True,
        "device_change": devices.get("changed_last_24h") is True or devices.get("new_device") is True
            or bool(registered and session and registered != session)
            or any((e.get("new_device") is True or e.get("new_location") is True)
                    and recent(e.get("time", e.get("timestamp")), now, 24)
                    for e in list_data(devices, "login_events", "events")),
        "impersonation": "impersonation" in flags,
        "pressure": "pressure" in flags,
        "repeat_victim": any(re.search("scam|fraud|takeover", str(c.get("type", c.get("case_type", ""))), re.I)
                             and recent(c.get("time", c.get("created_at", c.get("date"))), now, 2160)
                             for c in list_data(previous, "cases", "prior_cases")),
        "mule": payee.get("mule_indicator") is True or (type(senders) is int and senders > 5),
    }
    points = {"amount_tier": tier, **{key: rules["risk_points"][key] for key, applies in factors.items() if applies}}
    score = sum(points.values())
    band = sum(score >= boundary for boundary in rules["band_boundaries"])
    return amount, tier, band, points
