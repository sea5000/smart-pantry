# Smart Pantry

SMSE final group project · Spencer Anderson, Elisabed Zhgenti

Tracks what's in the pantry, learns how fast each item gets used, and suggests what to reorder. A person checks any suggestion the system isn't sure about.

## Run

```bash
pip install -r requirements.txt
pytest -v          # compliance tests
python demo.py     # 3 days of the loop, then one user's export
```

The audit log needs an `AUDIT_KEY` env var (the key for pseudonymizing users). Tests and the demo set a throwaway one; real runs set it outside the repo.

## How it works

`Pantry.reorder(user, item)` in `src/pantry.py` is where every order starts:

1. `suggest_reorder()` works out daily use from logged use events and orders enough for 7 days. Confidence = events / 5 (capped at 1), so new items are unsure. It's rule-based for now; the real model will swap in behind the same call.
2. Confidence under 0.7 goes to the review queue. Anything else gets ordered.
3. Every decision is written to the audit log first. If logging fails, nothing gets ordered.

## Governance

### Which laws apply

- **GDPR:** yes. What a household buys and eats is personal data. Art 22 (no solely automated decisions with significant effects) only matters if orders get placed or paid automatically; the review queue keeps a person in that path.
- **AI Act:** reorder suggestions aren't high-risk (not in Annex III), so most duties don't apply. We follow Art 12 (logging) and Art 14 (human oversight) anyway, since they're cheap and make decisions explainable.
- **Cyber Resilience Act:** applies if we sell it, since it's a product with digital elements. Not covered by the three patterns below.
- **Data Act:** only applies with a connected device (e.g. a smart shelf scale). Today the export rests on GDPR; it already covers Data Act Art 4 and 5 if a device gets added.
- **Product Liability Directive:** software counts as a product, so a bad order could be a defect claim. The audit log is our evidence of how each order was made.

### Law map

| Component | Law · article | Code | Test | Main risk | Accountable role |
|---|---|---|---|---|---|
| Decision audit log | AI Act Art 12, 14; GDPR Art 22; PLD evidence | `src/audit.py` | `tests/test_audit.py` | an order can't be explained later, or the log gets altered | Engineering lead (Spencer) |
| Human review queue | AI Act Art 14; GDPR Art 22 | `src/review.py` | `tests/test_review.py` | the model orders the wrong amount with no person checking | Product owner (Elisabed) |
| Data export API | GDPR Art 15, 20; Data Act Art 4, 5 (with a device) | `src/export.py` | `tests/test_export.py` | a user can't get or move their data | Data protection lead (Spencer) |

`tests/test_flow.py` runs all three together: one sure item, one unsure item, a human approval, then the export.

### What each test proves

- **Audit log:** one decision makes one entry (model version, input hash, output, confidence, reviewer, `retain_until`). Editing or deleting an old entry breaks `verify_chain()`. Raw user ids never show up in the file (HMAC pseudonyms). With no `AUDIT_KEY` nothing gets logged *or* ordered.
- **Review queue:** unsure items don't reach the order list. Approving needs a reviewer and a reason. Approvals and overrides get logged with who did it.
- **Export:** returns all of a user's stock, use history, orders, pending reviews and decisions as valid JSON, and nothing about anyone else.

### CI

`.github/workflows/ci.yml` runs the tests and the demo on every push.
