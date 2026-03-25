import argparse

from src.config.config_schema import config
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


def view_stats():
    parser = argparse.ArgumentParser(description="Show info about DB")
    parser.add_argument("--details", "-d", action="store_true", help="Show article details")
    parser.add_argument("--limit", type=int, default=5, help="Maximum articles to show")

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

        if stats['points_count'] == 0:
            logger.warning("DB is empty. Download articles by command:\n" +
                           "python scripts/download_and_index_articles.py --categories cs.LG --max-per-category 10")
            return

        articles = repository.get_all_articles(limit=args.limit * 2)
        logger.info(f"Number of articles in DB: {len(articles)}")

        if args.details and articles:
            for i, article in enumerate(articles[:args.limit], 1):
                article_details = ""
                article_details += f"\n{i}. ID: {article['article_id']}\n"
                title = article['title'][:80] + "..." if len(article['title']) > 80 else article['title']
                article_details += f"   Title: {title}\n"
                article_details += f"   arxiv_url: {article.get('arxiv_url')}\n"
                authors = article.get('authors', [])
                if authors:
                    authors_str = ', '.join(authors[:3])
                    article_details += f"   Authors: {authors_str}"
                    if len(authors) > 3:
                        article_details += f"           ... and {len(authors) - 3} more\n"
                article_details += f"   Date: {article.get('date', 'N/A')}"
                article_details += f"   Total chunks: {article.get('total_chunks', 0)}"
                logger.info(article_details)

    except Exception as e:
        logger.error(f"Error while showing stats: {e}")


view_stats()
