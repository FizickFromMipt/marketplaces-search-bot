from __future__ import annotations

import asyncio
import logging
from typing import NamedTuple

from models.product import Product
from parsers.base import BaseParser

logger = logging.getLogger(__name__)


class SearchResult(NamedTuple):
    products: list[Product]
    errors: list[str]


class Aggregator:
    def __init__(self, parsers: list[BaseParser]) -> None:
        self.parsers = parsers

    async def search(self, query: str, max_per_market: int = 10) -> SearchResult:
        tasks = [p.search(query, max_per_market) for p in self.parsers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_products: list[Product] = []
        errors: list[str] = []

        for parser, result in zip(self.parsers, results):
            if isinstance(result, BaseException):
                msg = f"{parser.marketplace_name}: {result}"
                logger.warning(msg)
                errors.append(msg)
            else:
                all_products.extend(result)

        return SearchResult(products=all_products, errors=errors)

    @staticmethod
    def rank_by_price(products: list[Product]) -> list[Product]:
        return sorted(products, key=lambda p: p.price)

    @staticmethod
    def rank_by_quality(products: list[Product]) -> list[Product]:
        return sorted(products, key=lambda p: p.score, reverse=True)
