"""Пайплайн индексации"""

from typing import List

from src.core.models.article import Article
from src.core.models.chunk import Chunk
from src.pipeline.interfaces import IPipelineStep, IPipeline


class IndexingPipeline(IPipeline[Article, List[str]]):
    """
    Пайплайн индексации статьи (Composite Pattern)
    Последовательно применяет шаги: чанкинг -> эмбеддинг -> сохранение
    """

    def __init__(
            self,
            chunking_step: IPipelineStep[Article, List[Chunk]],
            embedding_step: IPipelineStep[List[Chunk], tuple],
            storage_step: IPipelineStep[tuple, List[str]]
    ):
        self._steps = [chunking_step, embedding_step, storage_step]

    def execute(self, input_data: Article) -> List[str]:
        result = input_data
        for step in self._steps:
            result = step.process(result)
        return result

    def get_steps(self) -> List[IPipelineStep]:
        return self._steps