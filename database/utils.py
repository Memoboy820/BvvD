from .datamines import delete_server_sql_dtmns
from .news import delete_server_sql_news
from .youtube import delete_server_sql_yt
import asyncio
import logging
from .warnedGuilds import get_warned, insert_warn, remove_warn
import discord
from config import forbidden_owner_text, INVITE

logger = logging.getLogger(__name__)

# ================= чистка при выходе

async def remove_server_data_allsql(guild):
    """удаляет записи сервера со всех бд"""
    results = await asyncio.gather(
        asyncio.to_thread(delete_server_sql_yt, guild.id),
        asyncio.to_thread(delete_server_sql_news, guild.id),
        asyncio.to_thread(delete_server_sql_dtmns, guild.id),
        asyncio.to_thread(remove_warn, guild.id),
        return_exceptions=True
    )

    errors = [r for r in results if isinstance(r, Exception)]
    if errors:
        logger.warning("Бот вышел с сервера: %s, но часть данных НЕ удалена. Ошибки: %s", guild.id, errors)
    else:
        logger.warning("Бот вышел с сервера: %s, все данные УСПЕШНО удалены", guild.id)



# =============================== одиночный варн при нехватке прав

async def warn_once(owner: discord.User | discord.Member, guild, channel_id: int, channel_name: str, missing_text):
    guild_name = guild.name
    if await asyncio.to_thread(get_warned, guild.id):
        return


    await asyncio.to_thread(insert_warn, guild.id)
    try:
        await owner.send(forbidden_owner_text(channel_id, guild_name, missing_text, INVITE))
        logger.warning(
            f"[SEND] Предупреждение владельцу: сервер «{guild_name}» ({guild.id}), "
            f"канал {channel_name}. Не хватает: {missing_text}"
        )
    except discord.HTTPException as e:
        logger.warning("Не удалось написать владельцу сервера %s: %s", guild.id, e)