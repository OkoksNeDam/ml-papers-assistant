# src/vision/pdf_annotator.py
"""Аннотирование PDF с выделением текста"""

import fitz  # PyMuPDF
import io
from typing import List, Dict, Tuple, Optional
import logging
from pathlib import Path

from src.core.models.match import TextMatch

logger = logging.getLogger(__name__)


class PDFAnnotator:
    """
    Аннотирование PDF: выделение текста, добавление комментариев
    Использует PyMuPDF (fitz) для работы с PDF
    """

    def __init__(self):
        self.highlight_colors = {
            "high": (1, 0.95, 0.6),  # ярко-желтый (score > 0.8)
            "medium": (1, 0.9, 0.7),  # светло-желтый (0.6 < score <= 0.8)
            "low": (1, 0.85, 0.8),  # бледно-желтый (score <= 0.6)
        }

    def find_text_positions(
            self,
            pdf_bytes: bytes,
            text_to_find: str
    ) -> List[Dict]:
        """
        Находит позиции текста в PDF

        Returns:
            List[Dict]: список найденных позиций с page_num, rect, text
        """
        positions = []
        doc = fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")

        for page_num in range(len(doc)):
            page = doc[page_num]

            # Ищем текст на странице
            text_instances = page.search_for(text_to_find[:200])  # первые 200 символов для поиска

            for rect in text_instances:
                # Получаем полный текст в этом прямоугольнике
                text = page.get_text("text", clip=rect)

                positions.append({
                    "page_num": page_num,
                    "rect": rect,
                    "text": text,
                    "page": page
                })

        doc.close()
        return positions

    def add_highlight(
            self,
            pdf_bytes: bytes,
            matches: List[TextMatch]
    ) -> bytes:
        """
        Добавляет выделения в PDF

        Args:
            pdf_bytes: исходный PDF в байтах
            matches: список совпадений с информацией о позициях

        Returns:
            bytes: аннотированный PDF
        """
        doc = fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")

        for match in matches:
            # Ищем текст на странице
            for page_num in range(len(doc)):
                page = doc[page_num]

                # Ищем текст, который нужно выделить
                text_to_highlight = match.article_text[:200]  # первые 200 символов
                text_instances = page.search_for(text_to_highlight)

                for rect in text_instances:
                    # Определяем цвет в зависимости от score
                    if match.score > 0.8:
                        color = self.highlight_colors["high"]
                    elif match.score > 0.6:
                        color = self.highlight_colors["medium"]
                    else:
                        color = self.highlight_colors["low"]

                    # Добавляем выделение
                    annot = page.add_highlight_annot(rect)
                    annot.set_colors(stroke=color, fill=color)
                    annot.update()

                    # Добавляем комментарий со score
                    annot.set_info(
                        title="Совпадение",
                        content=f"Сходство: {match.score:.3f}\n\nВаш текст:\n{match.query_text[:200]}..."
                    )

        # Сохраняем результат
        output_bytes = doc.write()
        doc.close()

        return output_bytes

    def add_watermark_with_metadata(
            self,
            pdf_bytes: bytes,
            article_title: str,
            overall_score: float,
            match_count: int
    ) -> bytes:
        """Добавляет водяной знак с метаданными"""
        doc = fitz.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")

        # Добавляем текст на первую страницу
        if len(doc) > 0:
            page = doc[0]

            # Создаем текстовую аннотацию
            text = f"Сходство: {overall_score:.3f} | Совпадений: {match_count}"
            rect = fitz.Rect(50, 50, 200, 80)
            annot = page.add_freetext_annot(
                rect,
                text,
                fontsize=10,
                fontname="helv",
                text_color=(0.2, 0.2, 0.2)
            )
            annot.update()

        return doc.write()