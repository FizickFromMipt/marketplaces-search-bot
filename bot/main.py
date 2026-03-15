import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.handlers import search, start
from parsers.megamarket import MegamarketParser
from parsers.ozon import OzonParser
from parsers.wildberries import WildberriesParser
from parsers.yandex_market import YandexMarketParser
from services.aggregator import Aggregator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()

    # Подключаем парсеры
    parsers = [
        WildberriesParser(),
        OzonParser(),
        YandexMarketParser(),
        MegamarketParser(),
    ]
    aggregator = Aggregator(parsers)

    # Регистрируем роутеры
    dp.include_router(start.router)
    dp.include_router(search.router)

    # Передаём aggregator через workflow_data
    dp["aggregator"] = aggregator

    logger.info("Bot started")
    try:
        await dp.start_polling(bot)
    finally:
        for p in parsers:
            await p.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
