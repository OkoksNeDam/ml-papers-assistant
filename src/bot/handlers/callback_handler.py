# src/bot/handlers/callback_handler.py
"""Обработчик inline кнопок для запроса PDF-отчетов"""

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes
import logging
from src.core.storage.qdrant_repository import QdrantChunkRepository
from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.config.config_schema import config

from src.bot.services.report_service import ReportService

logger = logging.getLogger(__name__)


async def handle_report_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает нажатие на кнопку для генерации PDF-отчета"""
    query = update.callback_query
    await query.answer()

    # Получаем article_id из callback_data
    article_id = query.data.replace("report_", "")

    # Получаем сохраненные результаты
    search_results = context.user_data.get('search_results', [])
    query_text = context.user_data.get('query_text', '')
    query_file_name = context.user_data.get('query_file_name', 'unknown.txt')

    # Находим нужную статью
    article_result = None
    matched_details = None

    for result in search_results:
        if result.get('article_id') == article_id:
            article_result = result
            matched_details = result.get('matched_chunks_details', [])
            break

    if not article_result:
        await query.edit_message_text("❌ Статья не найдена. Попробуйте поиск заново.")
        return

    embedder = SentenceTransformerEmbedder(model_name=config.embedding.model_name)
    repository = QdrantChunkRepository(
        collection_name=config.qdrant.collection_name,
        vector_size=embedder.dimension,
        use_local=config.qdrant.use_local,
        local_path=config.qdrant.local_path,
        host=config.qdrant.host,
        port=config.qdrant.port
    )

    report_service = ReportService(repository)

    # Создаем объект ArticleMatch
    article_match = report_service.create_article_match(article_result, matched_details)

    # Уведомляем пользователя о начале генерации
    await query.edit_message_text(
        f"📄 **Генерация отчета для:**\n"
        f"*{article_match.title[:80]}...*\n\n"
        f"⏳ Это может занять 10-30 секунд...",
        parse_mode=ParseMode.MARKDOWN
    )

    # Генерируем и отправляем отчет
    success = await report_service.generate_and_send_report(
        bot=context.bot,
        chat_id=update.effective_chat.id,
        article_match=article_match,
        query_text=query_text,
        query_file_name=query_file_name
    )

    if not success:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="❌ Не удалось сгенерировать PDF-отчет. Попробуйте позже."
        )