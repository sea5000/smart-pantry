import json

import pytest


def test_one_decision_one_entry(pantry):
    pantry.reorder("anna", "milk")
    entries = pantry.log.entries()
    assert len(entries) == 1
    e = entries[0]
    assert e["action"] == "ordered" and e["output"] == 5
    assert e["model_version"] and e["input_hash"] and e["retain_until"]


def test_editing_old_entry_breaks_chain(pantry):
    pantry.reorder("anna", "milk")
    pantry.reorder("ben", "bread")
    assert pantry.log.verify_chain()

    lines = pantry.log.path.read_text().splitlines()
    first = json.loads(lines[0])
    first["output"] = 50  # someone tries to hide what was ordered
    lines[0] = json.dumps(first)
    pantry.log.path.write_text("\n".join(lines) + "\n")
    assert not pantry.log.verify_chain()


def test_deleting_entry_breaks_chain(pantry):
    for user, item in [("anna", "milk"), ("anna", "eggs"), ("ben", "bread")]:
        pantry.reorder(user, item)
    lines = pantry.log.path.read_text().splitlines()
    pantry.log.path.write_text("\n".join([lines[0], lines[2]]) + "\n")
    assert not pantry.log.verify_chain()


def test_raw_user_id_never_logged(pantry):
    pantry.reorder("anna", "milk")
    pantry.reorder("ben", "bread")
    text = pantry.log.path.read_text()
    assert "anna" not in text and "ben" not in text


def test_no_key_no_logging(pantry, monkeypatch):
    monkeypatch.delenv("AUDIT_KEY")
    with pytest.raises(RuntimeError):
        pantry.reorder("anna", "milk")
    assert pantry.log.entries() == []
    assert pantry.orders == []  # unlogged decisions don't happen
