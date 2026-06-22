import aiosqlite
from bot.config import DB_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sent_news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url_hash TEXT UNIQUE NOT NULL,
    title TEXT,
    url TEXT,
    source TEXT,
    sent_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS race_cache (
    meeting_key INTEGER PRIMARY KEY,
    meeting_name TEXT,
    date_start TEXT,
    date_end TEXT,
    country_name TEXT,
    circuit_short_name TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS session_cache (
    session_key INTEGER PRIMARY KEY,
    meeting_key INTEGER,
    session_name TEXT,
    session_type TEXT,
    date_start TEXT,
    date_end TEXT,
    FOREIGN KEY (meeting_key) REFERENCES race_cache(meeting_key)
);
"""


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    db = await get_db()
    try:
        await db.executescript(_SCHEMA)
        await db.commit()
    finally:
        await db.close()


async def is_news_sent(url_hash: str) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT 1 FROM sent_news WHERE url_hash = ?", (url_hash,)
        )
        return await cursor.fetchone() is not None
    finally:
        await db.close()


async def mark_news_sent(url_hash: str, title: str, url: str, source: str):
    db = await get_db()
    try:
        await db.execute(
            "INSERT OR IGNORE INTO sent_news (url_hash, title, url, source) VALUES (?, ?, ?, ?)",
            (url_hash, title, url, source),
        )
        await db.commit()
    finally:
        await db.close()


async def cache_meetings(meetings: list[dict]):
    db = await get_db()
    try:
        for m in meetings:
            await db.execute(
                """INSERT OR REPLACE INTO race_cache
                   (meeting_key, meeting_name, date_start, date_end, country_name, circuit_short_name, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
                (
                    m.get("meeting_key"),
                    m.get("meeting_name"),
                    m.get("date_start"),
                    m.get("date_end"),
                    m.get("country_name"),
                    m.get("circuit_short_name"),
                ),
            )
        await db.commit()
    finally:
        await db.close()


async def cache_sessions(sessions: list[dict]):
    db = await get_db()
    try:
        for s in sessions:
            await db.execute(
                """INSERT OR REPLACE INTO session_cache
                   (session_key, meeting_key, session_name, session_type, date_start, date_end)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    s.get("session_key"),
                    s.get("meeting_key"),
                    s.get("session_name"),
                    s.get("session_type"),
                    s.get("date_start"),
                    s.get("date_end"),
                ),
            )
        await db.commit()
    finally:
        await db.close()
