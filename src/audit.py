"""Decision audit log: append-only, pseudonymized, tamper-evident, with a retention date."""
import hashlib
import hmac
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RETAIN_DAYS = 730  # 2 years, then the entry should be purged
GENESIS = "0" * 64


def pseudonym(user):
    # key lives outside the repo; no key means no logging, never a raw id
    key = os.environ.get("AUDIT_KEY")
    if not key:
        raise RuntimeError("AUDIT_KEY not set")
    return hmac.new(key.encode(), user.encode(), hashlib.sha256).hexdigest()[:16]


def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


class AuditLog:
    def __init__(self, path):
        self.path = Path(path)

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
            "reviewer": reviewer,
            "reason": reason,
            "retain_until": (date.today() + timedelta(days=RETAIN_DAYS)).isoformat(),
            "prev": old[-1]["hash"] if old else GENESIS,
        }
        entry["hash"] = _hash(entry)
        with self.path.open("a") as f:
            f.write(json.dumps(entry) + "\n")
        return entry

    def verify_chain(self):
        prev = GENESIS
        for e in self.entries():
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["prev"] != prev or _hash(body) != e["hash"]:
                return False
            prev = e["hash"]
        return True

    def for_user(self, user):
        p = pseudonym(user)
        return [e for e in self.entries() if e["subject"] == p]
