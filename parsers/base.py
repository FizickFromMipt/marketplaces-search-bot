from __future__ import annotations

from abc import ABC, abstractmethod

from models.product import Product


class BaseParser(ABC):
    marketplace_name: str

    @abstractmethod
    async def search(self, query: str, max_results: int = 10) -> list[Product]:
        ...

    async def close(self) -> None:
        pass
