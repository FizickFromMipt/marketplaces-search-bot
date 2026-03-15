from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.keyboards.inline import sorting_keyboard
from services.aggregator import Aggregator
from services.formatter import format_product_list

logger = logging.getLogger(__name__)
router = Router()

# In-memory cache: query -> products (простой кеш, без TTL пока)
_cache: dict[str, list] = {}


@router.message(F.text & ~F.text.startswith("/"))
async def handle_search(message: Message, aggregator: Aggregator) -> None:
    query = message.text.strip()
    if len(query) < 2:
        await message.answer("Введите хотя бы 2 символа для поиска.")
        return

    if len(query) > 100:
        await message.answer("Слишком длинный запрос. Максимум 100 символов.")
        return

    status_msg = await message.answer("🔍 Ищу товары на 4 маркетплейсах… Подождите ~10 сек.")

    result = await aggregator.search(query)
    _cache[query] = result.products

    if not result.products:
        text = "Ничего не найдено по вашему запросу."
        if result.errors:
            text += "\n\n⚠️ Ошибки:\n" + "\n".join(f"• {e}" for e in result.errors)
        await status_msg.edit_text(text, parse_mode="HTML")
        return

    # По умолчанию — сортировка по цене
    sorted_products = Aggregator.rank_by_price(result.products)
    text = format_product_list(
        sorted_products,
        result.errors,
        title=f"🔍 «{query}» — сначала дешёвые",
    )

    await status_msg.edit_text(
        text,
        parse_mode="HTML",
        disable_web_page_preview=True,
        reply_markup=sorting_keyboard(query),
    )


@router.callback_query(F.data.startswith("sort:"))
async def handle_sort(callback: CallbackQuery) -> None:
    parts = callback.data.split(":", 2)
    if len(parts) < 3:
        await callback.answer("Ошибка")
        return

    sort_type = parts[1]
    query = parts[2]

    products = _cache.get(query, [])
    if not products:
        await callback.answer("Данные устарели. Отправьте запрос заново.")
        return

    if sort_type == "price":
        sorted_products = Aggregator.rank_by_price(products)
        title = f"🔍 «{query}» — сначала дешёвые"
    else:
        sorted_products = Aggregator.rank_by_quality(products)
        title = f"🔍 «{query}» — лучшие по качеству"

    text = format_product_list(sorted_products, title=title)

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        disable_web_page_preview=True,
        reply_markup=sorting_keyboard(query),
    )
    await callback.answer()
