import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
from services.requests.client import start_client, close_client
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

bot = commands.Bot(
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


# ======= инит

async def setup_hook():
    """загрузка когов"""
    await bot.load_extension("cogs.YouTube")
    await bot.load_extension("cogs.News")
    await bot.load_extension("cogs.Checker")
    await bot.load_extension("cogs.Datamines")

    """подгруз обьектов"""
    await asyncio.to_thread(start_client)


    """синк"""
    guild = discord.Object(id=GUILD_ID)

    global_synced = await bot.tree.sync()
    print("Global:", [cmd.name for cmd in global_synced])

    bot.tree.copy_global_to(guild=guild)
    guild_synced = await bot.tree.sync(guild=guild)
    print("Guild:", [cmd.name for cmd in guild_synced])


# ====== выгруз


async def close():
    """выгруз всего"""
    await close_client()
    await super().close()

bot.setup_hook = setup_hook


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
