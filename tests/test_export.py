import json

from src.audit import pseudonym
from src.export import export_user_data


def test_export_has_all_of_users_data(pantry):
    pantry.reorder("anna", "milk")
    pantry.reorder("anna", "eggs")
    data = json.loads(export_user_data(pantry, "anna", requester="anna"))  # parses = machine-readable

    assert data["stock"] == {"milk": 2, "eggs": 4}
    assert data["uses"] == {"milk": [1] * 6, "eggs": [2]}
    assert data["orders"] == [{"user": "anna", "item": "milk", "qty": 5}]
    assert [c["item"] for c in data["pending_review"]] == ["eggs"]
    assert [d["action"] for d in data["decisions"]] == ["ordered", "pending_review", "export"]


def test_export_has_nothing_of_other_users(pantry):
    pantry.reorder("anna", "milk")
    pantry.reorder("ben", "bread")
    assert pantry.reorder("ben", "jam") == "pending_review"  # ben has a case waiting too
    text = export_user_data(pantry, "anna", requester="anna")
    assert "ben" not in text and "bread" not in text and "jam" not in text
    assert pseudonym("ben") not in text


def test_cant_export_someone_else(pantry):
    import pytest
    pantry.reorder("anna", "milk")
    n = len(pantry.log.entries())
    with pytest.raises(PermissionError):
        export_user_data(pantry, "anna", requester="ben")
    assert len(pantry.log.entries()) == n  # refused, nothing sent


def test_every_export_is_logged(pantry):
    export_user_data(pantry, "anna", requester="anna")
    export_user_data(pantry, "anna", requester="anna")
    exports = [e for e in pantry.log.for_user("anna") if e["action"] == "export"]
    assert len(exports) == 2
    assert pantry.log.verify_chain()
