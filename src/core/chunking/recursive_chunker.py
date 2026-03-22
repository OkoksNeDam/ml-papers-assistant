"""Рекурсивный чанкер - только разбиение текста"""

from typing import List, Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.core.chunking.base_chunker import BaseChunker
from src.core.chunking.interfaces import IChunker


class RecursiveChunker(BaseChunker, IChunker):
    """
    Рекурсивный чанкер
    Разбивает текст по иерархии разделителей
    """

    def __init__(
            self,
            chunk_size: int = 500,
            chunk_overlap: int = 100,
            separators: Optional[List[str]] = None
    ):
        super().__init__(chunk_size, chunk_overlap)

        if separators is None:
            self.separators = [
                "\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""
            ]
        else:
            self.separators = separators

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=self.separators,
            length_function=len,
            keep_separator=True,
        )

    def _split_text(self, text: str) -> List[str]:
        """Разбивает текст рекурсивным методом"""
        return self.splitter.split_text(text)

    def get_info(self) -> dict:
        """Возвращает информацию о чанкере"""
        return {
            "name": self.__class__.__name__,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "separators": self.separators[:3]
        }