import sqlite3
from contextlib import closing
import discord
import os


DB_PATH = "/app/data/datamines.db"




def connect():
    return closing(sqlite3.connect(DB_PATH, timeout=10))


def init_db():
    os.makedirs("/app/data", exist_ok=True)


    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS datamines_settings (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS datamines_state (
                id INTEGER PRIMARY KEY,
                last_sha TEXT
            )
        """)


def get_rows_dtmns(guildid):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT guild_id, channel_id, role_id FROM datamines_settings
            WHERE guild_id = ?
        """, (guildid,))
        return cursor.fetchall()





def insert_sql_dtmns(interaction: discord.Interaction, role_id: int):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            INSERT INTO datamines_settings (guild_id, channel_id, role_id)
            VALUES (?, ?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET
                channel_id = excluded.channel_id,
                role_id = excluded.role_id
        """, (interaction.guild.id, interaction.channel.id, role_id))





def get_channel_ids_dtmns(interaction: discord.Interaction):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT channel_id FROM datamines_settings
            WHERE guild_id = ?;
        """, (interaction.guild.id,))
        return [row[0] for row in cursor.fetchall()]





def delete_sql_dtmns(interaction: discord.Interaction):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            DELETE FROM datamines_settings
            WHERE channel_id = ?;
        """, (interaction.channel.id,))


def delete_server_sql_dtmns(guild_id: int):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            DELETE FROM datamines_settings
            WHERE guild_id = ?;
        """, (guild_id,))





def get_sql_data_dtmns():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT guild_id, channel_id, role_id
            FROM datamines_settings
        """)
        return cursor.fetchall()





def update_sha_sql_dtmns(sha):
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            INSERT INTO datamines_state (id, last_sha)
            VALUES (1, ?)
            ON CONFLICT(id) DO UPDATE SET
                last_sha = excluded.last_sha
        """, (sha,))





def get_sha_sql_dtmns():
    with connect() as conn, conn, closing(conn.cursor()) as cursor:
        cursor.execute("""
            SELECT last_sha
            FROM datamines_state
            WHERE id = 1
        """)
        row = cursor.fetchone()
        return row[0] if row else None