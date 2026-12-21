import json
import asyncio
import re
import html
import time
import threading
from pathlib import Path

from services.requests.youtube import get_youtube_data
from services.requests.client import get_client
from config import NEWS_URL, NEWS_URLS


_desc_cache: dict = {}
_DESC_TTL = 600
_LANG_INDEX = {"Russian": 0, "English": 1}

_STORE_PATH = Path("data/descriptions.json")
_STORE_LIMIT = 500
_store: dict = {}
_store_lock = threading.Lock()


# =============== запросы


async def request(lang_list: int):
    try:
        response = await get_client().get(
            NEWS_URL,
            params={"appid": 236390, "lang_list": lang_list, "count_before": 0, "count_after": 5},
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f'[NWS] - {e}')
        return None


async def get_data_news():  # 8 - rus, 0 - eng
    data = await asyncio.gather(
        request(lang_list=8),
        request(lang_list=0)
    )
    return data


async def get_initial_sent_ids(language):
    main_url = NEWS_URLS.get(language)
    if main_url is None:
        return None

    response = await get_client().get(main_url, timeout=10)
    response.raise_for_status()
    data = response.json()

    events_sorted = sorted(
        data["events"][:5],
        key=lambda event: event.get("announcement_body", {}).get("posttime", 0),
        reverse=True
    )
    return [str(event["gid"]) for event in events_sorted[1:]]


# =============== парсинг


def select_event(data, sent_ids):
    for event in data["events"][:5]:
        if str(event["gid"]) not in sent_ids:
            return event
    return None


def parse_sent_ids(sent_news_ids, last_news_id):
    sent_ids = json.loads(sent_news_ids) if sent_news_ids else []
    if not sent_ids and last_news_id:
        sent_ids = [last_news_id]
    return [str(x) for x in sent_ids]


STEAM_IMG = 'https://clan.akamai.steamstatic.com/images'

KNOWN_TAGS = (
    r'list|olist|table|tr|td|th|p|h[1-6]|b|i|u|strike|spoiler|code|'
    r'quote|url|img|previewyoutube|carousel|center|noparse|hr|\*'
)


def _clean_bbcode(text: str) -> str:
    text = html.unescape(text).replace('\r\n', '\n')
    text = text.replace('{STEAM_CLAN_IMAGE}', STEAM_IMG)
    text = text.replace('{STEAM_CLAN_LOC_IMAGE}', STEAM_IMG)

    # карусели и медиа
    text = re.sub(r'\[carousel[^\]]*\].*?\[/carousel\]', '', text, flags=re.I | re.S)
    text = re.sub(r'\[img[^\]]*\].*?\[/img\]', '', text, flags=re.I | re.S)
    text = re.sub(
        r'\[previewyoutube=([^;\]]+)[^\]]*\]\s*\[/previewyoutube\]',
        r'\nhttps://youtu.be/\1\n', text, flags=re.I
    )

    # заголовки
    for level in (1, 2, 3):
        text = re.sub(
            rf'\[h{level}\](.*?)\[/h{level}\]',
            lambda m, l=level: f"\n\n{'#' * l} {m.group(1).strip()}\n",
            text, flags=re.I | re.S
        )
    text = re.sub(r'\[h[4-6]\](.*?)\[/h[4-6]\]', r'\n**\1**\n', text, flags=re.I | re.S)

    # оформление
    text = re.sub(r'\[b\](.*?)\[/b\]', r'**\1**', text, flags=re.I | re.S)
    text = re.sub(r'\[i\](.*?)\[/i\]', r'*\1*', text, flags=re.I | re.S)
    text = re.sub(r'\[u\](.*?)\[/u\]', r'__\1__', text, flags=re.I | re.S)
    text = re.sub(r'\[strike\](.*?)\[/strike\]', r'~~\1~~', text, flags=re.I | re.S)
    text = re.sub(r'\[spoiler\](.*?)\[/spoiler\]', r'||\1||', text, flags=re.I | re.S)
    text = re.sub(r'\[code\](.*?)\[/code\]', r'`\1`', text, flags=re.I | re.S)
    text = re.sub(r'\[hr\]\s*(\[/hr\])?', '\n──────────\n', text, flags=re.I)

    # цитаты
    text = re.sub(
        r'\[quote(?:=[^\]]*)?\](.*?)\[/quote\]',
        lambda m: '\n' + '\n'.join(
            f'> {line.strip()}' for line in m.group(1).splitlines() if line.strip()
        ) + '\n',
        text, flags=re.I | re.S
    )

    # ссылки
    def link(m):
        url, label = m.group(1).strip(), m.group(2).strip()
        return url if not label or label == url else f'{label} (<{url}>)'

    text = re.sub(r'\[url=([^\]]+)\](.*?)\[/url\]', link, text, flags=re.I | re.S)
    text = re.sub(r'\[url\](.*?)\[/url\]', r'\1', text, flags=re.I | re.S)

    # списки
    text = re.sub(r'\[/?o?list\]', '\n', text, flags=re.I)
    text = re.sub(r'\s*\[\*\]\s*', '\n- ', text)

    # таблицы
    text = re.sub(r'\[/t[dh]\]', ' | ', text, flags=re.I)
    text = re.sub(r'\[/tr\]', '\n', text, flags=re.I)

    # абзацы
    text = re.sub(r'\[/p\]', '\n\n', text, flags=re.I)

    # остаток известных тегов
    text = re.sub(rf'\[/?(?:{KNOWN_TAGS})(?:[=\s][^\]]*)?\]', '', text, flags=re.I)

    # чистка пробелов
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    text = re.sub(r' \|\s*(?=\n|$)', '', text)
    text = re.sub(r'([^\n])\n(#{1,3} )', r'\1\n\n\2', text)
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()


