import os
from typing import Optional
import fitz

from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class PDFTextExtractor:
    @staticmethod
    def extract_text(pdf_path: str) -> Optional[str]:
        """
        Extract text from PDF file

        Args:
            pdf_path: pdf path

        Returns:
            str: extracted text from PDF file
        """
        if not os.path.exists(pdf_path):
            logger.error(f"File not found: {pdf_path}")
            return None

        try:
            doc = fitz.open(pdf_path)
            text = ""

            for page_num, page in enumerate(doc):
                page_text = page.get_text()
                if page_text:
                    text += page_text + "\n"

            doc.close()
            return text.strip()

        except Exception as e:
            logger.error(f"Error while extracting text {pdf_path}: {e}")
            return None

    def extract_text_batch(self, pdf_paths: list) -> dict:
        """
        Extract text from batch of pdf files

        Returns:
            dict: {pdf_path: text}
        """
        results = {}
        for pdf_path in pdf_paths:
            text = self.extract_text(pdf_path)
            if text:
                results[pdf_path] = text
        return results
