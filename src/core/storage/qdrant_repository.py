# src/core/storage/qdrant_repository.py
"""Репозиторий для работы с Qdrant - ТОЛЬКО CRUD операции"""

from typing import List, Optional, Dict, Any
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    VectorParams,
    Distance,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from src.core.models.chunk import Chunk
from src.core.storage.interfaces import IChunkRepository


class QdrantChunkRepository(IChunkRepository):
    """
    Репозиторий для чанков в Qdrant
    Отвечает ТОЛЬКО за CRUD операции
    НЕ содержит логики поиска по сходству
    """

    def __init__(
            self,
            collection_name: str,
            vector_size: int,
            use_local: bool = True,
            local_path: str = "./qdrant_data",
            host: str = "localhost",
            port: int = 6333
    ):
        self.collection_name = collection_name
        self.vector_size = vector_size
        self.use_local = use_local

        if use_local:
            self._client = QdrantClient(path=local_path)
        else:
            self._client = QdrantClient(host=host, port=port)

        self._ensure_collection()

    def _ensure_collection(self):
        """Создает коллекцию если не существует"""
        collections = self._client.get_collections().collections
        if self.collection_name not in [c.name for c in collections]:
            self._client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE
                )
            )

    def save(self, chunks: List[Chunk], vectors: List[List[float]]) -> List[str]:
        """Сохраняет чанки с векторами"""
        if not chunks or not vectors:
            return []

        points = []
        for chunk, vector in zip(chunks, vectors):
            chunk_id = self._ensure_uuid(chunk)

            payload = {
                "article_id": chunk.article_id,
                "chunk_index": chunk.index,
                "text": chunk.text,
                "title": chunk.metadata.get("title", ""),
                "authors": chunk.metadata.get("authors", []),
                "date": chunk.metadata.get("date"),
                "source": chunk.metadata.get("source"),
                "total_chunks": chunk.metadata.get("total_chunks"),
            }
            payload = {k: v for k, v in payload.items() if v is not None}

            points.append(PointStruct(id=chunk_id, vector=vector, payload=payload))

        self._client.upsert(collection_name=self.collection_name, points=points)
        return [chunk.id for chunk in chunks]

    def _ensure_uuid(self, chunk: Chunk) -> str:
        """Гарантирует, что ID чанка - валидный UUID"""
        try:
            uuid.UUID(chunk.id)
            return chunk.id
        except ValueError:
            import hashlib
            namespace = uuid.NAMESPACE_DNS
            unique_string = f"{chunk.article_id}_{chunk.index}_{chunk.text[:100]}"
            new_id = str(uuid.uuid5(namespace, unique_string))
            chunk.id = new_id
            return new_id

    def find_by_id(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Находит чанк по ID"""
        result = self._client.retrieve(
            collection_name=self.collection_name,
            ids=[chunk_id],
            with_payload=True,
            with_vectors=False,
        )
        if not result:
            return None

        point = result[0]
        return {
            "id": point.id,
            "article_id": point.payload.get("article_id"),
            "chunk_index": point.payload.get("chunk_index"),
            "text": point.payload.get("text"),
            "metadata": point.payload
        }

    def find_by_article(self, article_id: str) -> List[Chunk]:
        """Находит все чанки статьи"""
        filter_condition = Filter(
            must=[FieldCondition(key="article_id", match=MatchValue(value=article_id))]
        )

        scroll_result = self._client.scroll(
            collection_name=self.collection_name,
            scroll_filter=filter_condition,
            limit=1000,
            with_payload=True,
            with_vectors=False,
        )

        chunks = []
        for point in scroll_result[0]:
            chunk = Chunk(
                id=point.id,
                article_id=point.payload.get("article_id", ""),
                index=point.payload.get("chunk_index", 0),
                text=point.payload.get("text", ""),
                metadata=point.payload
            )
            chunks.append(chunk)

        chunks.sort(key=lambda x: x.index)
        return chunks

    def delete_by_article(self, article_id: str) -> bool:
        """Удаляет все чанки статьи"""
        filter_condition = Filter(
            must=[FieldCondition(key="article_id", match=MatchValue(value=article_id))]
        )

        scroll_result = self._client.scroll(
            collection_name=self.collection_name,
            scroll_filter=filter_condition,
            limit=1000,
            with_payload=False,
        )

        point_ids = [point.id for point in scroll_result[0]]
        if point_ids:
            self._client.delete(collection_name=self.collection_name, points_selector=point_ids)
        return True

    def get_all_articles(self, limit: int = 1000) -> List[Dict[str, Any]]:
        """Получает список всех статей"""
        scroll_result = self._client.scroll(
            collection_name=self.collection_name,
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )

        articles = {}
        for point in scroll_result[0]:
            payload = point.payload
            article_id = payload.get("article_id")
            if article_id and article_id not in articles:
                articles[article_id] = {
                    "article_id": article_id,
                    "title": payload.get("title", ""),
                    "authors": payload.get("authors", []),
                    "date": payload.get("date", ""),
                    "source": payload.get("source", ""),
                    "total_chunks": payload.get("total_chunks", 0),
                }
        return list(articles.values())

    def get_stats(self) -> Dict[str, Any]:
        """Получает статистику"""
        collection_info = self._client.get_collection(self.collection_name)
        return {
            "collection_name": self.collection_name,
            "points_count": collection_info.points_count,
            "vector_size": self.vector_size,
        }