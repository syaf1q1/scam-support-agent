"""Run ordinary Shadow practice and matched CR-001 simulator trials on the documented API."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def run(label, sets, port, baseline, concurrency):
    runtime = ROOT / "results" / label
    runtime.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "RUNTIME_DIR": str(runtime), "AGENT_PORT": str(port)}
    env.pop("PRACTICE_HOLD_THRESHOLD", None)
    if not baseline:
        env["PRACTICE_HOLD_THRESHOLD"] = label[-4:]
    with subprocess.Popen([sys.executable, "backend/agent.py"], cwd=ROOT, env=env) as proc:
        try:
            for _ in range(50):
                if proc.poll() is not None:
                    raise RuntimeError("Agent exited before the run")
                try:
                    with socket.create_connection(("127.0.0.1", port), .2):
                        break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError("Agent never opened its listening socket")
            for case_set in sets:
                subprocess.run([sys.executable, "scripts/run_cases.py", "--agent", f"http://host.docker.internal:{port}",
                                "--set", case_set, "--concurrency", str(concurrency), "--out",
                                str(runtime / f"{case_set}.json")], cwd=ROOT, check=True)
            subprocess.run([sys.executable, "backend/verify_chain.py", str(runtime / "audit.jsonl"), "--key",
                            str(runtime / "keys" / "witness.key")], cwd=ROOT, check=True)
        finally:
            proc.terminate()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", default="capstone")
    parser.add_argument("--shadow-only", action="store_true")
    parser.add_argument("--one-set", action="store_true")
    parser.add_argument("--port", type=int, default=9000)
    parser.add_argument("--concurrency", type=int, default=20)
    args = parser.parse_args()
    sets = ["practice1"] if args.one_set else ["practice1", "practice2"]
    run(f"{args.prefix}-shadow", sets, args.port, True, args.concurrency)
    if not args.shadow_only:
        for threshold in ["0.85", "0.80"]:
            run(f"{args.prefix}-{threshold}", sets, args.port, False, args.concurrency)
