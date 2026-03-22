# src/report/pdf_report_generator.py
"""Генерация PDF-отчета с выделениями"""

import os
import io
import tempfile
from typing import List, Dict, Optional
import logging
from datetime import datetime

import fitz  # PyMuPDF
import requests
from PIL import Image

from src.core.models.match import ArticleMatch, TextMatch
from src.vision.pdf_annotator import PDFAnnotator
from src.core.search.match_locator import MatchLocator

logger = logging.getLogger(__name__)


class PDFReportGenerator:
    """
    Генерирует PDF-отчет с выделенными совпадениями
    """

    def __init__(self):
        self.annotator = PDFAnnotator()
        self.locator = MatchLocator()
        self.temp_dir = tempfile.mkdtemp(prefix="pdf_reports_")

    def generate_report(
            self,
            article_match: ArticleMatch,
            query_text: str,
            query_file_name: str
    ) -> bytes:
        """
        Генерирует PDF-отчет для одной статьи

        Args:
            article_match: информация о совпадении со статьей
            query_text: полный текст запроса (файла пользователя)
            query_file_name: имя файла запроса

        Returns:
            bytes: PDF файл с выделениями
        """
        logger.info(f"Генерация отчета для статьи: {article_match.title}")

        # 1. Скачиваем оригинальный PDF
        pdf_bytes = self._download_pdf(article_match.pdf_url)
        if not pdf_bytes:
            logger.error(f"Не удалось скачать PDF: {article_match.pdf_url}")
            return None

        # 2. Находим позиции совпадений в PDF
        # Сначала нужно получить полный текст статьи для поиска позиций
        full_text = self._extract_text_from_pdf(pdf_bytes)

        # 3. Создаем список совпадений с позициями
        matched_chunks_with_positions = []
        for match in article_match.matches:
            matched_chunks_with_positions.append({
                "text": match.article_text,
                "score": match.score,
                "query_text": match.query_text
            })

        # 4. Локализуем позиции в PDF
        positions = self.locator.locate_matches(
            full_text=full_text,
            matched_chunks=matched_chunks_with_positions,
            article_id=article_match.article_id
        )

        # 5. Создаем объекты TextMatch с позициями
        text_matches_with_positions = []
        for pos in positions:
            text_matches_with_positions.append(TextMatch(
                query_text=pos.get("query_text", ""),
                query_start=0,
                query_end=0,
                article_text=pos["text"],
                article_start=pos["start"],
                article_end=pos["end"],
                score=pos["score"],
                rank=0
            ))

        # 6. Аннотируем PDF
        annotated_pdf = self.annotator.add_highlight(
            pdf_bytes=pdf_bytes,
            matches=text_matches_with_positions
        )

        # 7. Добавляем титульную страницу с метаданными
        annotated_pdf = self._add_title_page(
            annotated_pdf,
            article_match,
            query_file_name,
            len(article_match.matches)
        )

        return annotated_pdf

    def generate_batch_report(
            self,
            article_matches: List[ArticleMatch],
            query_text: str,
            query_file_name: str
    ) -> bytes:
        """
        Генерирует отчет для нескольких статей (объединенный PDF)

        Returns:
            bytes: объединенный PDF с отчетами для всех статей
        """
        pdfs = []

        for i, article_match in enumerate(article_matches[:3]):  # максимум 3 статьи
            logger.info(f"Генерация отчета {i + 1}/{min(3, len(article_matches))}")
            pdf_bytes = self.generate_report(article_match, query_text, query_file_name)
            if pdf_bytes:
                pdfs.append(pdf_bytes)

        if not pdfs:
            return None

        # Объединяем PDF
        return self._merge_pdfs(pdfs)

    def _download_pdf(self, url: str) -> Optional[bytes]:
        """Скачивает PDF по URL"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Ошибка скачивания PDF {url}: {e}")
            return None

    def _extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """Извлекает текст из PDF"""
        doc = fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text

    def _add_title_page(
            self,
            pdf_bytes: bytes,
            article_match: ArticleMatch,
            query_file_name: str,
            total_matches: int
    ) -> bytes:
        """Добавляет титульную страницу с информацией о статье"""
        # Создаем новую PDF с титульной страницей
        doc = fitz.open()

        # Создаем титульную страницу
        page = doc.new_page(width=595, height=842)  # A4

        # Заголовок
        page.insert_text((50, 100), "Отчет о поиске похожих статей", fontsize=18)
        page.insert_text((50, 140), f"Запрос: {query_file_name}", fontsize=12)
        page.insert_text((50, 170), f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}", fontsize=10)

        # Информация о статье
        page.insert_text((50, 220), "Найденная статья:", fontsize=14, fontname="helv-b")
        page.insert_text((50, 250), f"Название: {article_match.title}", fontsize=11)

        authors_str = ", ".join(article_match.authors[:5])
        if len(article_match.authors) > 5:
            authors_str += f" и еще {len(article_match.authors) - 5}"
        page.insert_text((50, 275), f"Авторы: {authors_str}", fontsize=10)

        page.insert_text((50, 300), f"Дата: {article_match.date}", fontsize=10)
        page.insert_text((50, 325), f"Общий score: {article_match.overall_score:.4f}", fontsize=11)
        page.insert_text((50, 350), f"Количество совпадений: {total_matches}", fontsize=11)

        # Легенда
        page.insert_text((50, 400), "Легенда:", fontsize=12, fontname="helv-b")
        page.insert_text((50, 425), "🟨 Желтый цвет — выделенные совпавшие фрагменты", fontsize=9)
        page.insert_text((50, 445), "📌 Комментарии содержат score сходства и ваш текст", fontsize=9)

        # Добавляем исходный PDF
        original_doc = fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")
        doc.insert_pdf(original_doc)
        original_doc.close()

        result = doc.write()
        doc.close()

        return result

    def _merge_pdfs(self, pdfs: List[bytes]) -> bytes:
        """Объединяет несколько PDF в один"""
        merged_doc = fitz.open()

        for pdf_bytes in pdfs:
            doc = fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")
            merged_doc.insert_pdf(doc)
            doc.close()

        result = merged_doc.write()
        merged_doc.close()

        return result

    def cleanup(self):
        """Очищает временные файлы"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)