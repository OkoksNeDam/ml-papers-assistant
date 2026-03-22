"""Сборщик статей с arXiv"""

import io
import urllib.request
import logging
from typing import List, Optional
import arxiv
from pdfminer.high_level import extract_text

from src.core.models.article import Article
from src.collectors.interfaces import ICollector

logger = logging.getLogger(__name__)


class ArxivCollector(ICollector):
    """Реализация сборщика с arXiv"""

    def __init__(
            self,
            query: str = "machine learning",
            max_results: int = 100,
            delay_seconds: float = 3.0,
            download_pdf: bool = True
    ):
        """
        Args:
            query: поисковый запрос
            max_results: максимальное количество результатов
            delay_seconds: задержка между запросами (сек)
            download_pdf: скачивать ли PDF для извлечения полного текста
        """
        self.query = query
        self.max_results = max_results
        self.delay_seconds = delay_seconds
        self.download_pdf = download_pdf
        self._client = arxiv.Client(
            page_size=min(max_results, 100),
            delay_seconds=delay_seconds,
            num_retries=3
        )

    def collect(self) -> List[Article]:
        """Собирает статьи по запросу"""
        logger.info(f"Поиск на arXiv: {self.query} (макс: {self.max_results})")

        search = arxiv.Search(
            query=self.query,
            max_results=self.max_results,
            sort_by=arxiv.SortCriterion.Relevance,
            sort_order=arxiv.SortOrder.Descending
        )

        articles = []
        for i, paper in enumerate(self._client.results(search), 1):
            logger.info(f"  [{i}/{self.max_results}] Обработка: {paper.title[:60]}...")

            # Получаем полный текст
            full_text = self._get_full_text(paper)

            article = Article.create(
                title=paper.title,
                text=full_text,
                authors=[author.name for author in paper.authors],
                date=str(paper.published),
                source="arXiv.org",
                url=paper.pdf_url,
                metadata={
                    "arxiv_id": paper.entry_id,
                    "categories": paper.categories,
                    "abstract": paper.summary,
                    "doi": paper.doi,
                    "journal_ref": paper.journal_ref,
                    "comment": paper.comment,
                }
            )
            articles.append(article)

        logger.info(f"Загружено статей: {len(articles)}")
        return articles

    def _get_full_text(self, paper) -> str:
        """Получает полный текст статьи"""
        # Начинаем с аннотации
        full_text = paper.summary

        # Если нужно скачать PDF
        if self.download_pdf:
            pdf_bytes = self._download_pdf(paper.pdf_url)
            if pdf_bytes:
                pdf_text = self._extract_text_from_pdf(pdf_bytes)
                if pdf_text:
                    full_text += "\n\n" + pdf_text

        return full_text

    def _download_pdf(self, url: str) -> Optional[bytes]:
        """Скачивает PDF"""
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except Exception as e:
            logger.warning(f"Не удалось скачать PDF {url}: {e}")
            return None

    def _extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """Извлекает текст из PDF"""
        try:
            pdf_stream = io.BytesIO(pdf_bytes)
            text = extract_text(pdf_stream)
            return text
        except Exception as e:
            logger.warning(f"Не удалось извлечь текст из PDF: {e}")
            return ""

    def get_info(self) -> dict:
        """Возвращает информацию о сборщике"""
        return {
            "name": "ArxivCollector",
            "query": self.query,
            "max_results": self.max_results,
            "download_pdf": self.download_pdf,
        }


class ArxivCategoryCollector(ArxivCollector):
    """Сборщик статей по категориям arXiv"""

    # Популярные категории машинного обучения
    CATEGORIES = {
        "cs.LG": "Machine Learning",
        "cs.CV": "Computer Vision",
        "cs.CL": "Computation and Language",
        "cs.AI": "Artificial Intelligence",
        "stat.ML": "Statistics - Machine Learning",
        "cs.NE": "Neural and Evolutionary Computing",
    }

    def __init__(
            self,
            categories: List[str] = None,
            max_per_category: int = 50,
            delay_seconds: float = 3.0,
            download_pdf: bool = True
    ):
        """
        Args:
            categories: список категорий (например, ["cs.LG", "cs.CV"])
            max_per_category: максимум статей на категорию
            delay_seconds: задержка между запросами
            download_pdf: скачивать ли PDF
        """
        self.categories = categories or ["cs.LG"]
        self.max_per_category = max_per_category
        self.delay_seconds = delay_seconds
        self.download_pdf = download_pdf

        # Не вызываем super().__init__(), так как query не используется
        self._client = arxiv.Client(
            page_size=min(max_per_category, 100),
            delay_seconds=delay_seconds,
            num_retries=3
        )

    def collect(self) -> List[Article]:
        """Собирает статьи по категориям"""
        all_articles = []
        seen_ids = set()

        for category in self.categories:
            logger.info(f"Поиск в категории: {category} ({self.CATEGORIES.get(category, category)})")

            search = arxiv.Search(
                query=f"cat:{category}",
                max_results=self.max_per_category,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending
            )

            for paper in self._client.results(search):
                if paper.entry_id in seen_ids:
                    continue

                seen_ids.add(paper.entry_id)

                # Получаем полный текст
                full_text = self._get_full_text_paper(paper)

                article = Article.create(
                    title=paper.title,
                    text=full_text,
                    authors=[author.name for author in paper.authors],
                    date=str(paper.published),
                    source="arXiv.org",
                    url=paper.pdf_url,
                    metadata={
                        "arxiv_id": paper.entry_id,
                        "categories": paper.categories,
                        "abstract": paper.summary,
                        "category": category,
                    }
                )
                all_articles.append(article)

            logger.info(
                f"  Категория {category}: добавлено {len([a for a in all_articles if a.metadata.get('category') == category])} статей")

        logger.info(f"Всего загружено статей: {len(all_articles)}")
        return all_articles

    def _get_full_text_paper(self, paper) -> str:
        """Получает полный текст статьи"""
        full_text = paper.summary

        if self.download_pdf:
            pdf_bytes = self._download_pdf(paper.pdf_url)
            if pdf_bytes:
                pdf_text = self._extract_text_from_pdf(pdf_bytes)
                if pdf_text:
                    full_text += "\n\n" + pdf_text

        return full_text

    def _download_pdf(self, url: str) -> Optional[bytes]:
        """Скачивает PDF"""
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except Exception as e:
            logger.warning(f"Не удалось скачать PDF {url}: {e}")
            return None

    def _extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """Извлекает текст из PDF"""
        try:
            pdf_stream = io.BytesIO(pdf_bytes)
            text = extract_text(pdf_stream)
            return text
        except Exception as e:
            logger.warning(f"Не удалось извлечь текст из PDF: {e}")
            return ""

    def get_info(self) -> dict:
        """Возвращает информацию о сборщике"""
        return {
            "name": "ArxivCategoryCollector",
            "categories": self.categories,
            "max_per_category": self.max_per_category,
            "download_pdf": self.download_pdf,
        }