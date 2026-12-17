import pytest

from src.pantry import Pantry


class FixedRng:
    """Stands in for random.Random so sampling is predictable in tests."""
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


@pytest.fixture(autouse=True)
def audit_key(monkeypatch):
    monkeypatch.setenv("AUDIT_KEY", "test-key-not-secret")


@pytest.fixture
def pantry(tmp_path):
    p = Pantry(tmp_path / "audit.jsonl", rng=FixedRng(1.0))  # 1.0 = never sampled
    # anna: milk has 6 days of history (sure), eggs only 1 (unsure)
    p.add_stock("anna", "milk", 8)
    for _ in range(6):
        p.use("anna", "milk", 1)
    p.add_stock("anna", "eggs", 6)
    p.use("anna", "eggs", 2)
    # ben: second user, so tests can check nothing leaks between users
    p.add_stock("ben", "bread", 2)
    for _ in range(5):
        p.use("ben", "bread", 1)
    p.add_stock("ben", "jam", 0)
    p.use("ben", "jam", 1)  # one use, so jam is unsure and lands in review
    return p
