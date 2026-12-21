from discord import app_commands
import discord
from config import NO_CHANGES_TEXT, DATAMINE_FOOTER
import asyncio

from database.news import insert_sql, update_sql
from services.discord.embeds import SAVE_ERROR_TEXT, build_news_embed, success_embed, build_youtube_embed
from services.requests.news import get_initial_sent_ids, parse_sent_ids, select_event
from database.youtube import insert_sql_yt, update_sql_yt




# ========== общее

async def kd_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.CommandOnCooldown):
        await interaction.response.send_message(
            "10 second command cooldown",
            ephemeral=True
        )


# ========== датамины


async def broadcast_datamines(bot, rows, message, ai_text_list):
    for guild_id, channel_id, role_id in rows:
        channel = bot.get_channel(channel_id)
        if channel is None:
            continue
        try:
            if NO_CHANGES_TEXT not in ai_text_list:
                await channel.send(content=f'<@&{role_id}>')
            await channel.send(content=f'# {message}:')
            for text in ai_text_list:
                await channel.send(content=f"{text[:1950]}")
            await channel.send(content=DATAMINE_FOOTER)
        except Exception as e:
            print(f'[SEND] - {e}')


# ======== ньюсы


async def broadcast_news(bot, rows, data_by_language):
    for guild_id, channel_id, role_id, last_news_id, sent_news_ids, language in rows:
        try:
            lang_data = data_by_language.get(language)
            if lang_data is None:
                continue

            sent_ids = parse_sent_ids(sent_news_ids, last_news_id)

            selected_event = select_event(lang_data, sent_ids)
            if selected_event is None:
                continue

            channel = bot.get_channel(channel_id)
            if channel is None:
                continue

            embed = build_news_embed(selected_event, language)
            await channel.send(content=f"<@&{role_id}>", embed=embed)

            await asyncio.to_thread(
                update_sql,
                current_news_id=selected_event["gid"],
                channel_id=channel_id,
                language=language,
                sent_ids=sent_ids
            )

        except Exception as e:
            print(f"[SEND] guild={guild_id} language={language} error={type(e).__name__}: {e}")


async def save_news(interaction: discord.Interaction, language: str, role: discord.Role):
    try:
        sent_ids = await get_initial_sent_ids(language)
        if sent_ids is None:
            return

        await asyncio.to_thread(
            insert_sql,
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            role_id=role.id,
            language=language,
            sent_ids=sent_ids
        )

        embed = success_embed(
            f'{interaction.channel.mention} is now **set** for **{language}** WarThunder News, and will ping members with {role.mention} role'
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    except Exception as e:
        print(f'SetNWSPings: {e}')
        await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)


# ========= ютубчек


async def broadcast_youtube(bot, rows, data_by_language):
    for guild_id, channel_id, language, last_video_id, role_id in rows:
        try:
            video = data_by_language.get(language)
            if video is None:
                continue

            if video["video_id"] == last_video_id:
                continue

            channel = bot.get_channel(channel_id)
            if channel is None:
                continue

            embed = build_youtube_embed(video)
            await channel.send(content=f"<@&{role_id}>", embed=embed)

            await asyncio.to_thread(
                update_sql_yt,
                current_video_id=video["video_id"],
                guild_id=guild_id,
                language=language
            )

        except Exception as e:
            print(f"[SEND] guild={guild_id} language={language} error={type(e).__name__}: {e}")



async def save_youtube(interaction: discord.Interaction, language: str, role: discord.Role):
    try:
        await asyncio.to_thread(
            insert_sql_yt,
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            language=language,
            role_id=role.id
        )

        embed = success_embed(
            f'{interaction.channel.mention} is now **set** for **{language}** WarThunder YouTube, and will ping members with {role.mention} role'
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    except Exception as e:
        print(f'SetYTPings: {e}')
        await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)