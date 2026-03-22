"""Интерфейсы для чанкинга"""

from abc import ABC, abstractmethod
from typing import List

from src.core.models.article import Article
from src.core.models.chunk import Chunk


class IChunker(ABC):
    """Интерфейс для разбиения на чанки"""

    @abstractmethod
    def chunk_article(self, article: Article) -> List[Chunk]:
        """Разбивает статью на чанки"""
        pass

    @abstractmethod
    def get_info(self) -> dict:
        """Возвращает информацию о чанкере"""
        pass