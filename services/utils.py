import re
from datetime import datetime, timezone
from config import UNIT_NAMES



# ======================== строки

def short_file_name(path: str) -> str:
    return path.rsplit("/", 1)[-1]

def bbcode_to_discord(text: str) -> str:
    text = text.replace('{STEAM_CLAN_IMAGE}', 'https://clan.akamai.steamstatic.com/images')
    text = re.sub(r'\[img\s+src="[^"]+"\]\[/img\]', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\[h2\](.*?)\[/h2\]', r'\n## \1\n', text, flags=re.DOTALL)
    text = re.sub(r'\[b\](.*?)\[/b\]', r'**\1**', text, flags=re.DOTALL)
    text = re.sub(r'\[quote\](.*?)\[/quote\]', lambda m: '\n' + '\n'.join(
        f'> {line}' for line in m.group(1).splitlines() if line.strip()
    ) + '\n', text, flags=re.DOTALL)
    text = re.sub(r'\[list\]', '\n', text)
    text = re.sub(r'\[/list\]', '\n', text)
    text = re.sub(r'\[/?table.*?\]', '\n', text)
    text = re.sub(r'\[/?tr.*?\]', '\n', text)
    text = re.sub(r'\[/?td.*?\]', '\n', text)
    text = re.sub(r'\[p.*?\]', '', text)
    text = re.sub(r'\[/p\]', '\n', text)
    text = re.sub(r'\[.*?\]', '', text)
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'(\S)\|', r'\1 |', text)
    text = re.sub(r'\|(\S)', r'| \1', text)
    text = re.sub(r'\[(https?://[^\]]+)\]\(\1\)', r'\1', text)

    return text.strip()


def split_text(text: str, limit: int = 1900) -> list[str]:
    """отдает список текста, где элементы меньше лимита дискорда"""
    parts, current = [], ""

    for line in text.split("\n"):
        while len(line) > limit:
            if current:
                parts.append(current)
                current = ""

            parts.append(line[:limit])
            line = line[limit:]

        if current and len(current) + len(line) + 1 > limit:
            parts.append(current)
            current = line

        else:
            current = f"{current}\n{line}" if current else line

    if current:
        parts.append(current)

    return parts

# ==================== время

def to_unix(date):
    """перевод даты в уникс"""
    dt = datetime.strptime(date, "%Y-%m-%d %H:%M")
    return int(dt.replace(tzinfo=timezone.utc).timestamp())


def from_unix(timestamp):
    """перевод даты из уникса"""
    return datetime.fromtimestamp(timestamp, timezone.utc)


def is_valid(event, text, news_date) -> bool:
    """берет quote прикрепленного иишкой и проверяет на достоверность ответа"""
    quote = " ".join(event["quote"].split())
    end_day = str(from_unix(event["ends_at"]).day)
    start = max(event["starts_at"] or news_date, news_date)

    return (
        quote in " ".join(text.split())
        and end_day in re.findall(r"\d+", quote)
        and start < event["ends_at"] <= news_date + 180 * 86400
    )


# ================== csv

def get_unit_name(raw: str) -> str:
    """заменяет рав названия на нормальные английские"""
    key = raw.lower()
    name = UNIT_NAMES.get(key) or UNIT_NAMES.get(key.removesuffix("_ai"))

    if not name:
        return raw
    if key.endswith("_ai"):
        return f"{name} (AI)"
    return name


def replace_names(text: str) -> str:
    """ищет рав названия"""
    return re.sub(r"[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*", lambda m: get_unit_name(m[0]), text)