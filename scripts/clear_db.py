#!/usr/bin/env python
"""Скрипт для очистки базы данных"""

import os
import sys
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.config_schema import config
from src.core.embedding.sentence_transformer_embedder import SentenceTransformerEmbedder
from src.core.storage.qdrant_repository import QdrantChunkRepository


def main():
    """Очищает базу данных"""
    parser = argparse.ArgumentParser(description="Очистка базы данных")
    parser.add_argument("--force", "-f", action="store_true", help="Принудительная очистка без подтверждения")
    parser.add_argument("--article-id", help="Удалить только конкретную статью")

    args = parser.parse_args()

    print("=" * 80)
    print("ОЧИСТКА БАЗЫ ДАННЫХ")
    print("=" * 80)

    try:
        # Создаем эмбеддер
        embedder = SentenceTransformerEmbedder(model_name=config.embedding.model_name)

        # Создаем репозиторий
        repository = QdrantChunkRepository(
            collection_name=config.qdrant.collection_name,
            vector_size=config.qdrant.vector_size or embedder.dimension,
            use_local=config.qdrant.use_local,
            local_path=config.qdrant.local_path,
            host=config.qdrant.host,
            port=config.qdrant.port
        )

        stats = repository.get_stats()
        print(f"\nТекущее состояние:")
        print(f"  Коллекция: {stats['collection_name']}")
        print(f"  Всего чанков: {stats['points_count']}")

        if args.article_id:
            # Удаление конкретной статьи
            print(f"\n🗑️  Удаление статьи: {args.article_id}")

            # Проверяем, существует ли статья
            chunks = repository.find_by_article(args.article_id)
            if not chunks:
                print(f"❌ Статья {args.article_id} не найдена.")
                return

            title = chunks[0].metadata.get('title', 'N/A')[:50]
            print(f"   Название: {title}...")
            print(f"   Чанков: {len(chunks)}")

            if args.force:
                confirm = "yes"
            else:
                confirm = input("\nПодтвердите удаление (yes/no): ")

            if confirm.lower() == "yes":
                repository.delete_by_article(args.article_id)
                print(f"✅ Статья {args.article_id} удалена.")
            else:
                print("Удаление отменена.")

        else:
            # Удаление всех данных
            articles = repository.get_all_articles()

            if not articles:
                print("\nБаза данных уже пуста.")
                return

            print(f"\n📚 Статей в базе: {len(articles)}")
            print(f"   Всего чанков: {stats['points_count']}")

            if not args.force:
                confirm = input("\n⚠️  ВНИМАНИЕ! Это удалит ВСЕ данные. Продолжить? (yes/no): ")
            else:
                confirm = "yes"

            if confirm.lower() == "yes":
                for article in articles:
                    repository.delete_by_article(article["article_id"])
                    title = article['title'][:50] + "..." if len(article['title']) > 50 else article['title']
                    print(f"  Удалена: {article['article_id']} - {title}")
                print(f"\n✅ Удалено {len(articles)} статей.")
            else:
                print("Очистка отменена.")

        # Показываем итоговую статистику
        final_stats = repository.get_stats()
        print(f"\nИтоговое состояние:")
        print(f"  Всего чанков: {final_stats['points_count']}")

    except Exception as e:
        print(f"\n❌ Ошибка: {e}")


if __name__ == "__main__":
    main()