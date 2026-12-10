"""Canonical audit chain and independently authenticated head. No payloads from tools or customers."""
import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from threading import Event, Lock, RLock

GENESIS = "0" * 64
FIELDS = ("case_id time actor action evidence policy_rule policy_version model_version prompt_version "
          "stage confidence outcome prev_hash hash").split()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def digest(record):
    return hashlib.sha256(canonical({k: v for k, v in record.items() if k != "hash"})).hexdigest()


def tag(key, value):
    return hmac.new(key, canonical(value), hashlib.sha256).hexdigest()


def first_broken_record(lines):
    previous = GENESIS
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
            if set(record) != set(FIELDS) or record["prev_hash"] != previous or record["hash"] != digest(record):
                return number
            previous = record["hash"]
        except (ValueError, TypeError, KeyError):
            return number
    return None


def verify_head(lines, anchor, key):
    try:
        position, head = anchor["count"], anchor["head"]
        if not hmac.compare_digest(anchor["mac"], tag(key, [position, head])):
            return 1
        if position != len(lines):
            return min(position, len(lines)) + 1
        last = json.loads(lines[-1])["hash"] if lines else GENESIS
        return None if hmac.compare_digest(head, last) else max(1, position)
    except (KeyError, ValueError, TypeError):
        return 1


class AuditLog:
    def __init__(self, path, key_path):
        self.path = Path(path)
        self.checkpoint = self.path.with_suffix(".anchor")
        self.lock = RLock()
        self.failed = False
        self.queue_guard = Lock()
        self.pending = []
        self.writing = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        key_path = Path(key_path)
        key_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with key_path.open("xb") as f:
                f.write(os.urandom(32))
        except FileExistsError:
            pass
        self.key = key_path.read_bytes()
        if len(self.key) != 32:
            raise ValueError("Invalid audit witness key")
        if not self.path.exists() and not self.checkpoint.exists():
            self._anchor(0, GENESIS)
        if self.verify() is not None:
            self.failed = True
        lines = self._lines()
        self.count = len(lines)
        self.head = GENESIS if self.failed or not lines else json.loads(lines[-1])["hash"]

    def token(self, value):
        return tag(self.key, ["identifier", value])[:24]

    def _lines(self):
        return self.path.read_text(encoding="utf-8").splitlines() if self.path.exists() else []

    def _anchor(self, count, head):
        tmp = self.checkpoint.with_suffix(".tmp")
        with tmp.open("wb") as f:
            f.write(canonical({"count": count, "head": head, "mac": tag(self.key, [count, head])}))
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(5):
            try:
                tmp.replace(self.checkpoint)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(.01 * (attempt + 1))

    def append(self, **record):
        done = Event()
        errors = []
        with self.queue_guard:
            self.pending.append((record, done, errors))
            leader = not self.writing
            self.writing = True
        if leader:
            self._drain()
        done.wait()
        if errors:
            raise OSError("audit write failed") from errors[0]

    def _drain(self):
        # A short collection window shares the durable flush across concurrent turns.
        time.sleep(.003)
        while True:
            with self.queue_guard:
                if not self.pending:
                    self.writing = False
                    return
                batch, self.pending = self.pending, []
            try:
                self._persist([record for record, _, _ in batch])
            except (OSError, ValueError, TypeError) as error:
                self.failed = True
                for _, _, errors in batch:
                    errors.append(error)
            finally:
                for _, done, _ in batch:
                    done.set()

    def _persist(self, records):
        with self.lock:
            if self.failed:
                raise OSError("audit unavailable")
            head = self.head
            entries = []
            for record in records:
                full = {field: record.get(field) for field in FIELDS}
                full["prev_hash"] = head
                full["hash"] = head = digest(full)
                entries.append(canonical(full) + b"\n")
            with self.path.open("ab") as f:
                f.writelines(entries)
                f.flush()
                os.fsync(f.fileno())
            self._anchor(self.count + len(entries), head)
            self.head = head
            self.count += len(entries)

    def export(self, case_id=None):
        with self.lock:
            lines = self._lines()
            if case_id:
                lines = [line for line in lines if json.loads(line)["case_id"] == case_id]
            return "".join(line + "\n" for line in lines)

    def verify(self):
        with self.lock:
            try:
                lines = self._lines()
                broken = first_broken_record(lines)
                return broken or verify_head(lines, json.loads(self.checkpoint.read_text()), self.key)
            except (OSError, ValueError):
                return 1
