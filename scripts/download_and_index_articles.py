#!/usr/bin/env python
"""Скрипт для скачивания статей с arXiv и сохранения в базу данных"""

import os
import sys
import argparse
import logging
from datetime import datetime

# Добавляем путь к src
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.config_schema import config
from src.core.chunking.recursive_chunker import RecursiveChunker
from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.core.storage.qdrant_repository import QdrantChunkRepository
from src.pipeline.indexing_pipeline import IndexingPipeline
from src.pipeline.steps.chunking_step import ChunkingStep
from src.pipeline.steps.embedding_step import EmbeddingStep
from src.pipeline.steps.storage_step import StorageStep
from src.collectors.arxiv_collector import ArxivCollector, ArxivCategoryCollector


def setup_logging(log_dir: str = "./logs"):
    """Настройка логирования"""
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"arxiv_download_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def create_pipeline():
    """Создает пайплайн индексации"""

    # Чанкер
    chunker = RecursiveChunker(
        chunk_size=config.chunking.chunk_size,
        chunk_overlap=config.chunking.chunk_overlap
    )

    # Эмбеддер
    embedder = SentenceTransformerEmbedder(model_name=config.embedding.model_name)

    # Репозиторий
    repository = QdrantChunkRepository(
        collection_name=config.qdrant.collection_name,
        vector_size=config.qdrant.vector_size or embedder.dimension,
        use_local=config.qdrant.use_local,
        local_path=config.qdrant.local_path,
        host=config.qdrant.host,
        port=config.qdrant.port
    )

    # Пайплайн
    pipeline = IndexingPipeline(
        chunking_step=ChunkingStep(chunker),
        embedding_step=EmbeddingStep(embedder),
        storage_step=StorageStep(repository)
    )

    return pipeline, repository, embedder


def print_stats(repository, embedder):
    """Выводит статистику хранилища"""
    stats = repository.get_stats()
    print("\n" + "=" * 60)
    print("СТАТИСТИКА ХРАНИЛИЩА")
    print("=" * 60)
    print(f"Коллекция: {stats['collection_name']}")
    print(f"Всего чанков: {stats['points_count']}")
    print(f"Размер вектора: {stats['vector_size']}")
    print(f"Модель эмбеддингов: {config.embedding.model_name}")

    # Получаем список статей
    articles = repository.get_all_articles()
    print(f"\nВсего статей: {len(articles)}")

    if articles:
        print("\nПервые 5 статей:")
        for i, article in enumerate(articles[:5], 1):
            title = article['title'][:60] + "..." if len(article['title']) > 60 else article['title']
            print(f"  {i}. {article['article_id']}: {title}")
            print(f"     Чанков: {article.get('total_chunks', 0)}")


