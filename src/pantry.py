import math
import random

from .audit import AuditLog
from .review import ReviewQueue, review_reason

MODEL_VERSION = "rule-v1"
DAYS_AHEAD = 7
FULL_CONFIDENCE_AT = 5  # use events needed before we trust the rate


def suggest_reorder(stock, uses):
    """uses = amounts used per day, oldest first."""
    if not uses:
        return {"qty": 0, "confidence": 0.0}
    daily = sum(uses) / len(uses)
    qty = max(0, math.ceil(daily * DAYS_AHEAD - stock))
    confidence = min(1.0, len(uses) / FULL_CONFIDENCE_AT)
    return {"qty": qty, "confidence": confidence}


class Pantry:
    def __init__(self, log_path, rng=None):
        self.stock = {}   # (user, item) -> qty
        self.uses = {}    # (user, item) -> [qty per day]
        self.orders = []  # {"user", "item", "qty"}
        self.log = AuditLog(log_path)
        self.queue = ReviewQueue(self)
        self.model_version = MODEL_VERSION
        self.rng = rng or random.Random()  # tests pass a seeded one

    def add_stock(self, user, item, qty):
        self.stock[(user, item)] = self.stock.get((user, item), 0) + qty

    def use(self, user, item, qty):
        self.stock[(user, item)] = self.stock.get((user, item), 0) - qty
        self.uses.setdefault((user, item), []).append(qty)

    def reorder(self, user, item):
        """Every order starts here; unsure ones (and a random few sure ones) go to review."""
        inputs = {"item": item, "stock": self.stock.get((user, item), 0),
                  "uses": self.uses.get((user, item), [])}
        s = suggest_reorder(inputs["stock"], inputs["uses"])
        why = None
        if s["qty"] == 0:
            action = "no_order"
        else:
            why = review_reason(s["confidence"], self.rng)
            action = "pending_review" if why else "ordered"
        # log first: if logging fails, nothing gets ordered
        self.log.record(user, action, inputs, s["qty"], s["confidence"], self.model_version,
                        reason=why)
        if action == "ordered":
            self.orders.append({"user": user, "item": item, "qty": s["qty"]})
        elif action == "pending_review":
            self.queue.add(user, item, s["qty"], s["confidence"], why)
        return action
