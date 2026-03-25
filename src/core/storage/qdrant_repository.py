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

from src.config.config_schema import Config
from src.core.models.chunk import Chunk
from src.core.storage.interfaces import IChunkRepository


class QdrantChunkRepository(IChunkRepository):
    def __init__(self, config: Config):
        self.collection_name = config.qdrant.collection_name
        self.vector_size = config.qdrant.vector_size
        self.use_local = config.qdrant.use_local
        self.host = config.qdrant.host
        self.port = config.qdrant.port

        if config.qdrant.use_local:
            self._client = QdrantClient(path=config.qdrant.local_path)
        else:
            self._client = QdrantClient(host=config.qdrant.host, port=config.qdrant.port)

        self._ensure_collection()

    def _ensure_collection(self):
        """
        Create collections if it doesn't exist
        """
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
        """
        Save chunks with vectors
        """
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
                "arxiv_url": chunk.metadata.get("arxiv_url"),
                "category": chunk.metadata.get("category")
            }
            payload = {k: v for k, v in payload.items() if v is not None}

            points.append(PointStruct(id=chunk_id, vector=vector, payload=payload))

        self._client.upsert(collection_name=self.collection_name, points=points)
        return [chunk.id for chunk in chunks]

    def _ensure_uuid(self, chunk: Chunk) -> str:
        """
        Guarantees that chunk id is valid
        """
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
        """
        Find chunk by id
        """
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
        """
        Find article by ID
        """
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
        """
        Delete article by ID
        """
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
        """
        Get all articles
        """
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
                    "arxiv_url": payload.get("arxiv_url", "")
                }
        return list(articles.values())

    def get_stats(self) -> Dict[str, Any]:
        collection_info = self._client.get_collection(self.collection_name)
        return {
            "collection_name": self.collection_name,
            "points_count": collection_info.points_count,
            "vector_size": self.vector_size,
        }