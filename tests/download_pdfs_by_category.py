import argparse
import os
from pathlib import Path

import arxiv

from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


def download_pdfs_by_category(categories, max_per_category=10, base_output_dir="arxiv_pdfs"):
    """
    Downloading PDF articles by category, creating folder for each category

    Args:
        categories: list of arXiv categories (example: ["cs.AI", "cs.CV"])
        max_per_category: number of articles per category
        base_output_dir: base output folder
    """

    client = arxiv.Client()

    for category in categories:
        logger.info(f"Running category {category}")

        category_dir = os.path.join(base_output_dir, category.replace('.', '_'))
        Path(category_dir).mkdir(parents=True, exist_ok=True)
        logger.info(f"Category directory: {category_dir}")

        search = arxiv.Search(
            query=f"cat:{category}",
            max_results=max_per_category,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending
        )

        downloaded = 0
        for i, paper in enumerate(client.results(search), 1):
            try:
                arxiv_id = paper.entry_id.split('/abs/')[-1]

                safe_title = paper.title.replace('/', '_').replace('\\', '_').replace(':', '_')[:50]
                filename = f"{category}_{i:02d}_{arxiv_id}_{safe_title}.pdf"

                paper.download_pdf(dirpath=category_dir, filename=filename)
                downloaded += 1

            except Exception as e:
                logger.error(f"ERROR: {e}")

        logger.info(f"Downloaded {downloaded} PDF files into folder {category_dir}")

    logger.info("Ending downloading pdfs")


def main():
    parser = argparse.ArgumentParser(
        description="Downloading PDF articles from arxiv by categories",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        Usage example:
        
        # Download 20 articles by each category: cs.AI, cs.CV, cs.CL
        python3 -m tests.download_pdfs_by_category --categories cs.AI cs.CV cs.CL --max 20
            
        # Download 50 articles by each of 5 categories
        python3 -m tests.download_pdfs_by_category --categories cs.AI cs.CV cs.CL cs.RO math.OC --max 50
            
        # Download to another folder
        python3 -m tests.download_pdfs_by_category --categories cs.LG --max 30 --output my_papers
        """
    )

    parser.add_argument(
        "--categories", "-c",
        nargs="+",
        required=True,
        help="arXiv categories (например, cs.AI cs.CV cs.CL)"
    )
    parser.add_argument(
        "--max", "-n",
        type=int,
        default=20,
        help="max number of articles for each category"
    )
    parser.add_argument(
        "--output", "-o",
        default="data",
        help="Base folder for data"
    )

    args = parser.parse_args()

    logger.info("Starting downloading articles")
    logger.info(f"Categories: {', '.join(args.categories)}")
    logger.info(f"Number of articles per each category: {args.max}")
    logger.info(f"Output folder: {args.output}")

    download_pdfs_by_category(
        categories=args.categories,
        max_per_category=args.max,
        base_output_dir=args.output
    )


main()
