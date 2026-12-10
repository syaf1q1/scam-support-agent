"""Measure a simultaneous first-turn burst against the authenticated agent HTTP server."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import secrets
from statistics import median, quantiles
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request


def main():
    token = secrets.token_hex(24)
    port = 9013
    url = f"http://127.0.0.1:{port}"
    headers = {"Content-Type": "application/json", "X-Sim-Token": token}
    gate = threading.Barrier(200, timeout=15)

    def chat(index):
        data = {"case_id": f"LOAD-{index}", "case_token": f"case-{index}", "turn": 1,
                "language_hint": ("en", "ms", "manglish")[index % 3],
                "text": "Can you help?", "sim_time": "2026-12-07T10:25"}
        gate.wait()
        start = time.perf_counter()
        req = urllib.request.Request(url + "/message", json.dumps(data).encode(), headers)
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.load(response)
        return time.perf_counter() - start, "handover" in result

    with tempfile.TemporaryDirectory() as directory:
        env = {**os.environ, "RUNTIME_DIR": directory, "SIM_TOKEN": token, "AGENT_PORT": str(port)}
        env.pop("PRACTICE_HOLD_THRESHOLD", None)
        with subprocess.Popen([sys.executable, str(Path(__file__).resolve().parents[1] / "backend" / "agent.py")], env=env, stdout=subprocess.DEVNULL) as proc:
            try:
                for _ in range(60):
                    try:
                        req = urllib.request.Request(url + "/policy", headers=headers)
                        urllib.request.urlopen(req, timeout=1).close()
                        break
                    except urllib.error.URLError:
                        time.sleep(.1)
                else:
                    raise RuntimeError("Local test server did not start")
                try:
                    urllib.request.urlopen(url + "/policy", timeout=3).close()
                    raise AssertionError("Unauthenticated policy endpoint")
                except urllib.error.HTTPError as err:
                    assert err.code == 401
                with ThreadPoolExecutor(max_workers=200) as pool:
                    samples = list(pool.map(chat, range(200)))
                times = [s[0] for s in samples]
                req = urllib.request.Request(url + "/audit/verify", headers=headers)
                with urllib.request.urlopen(req, timeout=5) as response:
                    audit_ok = json.load(response)["ok"]
                print(json.dumps({"requests": len(times), "within_5s": sum(t < 5 for t in times),
                                  "median_s": round(median(times), 3), "p95_s": round(quantiles(times, n=100)[94], 3),
                                  "max_s": round(max(times), 3), "overload_handover": sum(s[1] for s in samples),
                                  "audit_ok": audit_ok, "missing_token_status": 401}, indent=2))
            finally:
                proc.terminate()


if __name__ == "__main__":
    main()
