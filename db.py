from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

_db: AsyncIOMotorDatabase | None = None


async def init_db(s) -> None:
    global _db
    client = AsyncIOMotorClient(s.mongo_uri.get_secret_value(), serverSelectionTimeoutMS=5000)
    _db = client[s.mongo_db]
    await _db.users.create_index("email", unique=True)
    await _db.users.create_index("stripe_customer_id", sparse=True)
    await _db.sessions.create_index("token_hash", unique=True)
    await _db.sessions.create_index("expires_at", expireAfterSeconds=0)
    # One usage document per user per UTC day. The unique index is what makes quota updates atomic.
    await _db.usage.create_index([("user_id", 1), ("day", 1)], unique=True)
    await _db.usage.create_index("created_at", expireAfterSeconds=60 * 60 * 24 * 3)
    await _db.conversations.create_index([("user_id", 1), ("updated_at", -1)])
    await _db.login_attempts.create_index("at", expireAfterSeconds=900)


def get_db() -> AsyncIOMotorDatabase:
    assert _db is not None, "database not initialised"
    return _db
