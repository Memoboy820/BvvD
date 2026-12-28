import asyncio
import json
import discord
import logging
import time
from discord import app_commands
from discord.ext import commands, tasks
from services.discord.embeds import build_events_embeds
from services.requests.datamines.ai import analyze_for_events
from config import NEWS_FILE, ENG_URL_NEWS
from services.requests.news import news_text_format, select_event
from database.events import add_analyzed_gid, add_event_data, get_analyzed_gids, get_events_data, init_db
from services.discord.utils import kd_error
import traceback

logger = logging.getLogger(__name__)


class EventsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        init_db()
        self.check_events.start()

    def cog_unload(self):
        self.check_events.cancel()


# --------------------------------------- КОМАНДЫ



    @app_commands.command(name='events', description='Shows current and upcoming ingame events')
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def get_events(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            embeds = await asyncio.to_thread(build_events_embeds, interaction.guild_id)
            await interaction.followup.send(embeds=embeds, ephemeral=True)
        except Exception:
            traceback.print_exc()


# ------------------------------------------ поиск



    @tasks.loop(minutes=1)
    async def check_events(self):
        try:
            if not NEWS_FILE.exists():
                return

            data = await asyncio.to_thread(json.loads, NEWS_FILE.read_text(encoding="utf-8"))
            event = select_event(data, await asyncio.to_thread(get_analyzed_gids))
            if not event:
                return

            gid = str(event["gid"])
            url = f"https://store.steampowered.com/news/app/236390/view/{gid}"
            news_date = event["announcement_body"]["posttime"]
            known = [row for row in await asyncio.to_thread(get_events_data) if row[4] > time.time()]

            found = await analyze_for_events(news_text_format(event), news_date, known)
            logger.info(f"gid={gid}, найдено событий: {len(found)}")

            for item in found:
                await asyncio.to_thread(add_event_data, item["title_ru"], item["title_en"], item["starts_at"],
                    item["ends_at"], news_date, url, item["quote"])

            await asyncio.to_thread(add_analyzed_gid, gid)
        except Exception:
            logger.exception(f"Ошибка в process_events")

    @check_events.before_loop
    async def before_check_events(self):
        await self.bot.wait_until_ready()



EventsCog.get_events.error(kd_error)




async def setup(bot):
    await bot.add_cog(EventsCog(bot))