"""Поиск похожих чанков"""

from typing import List, Dict, Any, Optional

from src.core.embedding.interfaces import IEmbedder
from src.core.storage.interfaces import IChunkRepository
from src.core.search.vector_index import QdrantVectorIndex
from src.core.search.interfaces import IChunkSearcher


class ChunkSearcher(IChunkSearcher):
    """Поиск похожих чанков"""

    def __init__(
        self,
        embedder: IEmbedder,
        repository: IChunkRepository,
        vector_index: QdrantVectorIndex
    ):
        self._embedder = embedder
        self._repository = repository
        self._vector_index = vector_index

    def search_by_text(
        self,
        text: str,
        limit: int = 10,
        threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Ищет похожие чанки по тексту"""
        vector = self._embedder.encode_single(text)
        return self._search_and_enrich(vector, limit, threshold)

    def search_by_vector(
        self,
        vector: List[float],
        limit: int = 10,
        threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Ищет похожие чанки по вектору"""
        return self._search_and_enrich(vector, limit, threshold)

    def _search_and_enrich(
        self,
        vector: List[float],
        limit: int,
        threshold: Optional[float]
    ) -> List[Dict[str, Any]]:
        """Поиск и обогащение результатов"""
        # Поиск в векторном индексе
        vector_results = self._vector_index.search(
            vector=vector,
            limit=limit,
            threshold=threshold
        )

        # Форматирование результатов
        enriched_results = []
        for vr in vector_results:
            enriched_results.append({
                "chunk_id": vr["id"],
                "score": vr["score"],
                "article_id": vr["payload"].get("article_id"),
                "chunk_index": vr["payload"].get("chunk_index"),
                "text": vr["payload"].get("text"),
                "title": vr["payload"].get("title"),
                "authors": vr["payload"].get("authors", []),
                "date": vr["payload"].get("date"),
                "source": vr["payload"].get("source"),
            })

        return enriched_results

    @property
    def embedder(self) -> IEmbedder:
        """Возвращает эмбеддер"""
        return self._embedder