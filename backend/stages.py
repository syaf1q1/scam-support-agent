"""Stage state derived from audited records and human review evidence."""
from collections import defaultdict
import json

LEVELS = ("shadow", "approval", "autonomous")


class Stages:
    def __init__(self, rules, records):
        self.rules = rules
        self.level = dict.fromkeys(rules["actions"], "shadow")
        self.reviews = defaultdict(dict)
        self.lockdown = False
        self.reason = dict.fromkeys(self.level, "Initial shadow stage")
        for line in records.splitlines():
            self.apply(json.loads(line))

    def apply(self, record):
        evidence = record["evidence"]
        if record["action"] == "kill_switch":
            self.lockdown = True
            for action in self.level:
                self.level[action] = "shadow"
                self.reason[action] = "Kill switch"
        elif record["action"] == "stage_change":
            action = evidence["action"]
            self.level[action] = evidence["to"]
            self.reason[action] = evidence["reason"]
            if evidence.get("unlock"):
                self.lockdown = False
        elif record["action"] == "review":
            self.reviews[evidence["action"]][evidence["review_id"]] = evidence

    def metrics(self, action):
        reviews = list(self.reviews[action].values())
        policy = self.rules["review"]
        eligible = [r for r in reviews if r["stage"] in ("shadow", "approval")][-policy["promotion_cases"]:]
        recent = reviews[-policy["demotion_cases"]:]
        return {
            "stage": self.level[action],
            "cases": len(eligible),
            "agreement": sum(r["agree"] for r in eligible) / len(eligible) if eligible else None,
            "critical_disagreements": sum(r["critical"] for r in eligible),
            "recent_cases": len(recent),
            "error_rate": sum(not r["agree"] for r in recent) / len(recent) if recent else None,
            "reason": self.reason[action],
        }

    def proposal(self, action, latest_critical=False):
        info = self.metrics(action)
        stats = self.rules["review"]
        level = LEVELS.index(info["stage"])
        ceiling = LEVELS.index(self.rules["actions"][action]["ceiling"])
        if level and (latest_critical or (info["recent_cases"] >= stats["demotion_cases"]
                                         and info["error_rate"] > stats["maximum_error"])):
            return LEVELS[level - 1], "Demotion after review"
        if (not self.lockdown and level < ceiling and info["cases"] >= stats["promotion_cases"]
                and info["agreement"] >= stats["minimum_agreement"] and not info["critical_disagreements"]):
            return LEVELS[level + 1], "A6 eligible, Chief Compliance Officer approval needed"
        return None, None

    def snapshot(self):
        snapshot = {}
        for action in self.level:
            metrics = self.metrics(action)
            proposed, reason = self.proposal(action)
            snapshot[action] = {**metrics, "eligible_stage": proposed, "eligibility_reason": reason}
        return snapshot
