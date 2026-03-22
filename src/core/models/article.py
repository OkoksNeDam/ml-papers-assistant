# src/core/models/article.py
"""Модель статьи"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import uuid


@dataclass
class Article:
    """
    Модель статьи - чистый объект данных
    """
    id: str
    title: str
    text: str
    authors: List[str] = field(default_factory=list)
    date: Optional[str] = None
    source: Optional[str] = None
    url: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, title: str, text: str, **kwargs) -> "Article":
        """Фабричный метод для создания статьи с генерацией ID"""
        return cls(
            id=str(uuid.uuid4()),
            title=title,
            text=text,
            **kwargs
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "text": self.text,
            "authors": self.authors,
            "date": self.date,
            "source": self.source,
            "url": self.url,
            "metadata": self.metadata
        }