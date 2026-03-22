"""Агрегатор результатов поиска"""

from typing import List, Dict, Any
from collections import defaultdict


class MaxSumAggregator:
    """Агрегатор с методом MAX_SUM"""

    def aggregate(
            self,
            query_chunks_count: int,
            search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Агрегирует результаты поиска чанков в рейтинг статей"""

        # Собираем максимальные scores для каждой статьи и чанка
        article_best_scores = defaultdict(dict)
        article_titles = {}  # <- ДОБАВЛЯЕМ словарь для хранения названий
        article_authors = {}  # <- для авторов (опционально)
        article_dates = {}  # <- для дат

        for result in search_results:
            article_id = result.get("article_id")
            query_idx = result.get("query_chunk_index", 0)
            score = result.get("score", 0)
            title = result.get("title", "")
            authors = result.get("authors", [])
            date = result.get("date", "")

            if article_id:
                # Сохраняем название статьи (берем первое попавшееся)
                if article_id not in article_titles and title:
                    article_titles[article_id] = title
                if article_id not in article_authors and authors:
                    article_authors[article_id] = authors
                if article_id not in article_dates and date:
                    article_dates[article_id] = date

                # Сохраняем лучший score для этой пары (статья, чанк запроса)
                if query_idx not in article_best_scores[article_id] or \
                        score > article_best_scores[article_id][query_idx]:
                    article_best_scores[article_id][query_idx] = score

        # Формируем результаты
        scores = []
        for article_id, best_scores in article_best_scores.items():
            chunk_scores = [0.0] * query_chunks_count
            for idx, score in best_scores.items():
                if idx < query_chunks_count:
                    chunk_scores[idx] = score

            total_score = sum(chunk_scores)
            normalized_score = total_score / query_chunks_count if query_chunks_count > 0 else 0
            matched_chunks = sum(1 for s in chunk_scores if s > 0)

            scores.append({
                "article_id": article_id,
                "title": article_titles.get(article_id, "Unknown"),  # <- ДОБАВЛЯЕМ title
                "authors": article_authors.get(article_id, []),  # <- ДОБАВЛЯЕМ authors
                "date": article_dates.get(article_id, ""),  # <- ДОБАВЛЯЕМ date
                "score": normalized_score,
                "total_score": total_score,
                "max_score": max(chunk_scores) if chunk_scores else 0,
                "matched_chunks": matched_chunks,
            })

        scores.sort(key=lambda x: x["score"], reverse=True)
        return scores


class SumAggregator:
    """Простое суммирование всех сходств"""

    def aggregate(
            self,
            query_chunks_count: int,
            search_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        article_scores = defaultdict(float)
        article_counts = defaultdict(int)
        article_titles = {}
        article_authors = {}
        article_dates = {}

        for result in search_results:
            article_id = result.get("article_id")
            score = result.get("score", 0)
            title = result.get("title", "")
            authors = result.get("authors", [])
            date = result.get("date", "")

            if article_id:
                article_scores[article_id] += score
                article_counts[article_id] += 1

                if article_id not in article_titles and title:
                    article_titles[article_id] = title
                if article_id not in article_authors and authors:
                    article_authors[article_id] = authors
                if article_id not in article_dates and date:
                    article_dates[article_id] = date

        scores = [
            {
                "article_id": aid,
                "title": article_titles.get(aid, "Unknown"),
                "authors": article_authors.get(aid, []),
                "date": article_dates.get(aid, ""),
                "score": total_score,
                "matched_chunks": article_counts[aid],
            }
            for aid, total_score in article_scores.items()
        ]
        scores.sort(key=lambda x: x["score"], reverse=True)
        return scores


def create_aggregator(method: str = "max_sum"):
    """Фабрика для создания агрегатора"""
    if method == "max_sum":
        return MaxSumAggregator()
    elif method == "sum":
        return SumAggregator()
    else:
        return MaxSumAggregator()