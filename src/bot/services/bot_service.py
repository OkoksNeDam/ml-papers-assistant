"""Сервис для бота (Facade Pattern)"""

import os
from typing import List, Dict, Any

from src.core.models.article import Article
from src.core.chunking.interfaces import IChunker
from src.core.embedding.interfaces import IEmbedder
from src.core.storage.interfaces import IChunkRepository
from src.core.search.interfaces import IChunkSearcher, IResultAggregator
from src.pipeline.search_pipeline import SearchPipeline


class BotService:
    """Фасад для работы бота"""

    def __init__(
            self,
            chunker: IChunker,
            embedder: IEmbedder,
            repository: IChunkRepository,
            chunk_searcher: IChunkSearcher,
            aggregator: IResultAggregator,
            max_file_size: int = 20 * 1024 * 1024,
            allowed_extensions: List[str] = None,
            temp_dir: str = "./temp"
    ):
        self._chunker = chunker
        self._embedder = embedder
        self._repository = repository
        self._chunk_searcher = chunk_searcher
        self._aggregator = aggregator
        self.max_file_size = max_file_size
        self.allowed_extensions = allowed_extensions or [
            '.txt', '.py', '.json', '.csv', '.md', '.xml', '.html', '.css', '.js'
        ]
        self.temp_dir = temp_dir

        os.makedirs(temp_dir, exist_ok=True)

    def search(self, query_article: Article, limit: int = 10) -> List[Dict[str, Any]]:
        """Поиск похожих статей"""
        pipeline = SearchPipeline(
            chunker=self._chunker,
            chunk_searcher=self._chunk_searcher,
            aggregator=self._aggregator
        )
        return pipeline.execute(query_article, limit=limit, chunks_per_query=5)