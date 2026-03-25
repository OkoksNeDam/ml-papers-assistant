from enum import Enum
from typing import Dict, Type, Any

from src.core.chunking.recursive_chunker import RecursiveChunker
from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.core.search.vector_index import QdrantVectorIndex
from src.core.storage.qdrant_repository import QdrantChunkRepository


class CoreComponents(Enum):
    RECURSIVE_CHUNKER = 1
    SENTENCE_TRANSFORMER_EMBEDDER = 2
    QDRANT_CHUNK_REPOSITORY = 3
    QDRANT_VECTOR_INDEX = 4


class CoreFactory:

    _registry: Dict[CoreComponents, Type] = {}

    @classmethod
    def register(cls, core_type: CoreComponents, class_type: Type):
        cls._registry[core_type] = class_type

    @classmethod
    def create(cls, core_type: CoreComponents, **kwargs) -> Any:
        if core_type not in cls._registry:
            raise ValueError(f"Unknown core type: {core_type}. Available: {list(cls._registry.keys())}")
        return cls._registry[core_type](**kwargs)

    @classmethod
    def create_multiple(cls, core_types: list, **kwargs) -> list:
        return [cls.create(core_type, **kwargs) for core_type in core_types]


CoreFactory.register(CoreComponents.RECURSIVE_CHUNKER, RecursiveChunker)
CoreFactory.register(CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER, SentenceTransformerEmbedder)
CoreFactory.register(CoreComponents.QDRANT_CHUNK_REPOSITORY, QdrantChunkRepository)
CoreFactory.register(CoreComponents.QDRANT_VECTOR_INDEX, QdrantVectorIndex)
