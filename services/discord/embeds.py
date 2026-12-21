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
    embed.add_field(name="Description:", value=bbcode_to_discord(announcement["body"])[:1000] + '...')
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
    embed.add_field(
        name='Description:',
        value=video["description"][:120] if video["description"] else "\u200b",
        inline=False
    )
    embed.set_image(url=video["thumb_url"])
    embed.set_footer(text='📍New video provided by BvvD bot')
    embed.set_author(name=video["channel_title"])
    return embed