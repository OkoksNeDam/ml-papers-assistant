#!/usr/bin/env python
"""Скрипт для просмотра статистики базы данных"""

import os
import sys
import argparse

# Добавляем путь к src
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.config_schema import config
from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.core.storage.qdrant_repository import QdrantChunkRepository


def main():
    """Показывает статистику базы данных"""
    parser = argparse.ArgumentParser(description="Просмотр статистики базы данных")
    parser.add_argument("--details", "-d", action="store_true", help="Показать детали статей")
    parser.add_argument("--article-id", help="Показать детали конкретной статьи")
    parser.add_argument("--limit", type=int, default=20, help="Максимум статей для показа")

    args = parser.parse_args()

    print("=" * 80)
    print("СТАТИСТИКА БАЗЫ ДАННЫХ")
    print("=" * 80)

    try:
        # Создаем эмбеддер
        print("\nЗагрузка модели эмбеддингов...")
        embedder = SentenceTransformerEmbedder(model_name=config.embedding.model_name)
        print(f"✓ Модель: {config.embedding.model_name}")
        print(f"  Размерность: {embedder.dimension}")

        # Создаем репозиторий
        print("\nПодключение к Qdrant...")
        repository = QdrantChunkRepository(
            collection_name=config.qdrant.collection_name,
            vector_size=config.qdrant.vector_size or embedder.dimension,
            use_local=config.qdrant.use_local,
            local_path=config.qdrant.local_path,
            host=config.qdrant.host,
            port=config.qdrant.port
        )
        print(f"✓ Коллекция: {config.qdrant.collection_name}")

        # Основная статистика
        stats = repository.get_stats()
        print(f"\n📊 Основная статистика:")
        print(f"   Коллекция: {stats['collection_name']}")
        print(f"   Всего чанков: {stats['points_count']}")
        print(f"   Размер вектора: {stats['vector_size']}")

        if stats['points_count'] == 0:
            print("\n⚠️ База данных пуста. Загрузите статьи командой:")
            print("   python scripts/download_and_index_articles.py --categories cs.LG --max-per-category 10")
            return

        # Список статей
        articles = repository.get_all_articles(limit=args.limit * 2)
        print(f"\n📚 Статьи в базе: {len(articles)}")

        if args.details and articles:
            print("\n" + "-" * 60)
            print("ДЕТАЛИ СТАТЕЙ")
            print("-" * 60)

            for i, article in enumerate(articles[:args.limit], 1):
                print(f"\n{i}. ID: {article['article_id']}")
                title = article['title'][:80] + "..." if len(article['title']) > 80 else article['title']
                print(f"   Название: {title}")
                print(f"   arxiv_url: {article.get('arxiv_url')}")
                authors = article.get('authors', [])
                if authors:
                    authors_str = ', '.join(authors[:3])
                    print(f"   Авторы: {authors_str}")
                    if len(authors) > 3:
                        print(f"           ... и еще {len(authors) - 3}")
                print(f"   Дата: {article.get('date', 'N/A')}")
                print(f"   Источник: {article.get('source', 'N/A')}")
                print(f"   Чанков: {article.get('total_chunks', 0)}")

        if args.article_id:
            print("\n" + "=" * 60)
            print(f"ДЕТАЛИ СТАТЬИ: {args.article_id}")
            print("=" * 60)

            chunks = repository.find_by_article(args.article_id)
            if chunks:
                print(f"\nНазвание: {chunks[0].metadata.get('title', 'N/A')}")
                authors = chunks[0].metadata.get('authors', [])
                if authors:
                    print(f"Авторы: {', '.join(authors)}")
                print(f"Дата: {chunks[0].metadata.get('date', 'N/A')}")
                print(f"Источник: {chunks[0].metadata.get('source', 'N/A')}")
                print(f"\nВсего чанков: {len(chunks)}")
                print(f"\nПервые 3 чанка:")
                for chunk in chunks[:3]:
                    print(f"\n  [Чанк {chunk.index}]")
                    print(f"  Текст: {chunk.text[:150]}...")
            else:
                print(f"\n❌ Статья {args.article_id} не найдена.")

        print("\n" + "=" * 80)

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        print("\nВозможные причины:")
        print("  1. Qdrant не запущен (для серверного режима)")
        print("  2. Нет данных в базе")
        print("  3. Неправильный путь к данным")
        print("\nДля серверного режима запустите Qdrant:")
        print("  docker run -p 6333:6333 qdrant/qdrant")


if __name__ == "__main__":
    main()