# src/core/models/chunk.py
"""Модель чанка"""

from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class Chunk:
    """
    Модель чанка - фрагмент статьи
    """
    id: str
    article_id: str
    index: int
    text: str
    start_position: int = 0
    end_position: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, article_id: str, index: int, text: str, **kwargs) -> "Chunk":
        """Фабричный метод для создания чанка"""
        import uuid
        namespace = uuid.NAMESPACE_DNS
        unique_string = f"{article_id}_{index}_{text[:100]}"
        chunk_id = str(uuid.uuid5(namespace, unique_string))

        return cls(
            id=chunk_id,
            article_id=article_id,
            index=index,
            text=text,
            **kwargs
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "article_id": self.article_id,
            "index": self.index,
            "text": self.text,
            "start_position": self.start_position,
            "end_position": self.end_position,
            "metadata": self.metadata
        }