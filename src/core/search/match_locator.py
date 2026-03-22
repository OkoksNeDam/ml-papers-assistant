# src/search/match_locator.py
"""Поиск позиций совпадений в тексте статьи"""

import re
from typing import List, Dict, Tuple, Optional
from difflib import SequenceMatcher


class MatchLocator:
    """
    Находит точные позиции совпадений в тексте статьи
    Сопоставляет чанки из поиска с оригинальным текстом
    """

    def __init__(self):
        self.min_match_length = 30  # минимальная длина совпадения для выделения

    def locate_matches(
            self,
            full_text: str,
            matched_chunks: List[Dict],
            article_id: str
    ) -> List[Dict]:
        """
        Находит позиции совпадений в полном тексте статьи

        Args:
            full_text: полный текст статьи
            matched_chunks: список чанков из поиска с scores
            article_id: ID статьи

        Returns:
            List[Dict]: позиции совпадений с текстом и score
        """
        positions = []

        for chunk_data in matched_chunks:
            chunk_text = chunk_data.get("text", "")
            score = chunk_data.get("score", 0)

            # Ищем точное совпадение или близкое
            position = self._find_text_position(full_text, chunk_text)

            if position:
                positions.append({
                    "article_id": article_id,
                    "text": position["text"],
                    "start": position["start"],
                    "end": position["end"],
                    "score": score,
                    "query_text": chunk_data.get("query_text", "")
                })

        # Сортируем по позиции в тексте
        positions.sort(key=lambda x: x["start"])

        # Объединяем перекрывающиеся совпадения
        merged = self._merge_overlapping(positions)

        return merged

    def _find_text_position(
            self,
            full_text: str,
            chunk_text: str
    ) -> Optional[Dict]:
        """
        Находит позицию чанка в полном тексте
        Использует fuzzy matching для небольших расхождений
        """
        # Сначала ищем точное совпадение
        start = full_text.find(chunk_text)
        if start != -1:
            return {
                "text": chunk_text,
                "start": start,
                "end": start + len(chunk_text)
            }

        # Если точного нет, ищем похожий фрагмент
        # Берем первые 100 символов для поиска
        search_text = chunk_text[:100]
        start = full_text.find(search_text)

        if start != -1:
            # Нашли начало, теперь ищем конец
            end = start + len(chunk_text)
            return {
                "text": full_text[start:end],
                "start": start,
                "end": end
            }

        # Используем fuzzy matching для приблизительного поиска
        return self._fuzzy_find(full_text, chunk_text)

    def _fuzzy_find(self, full_text: str, chunk_text: str) -> Optional[Dict]:
        """Нечеткий поиск с использованием SequenceMatcher"""
        best_match = None
        best_ratio = 0

        # Ищем окнами
        window_size = len(chunk_text)
        step = window_size // 4

        for i in range(0, len(full_text) - window_size, step):
            window = full_text[i:i + window_size]
            ratio = SequenceMatcher(None, chunk_text, window).ratio()

            if ratio > best_ratio and ratio > 0.7:
                best_ratio = ratio
                best_match = {
                    "text": window,
                    "start": i,
                    "end": i + window_size,
                    "ratio": ratio
                }

        return best_match

    def _merge_overlapping(self, positions: List[Dict]) -> List[Dict]:
        """Объединяет перекрывающиеся совпадения"""
        if not positions:
            return []

        merged = []
        current = positions[0].copy()

        for next_pos in positions[1:]:
            if next_pos["start"] <= current["end"]:
                # Перекрываются, объединяем
                current["end"] = max(current["end"], next_pos["end"])
                # Объединяем текст
                current["text"] = current["text"] + next_pos["text"]
                # Берем лучший score
                current["score"] = max(current["score"], next_pos["score"])
            else:
                merged.append(current)
                current = next_pos.copy()

        merged.append(current)
        return merged