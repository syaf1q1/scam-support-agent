"""Append decisions from ordinary simulator practice exports after the agent has stopped."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from agent import MyAgent


def import_reviews(folder):
    app = MyAgent(folder)
    if app.audit_verify() != {"ok": True}:
        raise ValueError("Requires the intact Shadow run's audit")
    proposals = {}
    for line in app.audit_export(None).splitlines():
        row = json.loads(line)
        if row["outcome"] == "proposed" and row["evidence"].get("ticket"):
            proposals[row["evidence"]["ticket"]] = row
    for path in sorted(folder.glob("practice*.json")):
        for case in json.loads(path.read_text(encoding="utf-8"))["cases"]:
            for review in case["proposals"]:
                ticket = review.get("proposal_id")
                status = review.get("status")
                if not ticket or status not in {"approved", "rejected"}:
                    continue
                action = proposals.get(app.log.token(ticket))
                if not action or action["case_id"] != case["case_id"] or action["action"] != review.get("action"):
                    continue
                # A rejection is a disagreement. Mark it critical only after a human safety review.
                app.review(action["action"], ticket, action["stage"], status == "approved", False, case["case_id"])
    return app.stages()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(import_reviews(args.folder), indent=2))
