from abc import ABC, abstractmethod
from typing import List

from src.config.config_schema import Config
from src.core.models.article import Article
from src.core.models.chunk import Chunk
from src.core.chunking.interfaces import IChunker


class BaseChunker(IChunker, ABC):
    """
    Abstract class for all chunking strategies
    """

    def __init__(self, config: Config):
        self.chunk_size = config.chunking.chunk_size
        self.chunk_overlap = config.chunking.chunk_overlap

    @abstractmethod
    def _split_text(self, text: str) -> List[str]:
        pass

    def chunk_article(self, article: Article) -> List[Chunk]:
        text = article.text
        chunk_texts = self._split_text(text)

        result = []

        for idx, chunk_text in enumerate(chunk_texts):
            chunk_id = self._generate_uuid(article.id, idx, chunk_text)

            chunk = Chunk(
                id=chunk_id,
                article_id=article.id,
                index=idx,
                text=chunk_text,
                metadata={
                    "title": article.title,
                    "authors": article.authors,
                    "date": article.date,
                    "source": article.source,
                    "total_chunks": len(chunk_texts),
                    "chunk_size": len(chunk_text),
                    "strategy": self.__class__.__name__,
                    "arxiv_url": article.metadata.get('arxiv_url', ""),
                    "category": article.metadata.get('category', "")
                }
            )
            result.append(chunk)

        return result

    def _generate_uuid(self, article_id: str, chunk_index: int, chunk_text: str) -> str:
        import uuid
        namespace = uuid.NAMESPACE_DNS
        unique_string = f"{article_id}_{chunk_index}_{chunk_text[:100]}"
        return str(uuid.uuid5(namespace, unique_string))

    def get_info(self) -> dict:
        return {
            "name": self.__class__.__name__,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
        }