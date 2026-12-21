from services.discord.embeds import news_description, youtube_description


def _iter_events(obj):
    if isinstance(obj, dict):
        if 'events' in obj:
            yield from obj['events']
        else:
            for v in obj.values():
                yield from _iter_events(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _iter_events(v)


async def get_description(kind: str, item_id: str, lang: str) -> str | None:
    if kind == 'news':
        from database.news import get_all_data
        rows, data = await get_all_data()
        for ev in _iter_events(data):
            if str(ev.get('gid')) == str(item_id):
                return news_description(ev) or None
        return None

    if kind == 'yt':
        from services.requests.youtube import get_youtube_data   
        data_by_language = await get_youtube_data()
        video = data_by_language.get(lang)
        if video and video["video_id"] == item_id:
            return youtube_description(video) or None
        return None