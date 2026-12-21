import httpx

http_client: httpx.AsyncClient | None = None


def start_client() -> None:
    global http_client
    http_client = httpx.AsyncClient(timeout=20, follow_redirects=True)


async def close_client() -> None:
    global http_client
    if http_client is not None:
        await http_client.aclose()
        http_client = None


def get_client() -> httpx.AsyncClient:
    if http_client is None:
        raise RuntimeError("HTTP client is not started")
    return http_client