from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def sorting_keyboard(query: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💰 Сначала дешёвые",
                    callback_data=f"sort:price:{query[:50]}",
                ),
                InlineKeyboardButton(
                    text="⭐ Лучшие по качеству",
                    callback_data=f"sort:quality:{query[:50]}",
                ),
            ]
        ]
    )