def _event_text(event: dict):
    body = (event.get("announcement_body") or {}).get("body")
    if body:
        return _clean_bbcode(body)

    try:
        meta = json.loads(event.get("jsondata") or "{}")
    except ValueError:
        meta = {}

    for key in ("localized_summary", "localized_subtitle"):
        values = meta.get(key) or []
        for value in values:
            if value:
                return _clean_bbcode(value)

    return event.get("event_notes") or None


# =============== единое хранилище описаний (YouTube + новости)


def _store_key(kind: str, item_id, lang: str) -> str:
    return f"yt:{item_id}" if kind != "news" else f"news:{item_id}:{lang}"


def _load_store():
    global _store
    try:
        _store = json.loads(_STORE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        _store = {}


def remember(kind: str, item_id, lang: str, text: str) -> None:
    if not item_id or not text:
        return
    key = _store_key(kind, item_id, lang)
    with _store_lock:
        if _store.get(key) == text:
            return
        _store[key] = text
        if len(_store) > _STORE_LIMIT:
            for old in list(_store)[:len(_store) - _STORE_LIMIT]:
                _store.pop(old, None)
        _STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = _STORE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(_store, ensure_ascii=False), encoding="utf-8")
        tmp.replace(_STORE_PATH)


def remember_video(video: dict) -> None:
    remember("yt", video.get("video_id"), "", video.get("description") or "")


_load_store()


# =============== описание


async def get_description(kind: str, item_id: str, lang: str) -> str | None:
    key = (kind, str(item_id), lang)
    cached = _desc_cache.get(key)
    if cached and time.time() - cached[0] < _DESC_TTL:
        return cached[1]

    text = _store.get(_store_key(kind, item_id, lang))

    if not text and kind == "news":
        results = await get_data_news()          # [rus_response, eng_response]
        idx = _LANG_INDEX.get(lang, 1)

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

        text = await asyncio.to_thread(_event_text, event)
        if text and save:
            await asyncio.to_thread(remember, "news", item_id, lang, text)

    elif not text:
        yt_data = await get_youtube_data()
        for code in (lang, "Russian" if lang == "English" else "English"):
            v = (yt_data or {}).get(code)
            if isinstance(v, dict) and str(v.get("video_id")) == str(item_id):
                await asyncio.to_thread(remember_video, v)
                text = v.get("description")
                break

    if not text:
        return None

    _desc_cache[key] = (time.time(), text)
    return text