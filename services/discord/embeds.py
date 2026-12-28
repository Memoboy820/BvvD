import time

import discord
import json
from database.events import get_active_events
from database.news import get_languages
from services.utils import bbcode_to_discord 
from config import AUTHOR_NAMES, SECTION_RU

# =============== локальные переменные конфиги которыу нужны только здесь

COLOR = 0xFFFFFF

# ================ общее


def title_embed(description: str, title: str) -> discord.Embed:
    return discord.Embed(title=title, description=description, color=COLOR)


def removed_embed(section: str, channel_id: int) -> discord.Embed:
    section_ru = SECTION_RU.get(section, section)
    return title_embed(
        f':flag_us: **Removed all** {section} pings from <#{channel_id}>\n'
        f':flag_ru: **Убрал все** {section_ru} пинги с <#{channel_id}>',
        title="Success! | Успешно!"
        )


def not_set_embed(section: str) -> discord.Embed:
    section_ru = SECTION_RU.get(section, section)
    return title_embed(
        f':flag_us: This channel is **not** set for any **{section}** pings\n'
        f':flag_ru: В данном канале **не** заданы пинги на **{section_ru}**',
        title="Oops | Упс"
        )


def success_embed(text: str, title: str = "Done! | Готово!") -> discord.Embed:
    embed = discord.Embed(color=COLOR)
    embed.add_field(name=title, value=text)
    return embed




# ======================= news

def news_description(event) -> str:
    return bbcode_to_discord(event["announcement_body"]["body"])


def build_news_embed(event, language):
    announcement = event["announcement_body"]
    app_id = event["appid"]
    news_id = event["gid"]
    clan_id = announcement["clanid"]
    image_id = json.loads(event["jsondata"])["localized_capsule_image"][0]

    embed = discord.Embed(
        title=event["event_name"],
        url=f"https://steamcommunity.com/games/{app_id}/announcements/detail/{news_id}",
        color=0xFFFFFF
    )
    embed.set_image(url=f"https://clan.akamai.steamstatic.com/images/{clan_id}/{image_id}")
    embed.set_footer(text='📍News provided by BvvD bot')

    author = AUTHOR_NAMES.get(language)
    if author:
        embed.set_author(name=author)
    return embed



# ============================== yt

def build_youtube_embed(video):
    embed = discord.Embed(
        title=video["title"],
        url=f'https://www.youtube.com/watch?v={video["video_id"]}',
        color=0xFFFFFF
    )

    if video["live"] != 'none':
        embed.add_field(name='📹 LIVE', value="\u200b", inline=False)

    embed.set_thumbnail(url=video["avatar_url"])
    embed.set_image(url=video["thumb_url"])
    embed.set_footer(text='📍New video provided by BvvD bot')
    embed.set_author(name=video["channel_title"])
    return embed


def youtube_description(video) -> str:
    return video.get("description") or ""


# ===================== ивенты

def build_events_embed(language, events):
    """универсальный билдер ембеда с ивентами для любого языка"""
    russian = language == "Russian"

    embed = discord.Embed(
        title="Акции и события War Thunder" if russian else "War Thunder sales and events",
        color=COLOR,
    )

    if not events:
        embed.description = "Нет активных или приближающихся акций и событий" if russian else "No active or upcoming sales and events"
        return embed


    now = time.time()
    current = []
    upcoming = []



    for title_ru, title_en, starts_at, ends_at, url in events:
        title = title_ru if russian else title_en
        name = f"**[{title[:80]}]({url})**"

        if starts_at and starts_at > now:
            start = "Начнётся" if russian else "Starts"
            end = "До" if russian else "Until"
            upcoming.append(f"{name}\n{start} <t:{starts_at}:R> · <t:{starts_at}:f>\n{end} <t:{ends_at}:f>")
        else:
            end = "Закончится" if russian else "Ends"
            current.append(f"{name}\n{end} <t:{ends_at}:R> · <t:{ends_at}:f>")

    empty = "Пока нет" if russian else "Nothing yet"

    embed.add_field(
        name="Сейчас идут" if russian else "Active now",
        value="\n\n".join(current[:4]) or empty,
        inline=False,
    )
    embed.add_field(
        name="Скоро начнутся" if russian else "Coming soon",
        value="\n\n".join(upcoming[:4]) or empty,
        inline=False,
    )

    return embed


def build_events_embeds(guild_id):
    events = get_active_events()
    embeds = [build_events_embed(language, events) for language in get_languages(guild_id)]
    for embed in embeds:
        embed.set_image(url="https://cdn.akamai.steamstatic.com/steam/apps/236390/header.jpg")
    return embeds