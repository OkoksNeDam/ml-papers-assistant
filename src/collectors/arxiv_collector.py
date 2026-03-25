import io
import urllib.request
import logging
from typing import List, Optional
import arxiv
from pdfminer.high_level import extract_text

from src.core.models.article import Article
from src.collectors.interfaces import ICollector

logger = logging.getLogger(__name__)


class ArxivCategoryCollector(ICollector):
    """
    Arxiv articles collector by categories
    """

    CATEGORIES = {
        "cs.LG": "Machine Learning",
        "cs.CV": "Computer Vision",
        "cs.CL": "Computation and Language",
        "cs.AI": "Artificial Intelligence",
        "stat.ML": "Statistics - Machine Learning",
        "cs.NE": "Neural and Evolutionary Computing",
    }

    def __init__(
            self,
            categories: List[str] = None,
            max_per_category: int = 50,
            delay_seconds: float = 3.0,
    ):
        """
        Args:
            categories: list of article categories (example: ["cs.LG", "cs.CV"])
            max_per_category: maximum number of articles per category
            delay_seconds: delay between requests
        """
        self.categories = categories or ["cs.LG"]
        self.max_per_category = max_per_category
        self.delay_seconds = delay_seconds

        self._client = arxiv.Client(
            page_size=min(max_per_category, 100),
            delay_seconds=delay_seconds,
            num_retries=3
        )

    def collect(self) -> List[Article]:
        """
        Collect all articles by category
        """
        all_articles = []
        seen_ids = set()

        for category in self.categories:
            search = arxiv.Search(
                query=f"cat:{category}",
                max_results=self.max_per_category,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending
            )

            for paper in self._client.results(search):
                try:
                    if paper.entry_id in seen_ids:
                        continue

                    paper.pdf_url = self._arxiv_to_pdf_url(paper.entry_id)

                    seen_ids.add(paper.entry_id)

                    full_text = self._get_full_text_paper(paper)

                    article = Article.create(
                        title=paper.title,
                        text=full_text,
                        authors=[author.name for author in paper.authors],
                        date=str(paper.published),
                        source="arXiv.org",
                        metadata={
                            "arxiv_url": paper.entry_id,
                            "categories": paper.categories,
                            "abstract": paper.summary,
                            "category": category,
                        }
                    )
                    all_articles.append(article)
                except Exception as e:
                    logger.error(f"ERROR while downloading article {paper.title}: {e}")

        return all_articles

    def _get_full_text_paper(self, paper) -> str:
        full_text = paper.summary

        pdf_bytes = self._download_pdf(paper.pdf_url)
        if pdf_bytes:
            pdf_text = self._extract_text_from_pdf(pdf_bytes)
            if pdf_text:
                full_text += "\n\n" + pdf_text

        return full_text

    def _arxiv_to_pdf_url(self, arxiv_url: str):
        return arxiv_url.replace("abs", "pdf")

    def _download_pdf(self, url: str) -> Optional[bytes]:
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except Exception as e:
            logger.error(f"ERROR while downloading pdf from {url}: {e}")
            return None

    def _extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        try:
            pdf_stream = io.BytesIO(pdf_bytes)
            text = extract_text(pdf_stream)
            return text
        except Exception as e:
            logger.error(f"ERROR while extracting text from PDF: {e}")
            return ""

    def get_info(self) -> dict:
        return {
            "name": "ArxivCategoryCollector",
            "categories": self.categories,
            "max_per_category": self.max_per_category
        }
