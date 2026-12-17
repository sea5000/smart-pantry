"""Human review queue: unsure suggestions wait for a person, who must give a reason."""
import itertools

THRESHOLD = 0.7  # below this the model doesn't order on its own

_ids = itertools.count(1)


def needs_review(confidence):
    return confidence < THRESHOLD


class ReviewQueue:
    def __init__(self, pantry):
        self.pantry = pantry
        self.pending = {}  # case id -> case

    def add(self, user, item, qty, confidence):
        case_id = next(_ids)
        self.pending[case_id] = {"id": case_id, "user": user, "item": item,
                                 "qty": qty, "confidence": confidence}
        return case_id

    def approve(self, case_id, reviewer, reason):
        case = self.pending[case_id]
        return self._decide(case, "approved", case["qty"], reviewer, reason)

    def override(self, case_id, reviewer, reason, qty):
        return self._decide(self.pending[case_id], "overridden", qty, reviewer, reason)

    def _decide(self, case, action, qty, reviewer, reason):
        if not reviewer or not (reason or "").strip():
            raise ValueError("reviewer and reason are required")
        self.pantry.log.record(case["user"], action, case, qty, case["confidence"],
                               self.pantry.model_version, reviewer=reviewer, reason=reason)
        del self.pending[case["id"]]
        if qty > 0:
            self.pantry.orders.append({"user": case["user"], "item": case["item"], "qty": qty})
        return action
