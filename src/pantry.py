import math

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
    def __init__(self):
        self.stock = {}   # (user, item) -> qty
        self.uses = {}    # (user, item) -> [qty per day]
        self.orders = []  # {"user", "item", "qty"}

    def add_stock(self, user, item, qty):
        self.stock[(user, item)] = self.stock.get((user, item), 0) + qty

    def use(self, user, item, qty):
        self.stock[(user, item)] = self.stock.get((user, item), 0) - qty
        self.uses.setdefault((user, item), []).append(qty)

    def reorder(self, user, item):
        """The only way an order gets placed."""
        stock = self.stock.get((user, item), 0)
        s = suggest_reorder(stock, self.uses.get((user, item), []))
        if s["qty"] > 0:
            self.orders.append({"user": user, "item": item, "qty": s["qty"]})
            return "ordered"
        return "no_order"
