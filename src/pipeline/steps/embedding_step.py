# src/pipeline/steps/embedding_step.py
"""Шаг пайплайна - генерация эмбеддингов"""

from typing import List, Tuple

from src.core.models.chunk import Chunk
from src.core.embedding.interfaces import IEmbedder
from src.pipeline.interfaces import IPipelineStep


class EmbeddingStep(IPipelineStep[List[Chunk], Tuple[List[Chunk], List[List[float]]]]):
    """Шаг генерации эмбеддингов для чанков"""

    def __init__(self, embedder: IEmbedder):
        self._embedder = embedder

    def process(self, input_data: List[Chunk]) -> Tuple[List[Chunk], List[List[float]]]:
        texts = [chunk.text for chunk in input_data]
        vectors = self._embedder.encode(texts)
        return input_data, vectors

    def get_name(self) -> str:
        return "EmbeddingStep"
