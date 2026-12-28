import json
import asyncio
import re
import html
from .client import get_client
from config import NEWS_URL, NEWS_URLS, STEAM_IMG, KNOWN_TAGS

# =============== запросы


async def request(lang_list: int):
    try:
        response = await get_client().get(
            NEWS_URL,
            params={"appid": 236390, "lang_list": lang_list, "count_before": 0, "count_after": 15},
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f'[NWS] - {e}')
        return None


async def get_data_news():  # 8 - rus, 0 - eng
    d_data = await asyncio.gather(
        request(lang_list=8),
        request(lang_list=0)
    )
    return d_data


async def get_initial_sent_ids(language):
    main_url = NEWS_URLS.get(language)
    if main_url is None:
        return None

    response = await get_client().get(main_url, timeout=10)
    response.raise_for_status()
    d_data = response.json()

    events_sorted = sorted(
        d_data["events"][:15],
        key=lambda event: event.get("announcement_body", {}).get("posttime", 0),
        reverse=True
    )
    return [str(event["gid"]) for event in events_sorted[1:]]


# =============== парсинг


def select_event(d_data, sent_ids):
    for event in d_data["events"][:15]:
        if str(event["gid"]) not in sent_ids:
            return event
    return None


def parse_sent_ids(sent_news_ids, last_news_id):
    sent_ids = json.loads(sent_news_ids) if sent_news_ids else []
    if not sent_ids and last_news_id:
        sent_ids = [last_news_id]
    return [str(x) for x in sent_ids]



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


def news_text_format(event: dict):
    """отдает чистый текст описания из словаря стима"""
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


