import pytest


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
        pantry.queue.approve(case_id, reviewer="elisabed", reason="  ")
    assert pantry.orders == [] and case_id in pantry.queue.pending


def test_approve_orders_and_logs_reviewer(pantry):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    pantry.queue.approve(case_id, reviewer="elisabed", reason="baking this week")
    assert pantry.orders == [{"user": "anna", "item": "eggs", "qty": 10}]
    last = pantry.log.entries()[-1]
    assert last["action"] == "approved" and last["reviewer"] == "elisabed"


def test_override_uses_human_qty_and_is_logged(pantry):
    pantry.reorder("anna", "eggs")
    case_id = next(iter(pantry.queue.pending))
    pantry.queue.override(case_id, reviewer="elisabed", reason="only need a few", qty=4)
    assert pantry.orders == [{"user": "anna", "item": "eggs", "qty": 4}]
    last = pantry.log.entries()[-1]
    assert last["action"] == "overridden" and last["output"] == 4
    assert pantry.log.verify_chain()
