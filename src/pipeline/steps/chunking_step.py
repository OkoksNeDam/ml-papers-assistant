# src/pipeline/steps/chunking_step.py
"""Шаг пайплайна - разбиение на чанки"""

from typing import List

from src.core.models.article import Article
from src.core.models.chunk import Chunk
from src.core.chunking.interfaces import IChunker
from src.pipeline.interfaces import IPipelineStep


class ChunkingStep(IPipelineStep[Article, List[Chunk]]):
    """Шаг разбиения статьи на чанки"""

    def __init__(self, chunker: IChunker):
        self._chunker = chunker

    def process(self, input_data: Article) -> List[Chunk]:
        return self._chunker.chunk_article(input_data)

    def get_name(self) -> str:
        return "ChunkingStep"