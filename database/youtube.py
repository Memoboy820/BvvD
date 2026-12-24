import sqlite3
import os
from contextlib import closing


DB_PATH = "/app/data/database.db"



def connect():
    return closing(sqlite3.connect(DB_PATH, timeout=10))




def init_db():
    os.makedirs("/app/data", exist_ok=True)


    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS youtube_settings (
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                language TEXT NOT NULL,
                last_video_id TEXT,
                role_id INTEGER,
                PRIMARY KEY (guild_id, language)
            )
        """)




def get_rowsyt(guildid):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT guild_id, channel_id, role_id, language FROM youtube_settings
            WHERE guild_id = ?
        """, (guildid,))
        return cursor.fetchall()





def get_all_info_yt():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT guild_id, channel_id, language, last_video_id, role_id
            FROM youtube_settings
        """)
        return cursor.fetchall()




def insert_sql_yt(guild_id, channel_id, language, role_id):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            INSERT OR REPLACE INTO youtube_settings (guild_id, channel_id, language, last_video_id, role_id)
            VALUES (?, ?, ?, COALESCE(
                (SELECT last_video_id FROM youtube_settings
                WHERE guild_id = ? AND language = ?
                ), NULL
            ), ?)
        """, (guild_id, channel_id, language, guild_id, language, role_id))





def update_sql_yt(current_video_id, guild_id, language):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            UPDATE youtube_settings
            SET last_video_id = ?
            WHERE guild_id = ? AND language = ?
        """, (current_video_id, guild_id, language))





def get_channel_ids_yt(interaction):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT channel_id FROM youtube_settings
            WHERE guild_id = ?;
        """, (interaction.guild.id,))
        return [row[0] for row in cursor.fetchall()]



def delete_sql_yt(interaction):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            DELETE FROM youtube_settings
            WHERE guild_id = ? AND channel_id = ?
        """, (interaction.guild.id, interaction.channel.id))



def delete_server_sql_yt(guild_id):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            DELETE FROM youtube_settings
            WHERE guild_id = ? 
        """, (guild_id,))



def update_sql_many_yt(package: list[tuple[str, int, str]]):
    try:
        with connect() as conn, conn, closing(conn.cursor()) as cursor:
            for current_video_id, guild_id, language in package:
                cursor.execute("""
                    UPDATE youtube_settings
                    SET last_video_id = ?
                    WHERE guild_id = ? AND language = ?
                """, (current_video_id, guild_id, language))
    except Exception as e:
        print(f"[PCKG SQL YT] - не удалось сохранить: {e}")
