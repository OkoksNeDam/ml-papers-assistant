# src/core/search/interfaces.py
"""Интерфейсы для поиска"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class IChunkSearcher(ABC):
    """Интерфейс для поиска похожих чанков"""

    @abstractmethod
    def search_by_text(
            self,
            text: str,
            limit: int = 10,
            threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Ищет похожие чанки по тексту"""
        pass

    @abstractmethod
    def search_by_vector(
            self,
            vector: List[float],
            limit: int = 10,
            threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Ищет похожие чанки по вектору"""
        pass


class IResultAggregator(ABC):
    """Интерфейс для агрегации результатов"""

    @abstractmethod
    def aggregate(
            self,
            query_chunks_count: int,
            search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Агрегирует результаты в рейтинг статей"""
        pass