import discord
import json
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