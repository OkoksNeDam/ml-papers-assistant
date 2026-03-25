from pathlib import Path
from typing import List, Dict, Any

from src.config.config_schema import config
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.core.models.article import Article
from src.pipeline.indexing_pipeline import IndexingPipeline
from src.pipeline.steps.chunking_step import ChunkingStep
from src.pipeline.steps.embedding_step import EmbeddingStep
from src.pipeline.steps.storage_step import StorageStep
from src.utils.pdf_extractor import PDFTextExtractor
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class TestDataLoader:
    def __init__(self, test_data_dir: str = "test_data"):
        self.test_data_dir = Path(test_data_dir)
        self.pdf_extractor = PDFTextExtractor()

        self._init_components()

    def _init_components(self):
        logger.info("Initializing components...")

        core_components = [
            CoreComponents.RECURSIVE_CHUNKER,
            CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER,
            CoreComponents.QDRANT_CHUNK_REPOSITORY,
        ]
        self.chunker, self.embedder, self.repository = CoreFactory.create_multiple(
            core_types=core_components,
            config=config
        )
        self.pipeline = IndexingPipeline(
            chunking_step=ChunkingStep(self.chunker),
            embedding_step=EmbeddingStep(self.embedder),
            storage_step=StorageStep(self.repository)
        )

    def get_categories(self) -> List[str]:
        categories = []
        for item in self.test_data_dir.iterdir():
            if item.is_dir():
                categories.append(item.name)
        return sorted(categories)

    def get_pdf_files(self, category: str) -> List[Path]:
        category_dir = self.test_data_dir / category
        if not category_dir.exists():
            return []
        return list(category_dir.glob("*.pdf"))

    def load_category(self, category: str, save_category_to_metadata: bool = True) -> Dict[str, Any]:
        logger.info(f"Loading category: {category}")

        pdf_files = self.get_pdf_files(category)
        logger.info(f"  Number of found PDF files: {len(pdf_files)}")

        stats = {
            "category": category,
            "total": len(pdf_files),
            "success": 0,
            "failed": 0,
            "articles": []
        }

        for pdf_file in pdf_files:
            try:
                text = self.pdf_extractor.extract_text(str(pdf_file))
                if not text:
                    logger.warning(f"    Can't extract text from PDF: {pdf_file.name}")
                    stats["failed"] += 1
                    continue

                article = Article.create(
                    title=pdf_file.stem,
                    text=text,
                    source="Test PDF",
                    metadata={
                        "category": category,
                        "original_file": pdf_file.name,
                        "is_test_article": True,
                    }
                )

                chunk_ids = self.pipeline.execute(article)

                stats["success"] += 1
                stats["articles"].append({
                    "file": pdf_file.name,
                    "article_id": article.id,
                    "chunks": len(chunk_ids)
                })

                logger.info(f"    ✓ {pdf_file.name} -> {len(chunk_ids)} chunks")

            except Exception as e:
                logger.error(f"    ✗ Error while loading {pdf_file.name}: {e}")
                stats["failed"] += 1

        return stats

    def load_all(self, save_category_to_metadata: bool = True) -> Dict[str, Any]:
        """
        Load all PDF files from all categories

        Returns:
            Dict: general stats
        """
        logger.info("Load test PDF into DB")

        categories = self.get_categories()
        logger.info(f"Number of found categories: {categories}")

        total_stats = {
            "categories": {},
            "total_success": 0,
            "total_failed": 0,
            "total_articles": 0
        }

        for category in categories:
            stats = self.load_category(category, save_category_to_metadata)
            total_stats["categories"][category] = stats
            total_stats["total_success"] += stats["success"]
            total_stats["total_failed"] += stats["failed"]
            total_stats["total_articles"] += stats["success"]

        logger.info("Loading stats:")

        for category, stats in total_stats["categories"].items():
            logger.info(f"  {category}: {stats['success']}/{stats['total']} success")
        logger.info(f"  Total: {total_stats['total_success']} articles")

        repo_stats = self.repository.get_stats()
        logger.info(f"\nStorage: {repo_stats['collection_name']}")
        logger.info(f"  Chunks: {repo_stats['points_count']}")

        return total_stats

    def clear_collection(self):
        logger.warning("Clear collections...")

        articles = self.repository.get_all_articles()
        for article in articles:
            self.repository.delete_by_article(article["article_id"])

        logger.info(f"Deleted {len(articles)} articles")


def index_data():
    import argparse

    parser = argparse.ArgumentParser(description="Loading test PDF into Qdrant")
    parser.add_argument(
        "--clear", "-c",
        action="store_true",
        help="clear DB before indexing"
    )
    parser.add_argument(
        "--input-folder", "-o",
        default="test_data",
        help="Input folder path"
    )

    args = parser.parse_args()

    logger.info("Indexing test PDF articles")
    logger.info(f"Qdrant: {config.qdrant.host}:{config.qdrant.port}")
    logger.info(f"Collection name: {config.qdrant.collection_name}")

    loader = TestDataLoader(test_data_dir=args.input_folder)

    if args.clear:
        loader.clear_collection()

    stats = loader.load_all()
    logger.info(f"\n✅ Indexed {stats['total_success']} articles from all categories")


index_data()
