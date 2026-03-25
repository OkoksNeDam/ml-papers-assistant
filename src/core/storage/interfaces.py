from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from src.core.models.chunk import Chunk


class IChunkRepository(ABC):
    @abstractmethod
    def save(self, chunks: List[Chunk], vectors: List[List[float]]) -> List[str]:
        pass

    @abstractmethod
    def find_by_id(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def find_by_article(self, article_id: str) -> List[Chunk]:
        pass

    @abstractmethod
    def delete_by_article(self, article_id: str) -> bool:
        pass

    @abstractmethod
    def get_all_articles(self, limit: int = 1000) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        pass
