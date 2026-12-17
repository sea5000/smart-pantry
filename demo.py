"""Runs 3 days of the pantry loop and prints one user's export."""
import os
import tempfile
from pathlib import Path

from src.export import export_user_data
from src.pantry import Pantry

# demo only: real runs set AUDIT_KEY outside the repo
os.environ.setdefault("AUDIT_KEY", "demo-key-not-secret")

log = Path(tempfile.mkdtemp()) / "audit.jsonl"
p = Pantry(log)
p.add_stock("anna", "milk", 8)
for _ in range(5):  # milk has history, so the model is sure
    p.use("anna", "milk", 1)
p.add_stock("anna", "eggs", 6)  # eggs are new, so it's unsure

delivered = 0
for day in range(1, 4):
    p.use("anna", "milk", 1)
    p.use("anna", "eggs", 2)
    for item in ["milk", "eggs"]:
        print(f"day {day}: {item} -> {p.reorder('anna', item)}")
    for case_id in list(p.queue.pending):
        p.queue.approve(case_id, reviewer="demo-reviewer", reason="checked the shelf")
        print(f"day {day}: case {case_id} approved by a person")
    for o in p.orders[delivered:]:  # orders arrive overnight
        p.add_stock(o["user"], o["item"], o["qty"])
    delivered = len(p.orders)

print("audit chain ok:", p.log.verify_chain())
print(export_user_data(p, "anna", requester="anna"))
