from telegram import Update
from telegram.ext import ContextTypes

from src.bot.services.articles_searcher_rag import ArticlesSearcherRAG
from src.config.config_schema import config
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.core.search.aggregator import create_aggregator
from src.core.search.chunk_searcher import ChunkSearcher
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class TextHandler:
    def __init__(self, bot_service):
        self.bot_service = bot_service

    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        message = update.message
        text = message.text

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

        articles_searcher = ArticlesSearcherRAG(user_query=text,
                                                aggregator=aggregator,
                                                chunk_searcher=chunk_searcher,
                                                config=config)
        formatted_response = articles_searcher.run()

        await message.reply_text(
            formatted_response
        )
