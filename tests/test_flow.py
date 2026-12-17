from src.pantry import suggest_reorder


def test_suggest_covers_a_week():
    s = suggest_reorder(stock=2, uses=[1, 1, 1, 1, 1])
    assert s == {"qty": 5, "confidence": 1.0}


def test_new_item_is_unsure():
    assert suggest_reorder(stock=0, uses=[2])["confidence"] < 0.5


def test_sure_item_gets_ordered(pantry):
    assert pantry.reorder("anna", "milk") == "ordered"
    assert pantry.orders == [{"user": "anna", "item": "milk", "qty": 5}]


def test_end_to_end(pantry):
    """One sure item, one unsure item: governance on every step."""
    import json
    from src.export import export_user_data

    assert pantry.reorder("anna", "milk") == "ordered"
    assert pantry.reorder("anna", "eggs") == "pending_review"
    case_id = next(iter(pantry.queue.pending))
    pantry.queue.approve(case_id, reviewer="elisabed", reason="baking this week")

    assert [o["item"] for o in pantry.orders] == ["milk", "eggs"]
    assert pantry.log.verify_chain()
    data = json.loads(export_user_data(pantry, "anna", requester="anna"))
    assert [d["action"] for d in data["decisions"]] == ["ordered", "pending_review", "approved", "export"]
    assert len(data["orders"]) == 2
