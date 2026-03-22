"""Базовый класс для всех чанкеров - только разбиение текста"""

from abc import ABC, abstractmethod
from typing import List

from src.core.models.article import Article
from src.core.models.chunk import Chunk
from src.core.chunking.interfaces import IChunker


class BaseChunker(IChunker, ABC):
    """
    Абстрактный базовый класс для всех стратегий разбиения на чанки
    Отвечает только за разбиение текста на чанки
    """

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    @abstractmethod
    def _split_text(self, text: str) -> List[str]:
        """Абстрактный метод разбиения текста - реализуется в наследниках"""
        pass

    def chunk_article(self, article: Article) -> List[Chunk]:
        """
        Разбивает статью на чанки
        Возвращает объекты Chunk без эмбеддингов
        """
        text = article.text
        chunk_texts = self._split_text(text)

        result = []
        current_position = 0

        for idx, chunk_text in enumerate(chunk_texts):
            # Находим позицию чанка в исходном тексте
            start_pos = text.find(chunk_text[:50], current_position)
            if start_pos == -1:
                start_pos = current_position

            end_pos = start_pos + len(chunk_text)
            current_position = end_pos

            # Генерируем UUID для чанка
            chunk_id = self._generate_uuid(article.id, idx, chunk_text)

            chunk = Chunk(
                id=chunk_id,
                article_id=article.id,
                index=idx,
                text=chunk_text,
                start_position=start_pos,
                end_position=end_pos,
                metadata={
                    "title": article.title,
                    "authors": article.authors,
                    "date": article.date,
                    "source": article.source,
                    "total_chunks": len(chunk_texts),
                    "chunk_size": len(chunk_text),
                    "strategy": self.__class__.__name__,
                }
            )
            result.append(chunk)

        return result

    def _generate_uuid(self, article_id: str, chunk_index: int, chunk_text: str) -> str:
        """Генерирует UUID для чанка"""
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