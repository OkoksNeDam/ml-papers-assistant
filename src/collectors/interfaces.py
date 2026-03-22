"""Интерфейсы для сборщиков данных"""

from abc import ABC, abstractmethod
from typing import List

from src.core.models.article import Article


class ICollector(ABC):
    """Интерфейс для сборщика статей"""

    @abstractmethod
    def collect(self) -> List[Article]:
        """Собирает статьи из источника"""
        pass

    @abstractmethod
    def get_info(self) -> dict:
        """Возвращает информацию о сборщике"""
        pass