import json
import asyncio
from .client import get_client
from config import NEWS_URL, NEWS_URLS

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