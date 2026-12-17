# Smart Pantry

SMSE final group project · Spencer Anderson, Elisabed Zhgenti

Tracks what's in the pantry, learns how fast each item gets used, and suggests what to reorder. The household checks any suggestion the system isn't sure about.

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
2. Confidence under 0.7 goes to the review queue, plus a random 5% of sure ones (spot checks). The household user whose pantry it is reviews these, and nobody else can. Anything else goes straight onto the order list.
3. Every decision is written to the audit log first. If logging fails, nothing gets ordered.

"Ordered" means the item is on the household's order list. Nothing is sent to a shop or paid for yet (see "Not built yet").

## Governance

### Which laws apply

- **GDPR:** yes. What a household buys and eats is personal data. Art 22 (no solely automated decisions with significant effects): sure items go onto the order list without a person today. We think a grocery top-up isn't a significant effect, but if orders ever get paid automatically, a user confirm step goes in before payment. Unsure orders and spot checks already go to the household to decide.
- **AI Act:** reorder suggestions aren't high-risk (not in Annex III), so most duties don't apply. We follow Art 12 (logging) and Art 14 (human oversight) anyway, since they're cheap and make decisions explainable.
- **Cyber Resilience Act:** applies if we sell it, since it's a product with digital elements. Not covered by the three patterns below.
- **Data Act:** only applies with a connected device (e.g. a smart shelf scale). Today the export rests on GDPR. With a device it would cover Art 4 (user gets their data); Art 5 (send it to a partner they pick) isn't built yet.
- **Product Liability Directive:** software counts as a product, so a bad order could be a defect claim. The audit log is our evidence of how each order was made.

### Law map

| Component | Law · article | Code | Test | Main risk | Accountable role |
|---|---|---|---|---|---|
| Decision audit log | AI Act Art 12, 14; GDPR Art 22; PLD evidence | `src/audit.py` | `tests/test_audit.py` | an order can't be explained later, or the log gets altered | Engineering lead (Spencer) |
| Human review queue | AI Act Art 14; GDPR Art 22 | `src/review.py` | `tests/test_review.py` | the model orders the wrong amount with no person checking | Product owner (Elisabed) |
| Data export API | GDPR Art 15, 20; Data Act Art 4 (with a device) | `src/export.py` | `tests/test_export.py` | a user can't get or move their data | Data protection lead (Spencer) |

`tests/test_flow.py` runs all three together: one sure item, one unsure item, a human approval, then the export.

### What each test proves

- **Audit log:** one decision makes one entry (model version, input hash, output, confidence, reviewer, `retain_until`). Editing, deleting or cutting entries off the end breaks `verify_chain()`, and so does deleting the log or rebuilding the whole chain without the key (hashes are keyed with `AUDIT_KEY`; the newest hash and count sit in a separate head file). Raw user ids never show up in the file, whether the user is the customer or the reviewer (both are HMAC pseudonyms), not even inside a hash. With no `AUDIT_KEY` nothing gets logged *or* ordered.
- **Review queue:** unsure items don't reach the order list, and about 5% of sure ones get spot-checked. Only the household whose order it is can approve or override, and they have to give a reason. Overrides must be 0 to 50. Approvals and overrides get logged with the reviewer's pseudonym.
- **Export:** returns all of a user's stock, use history, orders, pending reviews and decisions as valid JSON, and nothing about anyone else, including another user's pending reviews. Only the user can export their own data, and every export is logged.

### Not built yet

- Sending the order list to a shop. The plan from our topic proposal is that the household confirms or edits the whole list before it goes out.
- Contesting an order that already went through (it would go back to the review queue).
- Login and rate limiting in front of the export (`requester` stands in for the logged-in user).
- Sending an export to a partner (Data Act Art 5).
- Purging entries after `retain_until`; the date is recorded, nothing deletes yet.

### CI

`.github/workflows/ci.yml` runs the tests and the demo on every push.
