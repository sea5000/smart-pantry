"""Data export API: one call gives a user all their data as JSON. Only they can ask for
it, and every export is logged."""
import json
from datetime import datetime, timezone


def export_user_data(pantry, user, requester):
    # requester = the logged-in user; real auth would sit in front of this
    if requester != user:
        raise PermissionError("users can only export their own data")
    # log first: if logging fails, nothing leaves the system
    pantry.log.record(user, "export", {}, None, None, pantry.model_version)
    data = {
        "user": user,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "stock": {item: qty for (u, item), qty in pantry.stock.items() if u == user},
        "uses": {item: uses for (u, item), uses in pantry.uses.items() if u == user},
        "orders": [o for o in pantry.orders if o["user"] == user],
        "pending_review": [c for c in pantry.queue.pending.values() if c["user"] == user],
        # log only holds pseudonyms, so find theirs by recomputing it
        "decisions": pantry.log.for_user(user),
    }
    return json.dumps(data, indent=2)
