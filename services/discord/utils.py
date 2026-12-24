from discord import app_commands
import discord
from config import NO_CHANGES_TEXT, DATAMINE_FOOTER, REQUIRED_PERMS, _notified_channels, INVITE, forbidden_owner_text, SAVE_ERROR_TEXT, SECTION_RU
import asyncio

from database.news import insert_sql, update_sql_many_news
from database.datamines import insert_sql_dtmns
from services.discord.embeds import build_news_embed, success_embed, build_youtube_embed
from services.requests.news import get_initial_sent_ids, parse_sent_ids, select_event
from database.youtube import insert_sql_yt, update_sql_many_yt
from services.discord.ui import description_view
from services.discord.data import remember_news, remember_video




# =============================== общее

async def kd_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.CommandOnCooldown):
        await interaction.response.send_message(
            ":flag_us: 10 second command cooldown \n:flag_ru: задержка между коммандами в 10 сек",
            ephemeral=True
        )


def role_mention(role_id: int, guild_id: int) -> str | None:
    """если записано как евери отдаст буквально @everyone, если роль, то формат <@&123>, если нет роли (айди 0 | заглушка чтоб бд не мигрировать) - нон"""
    if not role_id:
        return None 
    if role_id == guild_id:
        return "@everyone"
    return f"<@&{role_id}>"


def role_to_id(role: discord.Role | None) -> int:
    """идет на вход в бд, конвертация из названия в айди, если евери"""
    return role.id if role else 0

    

# ============================== датамины


async def broadcast_datamines(bot, rows, message, ai_text_list):
    """фулл рассылка с запоминанием датамайнов"""
    sem = asyncio.Semaphore(5)

    async def send_one(guild_id, channel_id, role_id):
        async with sem:
            channel = bot.get_channel(channel_id)

            if channel is None:
                return

            role_mention_str = role_mention(role_id, guild_id)
            has_changes: bool = NO_CHANGES_TEXT not in ai_text_list
            
            try:
                if has_changes and role_mention_str:
                    await channel.send(content=role_mention_str)
                await channel.send(content=f'# {message}:')
                for text in ai_text_list:
                    await channel.send(content=f"{text[:1950]}")
                await channel.send(content=DATAMINE_FOOTER)

            except discord.Forbidden:
                await handle_forbidden(bot, guild_id, channel_id)
                
            except Exception as e:
                print(f"[SEND] guild={guild_id} error={type(e).__name__}: {e}")

    await asyncio.gather(*(send_one(*row) for row in rows))


async def save_datamines(interaction: discord.Interaction, role: discord.Role | None):
    try:
        await asyncio.to_thread(
            insert_sql_dtmns,
            interaction=interaction,
            role_id=role_to_id(role)
        )

        embed = success_embed(
            f":flag_us: {interaction.channel.mention} - WarThunder datamines - {role.mention if role else "No Pings"}\n"
            f":flag_ru: {interaction.channel.mention} - Датамайны WarThunder - {role.mention if role else "Без Пингов"}"
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

    except Exception as e:
        print(f'SetDTMNSpings: {e}')
        await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)


# ========================================= ньюсы


async def broadcast_news(bot, rows, data_by_language):
    """фулл рассылка с запоминанием новостей"""
    
    sem = asyncio.Semaphore(10)
    to_save = {}
    package = []

    async def send_one(guild_id, channel_id, role_id, last_news_id, sent_news_ids, language):
        async with sem:
            try:
                lang_data = data_by_language.get(language)
                if lang_data is None:
                    return

                sent_ids = parse_sent_ids(sent_news_ids, last_news_id)
                selected_event = select_event(lang_data, sent_ids)
                if selected_event is None:
                    return

                channel = bot.get_channel(channel_id)
                if channel is None:
                    return

                embed = build_news_embed(selected_event, language)
                await channel.send(
                    content=role_mention(role_id, guild_id),
                    embed=embed,
                    view=description_view('news', selected_event["gid"], language)
                )

                to_save[(selected_event["gid"], language)] = selected_event
                package.append((selected_event["gid"], channel_id, language, sent_ids))

            except discord.Forbidden:
                await handle_forbidden(bot, guild_id, channel_id)

            except Exception as e:
                print(f"[SEND] guild={guild_id} language={language} error={type(e).__name__}: {e}")

    await asyncio.gather(*(send_one(*row) for row in rows))

    if package:
        await asyncio.to_thread(
                    update_sql_many_news,
                    package=package
                )
    
    for (gid, lang), event in to_save.items():
        try:
            await asyncio.to_thread(remember_news, gid, lang, event)
        except Exception as e:
            print(f"[SAVE] gid={gid} language={lang} error={type(e).__name__}: {e}")





