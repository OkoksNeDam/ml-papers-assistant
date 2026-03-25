# src/core/search/vector_index.py
"""Векторный индекс для поиска по сходству"""

from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient

from src.config.config_schema import Config


class QdrantVectorIndex:
    """
    Отвечает ТОЛЬКО за поиск по сходству в векторном пространстве
    Не знает о структуре чанков, только о векторах и их ID
    """

    def __init__(self, config: Config):
        self.collection_name = config.qdrant.collection_name

        if config.qdrant.use_local:
            self._client = QdrantClient(path=config.qdrant.local_path)
        else:
            self._client = QdrantClient(host=config.qdrant.host, port=config.qdrant.port)

    def search(
            self,
            vector: List[float],
            limit: int = 10,
            threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Ищет ближайшие векторы

        Returns:
            List[Dict]: список с id, score и payload
        """
        search_result = self._client.search(
            collection_name=self.collection_name,
            query_vector=vector,
            limit=limit,
            score_threshold=threshold,
        )

        results = []
        for point in search_result:
            results.append({
                "id": point.id,
                "score": point.score,
                "payload": point.payload
            })
        return results

    def search_batch(
            self,
            vectors: List[List[float]],
            limit: int = 10,
            threshold: Optional[float] = None
    ) -> List[List[Dict[str, Any]]]:
        """
        Ищет ближайшие векторы для нескольких запросов
        """
        results = []
        for vector in vectors:
            results.append(self.search(vector, limit, threshold))
        return results