def main():
    """Основная функция"""
    parser = argparse.ArgumentParser(
        description="Скачивание статей с arXiv и сохранение в базу данных",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Поиск по запросу
  python scripts/download_arxiv.py --query "machine learning" --max-results 20

  # Поиск по категориям
  python scripts/download_arxiv.py --categories cs.LG cs.CV --max-per-category 10

  # Без скачивания PDF (только аннотации)
  python scripts/download_arxiv.py --categories cs.LG --no-pdf --max-per-category 30

  # Только показать статистику
  python scripts/download_arxiv.py --stats
        """
    )

    parser.add_argument(
        "--query", "-q",
        type=str,
        help="Поисковый запрос (например, 'machine learning')"
    )
    parser.add_argument(
        "--categories", "-c",
        nargs="+",
        help="Категории arXiv (например, cs.LG cs.CV)"
    )
    parser.add_argument(
        "--max-results", "-n",
        type=int,
        default=50,
        help="Максимальное количество результатов (для запроса)"
    )
    parser.add_argument(
        "--max-per-category",
        type=int,
        default=30,
        help="Максимум статей на категорию (для категорий)"
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        help="Не скачивать PDF (использовать только аннотации)"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Только показать статистику хранилища"
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Очистить все данные перед загрузкой (ОСТОРОЖНО!)"
    )

    args = parser.parse_args()

    # Настройка логирования
    logger = setup_logging(config.log_dir)

    print("=" * 80)
    print("СКАЧИВАНИЕ СТАТЕЙ С ARXIV.ORG")
    print("=" * 80)

    # Создаем пайплайн
    pipeline, repository, embedder = create_pipeline()

    # Если нужна только статистика
    if args.stats:
        print_stats(repository, embedder)
        return

    # Очистка данных
    if args.clear:
        confirm = input("\n⚠️  ВНИМАНИЕ! Это удалит ВСЕ данные. Продолжить? (yes/no): ")
        if confirm.lower() == "yes":
            logger.warning("Очистка всех данных...")
            articles = repository.get_all_articles()
            for article in articles:
                repository.delete_by_article(article["article_id"])
            logger.info(f"Удалено {len(articles)} статей")
            print_stats(repository, embedder)
        else:
            print("Очистка отменена.")
            return

    # Проверка аргументов
    if not args.query and not args.categories:
        print("❌ Ошибка: необходимо указать --query или --categories")
        print("Используйте --help для справки")
        return

    # Создаем сборщик
    download_pdf = not args.no_pdf

    if args.categories:
        logger.info(f"Загрузка по категориям: {args.categories}")
        collector = ArxivCategoryCollector(
            categories=args.categories,
            max_per_category=args.max_per_category,
            delay_seconds=config.arxiv.delay_seconds,
            download_pdf=download_pdf
        )
    else:
        logger.info(f"Загрузка по запросу: {args.query}")
        collector = ArxivCollector(
            query=args.query,
            max_results=args.max_results,
            delay_seconds=config.arxiv.delay_seconds,
            download_pdf=download_pdf
        )

    print(f"\n📊 Настройки:")
    print(f"   Скачивание PDF: {'Да' if download_pdf else 'Нет (только аннотации)'}")
    print(f"   Размер чанка: {config.chunking.chunk_size} символов")
    print(f"   Перекрытие: {config.chunking.chunk_overlap} символов")
    print(f"   Модель эмбеддингов: {config.embedding.model_name}")
    print(f"   Коллекция Qdrant: {config.qdrant.collection_name}")

    # Загрузка и индексация
    print("\n" + "-" * 60)
    print("ЗАГРУЗКА СТАТЕЙ")
    print("-" * 60)

    articles = collector.collect()

    if not articles:
        print("❌ Статьи не найдены.")
        return

    print(f"\n📥 Загружено статей: {len(articles)}")

    # Индексация
    print("\n" + "-" * 60)
    print("ИНДЕКСАЦИЯ СТАТЕЙ")
    print("-" * 60)

    indexed_count = 0
    failed_count = 0

    for i, article in enumerate(articles, 1):
        try:
            title = article.title[:60] + "..." if len(article.title) > 60 else article.title
            print(f"  [{i}/{len(articles)}] {title}", end=" ")
            print(f"  URL: {article.metadata['arxiv_url']}")
            chunk_ids = pipeline.execute(article)
            print(f"✓ {len(chunk_ids)} чанков")
            indexed_count += 1
        except Exception as e:
            print(f"✗ Ошибка: {e}")
            failed_count += 1
            logger.error(f"Ошибка при индексации {article.title}: {e}")

    # Статистика
    print("\n" + "=" * 60)
    print("ИТОГИ")
    print("=" * 60)
    print(f"Всего загружено: {len(articles)}")
    print(f"Успешно индексировано: {indexed_count}")
    print(f"Не удалось: {failed_count}")

    # Статистика хранилища
    print_stats(repository, embedder)

    print("\n" + "=" * 60)
    print("ГОТОВО!")
    print("=" * 60)


if __name__ == "__main__":
    main()