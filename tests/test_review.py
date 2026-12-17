import pytest

from src.audit import pseudonym


def test_unsure_item_waits_for_review(pantry):
    assert pantry.reorder("anna", "eggs") == "pending_review"
    assert pantry.orders == []
    assert len(pantry.queue.pending) == 1


def test_sure_item_skips_review(pantry):
    assert pantry.reorder("anna", "milk") == "ordered"
    assert pantry.queue.pending == {}


def test_approve_needs_a_reason(pantry):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    with pytest.raises(ValueError):
        pantry.queue.approve(case_id, reviewer="anna", reason="  ")
    assert pantry.orders == [] and case_id in pantry.queue.pending


def test_approve_orders_and_logs_reviewer(pantry):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    pantry.queue.approve(case_id, reviewer="anna", reason="baking this week")
    assert pantry.orders == [{"user": "anna", "item": "eggs", "qty": 10}]
    last = pantry.log.entries()[-1]
    assert last["action"] == "approved" and last["reviewer"] == pseudonym("anna")


def test_override_uses_human_qty_and_is_logged(pantry):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    pantry.queue.override(case_id, reviewer="anna", reason="only need a few", qty=4)
    assert pantry.orders == [{"user": "anna", "item": "eggs", "qty": 4}]
    last = pantry.log.entries()[-1]
    assert last["action"] == "overridden" and last["output"] == 4
    assert pantry.log.verify_chain()


def test_some_sure_orders_get_spot_checked(pantry):
    from tests.conftest import FixedRng
    pantry.rng = FixedRng(0.0)  # under SAMPLE_RATE, so this one is sampled
    assert pantry.reorder("anna", "milk") == "pending_review"
    assert pantry.orders == []
    case = next(iter(pantry.queue.pending.values()))
    assert case["why"] == "random_sample"
    assert pantry.log.entries()[-1]["reason"] == "random_sample"


def test_sample_rate_is_roughly_right(tmp_path):
    import random
    from src.pantry import Pantry
    from src.review import SAMPLE_RATE
    p = Pantry(tmp_path / "audit.jsonl", rng=random.Random(42))
    p.add_stock("anna", "milk", 0)
    for _ in range(5):
        p.use("anna", "milk", 1)
    results = [p.reorder("anna", "milk") for _ in range(1000)]
    sampled = results.count("pending_review") / len(results)
    assert 0.02 < sampled < 0.08  # around SAMPLE_RATE (5%)
    assert SAMPLE_RATE == 0.05


@pytest.mark.parametrize("reviewer,reason,qty", [
    ("   ", "fine", 4),      # blank reviewer
    ("anna", 123, 4),       # reason not text
    ("anna", "fine", -5),   # negative order
    ("anna", "fine", 1000), # way over the cap
])
def test_bad_review_input_is_rejected(pantry, reviewer, reason, qty):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    n = len(pantry.log.entries())
    with pytest.raises(ValueError):
        pantry.queue.override(case_id, reviewer=reviewer, reason=reason, qty=qty)
    assert pantry.orders == [] and len(pantry.log.entries()) == n


def test_review_log_hash_has_no_raw_name(pantry):
    """input_hash must not be a hash of anything holding the user's name."""
    import hashlib
    import json
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    case = dict(pantry.queue.pending[case_id])
    pantry.queue.approve(case_id, reviewer="anna", reason="baking")
    plain = hashlib.sha256(json.dumps(case, sort_keys=True).encode()).hexdigest()
    assert pantry.log.entries()[-1]["input_hash"] != plain


def test_reviewer_name_never_logged(pantry):
    """The reviewer is a household user, so their name gets the same pseudonym treatment."""
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    pantry.queue.approve(case_id, reviewer="anna", reason="baking")
    assert "anna" not in pantry.log.path.read_text()


def test_only_the_household_can_review(pantry):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    n = len(pantry.log.entries())
    with pytest.raises(PermissionError):
        pantry.queue.approve(case_id, reviewer="ben", reason="looks fine")
    assert pantry.orders == [] and case_id in pantry.queue.pending
    assert len(pantry.log.entries()) == n
