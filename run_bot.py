from src.bot.filters.url_filter import ArxivURLFilter
from src.bot.handlers.text_handler import TextHandler
from src.bot.handlers.url_handler import URLHandler
from src.core.factory.core_factory import CoreFactory, CoreComponents
from src.utils.setup_logging import setup_logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from src.config.config_schema import config
from src.core.search.chunk_searcher import ChunkSearcher
from src.core.search.aggregator import create_aggregator
from src.bot.handlers.start_handler import StartHandler
from src.bot.handlers.document_handler import DocumentHandler
from src.bot.services.bot_service import BotService
import traceback

logger = setup_logging(__name__)


def run_bot():
    logger.info("Starting bot...")

    if not config.bot.token:
        logger.error("missing BOT_TOKEN in .env file")
        return

    try:
        logger.info("Creating components...")

        core_components = [
            CoreComponents.RECURSIVE_CHUNKER,
            CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER,
            CoreComponents.QDRANT_CHUNK_REPOSITORY,
            CoreComponents.QDRANT_VECTOR_INDEX
        ]
        chunker, embedder, repository, vector_index = CoreFactory.create_multiple(
            core_types=core_components,
            config=config
        )

        logger.info(f"Chunker info: {chunker.get_info()}")
        logger.info(f"Embedder info: {embedder.get_info()}")
        repo_stats = repository.get_stats()
        logger.info(f"Repository info: {repo_stats['collection_name']}, num chunks: {repo_stats['points_count']}")

        chunk_searcher = ChunkSearcher(
            embedder=embedder,
            repository=repository,
            vector_index=vector_index
        )

        aggregator = create_aggregator(config.search.aggregation_method)
        logger.info(f"Aggregation method: {config.search.aggregation_method}")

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

        application = Application.builder().token(config.bot.token).build()

        start_handler = StartHandler()
        document_handler = DocumentHandler(bot_service)
        text_handler = TextHandler(bot_service)
        url_handler = URLHandler(bot_service)

        application.add_handler(CommandHandler("start", start_handler.process))
        application.add_handler(MessageHandler(filters.Document.ALL, document_handler.process))
        application.add_handler(MessageHandler(ArxivURLFilter(), url_handler.process))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & ~ArxivURLFilter(), text_handler.process))

        logger.info("Bot was successfully started.\n" +
                    f"TMP dir: {config.temp_dir}\n" +
                    f"Log dir: {config.log_dir}/bot.log\n" +
                    f"DB localpath: {config.qdrant.local_path}\n" +
                    f"DB port: {config.qdrant.port}\n" +
                    f"Encoder model: {config.embedding.model_name}\n")

        application.run_polling(drop_pending_updates=True)

    except Exception as e:
        logger.error(f"ERROR while starting bot: {e}")
        traceback.print_exc()


run_bot()
