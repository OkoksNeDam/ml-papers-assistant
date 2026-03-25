from collections import defaultdict
from pathlib import Path
from typing import List, Dict, Any, Optional

from src.config.config_schema import config as app_config, config
from src.core.factory.core_factory import CoreComponents, CoreFactory
from src.core.models.article import Article
from src.core.search.aggregator import create_aggregator
from src.core.search.chunk_searcher import ChunkSearcher
from src.pipeline.search_pipeline import SearchPipeline
from src.utils.pdf_extractor import PDFTextExtractor
from src.utils.setup_logging import setup_logging
from tests.metrics import SearchMetrics, ConfusionMatrix

logger = setup_logging(__name__)


class CategoryTester:
    def __init__(self, test_data_dir: str = "test_data"):
        self.test_data_dir = Path(test_data_dir)
        self.pdf_extractor = PDFTextExtractor()
        self.metrics = SearchMetrics()

        self._init_search_components()

    def _init_search_components(self):
        logger.info("Initializing components...")
        logger.info(f"Collection name: {app_config.qdrant.collection_name}")
        logger.info(f"Qdrant port: {app_config.qdrant.port}")
        logger.info(f"Qdrant host: {app_config.qdrant.port}")

        core_components = [
            CoreComponents.RECURSIVE_CHUNKER,
            CoreComponents.SENTENCE_TRANSFORMER_EMBEDDER,
            CoreComponents.QDRANT_CHUNK_REPOSITORY,
            CoreComponents.QDRANT_VECTOR_INDEX
        ]
        self.chunker, self.embedder, self.repository, self.vector_index = CoreFactory.create_multiple(
            core_types=core_components,
            config=config
        )

        self.chunk_searcher = ChunkSearcher(
            embedder=self.embedder,
            repository=self.repository,
            vector_index=self.vector_index
        )

        self.aggregator = create_aggregator(app_config.search.aggregation_method)

        self.search_pipeline = SearchPipeline(
            chunker=self.chunker,
            chunk_searcher=self.chunk_searcher,
            aggregator=self.aggregator
        )

    def get_categories(self) -> List[str]:
        categories = []
        for item in self.test_data_dir.iterdir():
            if item.is_dir():
                categories.append(item.name)
        return sorted(categories)

    def get_articles_in_category(self, category: str) -> List[Path]:
        category_dir = self.test_data_dir / category
        if not category_dir.exists():
            return []

        pdf_files = list(category_dir.glob("*.pdf"))
        return sorted(pdf_files)

    def get_article_category(self, article_id: str) -> Optional[str]:
        chunks = self.repository.find_by_article(article_id)
        if chunks:
            category = chunks[0].metadata.get("category")
            if category:
                return category
        return None

    def get_all_articles_count_by_category(self) -> Dict[str, int]:
        counts = defaultdict(int)
        articles = self.repository.get_all_articles()

        for article in articles:
            category = self.get_article_category(article["article_id"])
            if category:
                counts[category] += 1

        return dict(counts)

    def search_similar(self, query_text: str, limit: int = 20) -> List[Dict[str, Any]]:
        query_article = Article.create(title="Test Query", text=query_text, metadata={'arxiv_url': '', 'category': ''})

        results = self.search_pipeline.execute(
            query_article,
            limit=limit,
            score_threshold=None
        )

        for result in results:
            category = self.get_article_category(result["article_id"])
            result["category"] = category or "unknown"

        return results

    def run_test(self, samples_per_category: int = 5, k_values: List[int] = None) -> Dict[str, Any]:
        logger.info("=" * 60)
        logger.info("ЗАПУСК ТЕСТИРОВАНИЯ ПОИСКА")
        logger.info("=" * 60)

        if k_values:
            self.metrics = SearchMetrics(k_values)

        categories = self.get_categories()
        logger.info(f"Найдено категорий: {categories}")

        category_counts = self.get_all_articles_count_by_category()
        logger.info(f"Статей в базе: {category_counts}")

        confusion_matrix = ConfusionMatrix(categories)

        category_results = defaultdict(list)
        detailed_results = []

        total_tests = 0

        for category in categories:
            logger.info(f"\n--- Тестирование категории: {category} ---")

            pdf_files = self.get_articles_in_category(category)
            logger.info(f"  Найдено PDF в папке: {len(pdf_files)}")

            test_files = pdf_files[:samples_per_category]
            logger.info(f"  Тестовых статей: {len(test_files)}")

            for test_file in test_files:
                total_tests += 1
                logger.info(f"    [{total_tests}] Тестирование: {test_file.name}")

                query_text = self.pdf_extractor.extract_text(str(test_file))
                if not query_text:
                    logger.warning(f"      Не удалось извлечь текст, пропускаем")
                    continue

                try:
                    results = self.search_similar(query_text, limit=20)

                    retrieved_categories = [r.get("category", "unknown") for r in results]
                    total_in_category = category_counts.get(category, 0)
                    metrics = self.metrics.calculate_all(
                        retrieved_categories, category, total_in_category
                    )

                    category_results[category].append(metrics)
                    detailed_results.append({
                        "category": category,
                        "file": test_file.name,
                        "metrics": metrics,
                        "retrieved_categories": retrieved_categories[:10],
                        "retrieved_titles": [r.get("title", "")[:50] for r in results[:10]]
                    })

                    confusion_matrix.add(category, retrieved_categories, k=10)

                    logger.info(f"      Precision@5: {metrics['precision@5']:.3f}")
                    logger.info(f"      Precision@10: {metrics['precision@10']:.3f}")

                except Exception as e:
                    logger.error(f"      Ошибка при поиске: {e}")
                    continue

        aggregated_results = self._aggregate_results(category_results, categories)

        return {
            "categories": categories,
            "total_tests": total_tests,
            "category_counts": category_counts,
            "category_results": aggregated_results,
            "detailed_results": detailed_results,
            "confusion_matrix": confusion_matrix.get_matrix(),
            "most_confused": confusion_matrix.get_most_confused(5)
        }

    def _aggregate_results(self, category_results: Dict, categories: List[str]) -> Dict:
        aggregated = {}

        for category in categories:
            results = category_results.get(category, [])
            if not results:
                aggregated[category] = {}
                continue

            avg_metrics = {}
            for metric in results[0].keys():
                values = [r[metric] for r in results]
                avg_metrics[metric] = sum(values) / len(values)

            aggregated[category] = {
                "sample_count": len(results),
                "metrics": avg_metrics
            }

        all_metrics = {}
        for category, data in aggregated.items():
            for metric, value in data["metrics"].items():
                if metric not in all_metrics:
                    all_metrics[metric] = []
                all_metrics[metric].append(value)

        aggregated["overall"] = {
            metric: sum(values) / len(values)
            for metric, values in all_metrics.items()
        }

        return aggregated

    def print_results(self, results: Dict[str, Any]):
        print("\n" + "=" * 80)
        print("РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
        print("=" * 80)

        print(f"\n📊 Всего тестов: {results['total_tests']}")
        print(f"📂 Категории: {', '.join(results['categories'])}")

        print("\n" + "-" * 80)
        print("РЕЗУЛЬТАТЫ ПО КАТЕГОРИЯМ")
        print("-" * 80)

        print(f"\n{'Категория':<15}", end="")
        for metric in ["precision@5", "precision@10", "average_precision"]:
            print(f"{metric:>15}", end="")
        print()
        print("-" * 60)

        for category in results['categories']:
            cat_data = results['category_results'].get(category, {})
            metrics = cat_data.get('metrics', {})
            print(f"{category:<15}", end="")
            print(f"{metrics.get('precision@5', 0):>15.3f}", end="")
            print(f"{metrics.get('precision@10', 0):>15.3f}", end="")
            print(f"{metrics.get('average_precision', 0):>15.3f}")

        print("-" * 60)
        overall = results['category_results'].get('overall', {})
        print(f"{'СРЕДНЕЕ':<15}", end="")
        print(f"{overall.get('precision@5', 0):>15.3f}", end="")
        print(f"{overall.get('precision@10', 0):>15.3f}", end="")
        print(f"{overall.get('average_precision', 0):>15.3f}")

        print("\n" + "-" * 80)
        print("Confusion matrix (топ-10 результатов)")
        print("-" * 80)

        confusion = results.get('confusion_matrix', {})
        if confusion:
            categories = list(confusion.keys())
            max_len = max(len(c) for c in categories)
            col_width = max(max_len, 8)

            print("\n" + " " * (col_width + 2), end="")
            for cat in categories:
                print(f"{cat:>{col_width}}", end="")
            print()
            print("-" * (col_width + 2 + len(categories) * (col_width + 1)))

            for expected in categories:
                print(f"{expected:<{col_width}} |", end="")
                for predicted in categories:
                    count = confusion.get(expected, {}).get(predicted, 0)
                    print(f"{count:>{col_width}}", end="")
                print()

        most_confused = results.get('most_confused', [])
        if most_confused:
            print("\n" + "-" * 80)
            print("НАИБОЛЕЕ ЧАСТЫЕ ОШИБКИ")
            print("-" * 80)
            print(f"\n{'Ожидалось':<15} {'Найдено':<15} {'Количество':<10}")
            print("-" * 40)
            for expected, predicted, count in most_confused:
                print(f"{expected:<15} {predicted:<15} {count:<10}")

        print("\n" + "=" * 80)