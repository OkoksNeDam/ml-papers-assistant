from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config.config_schema import Config
from src.core.chunking.base_chunker import BaseChunker
from src.core.chunking.interfaces import IChunker


class RecursiveChunker(BaseChunker, IChunker):
    def __init__(self, config: Config):
        super().__init__(config)

        separators = config.chunking.separators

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
        return self.splitter.split_text(text)

    def get_info(self) -> dict:
        return {
            "name": self.__class__.__name__,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "separators": self.separators[:3]
        }