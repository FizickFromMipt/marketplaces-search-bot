from __future__ import annotations

import math
from enum import Enum

from pydantic import BaseModel


class Marketplace(str, Enum):
    WILDBERRIES = "Wildberries"
    OZON = "Ozon"
    YANDEX_MARKET = "Яндекс Маркет"
    MEGAMARKET = "МегаМаркет"


class Product(BaseModel):
    marketplace: Marketplace
    title: str
    price: float
    original_price: float | None = None
    rating: float | None = None
    review_count: int = 0
    url: str
    image_url: str | None = None

    @property
    def discount_pct(self) -> int | None:
        if self.original_price and self.original_price > self.price:
            return round((1 - self.price / self.original_price) * 100)
        return None

    @property
    def score(self) -> float:
        """Composite score: higher is better quality."""
        rating = self.rating or 0
        review_factor = math.log10(self.review_count + 1)
        return rating * 2.0 + review_factor * 1.5
