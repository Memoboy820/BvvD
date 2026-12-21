
from discord import app_commands
from discord.ext import commands, tasks
from services.requests.datamines.ai import analyze
from services.requests.datamines.github import get_latest_commit
from database.datamines import insert_sql_dtmns, get_channel_ids_dtmns, get_sha_sql_dtmns, get_sql_data_dtmns, update_sha_sql_dtmns, delete_sql_dtmns, init_db
from services.discord.utils import kd_error, broadcast_datamines
from services.discord.embeds import success_embed, title_embed, removed_embed, not_set_embed
import discord
import asyncio
import httpx



#--------------------- ПОДГОТОВКА


class DataminesCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        init_db()
        self.datamines_checker.start()


    def cog_unload(self):
        self.datamines_checker.cancel()


#---------------------- КОМАНДЫ 

    @app_commands.command(name='setdataminespings', description="Sets pings for changes in game's files")
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def setdataminepings(self, interaction: discord.Interaction, role: discord.Role):
        await interaction.response.defer(ephemeral=True)
        role_id = role.id

        async def on_select(interaction: discord.Interaction, language: str):
            await self.save_news(interaction, language, role)

        embed = success_embed(
            f"{interaction.channel.mention} is now **set** for WarThunder datamines, and will ping members on changes in game's files with {role.mention} role"
        )

        await asyncio.to_thread(insert_sql_dtmns, interaction=interaction, role_id=role_id)


        await interaction.followup.send(embed=embed, ephemeral=True)
        await interaction.followup.send("Не удалось сохранить изменения | Couldn't save the changes", ephemeral=True)




# -- удаление


    @app_commands.command(name='removedataminespings', description='Removes datamine pings from this channel')
    @app_commands.checks.cooldown(1, 10, key=lambda interaction: interaction.guild_id)
    async def removedataminespings(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)


        try:
            channel_ids = await asyncio.to_thread(get_channel_ids_dtmns, interaction=interaction)


            if interaction.channel.id in channel_ids:
                await asyncio.to_thread(delete_sql_dtmns, interaction=interaction)
                embed1 = removed_embed('Datamines', interaction.channel.id)
                await interaction.followup.send(embed=embed1, ephemeral=True)
            else:
                embed2 = not_set_embed('Datamines')
                await interaction.followup.send(embed=embed2, ephemeral=True)
        except Exception as e:
            print(f'RemoveDTMNS: {e}')
            await interaction.followup.send("Не удалось сохранить изменения | Couldn't save the changes", ephemeral=True)



#----------------------- поиск 


    @tasks.loop(minutes=15)
    async def datamines_checker(self):
        try:

            rows = await asyncio.to_thread(get_sql_data_dtmns)
            if not rows:
                return
            
            sha, message = await get_latest_commit()

            last_datamine_sha = await asyncio.to_thread(get_sha_sql_dtmns)

            if last_datamine_sha is None:
                await asyncio.to_thread(update_sha_sql_dtmns, sha=sha)
                return

            if last_datamine_sha == sha:
                return

            ai_text_list = await analyze(last_datamine_sha, sha)
            if ai_text_list is None:
                return

            await broadcast_datamines(self.bot, rows, message, ai_text_list)
            await asyncio.to_thread(update_sha_sql_dtmns, sha=sha)

        except httpx.HTTPError as e:
            print(f"Ошибка запроса: {e}")
        except Exception as e:
            print(e)


    @datamines_checker.before_loop
    async def before_check_datamines(self):
        await self.bot.wait_until_ready()

DataminesCog.setdataminepings.error(kd_error)
DataminesCog.removedataminespings.error(kd_error)

async def setup(bot):
    await bot.add_cog(DataminesCog(bot))