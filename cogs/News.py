import asyncio
import discord
import logging
from discord import app_commands
from discord.ext import commands, tasks
from config import SAVE_ERROR_TEXT
from database.news import delete_sql, get_channel_ids_sql, get_all_data, init_db
from services.discord.utils import kd_error, broadcast_news, save_news
from services.discord.embeds import removed_embed, not_set_embed
from services.discord.ui import create_language_view
from services.discord.data import save_news_for_events
logger = logging.getLogger(__name__)


class NewsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        init_db()
        self.check_news.start()

    def cog_unload(self):
        self.check_news.cancel()


# ------------------------------------- КОМАНДЫ



    @app_commands.command(name='setnewspings', description='Sets channel for WT news')
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def setnews(self, interaction: discord.Interaction, role: discord.Role | None = None):
        await interaction.response.defer(ephemeral=True)


        async def on_select(interaction: discord.Interaction, language: str):
            await save_news(interaction, language, role)

        view = create_language_view(role, on_select)
        embed = discord.Embed(
            title='News Pings / Пинги Новостей',
            description=':flag_us: Choose one of the WT News languages for this channel: \n:flag_ru: Выберите язык Новостей ВарТандера для этого канала:',
            color=0xFFFFFF
        )
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)


# -- удаление



    @app_commands.command(name='removenewspings', description='Removes News pings from this channel')
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def removenewspings(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            channel_ids = await asyncio.to_thread(get_channel_ids_sql, interaction=interaction)

            if interaction.channel.id in channel_ids:
                await asyncio.to_thread(delete_sql, interaction=interaction)
                embed = removed_embed('News', interaction.channel.id)
            else:
                embed = not_set_embed('News')

            await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            print(f'RemoveNEWS: {e}')
            await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)



# ------------------------------------------ поиск



    @tasks.loop(minutes=1)
    async def check_news(self):
        try:
            rows, data = await get_all_data()
            data_rus, data_eng = data
        except Exception:
            logger.exception(f"Получение данных")
            return

        data_by_language = {'Russian': data_rus, 'English': data_eng}
        await broadcast_news(self.bot, rows, data_by_language)

        try:
            await save_news_for_events(data_eng)
        except Exception:
            logger.exception(f"Не удалось сохранить новости для events")



    @check_news.before_loop
    async def before_check_news(self):
        await self.bot.wait_until_ready()



NewsCog.setnews.error(kd_error)
NewsCog.removenewspings.error(kd_error)



async def setup(bot):
    await bot.add_cog(NewsCog(bot))