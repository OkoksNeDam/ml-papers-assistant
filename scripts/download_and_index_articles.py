import argparse
import os

from src.collectors.arxiv_collector import ArxivCategoryCollector
from src.config.config_schema import config
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.pipeline.indexing_pipeline import IndexingPipeline
from src.pipeline.steps.chunking_step import ChunkingStep
from src.pipeline.steps.embedding_step import EmbeddingStep
from src.pipeline.steps.storage_step import StorageStep
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')


def download_and_index():
    parser = argparse.ArgumentParser(
        description="Downloading articles from arxiv and saving to DB",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        Usage examples:
          # Search by category:
          python scripts/download_and_index_articles.py --categories cs.LG cs.CV --max-per-category 10
        """
    )
    parser.add_argument(
        "--categories", "-c",
        nargs="+",
        help="arxiv categories (example: cs.LG cs.CV)"
    )
    parser.add_argument(
        "--max-per-category",
        type=int,
        default=30,
        help="Number of articles per category"
    )

    args = parser.parse_args()

    logger.info("Starting downloading and indexing articles")

    core_components = [
        CoreComponents.RECURSIVE_CHUNKER,
        CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER,
        CoreComponents.QDRANT_CHUNK_REPOSITORY
    ]
    chunker, embedder, repository = CoreFactory.create_multiple(
        core_types=core_components,
        config=config
    )

    pipeline = IndexingPipeline(
        chunking_step=ChunkingStep(chunker),
        embedding_step=EmbeddingStep(embedder),
        storage_step=StorageStep(repository)
    )

    if not args.categories:
        logger.error("ERROR: you should specify --categories")
        return

    collector = ArxivCategoryCollector(
        categories=args.categories,
        max_per_category=args.max_per_category,
        delay_seconds=config.arxiv.delay_seconds,
    )

    logger.info("Settings:\n" +
                f"-- chunk size: {config.chunking.chunk_size}\n" +
                f"-- chunk overlap: {config.chunking.chunk_overlap}\n" +
                f"-- encoder model: {config.embedding.model_name}\n" +
                f"-- qdrant collection name: {config.qdrant.collection_name}\n" +
                f"-- qdrant host: {config.qdrant.host}\n" +
                f"-- qdrant port: {config.qdrant.port}\n")

    logger.info("Starting data download..")

    articles = collector.collect()

    if not articles:
        logger.error("Articles not found")
        return

    num_articles_to_index = len(articles)
    logger.info(f"Number of downloaded articles: {num_articles_to_index}")

    logger.info("Starting indexing articles")

    indexed_count = 0
    failed_count = 0

    for i, article in enumerate(articles, 1):
        try:
            pipeline.execute(article)
            clear_console()
            logger.info(f"Processed: {round(100 * i / num_articles_to_index)}%")
            indexed_count += 1
        except Exception as e:
            logger.error(f"ERROR with article {article.title}: {e}")
            failed_count += 1

    logger.info(f"Number of downloaded: {len(articles)}")
    logger.info(f"Number of indexed: {indexed_count}")
    logger.info(f"Number of fails while indexing : {failed_count}")


download_and_index()
