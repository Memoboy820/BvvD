# =============== единое хранилище описаний (YouTube + новости)


import asyncio
import json
import time
from config import STORE_LIMIT, STORE_PATH, store_lock, desc_cache, DESC_TTL, LANG_INDEX, NEWS_FILE
from services.requests.news import get_data_news, news_text_format
from services.requests.youtube import get_youtube_data

d_data = None

def store_key(kind: str, item_id, lang: str) -> str:
    return f"yt:{item_id}" if kind != "news" else f"news:{item_id}:{lang}"


def load_data():
    """отдает и создает description data json"""
    global d_data

    try:
        d_data = json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        d_data = {}
    return d_data


def get_data() -> dict:
    """лениво задает глобал d_data, если не задан запускает load_data"""
    global d_data
    if d_data is None:
        d_data = load_data()
    return d_data


def remember(kind: str, item_id, lang: str, text: str) -> None:
    """сохраняет описание к видео и новости в жсон (d_data/.json)"""
    if not item_id or not text:
        return
    
    key = store_key(kind, item_id, lang)

    d_data = get_data() 

    with store_lock:  # лок мультипотока
        if d_data.get(key) == text:
            return
        
        d_data[key] = text
        if len(d_data) > STORE_LIMIT:
            for old in list(d_data)[:len(d_data) - STORE_LIMIT]:
                d_data.pop(old, None)

        STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = STORE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(d_data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STORE_PATH)
        desc_cache[(kind, str(item_id), lang)] = (time.time(), text)


def remember_video(video: dict, lang: str) -> None:
    """сохраняет описание ютуб видео"""
    remember("yt", video.get("video_id"), lang, video.get("description") or "")

def remember_news(gid, lang: str, event: dict) -> None:
    """сохраняет описание новости"""
    text = news_text_format(event)
    remember("news", gid, lang, text)


# =============== описание новостей


async def get_description(kind: str, item_id: str, lang: str) -> str | None:
    """отдает описание нужного типа и категории"""
    """сначала ищет в кэше, потом в жсоне, потом уже запрос"""
    # проверка кэша
    key = (kind, str(item_id), lang)
    cached = desc_cache.get(key)

    if cached and time.time() - cached[0] < DESC_TTL:
        return cached[1]


    #проверка жсон
    d_data = get_data()
    text = d_data.get(store_key(kind, item_id, lang))

    # =-== крайняя мера

    # запрос в стим
    if not text and kind == "news":
        results = await get_data_news()        # [rus_response, eng_response]
        idx = LANG_INDEX.get(lang, 1)

        event = next(
            (e for e in (results[idx] or {}).get("events", [])
             if str(e.get("gid")) == str(item_id)),
            None,
        )
        save = event is not None
        if event is None:
            event = next(
                (e for e in (results[1 - idx] or {}).get("events", [])
                 if str(e.get("gid")) == str(item_id)),
                None,
            )
        if event is None:
            return None

        text = await asyncio.to_thread(news_text_format, event)
        if text and save:
            await asyncio.to_thread(remember, "news", item_id, lang, text)

    #запрос в ютб
    elif not text:
        yt_data = await get_youtube_data()
        for code in (lang, "Russian" if lang == "English" else "English"):
            v = (yt_data or {}).get(code)
            if isinstance(v, dict) and str(v.get("video_id")) == str(item_id):
                await asyncio.to_thread(remember_video, v, lang)
                text = v.get("description")
                break

    if not text:
        return None

    desc_cache[key] = (time.time(), text)
    return text



# ============================= ивент дата



def write_last_news(data):
    """запись последних 5 новостей в память"""
    NEWS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = NEWS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(NEWS_FILE)


async def save_news_for_events(data_eng):
    """чек ответа и запись через поток"""
    if not data_eng or not data_eng.get("events"):
        return
    await asyncio.to_thread(write_last_news, data_eng)


