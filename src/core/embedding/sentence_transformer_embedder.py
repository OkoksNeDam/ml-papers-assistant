"""Реализация эмбеддера на базе sentence-transformers"""

from typing import List
import logging

from src.core.embedding.interfaces import IEmbedder

logger = logging.getLogger(__name__)


class SentenceTransformerEmbedder(IEmbedder):
    """Адаптер для sentence-transformers"""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._dimension = None
        self._load_model()

    def _load_model(self):
        """Загрузка модели"""
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Загрузка модели: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            self._dimension = self._model.get_sentence_embedding_dimension()
            logger.info(f"Модель загружена, размерность: {self._dimension}")
        except ImportError:
            raise ImportError("Установите sentence-transformers: pip install sentence-transformers")
        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}")
            raise

    def encode(self, texts: List[str]) -> List[List[float]]:
        """Преобразует список текстов в эмбеддинги"""
        if not texts:
            return []

        try:
            embeddings = self._model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"Ошибка при генерации эмбеддингов: {e}")
            raise

    def encode_single(self, text: str) -> List[float]:
        """Преобразует один текст в эмбеддинг"""
        return self.encode([text])[0]

    def get_info(self) -> dict:
        """Возвращает информацию о модели"""
        return {
            "model_name": self.model_name,
            "dimension": self._dimension,
            "model_loaded": self._model is not None
        }

    @property
    def dimension(self) -> int:
        """Размерность эмбеддинга"""
        return self._dimension