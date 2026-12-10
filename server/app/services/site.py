from __future__ import annotations

from app.schemas.site import RecentChangeItem, RecentChangesResponse
from app.wiki.client import WikiClientManager


def list_recent_changes(
    wiki: WikiClientManager,
    limit: int = 50,
    continue_token: str | None = None,
    namespace: int | None = None,
) -> RecentChangesResponse:
    data = wiki.recent_changes(limit=limit, continue_token=continue_token, namespace=namespace)
    items_raw = data.get("query", {}).get("recentchanges", [])
    items = [
        RecentChangeItem(
            type=str(x.get("type", "")),
            ns=int(x.get("ns", 0)),
            title=str(x.get("title", "")),
            pageid=int(x["pageid"]) if x.get("pageid") is not None else None,
            revid=int(x["revid"]) if x.get("revid") is not None else None,
            old_revid=int(x["old_revid"]) if x.get("old_revid") is not None else None,
            timestamp=str(x.get("timestamp", "")),
            user=str(x.get("user", "")),
            comment=str(x.get("comment", "")),
            oldlen=int(x["oldlen"]) if x.get("oldlen") is not None else None,
            newlen=int(x["newlen"]) if x.get("newlen") is not None else None,
            minor="minor" in x and bool(x.get("minor", True)),
        )
        for x in items_raw
    ]
    next_token = data.get("continue", {}).get("rccontinue")
    return RecentChangesResponse(
        items=items,
        continue_token=str(next_token) if next_token else None,
    )
