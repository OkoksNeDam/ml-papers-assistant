"""Главный файл запуска бота"""

import os
import sys
import logging

# Добавляем путь к src
from src.bot.handlers.callback_handler import handle_report_callback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Правильные импорты для python-telegram-bot v20+
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler

from src.config.config_schema import config
from src.core.chunking.recursive_chunker import RecursiveChunker
from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.core.storage.qdrant_repository import QdrantChunkRepository
from src.core.search.vector_index import QdrantVectorIndex
from src.core.search.chunk_searcher import ChunkSearcher
from src.core.search.aggregator import create_aggregator
from src.bot.handlers.start_handler import StartHandler
from src.bot.handlers.document_handler import DocumentHandler
from src.bot.services.bot_service import BotService


def setup_logging():
    """Настройка логирования"""
    log_dir = config.log_dir
    os.makedirs(log_dir, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, 'bot.log'), encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def main():
    """Главная функция"""
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("Запуск бота...")

    # Проверка токена
    if not config.bot.token:
        logger.error("BOT_TOKEN не найден в .env файле!")
        print("\n❌ Ошибка: BOT_TOKEN не найден.")
        print("Добавьте BOT_TOKEN=your_token в файл .env")
        return

    try:
        # ========== СОЗДАНИЕ КОМПОНЕНТОВ ==========
        logger.info("Создание компонентов...")

        # Чанкер
        chunker = RecursiveChunker(
            chunk_size=config.chunking.chunk_size,
            chunk_overlap=config.chunking.chunk_overlap
        )
        logger.info(f"✓ Чанкер: {chunker.get_info()}")

        # Эмбеддер
        embedder = SentenceTransformerEmbedder(model_name=config.embedding.model_name)
        logger.info(f"✓ Эмбеддер: {embedder.get_info()}")

        # Репозиторий
        repository = QdrantChunkRepository(
            collection_name=config.qdrant.collection_name,
            vector_size=config.qdrant.vector_size or embedder.dimension,
            use_local=config.qdrant.use_local,
            local_path=config.qdrant.local_path,
            host=config.qdrant.host,
            port=config.qdrant.port
        )
        stats = repository.get_stats()
        logger.info(f"✓ Репозиторий: {stats['collection_name']}, чанков: {stats['points_count']}")

        # Векторный индекс
        vector_index = QdrantVectorIndex(
            collection_name=config.qdrant.collection_name,
            use_local=config.qdrant.use_local,
            local_path=config.qdrant.local_path,
            host=config.qdrant.host,
            port=config.qdrant.port
        )
        logger.info(f"✓ Векторный индекс создан")

        # Поисковик чанков
        chunk_searcher = ChunkSearcher(
            embedder=embedder,
            repository=repository,
            vector_index=vector_index
        )
        logger.info("✓ Поисковик чанков")

        # Агрегатор
        aggregator = create_aggregator(config.search.aggregation_method)
        logger.info(f"✓ Агрегатор: {config.search.aggregation_method}")

        # Сервис бота
        bot_service = BotService(
            chunker=chunker,
            embedder=embedder,
            repository=repository,
            chunk_searcher=chunk_searcher,
            aggregator=aggregator,
            max_file_size=config.bot.max_file_size,
            allowed_extensions=config.bot.allowed_extensions,
            temp_dir=config.temp_dir
        )

        # ========== НАСТРОЙКА БОТА ==========

        # Создание приложения
        application = Application.builder().token(config.bot.token).build()

        # Создание обработчиков
        start_handler = StartHandler()
        document_handler = DocumentHandler(bot_service)

        # Регистрация обработчиков
        application.add_handler(CommandHandler("start", start_handler.process))
        application.add_handler(MessageHandler(filters.Document.ALL, document_handler.process))
        application.add_handler(CallbackQueryHandler(handle_report_callback, pattern="^report_"))

        logger.info("🤖 Бот запущен!")
        print("\n" + "=" * 60)
        print("🤖 БОТ ЗАПУЩЕН")
        print("=" * 60)
        print(f"📁 Временная директория: {config.temp_dir}")
        print(f"📝 Логи: {config.log_dir}/bot.log")
        print(f"💾 База данных: {config.qdrant.local_path}")
        print(f"📚 Модель эмбеддингов: {config.embedding.model_name}")
        print("\n📱 Отправьте файл боту в Telegram для поиска похожих статей.")
        print("=" * 60)

        # Запуск бота
        application.run_polling()

    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
        import traceback
        traceback.print_exc()
        print(f"\n❌ Ошибка: {e}")


if __name__ == "__main__":
    main()