from __future__ import annotations

import logging
import re

from models.product import Marketplace, Product
from parsers.base import BaseParser
from utils.http_client import create_session

logger = logging.getLogger(__name__)

_SEARCH_URL = "https://market.yandex.ru/api/search"


class YandexMarketParser(BaseParser):
    marketplace_name = "Яндекс Маркет"

    async def search(self, query: str, max_results: int = 10) -> list[Product]:
        """Search via Yandex Market frontend API.

        Yandex Market heavily protects its API — this approach may require
        valid cookies or may get blocked. Falls back gracefully.
        """
        headers = {
            "Accept": "application/json",
            "Referer": f"https://market.yandex.ru/search?text={query}",
            "Origin": "https://market.yandex.ru",
            "X-Requested-With": "XMLHttpRequest",
        }
        params = {
            "text": query,
            "cvredirect": "2",
            "local-offers-first": "0",
            "page": "1",
        }

        async with create_session() as session:
            # Try the API endpoint
            async with session.get(_SEARCH_URL, params=params, headers=headers) as resp:
                if resp.status != 200:
                    logger.warning("YandexMarket API returned status %s", resp.status)
                    # Fallback: try scraping the HTML search page
                    return await self._scrape_html(session, query, max_results)
                try:
                    data = await resp.json(content_type=None)
                except Exception:
                    return await self._scrape_html(session, query, max_results)

        return self._parse_api_response(data, max_results)

    def _parse_api_response(self, data: dict, max_results: int) -> list[Product]:
        results: list[Product] = []
        items = data.get("collections", {}).get("offer", {})
        if not items:
            items = data.get("results", [])

        if isinstance(items, dict):
            items = list(items.values())

        for item in items[:max_results]:
            try:
                title = item.get("titles", {}).get("raw", "") or item.get("title", "")
                price_info = item.get("price", {})
                price = float(price_info.get("value", 0))

                if price <= 0 or not title:
                    continue

                original_price = None
                old_price = price_info.get("base")
                if old_price:
                    original_price = float(old_price)

                rating_info = item.get("rating", {})
                rating = rating_info.get("value")
                review_count = rating_info.get("count", 0)

                slug = item.get("slug", "")
                model_id = item.get("id", "")
                url = f"https://market.yandex.ru/product/{model_id}" if model_id else ""
                if slug and model_id:
                    url = f"https://market.yandex.ru/product--{slug}/{model_id}"

                if not url:
                    continue

                results.append(
                    Product(
                        marketplace=Marketplace.YANDEX_MARKET,
                        title=title,
                        price=price,
                        original_price=original_price if original_price and original_price > price else None,
                        rating=float(rating) if rating else None,
                        review_count=review_count,
                        url=url,
                    )
                )
            except (KeyError, ValueError, TypeError) as e:
                logger.debug("YandexMarket parse error: %s", e)

        return results

    async def _scrape_html(
        self, session, query: str, max_results: int
    ) -> list[Product]:
        """Fallback: scrape the HTML search page."""
        url = f"https://market.yandex.ru/search?text={query}"
        headers = {
            "Accept": "text/html,application/xhtml+xml",
            "Referer": "https://market.yandex.ru/",
        }

        try:
            async with session.get(url, headers=headers) as resp:
                if resp.status != 200:
                    logger.warning("YandexMarket HTML returned status %s", resp.status)
                    return []
                html = await resp.text()
        except Exception as e:
            logger.warning("YandexMarket HTML request failed: %s", e)
            return []

        return self._parse_html(html, max_results)

    def _parse_html(self, html: str, max_results: int) -> list[Product]:
        """Parse products from YandexMarket search HTML using selectolax."""
        try:
            from selectolax.parser import HTMLParser
        except ImportError:
            logger.warning("selectolax not installed, cannot parse YandexMarket HTML")
            return []

        results: list[Product] = []
        tree = HTMLParser(html)

        # Try to find product cards — selectors may change
        cards = tree.css("[data-autotest-id='product-snippet']") or tree.css(
            "article[data-zone-name='snippet-card']"
        )

        for card in cards[:max_results]:
            try:
                title_el = card.css_first("a[title]") or card.css_first("h3")
                title = title_el.attributes.get("title", "") if title_el else ""
                if not title and title_el:
                    title = title_el.text(strip=True)

                price_el = card.css_first("[data-auto='mainPrice'] span") or card.css_first(
                    "[data-zone-name='price'] span"
                )
                price_text = price_el.text(strip=True) if price_el else ""
                price = self._extract_price(price_text)

                if not title or price <= 0:
                    continue

                link_el = card.css_first("a[href*='/product']")
                href = link_el.attributes.get("href", "") if link_el else ""
                if href and not href.startswith("http"):
                    href = f"https://market.yandex.ru{href}"

                if not href:
                    continue

                rating_el = card.css_first("[data-auto='rating'] span")
                rating = None
                if rating_el:
                    try:
                        rating = float(rating_el.text(strip=True))
                    except ValueError:
                        pass

                review_el = card.css_first("[data-auto='reviews-count']")
                review_count = 0
                if review_el:
                    review_count = self._extract_int(review_el.text(strip=True))

                results.append(
                    Product(
                        marketplace=Marketplace.YANDEX_MARKET,
                        title=title,
                        price=price,
                        rating=rating,
                        review_count=review_count,
                        url=href,
                    )
                )
            except Exception as e:
                logger.debug("YandexMarket HTML parse error: %s", e)

        return results

    @staticmethod
    def _extract_price(text: str) -> float:
        digits = re.sub(r"[^\d,.]", "", text)
        digits = digits.replace(",", ".")
        try:
            return float(digits)
        except ValueError:
            return 0.0

    @staticmethod
    def _extract_int(text: str) -> int:
        digits = re.sub(r"\D", "", text)
        return int(digits) if digits else 0
