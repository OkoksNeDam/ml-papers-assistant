import logging
from typing import Dict, Any
import io

from src.collectors.arxiv_collector import ArxivCategoryCollector
from src.core.models.article import Article
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.pipeline.indexing_pipeline import IndexingPipeline
from src.pipeline.steps.chunking_step import ChunkingStep
from src.pipeline.steps.embedding_step import EmbeddingStep
from src.pipeline.steps.storage_step import StorageStep

logger = logging.getLogger(__name__)

def process_single_article(article_meta: Dict[str, Any], config: Any) -> bool:
    try:
        pdf_bytes = ArxivCategoryCollector.download_pdf(article_meta["pdf_url"])
        if not pdf_bytes:
            logger.error(f"Failed to download PDF: {article_meta['pdf_url']}")
            return False

        pdf_text = ArxivCategoryCollector.extract_text_from_pdf(pdf_bytes)
        if pdf_text:
            full_text = article_meta["abstract"] + "\n\n" + pdf_text
        else:
            full_text = article_meta["abstract"]
            logger.warning(f"No PDF text extracted for {article_meta['title']}, using abstract only")

        article = Article.create(
            title=article_meta["title"],
            text=full_text,
            authors=article_meta["authors"],
            date=article_meta["published"],
            source="arXiv.org",
            metadata={
                "arxiv_url": article_meta["entry_id"],
                "categories": article_meta["categories"],
                "abstract": article_meta["abstract"],
                "category": article_meta["source_category"],
            }
        )

        chunker, embedder, repository = CoreFactory.create_multiple(
            core_types=[
                CoreComponents.RECURSIVE_CHUNKER,
                CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER,
                CoreComponents.QDRANT_CHUNK_REPOSITORY
            ],
            config=config
        )

        pipeline = IndexingPipeline(
            chunking_step=ChunkingStep(chunker),
            embedding_step=EmbeddingStep(embedder),
            storage_step=StorageStep(repository)
        )
        pipeline.execute(article)

        logger.info(f"Successfully indexed: {article_meta['title']}")
        return True

    except Exception as e:
        logger.exception(f"Error processing article {article_meta['title']}: {e}")
        return False