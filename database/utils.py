from .datamines import delete_server_sql_dtmns
from .news import delete_server_sql_news
from .youtube import delete_server_sql_yt
import asyncio
import logging

logger = logging.getLogger(__name__)

async def remove_server_data_allsql(guild):
    """удаляет записи сервера со всех бд"""
    try:
        await asyncio.gather(
            asyncio.to_thread(delete_server_sql_yt, guild.id),
            asyncio.to_thread(delete_server_sql_news, guild.id),
            asyncio.to_thread(delete_server_sql_dtmns, guild.id),
            return_exceptions=True
        )
        logging.warning("Бот вышел с сервера: %s, все данные УСПЕШНО стерты", guild.id)
    except Exception as e:
        logger.warning("Бот вышел с сервера: %s, но изменения в БД НЕ удалось записать. Ошибка: \n%s", guild.id, e)
