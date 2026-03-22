"""Пайплайн поиска"""

from typing import List, Dict, Any, Optional

from src.core.models.article import Article
from src.core.chunking.interfaces import IChunker
from src.core.search.interfaces import IChunkSearcher, IResultAggregator


class SearchPipeline:
    """
    Пайплайн поиска похожих статей
    """

    def __init__(
        self,
        chunker: IChunker,
        chunk_searcher: IChunkSearcher,
        aggregator: IResultAggregator
    ):
        self._chunker = chunker
        self._chunk_searcher = chunk_searcher
        self._aggregator = aggregator

    def execute(
        self,
        query_article: Article,
        limit: int = 10,
        chunks_per_query: int = 10,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Выполняет поиск похожих статей

        Returns:
            List[Dict]: список похожих статей с информацией о сходстве
        """
        # Шаг 1: Разбиваем запрос на чанки
        query_chunks = self._chunker.chunk_article(query_article)

        if not query_chunks:
            return []

        # Ограничиваем количество чанков
        query_chunks = query_chunks[:chunks_per_query]

        # Шаг 2: Для каждого чанка ищем похожие чанки
        all_results = []

        for chunk_idx, chunk in enumerate(query_chunks):
            similar_chunks = self._chunk_searcher.search_by_text(
                text=chunk.text,
                limit=limit * 3,
                threshold=score_threshold
            )

            for result in similar_chunks:
                result["query_chunk_index"] = chunk_idx

            all_results.extend(similar_chunks)

        # Шаг 3: Агрегируем результаты
        aggregated = self._aggregator.aggregate(
            query_chunks_count=len(query_chunks),
            search_results=all_results
        )

        return aggregated[:limit]