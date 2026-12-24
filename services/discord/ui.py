from services.discord.data import get_description
import discord
import re
import asyncio
import time
from config import INVITE, USER_COOLDOWN
from services.utils import split_text


# ================== callback

async def language_callback(button, interaction: discord.Interaction):
    """обработчик выбора языка"""
    await interaction.response.defer(ephemeral=True)
    for item in button.view.children:
        item.disabled = True
    await interaction.edit_original_response(view=button.view)

    await button.view.on_select(interaction, button.language)


# ================= buttons


def create_button(label: str, callback_func, style: discord.ButtonStyle | None = discord.ButtonStyle.secondary, custom_id: str | None = None, **kwargs) -> discord.ui.Button:
    """универсальное создание кнопки"""
    class Button(discord.ui.Button):
        def __init__(self):
            super().__init__(label=label, style=style, custom_id=custom_id)

            for key, value in kwargs.items():
                setattr(self, key, value)

        async def callback(self, interaction: discord.Interaction):
            await callback_func(self, interaction)

    return Button()




# ================= view


def create_view(Buttons: list[discord.ui.Button], **kwargs) -> discord.ui.View:
    """универсальное создание view с кнопками"""
    class View(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=None)

            for key, value in kwargs.items():
                setattr(self, key, value)

            for Button in Buttons:
                self.add_item(Button)
    return View()



def create_language_view(role: discord.Role, on_select) -> discord.ui.View:
    """отдает вью для выбора языка"""
    buttons = [
        create_button(language, language_callback, language=language)
        for language in ("Russian", "English")
    ]
    return create_view(
        buttons,
        role=role.mention if role else None,
        role_id=role.id if role else 0,
        on_select=on_select,
    )



def description_view(kind: str, item_id, lang: str) -> discord.ui.View:
    """готовый view с уже прикрепленными кнопками"""
    view = discord.ui.View(timeout=None)
    
    view.add_item(DescriptionButton(kind, str(item_id), lang))
    view.add_item(discord.ui.Button(
        label="Add BvvD",
        style=discord.ButtonStyle.link,
        url=INVITE,
        emoji="📍",
    ))
    return view


# ================= modal



def create_modal(ModalTitle: str, items: list[discord.ui.TextInput], callback_func, custom_id: str | None = None, **kwargs) -> discord.ui.Modal:
    """универсальное создания модала"""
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


# ============= dynamic item (с памятью)
_user_last: dict[int, float] = {}    # кэш память юзеров на кд


class DescriptionButton(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r'desc:(?P<kind>news|yt):(?P<item_id>[\w-]+):(?P<lang>\w+)'
):
    """шаблон динамической кнопки под описания новостей"""

    def __init__(self, kind: str, item_id: str, lang: str):
        super().__init__(discord.ui.Button(
            label='Description' if lang == 'English' else 'Описание',
            style=discord.ButtonStyle.secondary,
            custom_id=f'desc:{kind}:{item_id}:{lang}',
        ))

        self.kind = kind
        self.item_id = item_id
        self.lang = lang


    @classmethod
    async def from_custom_id(cls, interaction, item, match: re.Match[str], /):
        """восстанавливает обьект кнопки при нажатии, вызывается дискордом"""
        return cls(match['kind'], match['item_id'], match['lang'])

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)

        # кд чекер / костыль
        now = time.monotonic()
        uid = interaction.user.id
        if now - _user_last.get(uid, 0) < USER_COOLDOWN:
            kd_time_remaining = round(USER_COOLDOWN - (now - _user_last.get(uid, 0)), 1)
            await interaction.followup.send(f":flag_ru: Команда на кд, подождите {kd_time_remaining} секунд \n:flag_us: Command is on cooldown, please wait {kd_time_remaining} seconds", ephemeral=True)
            return
        _user_last[uid] = now


        # чистка кэша людей на кд, на какой нибудь крайняк шалунства дс
        if len(_user_last) > 5000:
            for user in [user for user, t in _user_last.items() if now - t > USER_COOLDOWN]:
                _user_last.pop(user, None)


        text = await get_description(self.kind, self.item_id, self.lang)
        if not text:
            await interaction.followup.send("Description not found.", ephemeral=True)
            return


        # поштучная отправка
        for part in split_text(text, 1900):
            await interaction.followup.send(part, ephemeral=True)
            await asyncio.sleep(0.3)

