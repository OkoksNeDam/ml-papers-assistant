import os
from typing import Optional, List
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class ChunkingConfig:
    """Конфигурация чанкинга"""
    chunk_size: int = 500
    chunk_overlap: int = 100
    separators: Optional[List[str]] = None


@dataclass
class EmbeddingConfig:
    """Конфигурация эмбеддингов"""
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    batch_size: int = 32


@dataclass
class QdrantConfig:
    """Конфигурация Qdrant"""
    collection_name: str = "article_chunks"
    host: str = "localhost"
    port: int = 6333
    use_local: bool = True
    local_path: str = "./qdrant_data"
    vector_size: Optional[int] = 384


@dataclass
class SearchConfig:
    """Конфигурация поиска"""
    default_limit: int = 10
    chunks_per_query: int = 10
    score_threshold: float = 0.3
    aggregation_method: str = "max_sum"


@dataclass
class BotConfig:
    """Конфигурация Telegram бота"""
    token: Optional[str] = None
    max_file_size: int = 100 * 1024 * 1024
    allowed_extensions: List[str] = field(default_factory=lambda: [
        '.txt', '.pdf'
    ])


@dataclass
class ArxivConfig:
    """Конфигурация arXiv"""
    default_query: str = "machine learning"
    max_results: int = 100
    delay_seconds: float = 3.0


@dataclass
class TestingConfig:
    test_data_dir: str = "tests/test_data"
    samples_per_category: int = 5
    k_values: List[int] = None
    score_threshold: Optional[float] = None
    search_limit: int = 20
    chunks_per_query: int = 10

    def __post_init__(self):
        if self.k_values is None:
            self.k_values = [5, 10]


@dataclass
class VectorFilterConfig:

    model_path: str = None
    use_filter: bool = True
    _filter: Optional[object] = None

    @property
    def filter(self):
        from src.core.embedding.vector_filter.gb_vector_filter import GradientBoostingVectorFilter
        if self._filter is None and self.use_filter:
            self._filter = GradientBoostingVectorFilter(
                model_path=self.model_path,
            )
        return self._filter


@dataclass
class AppConfig:
    """Главная конфигурация"""
    chunking: ChunkingConfig = field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    qdrant: QdrantConfig = field(default_factory=QdrantConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    bot: BotConfig = field(default_factory=BotConfig)
    arxiv: ArxivConfig = field(default_factory=ArxivConfig)
    testing: TestingConfig = field(default_factory=TestingConfig)
    vector_filter: VectorFilterConfig = field(default_factory=VectorFilterConfig)
    temp_dir: str = "./temp"
    log_dir: str = "./logs"
    log_level: str = "INFO"


def _load_from_env() -> AppConfig:
    """Загружает конфигурацию из переменных окружения"""
    config = AppConfig()

    # BotConfig
    config.bot.token = os.getenv("BOT_TOKEN")
    if os.getenv("BOT_MAX_FILE_SIZE"):
        config.bot.max_file_size = int(os.getenv("BOT_MAX_FILE_SIZE"))

    # QdrantConfig
    config.qdrant.use_local = os.getenv("QDRANT_USE_LOCAL", "True").lower() == "true"
    config.qdrant.local_path = os.getenv("QDRANT_LOCAL_PATH", config.qdrant.local_path)
    config.qdrant.host = os.getenv("QDRANT_HOST", config.qdrant.host)
    if os.getenv("QDRANT_PORT"):
        config.qdrant.port = int(os.getenv("QDRANT_PORT"))
    config.qdrant.collection_name = os.getenv("QDRANT_COLLECTION_NAME", config.qdrant.collection_name)

    # ChunkingConfig
    if os.getenv("CHUNK_SIZE"):
        config.chunking.chunk_size = int(os.getenv("CHUNK_SIZE"))
    if os.getenv("CHUNK_OVERLAP"):
        config.chunking.chunk_overlap = int(os.getenv("CHUNK_OVERLAP"))

    # EmbeddingConfig
    if os.getenv("EMBEDDING_MODEL_NAME"):
        config.embedding.model_name = os.getenv("EMBEDDING_MODEL_NAME")

    # SearchConfig
    if os.getenv("SEARCH_DEFAULT_LIMIT"):
        config.search.default_limit = int(os.getenv("SEARCH_DEFAULT_LIMIT"))
    if os.getenv("SEARCH_CHUNKS_PER_QUERY"):
        config.search.chunks_per_query = int(os.getenv("SEARCH_CHUNKS_PER_QUERY"))
    if os.getenv("SEARCH_SCORE_THRESHOLD"):
        config.search.score_threshold = float(os.getenv("SEARCH_SCORE_THRESHOLD"))
    if os.getenv("SEARCH_AGGREGATION_METHOD"):
        config.search.aggregation_method = os.getenv("SEARCH_AGGREGATION_METHOD")

    # ArxivConfig
    if os.getenv("ARXIV_DEFAULT_QUERY"):
        config.arxiv.default_query = os.getenv("ARXIV_DEFAULT_QUERY")
    if os.getenv("ARXIV_MAX_RESULTS"):
        config.arxiv.max_results = int(os.getenv("ARXIV_MAX_RESULTS"))
    if os.getenv("ARXIV_DELAY_SECONDS"):
        config.arxiv.delay_seconds = float(os.getenv("ARXIV_DELAY_SECONDS"))

    # Vector filter config
    if os.getenv("USE_VECTOR_FILTER"):
        config.vector_filter.use_filter = os.getenv("USE_VECTOR_FILTER", "False").lower() == "true"
    if os.getenv("VECTOR_FILTER_MODEL_PATH"):
        config.vector_filter.model_path = os.getenv("VECTOR_FILTER_MODEL_PATH")

    # Общие настройки
    config.temp_dir = os.getenv("TEMP_DIR", config.temp_dir)
    config.log_dir = os.getenv("LOG_DIR", config.log_dir)
    config.log_level = os.getenv("LOG_LEVEL", config.log_level)

    return config


# Глобальная конфигурация
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """Получение конфигурации (ленивая загрузка)"""
    global _config
    if _config is None:
        _config = _load_from_env()
    return _config


# Создаем объект для удобного доступа
class Config:
    """Упрощенный доступ к конфигурации"""

    @property
    def chunking(self) -> ChunkingConfig:
        return get_config().chunking

    @property
    def embedding(self) -> EmbeddingConfig:
        return get_config().embedding

    @property
    def qdrant(self) -> QdrantConfig:
        return get_config().qdrant

    @property
    def search(self) -> SearchConfig:
        return get_config().search

    @property
    def bot(self) -> BotConfig:
        return get_config().bot

    @property
    def arxiv(self) -> ArxivConfig:
        return get_config().arxiv

    @property
    def temp_dir(self) -> str:
        return get_config().temp_dir

    @property
    def log_dir(self) -> str:
        return get_config().log_dir

    @property
    def log_level(self) -> str:
        return get_config().log_level

    @property
    def testing(self) -> TestingConfig:
        return get_config().testing

    @property
    def vector_filter(self) -> VectorFilterConfig:
        return get_config().vector_filter


config = Config()
