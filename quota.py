from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError


def today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


async def reserve(db, user_id, cost: int, limit: int) -> str | None:
    """Atomically spend `cost` points. Returns the day key on success, None if over quota.

    One update_one does check-and-increment in a single operation:
      - the filter only matches while used <= limit - cost
      - if no doc exists yet, upsert creates it with used = cost
      - if a doc exists but is over the limit, the filter misses, the upsert tries to insert,
        and the unique (user_id, day) index raises DuplicateKeyError -> quota exhausted.
    Concurrent requests can never push `used` past the limit.
    """
    assert 0 < cost <= limit
    day = today()
    try:
        await db.usage.update_one(
            {"user_id": user_id, "day": day, "used": {"$lte": limit - cost}},
            {"$inc": {"used": cost}, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
        return day
    except DuplicateKeyError:
        return None


async def refund(db, user_id, day: str, cost: int) -> None:
    await db.usage.update_one({"user_id": user_id, "day": day}, {"$inc": {"used": -cost}})


async def used_today(db, user_id) -> int:
    doc = await db.usage.find_one({"user_id": user_id, "day": today()})
    return doc["used"] if doc else 0
