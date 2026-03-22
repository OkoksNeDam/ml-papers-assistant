# src/core/storage/interfaces.py
"""Интерфейсы для хранилища"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from src.core.models.article import Article
from src.core.models.chunk import Chunk


class IChunkRepository(ABC):
    """
    Репозиторий для чанков
    Отвечает ТОЛЬКО за CRUD операции
    НЕ содержит методов поиска по сходству
    """

    @abstractmethod
    def save(self, chunks: List[Chunk], vectors: List[List[float]]) -> List[str]:
        """Сохраняет чанки с векторами"""
        pass

    @abstractmethod
    def find_by_id(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Находит чанк по ID"""
        pass

    @abstractmethod
    def find_by_article(self, article_id: str) -> List[Chunk]:
        """Находит все чанки статьи"""
        pass

    @abstractmethod
    def delete_by_article(self, article_id: str) -> bool:
        """Удаляет все чанки статьи"""
        pass

    @abstractmethod
    def get_all_articles(self, limit: int = 1000) -> List[Dict[str, Any]]:
        """Получает список всех статей"""
        pass

    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """Получает статистику"""
        pass