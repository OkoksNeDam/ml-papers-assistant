import argparse

from src.config.config_schema import config
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


def clear_db():
    parser = argparse.ArgumentParser(description="Clear DB")
    parser.add_argument("--force", "-f", action="store_true", help="Force clear")
    args = parser.parse_args()

    try:
        core_components = [
            CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER,
            CoreComponents.QDRANT_CHUNK_REPOSITORY,
        ]
        embedder, repository = CoreFactory.create_multiple(
            core_types=core_components,
            config=config
        )

        stats = repository.get_stats()
        logger.info("Main stats:\n" +
                    f"Collection name: {stats['collection_name']}\n" +
                    f"Number of chunks: {stats['points_count']}\n" +
                    f"Vector size: {stats['vector_size']}\n" +
                    f"Qdrant host: {repository.host}\n" +
                    f"Qdrant port: {repository.port}")

        articles = repository.get_all_articles()

        if not articles:
            logger.info("DB is already empty")
            return

        logger.info(f"Number of articles in DB: {len(articles)}")

        if not args.force:
            confirm = input("WARNING! This operation will delete ALL data. Continue? (yes/no): ")
        else:
            confirm = "yes"

        if confirm.lower() == "yes":
            for article in articles:
                repository.delete_by_article(article["article_id"])
            logger.info(f"Deleted {len(articles)} articles")
        else:
            logger.info("Cancel DB clear")

        final_stats = repository.get_stats()
        logger.info("Final state:\n" +
                    f"Number of chunks: {final_stats['points_count']}")

    except Exception as e:
        logger.error(f"ERROR while clearing DB: {e}")


clear_db()
