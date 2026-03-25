import os
from typing import Optional, List

import joblib
import numpy as np

from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class GradientBoostingVectorFilter:
    def __init__(self, model_path):
        self.model_path = model_path
        self.classifier = None
        self.threshold = 0.5

        self._load_model()

    def _load_model(self):
        if not os.path.exists(self.model_path):
            logger.warning(f"Model not found: {self.model_path}")
            self.classifier = None
            return
        try:
            self.classifier = joblib.load(self.model_path)
            logger.info(f"Loaded model from {self.model_path}")
        except Exception as e:
            logger.error(f"Error during loading model: {e}")
            self.classifier = None

    def predict(self, vector: List[float]) -> Optional[int]:
        if self.classifier is None:
            logger.warning("Model was not loaded")
            return None

        embedding = np.array(vector).reshape(1, -1)

        proba = self.classifier.predict_proba(embedding)[0]
        confidence = proba[1]

        return int(confidence >= self.threshold)
