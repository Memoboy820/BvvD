import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
from services.requests.client import start_client, close_client
from services.discord.ui import DescriptionButton
from services.discord.data import load_data
import asyncio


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

        
        """загрузка когов"""
        await self.load_extension("cogs.YouTube")
        await self.load_extension("cogs.News")
        await self.load_extension("cogs.Checker")
        await self.load_extension("cogs.Datamines")


        """подгруз обьектов"""
        self.add_dynamic_items(DescriptionButton)
        await asyncio.to_thread(start_client)


        """синк"""
        guild = discord.Object(id=GUILD_ID)


        global_synced = await self.tree.sync()
        print("Global:", [cmd.name for cmd in global_synced])


        self.tree.copy_global_to(guild=guild)
        guild_synced = await self.tree.sync(guild=guild)
        print("Guild:", [cmd.name for cmd in guild_synced])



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
    print(f'Зашел на новый сервер: {guild}')



@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    print(f"{bot.user} | Кол-во серверов: {len(bot.guilds)}")
    for guild in bot.guilds:
        print(f" - {guild.name} ({guild.id}), участников: {guild.member_count}")



bot.run(TOKEN)