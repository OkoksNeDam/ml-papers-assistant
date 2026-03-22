# src/core/embedding/interfaces.py
"""Интерфейсы для эмбеддингов"""

from abc import ABC, abstractmethod
from typing import List


class IEmbedder(ABC):
    """Интерфейс для генерации эмбеддингов"""

    @abstractmethod
    def encode(self, texts: List[str]) -> List[List[float]]:
        """Генерирует эмбеддинги для списка текстов"""
        pass

    @abstractmethod
    def encode_single(self, text: str) -> List[float]:
        """Генерирует эмбеддинг для одного текста"""
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Размерность эмбеддинга"""
        pass