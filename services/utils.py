import re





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