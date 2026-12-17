from src.pantry import suggest_reorder


def test_suggest_covers_a_week():
    s = suggest_reorder(stock=2, uses=[1, 1, 1, 1, 1])
    assert s == {"qty": 5, "confidence": 1.0}


def test_new_item_is_unsure():
    assert suggest_reorder(stock=0, uses=[2])["confidence"] < 0.5


def test_sure_item_gets_ordered(pantry):
    assert pantry.reorder("anna", "milk") == "ordered"
    assert pantry.orders == [{"user": "anna", "item": "milk", "qty": 5}]
