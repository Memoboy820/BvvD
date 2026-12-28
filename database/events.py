import sqlite3
import os
from contextlib import closing
import time

DB_PATH = "/app/data/databaseEvents.db"




def connect():
    return closing(sqlite3.connect(DB_PATH, timeout=10))



def init_db():
    os.makedirs("/app/data", exist_ok=True)


    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("DROP TABLE IF EXISTS analyzed_news")
        cursor.execute("DROP TABLE IF EXISTS events_data")
        cursor.execute("CREATE TABLE IF NOT EXISTS analyzed_news (gid TEXT PRIMARY KEY)")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events_data (
                id INTEGER NOT NULL,
                title_ru TEXT NOT NULL,
                title_en TEXT NOT NULL,
                starts_at INTEGER,
                ends_at INTEGER,
                dates_from INTEGER,
                url TEXT NOT NULL,
                quote TEXT,
                PRIMARY KEY (id)
            )
        """)


def get_events_data():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT id, title_ru, title_en, starts_at, ends_at, dates_from, url, quote
            FROM events_data
        """)
        return cursor.fetchall()


def get_active_events():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT title_ru, title_en, starts_at, ends_at, url
            FROM events_data
            WHERE ends_at > ?
            ORDER BY ends_at
            LIMIT 10
        """, (int(time.time()),))
        return cursor.fetchall()

def add_event_data(title_ru, title_en, starts_at, ends_at, dates_from, url, quote):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            INSERT INTO events_data (title_ru, title_en, starts_at, ends_at, dates_from, url, quote)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (title_ru, title_en, starts_at, ends_at, dates_from, url, quote))



def get_analyzed_gids():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("SELECT gid FROM analyzed_news")
        return {row[0] for row in cursor.fetchall()}



def add_analyzed_gid(gid):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("INSERT OR IGNORE INTO analyzed_news (gid) VALUES (?)", (gid,))