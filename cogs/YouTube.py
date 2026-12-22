import asyncio
import discord
from discord import app_commands
from discord.ext import commands, tasks
from database.youtube import init_db, get_all_info_yt, get_channel_ids_yt, delete_sql_yt
from services.requests.youtube import get_youtube_data
from services.discord.utils import kd_error, broadcast_youtube, save_youtube
from services.discord.embeds import removed_embed, not_set_embed, SAVE_ERROR_TEXT
from services.discord.ui import create_language_view




class YouTubeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        init_db()
        self.check_youtube.start()

    def cog_unload(self):
        self.check_youtube.cancel()


# ------------------------------------- КОМАНДЫ

    @app_commands.command(name='setyoutubepings', description="Bot will make pings on new WT videos in the channel you've written this command")
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def setyoutubepings(self, interaction: discord.Interaction, role: discord.Role):
        await interaction.response.defer(ephemeral=True)

        try:
            async def on_select(interaction: discord.Interaction, language: str):
                await save_youtube(interaction, language, role)


            view = create_language_view(role, on_select)
            embed = discord.Embed(
                title='YouTube Pings / Пинги Ютуба',
                description=':flag_us: Choose one of the WT YouTube languages for this channel: \n:flag_ru: Выберите язык Ютуб канала ВарТандера для этого канала:',
                color=0xFFFFFF
            )
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)

        except Exception as e:
            print(f'SetYT: {e}')
            await interaction.followup.send("Не удалось сохранить изменения | Couldn't save the changes", ephemeral=True)



# -- удаление

    @app_commands.command(name='removeyoutubepings', description='Bot will stop making pings on new WT videos in the channel command was written in')
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def removeyoutubepings(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            channel_ids = await asyncio.to_thread(get_channel_ids_yt, interaction=interaction)

            if interaction.channel.id in channel_ids:
                await asyncio.to_thread(delete_sql_yt, interaction=interaction)
                embed = removed_embed('YouTube', interaction.channel.id)
            else:
                embed = not_set_embed('YouTube')


            await interaction.followup.send(embed=embed, ephemeral=True)


        except Exception as e:
            print(f'RemoveYT: {e}')
            await interaction.followup.send(SAVE_ERROR_TEXT, ephemeral=True)




# ------------------------------------------ поиск


    @tasks.loop(minutes=1)
    async def check_youtube(self):
        try:
            rows = await asyncio.to_thread(get_all_info_yt)
            if not rows:
                return

            data_by_language = await get_youtube_data()

        except Exception as e:
            print(f"[YT] Получение данных: {type(e).__name__}: {e}")
            return


        await broadcast_youtube(self.bot, rows, data_by_language)




    @check_youtube.before_loop
    async def before_check_youtube(self):
        await self.bot.wait_until_ready()




YouTubeCog.setyoutubepings.error(kd_error)
YouTubeCog.removeyoutubepings.error(kd_error)




async def setup(bot):
    await bot.add_cog(YouTubeCog(bot))