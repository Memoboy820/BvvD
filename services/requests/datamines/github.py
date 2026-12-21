from services.requests.client import get_client
from config import DATAMINE_REPO, GITHUB_HEADERS



async def get_latest_commit():
    url = f"https://api.github.com/repos/{DATAMINE_REPO}/commits/master"
    response = await get_client().get(url, headers=GITHUB_HEADERS)
    response.raise_for_status()
    data = response.json()
    return data["sha"], data["commit"]["message"]


async def get_compare_data(old_sha: str, new_sha: str) -> dict:  # сравнение гитов
    url = (
        f"https://api.github.com/repos/{DATAMINE_REPO}/compare/"
        f"{old_sha}...{new_sha}"
    )
    response = await get_client().get(url, headers=GITHUB_HEADERS, timeout=30)
    response.raise_for_status()
    return response.json()