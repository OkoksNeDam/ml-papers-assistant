import logging
from typing import List, Optional

from sentence_transformers import SentenceTransformer

from src.config.config_schema import Config
from src.core.embedding.interfaces import IEmbedder

logger = logging.getLogger(__name__)


class SentenceTransformerEmbedder(IEmbedder):
    def __init__(self, config: Config):
        self.model_name = config.embedding.model_name
        self.vector_filter = config.vector_filter.filter
        self.use_filter = config.vector_filter.use_filter
        self._model = None
        self._dimension = None
        self._load_model()

    def _load_model(self):
        try:
            self._model = SentenceTransformer(self.model_name)
            self._dimension = self._model.get_sentence_embedding_dimension()
        except Exception as e:
            logger.error(f"Error while loading encoder model: {e}")
            raise

    def encode(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        try:
            embeddings = self._model.encode(texts, convert_to_numpy=True, show_progress_bar=False).tolist()
            if self.use_filter:
                embeddings = [vector for vector in embeddings if self.vector_filter.predict(vector) == 1]
            return embeddings
        except Exception as e:
            logger.error(f"Error while creating embeddings: {e}")
            raise

    def encode_single(self, text: str) -> Optional[List[float]]:
        embedding = self.encode([text])
        if len(embedding) >= 1:
            return embedding[0]
        else:
            return None

    def get_info(self) -> dict:
        return {
            "model_name": self.model_name,
            "dimension": self._dimension,
            "model_loaded": self._model is not None
        }

    @property
    def dimension(self) -> int:
        return self._dimension
