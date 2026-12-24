import sqlite3
from contextlib import closing


DB_PATH = "/app/data/databaseWarnedGuilds.db"  


def init_WarnedGuilds_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS warned_guilds (guild_id INTEGER PRIMARY KEY)"
            )


def get_warned(guild_id: int) -> bool:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT 1 FROM warned_guilds WHERE guild_id = ?", (guild_id,)
        ).fetchone()
    return row is not None


def insert_warn(guild_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute(
                "INSERT OR IGNORE INTO warned_guilds (guild_id) VALUES (?)", (guild_id,)
            )


def remove_warn(guild_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute("DELETE FROM warned_guilds WHERE guild_id = ?", (guild_id,))