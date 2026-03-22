# src/core/models/match.py
"""Модели для хранения информации о совпадениях"""

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class TextMatch:
    """Информация о совпадении между двумя текстами"""
    # Из запроса (файла пользователя)
    query_text: str
    query_start: int
    query_end: int

    # Из статьи в базе
    article_text: str
    article_start: int
    article_end: int

    # Метрики
    score: float
    rank: int  # номер совпадения по силе

    query_section: Optional[str] = None
    article_page: Optional[int] = None
    article_section: Optional[str] = None


@dataclass
class ArticleMatch:
    """Информация о совпадении со статьей"""
    article_id: str
    title: str
    authors: List[str]
    date: str
    pdf_url: str
    overall_score: float
    matches: List[TextMatch]
    total_matches: int