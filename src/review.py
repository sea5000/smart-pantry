"""Human review queue: unsure suggestions, plus a random sample of sure ones, wait for the
household user whose pantry it is. They must give a reason."""
import itertools

THRESHOLD = 0.7     # below this the model doesn't order on its own
SAMPLE_RATE = 0.05  # share of sure orders a person spot-checks anyway
MAX_QTY = 50        # most a reviewer can order of one item

_ids = itertools.count(1)


def review_reason(confidence, rng):
    """Why a suggestion needs a person, or None if it doesn't."""
    if confidence < THRESHOLD:
        return "low_confidence"
    if rng.random() < SAMPLE_RATE:
        return "random_sample"  # checks the model, and that reviewers don't just click yes
    return None


class ReviewQueue:
    def __init__(self, pantry):
        self.pantry = pantry
        self.pending = {}  # case id -> case

    def add(self, user, item, qty, confidence, why):
        case_id = next(_ids)
        self.pending[case_id] = {"id": case_id, "user": user, "item": item,
                                 "qty": qty, "confidence": confidence, "why": why}
        return case_id

    def approve(self, case_id, reviewer, reason):
        case = self.pending[case_id]
        return self._decide(case, "approved", case["qty"], reviewer, reason)

    def override(self, case_id, reviewer, reason, qty):
        return self._decide(self.pending[case_id], "overridden", qty, reviewer, reason)

    def _decide(self, case, action, qty, reviewer, reason):
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("reviewer is required")
        if reviewer != case["user"]:
            raise PermissionError("only the household can review its own orders")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason is required")
        if not isinstance(qty, int) or not 0 <= qty <= MAX_QTY:
            raise ValueError(f"qty must be 0 to {MAX_QTY}")
        inputs = {k: v for k, v in case.items() if k != "user"}  # no raw name in the hash
        self.pantry.log.record(case["user"], action, inputs, qty, case["confidence"],
                               self.pantry.model_version, reviewer=reviewer, reason=reason)
        del self.pending[case["id"]]
        if qty > 0:
            self.pantry.orders.append({"user": case["user"], "item": case["item"], "qty": qty})
        return action
