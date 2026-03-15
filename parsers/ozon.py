from __future__ import annotations

import json
import logging
import re

from models.product import Marketplace, Product
from parsers.base import BaseParser
from utils.http_client import create_session

logger = logging.getLogger(__name__)

_SEARCH_URL = "https://www.ozon.ru/api/composer-api.bx/page/json/v2"


class OzonParser(BaseParser):
    marketplace_name = "Ozon"

    async def search(self, query: str, max_results: int = 10) -> list[Product]:
        params = {
            "url": f"/search/?text={query}&from_global=true",
        }
        headers = {
            "Accept": "application/json",
            "Referer": "https://www.ozon.ru/",
            "Origin": "https://www.ozon.ru",
        }

        async with create_session() as session:
            async with session.get(_SEARCH_URL, params=params, headers=headers) as resp:
                if resp.status != 200:
                    logger.warning("Ozon returned status %s", resp.status)
                    return []
                data = await resp.json(content_type=None)

        return self._parse_response(data, max_results)

    def _parse_response(self, data: dict, max_results: int) -> list[Product]:
        results: list[Product] = []
        widget_states = data.get("widgetStates", {})

        for key, value in widget_states.items():
            if "searchResultsV2" not in key:
                continue

            try:
                state = json.loads(value) if isinstance(value, str) else value
            except json.JSONDecodeError:
                continue

            items = state.get("items", [])
            for item in items[:max_results]:
                product = self._parse_item(item)
                if product:
                    results.append(product)

            if results:
                break

        return results[:max_results]

    def _parse_item(self, item: dict) -> Product | None:
        try:
            main_state = item.get("mainState", [])

            title = ""
            price = 0.0
            original_price = None

            for atom_list in main_state:
                for atom in atom_list.get("atom", {}).get("textAtom", []) if isinstance(atom_list, dict) else []:
                    pass

            title = item.get("title", "") or ""
            if not title:
                for state in main_state:
                    if isinstance(state, dict) and state.get("atom", {}).get("type") == "title":
                        title = state["atom"].get("textAtom", {}).get("text", "")
                        break

            price_str = ""
            main_state_flat = main_state if isinstance(main_state, list) else []
            for state in main_state_flat:
                if not isinstance(state, dict):
                    continue
                atom = state.get("atom", {})
                if atom.get("type") == "price":
                    price_text = atom.get("textAtom", {}).get("text", "")
                    if price_text:
                        price_str = price_text
                        break

            if not price_str:
                price_str = item.get("price", "") or item.get("finalPrice", "")

            price = self._extract_price(str(price_str))
            if price <= 0:
                return None

            orig_str = item.get("originalPrice", "")
            if orig_str:
                original_price = self._extract_price(str(orig_str))

            rating = item.get("rating", {})
            rating_val = None
            review_count = 0
            if isinstance(rating, dict):
                rating_val = rating.get("rating")
                review_count = rating.get("count", 0)
            elif isinstance(rating, (int, float)):
                rating_val = float(rating)

            link = item.get("action", {}).get("link", "") or item.get("link", "")
            if link and not link.startswith("http"):
                link = f"https://www.ozon.ru{link}"

            if not link or not title:
                return None

            return Product(
                marketplace=Marketplace.OZON,
                title=title,
                price=price,
                original_price=original_price if original_price and original_price > price else None,
                rating=rating_val,
                review_count=review_count,
                url=link,
            )
        except Exception as e:
            logger.debug("Ozon parse error: %s", e)
            return None

    @staticmethod
    def _extract_price(text: str) -> float:
        digits = re.sub(r"[^\d,.]", "", text)
        digits = digits.replace(",", ".")
        try:
            return float(digits)
        except ValueError:
            return 0.0
