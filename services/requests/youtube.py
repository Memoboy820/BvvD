from services.requests.client import get_client
from config import YOUTUBE_URLS, THUMB_PRIORITY




async def fetch_youtube_data(avatar_api_url, video_api_url):
    try:
        client = get_client()

        avatar_response = await client.get(avatar_api_url, timeout=10)
        avatar_response.raise_for_status()
        avatar_url = avatar_response.json()["items"][0]["snippet"]["thumbnails"]["high"]["url"]

        video_response = await client.get(video_api_url, timeout=10)
        video_response.raise_for_status()
        item = video_response.json()["items"][0]

        thumbs = item["snippet"]["thumbnails"]
        thumb_url = next(thumbs[key]["url"] for key in THUMB_PRIORITY if key in thumbs)

        return parse_video(item, avatar_url, thumb_url)

    except Exception as e:
        print(f"[YT] - {e}")
        return None


def parse_video(item, avatar_url, thumb_url):
    snippet = item["snippet"]
    return {
        "video_id": snippet["resourceId"]["videoId"],
        "channel_title": snippet["channelTitle"],
        "title": snippet["title"],
        "description": snippet["description"],
        "live": snippet.get("liveBroadcastContent", "none"),
        "avatar_url": avatar_url,
        "thumb_url": thumb_url,
    }


async def get_youtube_data():
    data_by_language = {}
    for language, (avatar_api_url, video_api_url) in YOUTUBE_URLS.items():
        data_by_language[language] = await fetch_youtube_data(avatar_api_url, video_api_url)
    return data_by_language