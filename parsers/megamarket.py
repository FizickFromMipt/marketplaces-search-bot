from __future__ import annotations

import logging
import uuid

from models.product import Marketplace, Product
from parsers.base import BaseParser
from utils.http_client import create_session

logger = logging.getLogger(__name__)

_SEARCH_URL = "https://megamarket.ru/api/mobile/v1/catalogService/catalog/search"


class MegamarketParser(BaseParser):
    marketplace_name = "МегаМаркет"

    async def search(self, query: str, max_results: int = 10) -> list[Product]:
        payload = {
            "requestId": str(uuid.uuid4()),
            "params": {
                "query": query,
                "offset": 0,
                "limit": max_results,
                "sortingOptions": [{"field": "price", "order": "asc"}],
                "filters": [],
                "showInactive": False,
            },
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Referer": "https://megamarket.ru/",
            "Origin": "https://megamarket.ru",
        }

        async with create_session() as session:
            async with session.post(_SEARCH_URL, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    logger.warning("Megamarket returned status %s", resp.status)
                    return []
                data = await resp.json(content_type=None)

        return self._parse_response(data, max_results)

    def _parse_response(self, data: dict, max_results: int) -> list[Product]:
        results: list[Product] = []
        items = data.get("items", [])

        # Megamarket может отдавать items внутри разных ключей
        if not items:
            items = (
                data.get("data", {}).get("items", [])
                or data.get("result", {}).get("items", [])
            )

        for item in items[:max_results]:
            try:
                title = item.get("title", "") or item.get("goodsName", "")
                price = item.get("finalPrice", 0) or item.get("price", 0)

                if isinstance(price, str):
                    price = float(price)
                price = float(price)

                if price <= 0 or not title:
                    continue

                original_price = item.get("originalPrice") or item.get("basePrice")
                if original_price:
                    original_price = float(original_price)

                goods_id = item.get("goodsId", "") or item.get("id", "")
                slug = item.get("slug", goods_id)
                url = f"https://megamarket.ru/catalog/details/{slug}/"

                rating = item.get("rating")
                if rating is not None:
                    rating = float(rating)

                review_count = item.get("reviewCount", 0) or item.get("feedbackCount", 0)

                results.append(
                    Product(
                        marketplace=Marketplace.MEGAMARKET,
                        title=title,
                        price=price,
                        original_price=original_price if original_price and original_price > price else None,
                        rating=rating,
                        review_count=review_count,
                        url=url,
                    )
                )
            except (KeyError, ValueError, TypeError) as e:
                logger.debug("Megamarket parse error: %s", e)

        return results
