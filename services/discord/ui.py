from services.requests.news import get_description
import discord
import re
import asyncio
import time

_desc_cache: dict[tuple, tuple[float, str]] = {}
_user_last: dict[int, float] = {}

CACHE_TTL = 600
USER_COOLDOWN = 15



def create_view(Buttons: list[discord.ui.Button], **kwargs):
    class View(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=None)

            for key, value in kwargs.items():
                setattr(self, key, value)

            for Button in Buttons:
                self.add_item(Button)
    return View()

        
def create_modal(ModalTitle: str, items: list[discord.ui.TextInput], callback_func, custom_id: str | None = None,  **kwargs):
    class Modal(discord.ui.Modal):
        def __init__(self):
            super().__init__(title=ModalTitle, custom_id=custom_id)

            for key, value in kwargs.items():
                setattr(self, key, value)

            for item in items:
                self.add_item(item)


        async def on_submit(self, interaction: discord.Interaction):
            await callback_func(self, interaction)

    return Modal()
        


def create_button(label: str, callback_func, style: discord.ButtonStyle | None = discord.ButtonStyle.secondary, custom_id: str | None = None, **kwargs):
    class Button(discord.ui.Button):
        def __init__(self):
            super().__init__(label=label, style=style, custom_id=custom_id)

            for key, value in kwargs.items():
                setattr(self, key, value)
        
        async def callback(self, interaction: discord.Interaction):
            await callback_func(self, interaction)

    return Button()



async def language_callback(button, interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    for item in button.view.children:
        item.disabled = True
    await interaction.edit_original_response(view=button.view)

    await button.view.on_select(interaction, button.language)



def create_language_view(role: discord.Role, on_select):
    buttons = [
        create_button(language, language_callback, language=language)
        for language in ("Russian", "English")
    ]
    return create_view(buttons, role=role.mention, role_id=role.id, on_select=on_select)



def split_text(text: str, limit: int = 1900) -> list[str]:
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



class DescriptionButton(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r'desc:(?P<kind>news|yt):(?P<item_id>[\w-]+):(?P<lang>\w+)'
):
    def __init__(self, kind: str, item_id: str, lang: str):
        super().__init__(discord.ui.Button(
            label='Description' if lang == 'English' else 'Описание',
            style=discord.ButtonStyle.secondary,
            custom_id=f'desc:{kind}:{item_id}:{lang}',
        ))
        self.kind, self.item_id, self.lang = kind, item_id, lang

    @classmethod
    async def from_custom_id(cls, interaction, item, match: re.Match[str], /):
        return cls(match['kind'], match['item_id'], match['lang'])

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        now = time.monotonic()
        if now - _user_last.get(interaction.user.id, 0) < USER_COOLDOWN:
            await interaction.followup.send("Подождите немного / Please wait a bit.", ephemeral=True)
            return
        _user_last[interaction.user.id] = now

        key = (self.kind, self.item_id, self.lang)
        cached = _desc_cache.get(key)
        if cached and now - cached[0] < CACHE_TTL:
            text = cached[1]
        else:
            text = await get_description(self.kind, self.item_id, self.lang)
            if text:
                _desc_cache[key] = (now, text)

                
        text = await get_description(self.kind, self.item_id, self.lang)
        if not text:
            await interaction.followup.send("Description not found.", ephemeral=True)
            return

        for part in split_text(text, 1900):
            await interaction.followup.send(part, ephemeral=True)
            await asyncio.sleep(0.3)


def description_view(kind: str, item_id, lang: str) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(DescriptionButton(kind, str(item_id), lang))
    return view