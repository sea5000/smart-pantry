"""Decision audit log: append-only, pseudonymized, tamper-evident, with a retention date.

Hashes are keyed with AUDIT_KEY, so someone without the key can't rebuild a valid
chain. The newest hash + entry count also go in a separate head file, so cutting
entries off the end (or deleting the log) gets caught. In production the head
would live in a different store than the log."""
import hashlib
import hmac
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RETAIN_DAYS = 730  # 2 years; recorded per entry, purging isn't built yet
GENESIS = "0" * 64


def _key():
    # key lives outside the repo; no key means no logging, never a raw id
    key = os.environ.get("AUDIT_KEY")
    if not key:
        raise RuntimeError("AUDIT_KEY not set")
    return key.encode()


def pseudonym(user):
    return hmac.new(_key(), user.encode(), hashlib.sha256).hexdigest()[:16]


def _hash(obj):
    data = json.dumps(obj, sort_keys=True).encode()
    return hmac.new(_key(), data, hashlib.sha256).hexdigest()


class AuditLog:
    def __init__(self, path):
        self.path = Path(path)
        self.head = Path(str(path) + ".head")

    def entries(self):
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def record(self, user, action, inputs, output, confidence, model_version,
               reviewer=None, reason=None):
        old = self.entries()
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "subject": pseudonym(user),
            "action": action,
            "model_version": model_version,
            "input_hash": _hash(inputs),
            "output": output,
            "confidence": confidence,
            "reviewer": pseudonym(reviewer) if reviewer else None,  # reviewers are users too
            "reason": reason,
            "retain_until": (date.today() + timedelta(days=RETAIN_DAYS)).isoformat(),
            "prev": old[-1]["hash"] if old else GENESIS,
        }
        entry["hash"] = _hash(entry)
        with self.path.open("a") as f:
            f.write(json.dumps(entry) + "\n")
        self.head.write_text(json.dumps({"hash": entry["hash"], "count": len(old) + 1}))
        return entry

    def verify_chain(self):
        entries = self.entries()
        head = json.loads(self.head.read_text()) if self.head.exists() else {"hash": GENESIS, "count": 0}
        if head["count"] != len(entries):
            return False  # entries cut off the end, or the log deleted
        prev = GENESIS
        for e in entries:
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["prev"] != prev or _hash(body) != e["hash"]:
                return False
            prev = e["hash"]
        return prev == head["hash"]

    def for_user(self, user):
        p = pseudonym(user)
        return [e for e in self.entries() if e["subject"] == p]