async def save_news(interaction: discord.Interaction, language: str, role: discord.Role | None):
    try:
        sent_ids = await get_initial_sent_ids(language)
        if sent_ids is None:
            await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)
            return

        await asyncio.to_thread(
            insert_sql,
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            role_id=role_to_id(role),
            language=language,
            sent_ids=sent_ids
        )

        embed = success_embed(
            f":flag_us: {interaction.channel.mention} - {language} WarThunder News - {role.mention if role else "No Pings"}\n"
            f":flag_ru: {interaction.channel.mention} - {SECTION_RU.get(language, language)} Новости WarThunder - {role.mention if role else "Без Пингов"}"
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    except Exception as e:
        print(f'SetNWSPings: {e}')
        await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)


# ========= ютубчек


async def broadcast_youtube(bot, rows, data_by_language):
    """фулл рассылка с запоминанием ютуба"""
    to_save = {}
    package = []
    sem = asyncio.Semaphore(10)

    async def send_one(guild_id, channel_id, language, last_video_id, role_id):
        async with sem:
            try:
                video = data_by_language.get(language)
                if video is None:
                    return

                if video["video_id"] == last_video_id:
                    return

                channel = bot.get_channel(channel_id)
                if channel is None:
                    return

                embed = build_youtube_embed(video)
                await channel.send(
                    content=role_mention(role_id, guild_id),
                    embed=embed,
                    view=description_view('yt', video["video_id"], language)
                )

                to_save[video["video_id"]] = video
                package.append((video["video_id"], guild_id, language))

            except discord.Forbidden:
                await handle_forbidden(bot, guild_id, channel_id)

            except Exception as e:
                print(f"[SEND] guild={guild_id} language={language} error={type(e).__name__}: {e}")

    await asyncio.gather(*(send_one(*row) for row in rows))

    if package:
        await asyncio.to_thread(
            update_sql_many_yt,
            package=package
        )

    for video_id, video in to_save.items():
        try:
            await asyncio.to_thread(remember_video, video)
        except Exception as e:
            print(f"[SAVE] video={video_id} error={type(e).__name__}: {e}")





async def save_youtube(interaction: discord.Interaction, language: str, role: discord.Role | None):
    try:
        await asyncio.to_thread(
            insert_sql_yt,
            guild_id=interaction.guild.id,
            channel_id=interaction.channel.id,
            language=language,
            role_id=role_to_id(role)
        )

        embed = success_embed(
            f":flag_us: {interaction.channel.mention} - {language} WarThunder YouTube - {role.mention if role else "No Pings"}\n"
            f":flag_ru: {interaction.channel.mention} - {SECTION_RU.get(language, language)} Ютуб Видео WarThunder - {role.mention if role else "Без Пингов"}"
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

    except Exception as e:
        print(f'SetYTPings: {e}')
        await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)




# ========================== перехват ошибок


async def handle_forbidden(bot, guild_id: int, channel_id: int):
    """пишет в личку овнера сервера при нехватке прав в отправке"""
    guild = bot.get_guild(guild_id)
    channel = bot.get_channel(channel_id)

    guild_name = guild.name if guild else str(guild_id)
    channel_name = f"#{channel.name}" if channel else str(channel_id)

    # недостоющие права
    missing = []
    if guild and channel:
        perms = channel.permissions_for(guild.me)
        missing = [name for attr, name in REQUIRED_PERMS.items() if not getattr(perms, attr)]

    missing_text = ", ".join(missing) if missing else "не удалось определить"
    print(f"[SEND] Нет прав: сервер «{guild_name}» ({guild_id}), канал {channel_name}. Не хватает: {missing_text}")

    # защита от спама в личку
    if channel_id in _notified_channels or guild is None:
        return
    _notified_channels.add(channel_id)

    try:
        owner = guild.owner or await bot.fetch_user(guild.owner_id)

        await owner.send(forbidden_owner_text(channel_id, guild_name, missing_text, INVITE))
    except discord.HTTPException:
        pass










# ============================== Описание роликов

# ============================= прочее

def get_guilds_info(bot) -> str:
    """собирает красиво сервера на которых"""
    log = ""
    guilds = bot.guilds
    for guild in guilds:
        log += f"{guild.name} | УЧ: {guild.member_count} | id: {guild.id} \n"
    return log







