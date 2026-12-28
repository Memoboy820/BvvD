import sqlite3
import asyncio
import os
import json
from contextlib import closing
import discord
from services.requests.news import get_data_news

DB_PATH = "/app/data/databaseNews.db"




def connect():
    return closing(sqlite3.connect(DB_PATH, timeout=10))



def init_db():
    os.makedirs("/app/data", exist_ok=True)


    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS news_settings (
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                last_news_id TEXT,
                sent_news_ids TEXT,
                language TEXT NOT NULL,
                PRIMARY KEY (guild_id, language)
            )
        """)
        try:
            cursor.execute("ALTER TABLE news_settings ADD COLUMN sent_news_ids TEXT")
        except sqlite3.OperationalError:
            pass




def get_rowsnw(guildid):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT guild_id, channel_id, role_id, language FROM news_settings
            WHERE guild_id = ?
        """, (guildid,))
        return cursor.fetchall()




def get_sql_data():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT guild_id, channel_id, role_id, last_news_id, sent_news_ids, language
            FROM news_settings
        """)
        return cursor.fetchall()



async def get_all_data():
    data = await asyncio.gather(
        asyncio.to_thread(get_sql_data),
        get_data_news()
    )
    return data



def update_sql(current_news_id, channel_id, language, sent_ids):
    sent_ids.append(current_news_id)
    sent_ids = list(dict.fromkeys(sent_ids))[-50:]


    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            UPDATE news_settings
            SET last_news_id = ?, sent_news_ids = ?
            WHERE channel_id = ? AND language = ?
        """, (current_news_id, json.dumps(sent_ids), channel_id, language))




def insert_sql(guild_id, channel_id, role_id, language, sent_ids):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            INSERT INTO news_settings (guild_id, channel_id, role_id, language, last_news_id, sent_news_ids)
            VALUES (?, ?, ?, ?, NULL, ?)
            ON CONFLICT(guild_id, language) DO UPDATE SET
                channel_id = excluded.channel_id,
                role_id = excluded.role_id
        """, (guild_id, channel_id, role_id, language, json.dumps(sent_ids)))



def get_channel_ids_sql(interaction: discord.Interaction):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT channel_id FROM news_settings
            WHERE guild_id = ?;
        """, (interaction.guild.id,))
        return [row[0] for row in cursor.fetchall()]



def delete_sql(interaction: discord.Interaction):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            DELETE FROM news_settings
            WHERE channel_id = ?;
        """, (interaction.channel.id,))


def delete_server_sql_news(guild_id: int):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            DELETE FROM news_settings
            WHERE guild_id = ?;
        """, (guild_id,))



def update_sql_many_news(package: list[tuple[str, int, str, list[str]]]):
    try:
        with connect() as conn, conn, closing(conn.cursor()) as cursor:
            for current_news_id, channel_id, language, sent_ids in package:
                new_ids = list(dict.fromkeys([*sent_ids, current_news_id]))[-20:]
                cursor.execute("""
                    UPDATE news_settings
                    SET last_news_id = ?, sent_news_ids = ?
                    WHERE channel_id = ? AND language = ?
                """, (current_news_id, json.dumps(new_ids), channel_id, language))
    except Exception as e:
        print(f"[PCKG SQL NEWS] - не удалось сохранить: {e}")


def get_languages(guild_id):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT DISTINCT language
            FROM news_settings
            WHERE guild_id = ?
            ORDER BY language DESC
        """, (guild_id,))
        return [row[0] for row in cursor.fetchall()] or ["English"]