from collections import defaultdict
from typing import List, Dict


class SearchMetrics:
    def __init__(self, k_values: List[int] = None):
        self.k_values = k_values or [5, 10]

    def precision_at_k(self, retrieved_categories: List[str], expected_category: str, k: int) -> float:
        """
        Precision@k: Proportion of articles in the correct category among the first k results

        Args:
            retrieved_categories: List of categories of retrieved articles
            expected_category: Expected category
            k: Number of first results to count

        Returns:
            float: precision@k (0-1)
        """
        if k > len(retrieved_categories):
            k = len(retrieved_categories)

        top_k = retrieved_categories[:k]
        correct = sum(1 for cat in top_k if cat == expected_category)

        return correct / k if k > 0 else 0

    def recall_at_k(self, retrieved_categories: List[str], expected_category: str,
                    total_in_category: int, k: int) -> float:
        """
        Recall@k: The proportion of retrieved articles in a category out of all articles in the category in the database

        Args:
            retrieved_categories: List of categories of retrieved articles
            expected_category: Expected category
            total_in_category: Total number of articles in this category in the database
            k: Number of first results to count

        Returns:
            float: recall@k (0-1)
        """
        if total_in_category == 0:
            return 0

        if k > len(retrieved_categories):
            k = len(retrieved_categories)

        top_k = retrieved_categories[:k]
        found = sum(1 for cat in top_k if cat == expected_category)

        return found / total_in_category

    def average_precision(self, retrieved_categories: List[str], expected_category: str) -> float:
        """
        Average Precision: average accuracy across all positions of relevant articles

        Returns:
            float: average precision (0-1)
        """
        relevant_found = 0
        precision_sum = 0

        for i, category in enumerate(retrieved_categories, 1):
            if category == expected_category:
                relevant_found += 1
                precision_sum += relevant_found / i

        if relevant_found == 0:
            return 0

        return precision_sum / relevant_found

    def calculate_all(self, retrieved_categories: List[str], expected_category: str,
                      total_in_category: int) -> Dict[str, float]:
        """
        Calculates all metrics for a single query

        Returns:
            dict: dictionary with metrics
        """
        metrics = {}

        for k in self.k_values:
            metrics[f"precision@{k}"] = self.precision_at_k(
                retrieved_categories, expected_category, k
            )
            metrics[f"recall@{k}"] = self.recall_at_k(
                retrieved_categories, expected_category, total_in_category, k
            )

        metrics["average_precision"] = self.average_precision(retrieved_categories, expected_category)

        return metrics


class ConfusionMatrix:
    def __init__(self, categories: List[str]):
        self.categories = categories
        self.matrix = defaultdict(lambda: defaultdict(int))
        self.category_to_idx = {cat: i for i, cat in enumerate(categories)}

    def add(self, expected_category: str, predicted_categories: List[str], k: int = 10):
        """
        Adds search results to the matrix.

        Args:
            expected_category: expected category
            predicted_categories: ist of categories of found articles (first k)
            k: number of results to consider
        """
        for pred in predicted_categories[:k]:
            if pred:
                self.matrix[expected_category][pred] += 1

    def get_matrix(self) -> Dict[str, Dict[str, int]]:
        return {cat: dict(counts) for cat, counts in self.matrix.items()}

    def print_matrix(self):
        categories = list(self.matrix.keys())
        if not categories:
            print("Matrix is empty")
            return

        max_cat_len = max(len(cat) for cat in categories)
        col_width = max(max_cat_len, 8)

        print("\n" + " " * (col_width + 2), end="")
        for cat in categories:
            print(f"{cat:>{col_width}}", end="")
        print()

        print("-" * (col_width + 2 + len(categories) * (col_width + 1)))

        for expected in categories:
            print(f"{expected:<{col_width}} |", end="")
            for predicted in categories:
                count = self.matrix[expected].get(predicted, 0)
                print(f"{count:>{col_width}}", end="")
            print()

    def get_most_confused(self, top_n: int = 5) -> List[tuple]:
        """
        Returns the most common errors

        Returns:
            List[tuple]: (expected, predicted, count)
        """
        errors = []
        for expected, preds in self.matrix.items():
            for predicted, count in preds.items():
                if expected != predicted and count > 0:
                    errors.append((expected, predicted, count))

        errors.sort(key=lambda x: x[2], reverse=True)
        return errors[:top_n]