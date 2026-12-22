import discord
import json
from services.utils import bbcode_to_discord 
from config import AUTHOR_NAMES


COLOR = 0xFFFFFF
SAVE_ERROR_TEXT = "Не удалось сохранить изменения | Couldn't save the changes"

# ================ общее

def success_embed(text: str, title: str = "Done!") -> discord.Embed:
    embed = discord.Embed(color=COLOR)
    embed.add_field(name=title, value=text)
    return embed


def title_embed(title: str) -> discord.Embed:
    return discord.Embed(title=title, color=COLOR)


def removed_embed(section: str, channel_id: int) -> discord.Embed:
    return title_embed(f'**Removed all** {section} pings from <#{channel_id}>')


def not_set_embed(section: str) -> discord.Embed:
    return title_embed(f'This channel is **not** set for any **{section}** pings')


def success_embed(text: str, title: str = "Done!") -> discord.Embed:
    embed = discord.Embed(color=COLOR)
    embed.add_field(name=title, value=text)
    return embed


def title_embed(title: str) -> discord.Embed:
    return discord.Embed(title=title, color=COLOR)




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
    embed.set_footer(text='📍News provided by [BvvD](https://discord.com/oauth2/authorize?client_id=1532035279165067396&permissions=150528&integration_type=0&scope=bot+applications.commands) bot')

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
    embed.set_footer(text='📍News provided by [BvvD](https://discord.com/oauth2/authorize?client_id=1532035279165067396&permissions=150528&integration_type=0&scope=bot+applications.commands) bot')
    embed.set_author(name=video["channel_title"])
    return embed


def youtube_description(video) -> str:
    return video.get("description") or ""