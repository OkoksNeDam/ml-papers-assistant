from abc import ABC, abstractmethod
from typing import List

from src.core.models.article import Article
from src.core.models.chunk import Chunk


class IChunker(ABC):
    @abstractmethod
    def chunk_article(self, article: Article) -> List[Chunk]:
        pass

    @abstractmethod
    def get_info(self) -> dict:
        pass
