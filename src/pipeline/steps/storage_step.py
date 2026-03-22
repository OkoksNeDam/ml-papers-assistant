# src/pipeline/steps/storage_step.py
"""Шаг пайплайна - сохранение в хранилище"""

from typing import List, Tuple

from src.core.models.chunk import Chunk
from src.core.storage.interfaces import IChunkRepository
from src.pipeline.interfaces import IPipelineStep


class StorageStep(IPipelineStep[Tuple[List[Chunk], List[List[float]]], List[str]]):
    """Шаг сохранения чанков и векторов в хранилище"""

    def __init__(self, repository: IChunkRepository):
        self._repository = repository

    def process(self, input_data: Tuple[List[Chunk], List[List[float]]]) -> List[str]:
        chunks, vectors = input_data
        return self._repository.save(chunks, vectors)

    def get_name(self) -> str:
        return "StorageStep"
