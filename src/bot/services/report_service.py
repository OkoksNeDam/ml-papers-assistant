# src/bot/services/report_service.py
"""Сервис для генерации отчетов и отправки пользователю"""

import logging
from typing import List, Dict, Any
from telegram import Bot
from telegram.constants import ParseMode

from src.core.models.match import ArticleMatch, TextMatch
from src.report.pdf_report_generator import PDFReportGenerator
from src.core.storage.qdrant_repository import QdrantChunkRepository

logger = logging.getLogger(__name__)


class ReportService:
    """Сервис для генерации и отправки PDF-отчетов"""

    def __init__(self, repository: QdrantChunkRepository):
        self.repository = repository
        self.generator = PDFReportGenerator()

    def create_article_match(
            self,
            search_result: Dict[str, Any],
            matched_chunks_details: List[Dict[str, Any]]
    ) -> ArticleMatch:
        """
        Создает объект ArticleMatch из результата поиска
        """
        text_matches = []

        for i, chunk_detail in enumerate(matched_chunks_details[:10]):  # топ-10 совпадений
            text_matches.append(TextMatch(
                query_text=chunk_detail.get("query_chunk_text", ""),
                query_start=0,
                query_end=0,
                article_text=chunk_detail.get("text", ""),
                article_start=0,
                article_end=0,
                score=chunk_detail.get("score", 0),
                rank=i + 1
            ))

        # Получаем полную информацию о статье
        article_chunks = self.repository.find_by_article(search_result["article_id"])
        article_info = article_chunks[0].metadata if article_chunks else {}

        return ArticleMatch(
            article_id=search_result["article_id"],
            title=search_result.get("title", "Unknown"),
            authors=search_result.get("authors", []),
            date=search_result.get("date", ""),
            pdf_url=article_info.get("url", ""),
            overall_score=search_result.get("score", 0),
            matches=text_matches,
            total_matches=search_result.get("matched_chunks", 0)
        )

    async def generate_and_send_report(
            self,
            bot: Bot,
            chat_id: int,
            article_match: ArticleMatch,
            query_text: str,
            query_file_name: str
    ) -> bool:
        """
        Генерирует PDF-отчет и отправляет пользователю
        """
        try:
            # Сообщение о начале генерации
            await bot.send_message(
                chat_id=chat_id,
                text=f"📄 Генерирую PDF-отчет для статьи:\n"
                     f"*{article_match.title[:50]}...*\n"
                     f"⏳ Пожалуйста, подождите...",
                parse_mode=ParseMode.MARKDOWN
            )

            # Генерация отчета
            pdf_bytes = self.generator.generate_report(
                article_match=article_match,
                query_text=query_text,
                query_file_name=query_file_name
            )

            if pdf_bytes:
                # Отправка файла
                file_name = f"report_{article_match.article_id[:8]}.pdf"
                await bot.send_document(
                    chat_id=chat_id,
                    document=pdf_bytes,
                    filename=file_name,
                    caption=f"📊 **Отчет по статье:** {article_match.title}\n"
                            f"📈 **Score:** {article_match.overall_score:.4f}\n"
                            f"🔍 **Совпадений:** {article_match.total_matches}\n\n"
                            f"🟨 Желтым выделены совпавшие фрагменты.\n"
                            f"💡 Наведите на выделение, чтобы увидеть score и ваш текст.",
                    parse_mode=ParseMode.MARKDOWN
                )
                return True
            else:
                await bot.send_message(
                    chat_id=chat_id,
                    text="❌ Не удалось сгенерировать PDF-отчет. "
                         "Возможно, PDF статьи недоступен."
                )
                return False

        except Exception as e:
            logger.error(f"Ошибка генерации отчета: {e}")
            await bot.send_message(
                chat_id=chat_id,
                text=f"❌ Ошибка при генерации отчета: {str(e)[:100]}"
            )
            return False

    def cleanup(self):
        """Очищает временные файлы"""
        self.generator.cleanup()