from __future__ import annotations

import logging

from models.product import Marketplace, Product
from parsers.base import BaseParser
from utils.http_client import create_session

logger = logging.getLogger(__name__)

_SEARCH_URL = "https://search.wb.ru/exactmatch/ru/common/v7/search"


class WildberriesParser(BaseParser):
    marketplace_name = "Wildberries"

    async def search(self, query: str, max_results: int = 10) -> list[Product]:
        params = {
            "appType": "1",
            "curr": "rub",
            "dest": "-1257786",
            "query": query,
            "resultset": "catalog",
            "sort": "popular",
            "spp": "30",
            "suppressSpellcheck": "false",
        }

        async with create_session() as session:
            async with session.get(_SEARCH_URL, params=params) as resp:
                if resp.status != 200:
                    logger.warning("WB returned status %s", resp.status)
                    return []
                data = await resp.json(content_type=None)

        raw_products = data.get("data", {}).get("products", [])
        results: list[Product] = []

        for item in raw_products[:max_results]:
            try:
                sizes = item.get("sizes", [])
                price_data = sizes[0].get("price", {}) if sizes else {}
                price = price_data.get("total", 0) / 100
                original = price_data.get("product", 0) / 100

                if price <= 0:
                    continue

                product_id = item["id"]
                results.append(
                    Product(
                        marketplace=Marketplace.WILDBERRIES,
                        title=item.get("name", ""),
                        price=price,
                        original_price=original if original > price else None,
                        rating=item.get("rating"),
                        review_count=item.get("feedbacks", 0),
                        url=f"https://www.wildberries.ru/catalog/{product_id}/detail.aspx",
                    )
                )
            except (KeyError, IndexError, TypeError) as e:
                logger.debug("WB parse error: %s", e)

        return results
