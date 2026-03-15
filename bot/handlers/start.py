from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "<b>Привет! 👋 Я бот для поиска товаров.</b>\n\n"
        "Отправь мне <b>название товара</b>, и я найду лучшие предложения на:\n"
        "• Wildberries\n"
        "• Ozon\n"
        "• Яндекс Маркет\n"
        "• МегаМаркет\n\n"
        "Покажу самые дешёвые и самые качественные варианты.\n\n"
        "Просто напиши, что хочешь найти! Например:\n"
        "<code>наушники bluetooth</code>",
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "<b>Как пользоваться:</b>\n\n"
        "1. Отправь название товара\n"
        "2. Подожди ~10 секунд\n"
        "3. Получи список лучших предложений\n\n"
        "Можешь переключать сортировку кнопками:\n"
        "• 💰 По цене — сначала дешёвые\n"
        "• ⭐ По качеству — лучшие отзывы",
        parse_mode="HTML",
    )
