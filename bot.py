import os
import discord
from discord import app_commands
from discord.ext import commands
from services.discord.utils import get_guilds_info
from dotenv import load_dotenv
from services.requests.client import start_client, close_client
from services.discord.ui import DescriptionButton
from services.discord.data import load_data
from common.logger import configure_logging
from database.utils import remove_server_data_allsql
import logging
import asyncio
from database.warnedGuilds import init_WarnedGuilds_db

logger = logging.getLogger(__name__)

configure_logging(level=logging.INFO)
load_dotenv()


# ====== секретики


TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))


intents = discord.Intents.default()
intents.message_content = True


# ====== конфиг бота


class MyTree(app_commands.CommandTree):
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            await interaction.response.send_message(
                "Cannot be used in DMs",
                ephemeral=True
            )
            return False

        if interaction.command and interaction.command.name == "events": # общий доступ
            return True

        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "Administrator only command",
                ephemeral=True
            )
            return False
        return True



# ======= инит


class BvvD(commands.Bot):
    async def setup_hook(self):
        """дата"""
        await asyncio.to_thread(load_data)
        logger.warning("DATA загружена")
        
        """загрузка когов"""
        await self.load_extension("cogs.YouTube")
        await self.load_extension("cogs.News")
        await self.load_extension("cogs.Checker")
        await self.load_extension("cogs.Datamines")
        await self.load_extension("cogs.Events")
        logger.warning("КОГИ загружены")


        """подгруз обьектов"""
        self.add_dynamic_items(DescriptionButton)
        await asyncio.to_thread(start_client)
        await asyncio.to_thread(init_WarnedGuilds_db)
        logger.warning("ОБЬЕКТЫ загружены")



        """синк"""
        guild = discord.Object(id=GUILD_ID)
        global_synced = await self.tree.sync()
        logger.warning(
            "ГЛОБАЛЬНО засинканы: \n%s",
            [cmd.name for cmd in global_synced]
            )


        self.tree.copy_global_to(guild=guild)
        guild_synced = await self.tree.sync(guild=guild)
        logger.warning(
            "ЛОКАЛЬНО засинканы: \n%s",
            [cmd.name for cmd in guild_synced]
            )


    # ====== выгруз



    async def close(self):
        """выгруз всего"""
        await close_client()
        await super().close()



bot = BvvD(
    command_prefix="!",
    intents=intents,
    case_insensitive=True,
    tree_cls=MyTree,
    allowed_mentions=discord.AllowedMentions(
        roles=True,
        users=True,
        replied_user=True
    ),
)



# ===== эвенты



@bot.event
async def on_guild_join(guild: discord.Guild):
    logger.warning("ЗАШЕЛ НА НОВЫЙ СЕРВЕР: %s", guild)



@bot.event
async def on_ready():
    logger.warning("Залогинился как: %s", bot.user)
    logger.warning("Кол-во серверов: %s", len(bot.guilds))
    logger.warning("Список серверов: \n%s", get_guilds_info(bot))

@bot.event
async def on_guild_remove(guild):
    await remove_server_data_allsql(guild)



bot.run(TOKEN)