# src/bot/handlers/base_handler.py
"""Базовый обработчик (Chain of Responsibility)"""

from abc import ABC, abstractmethod
from typing import Optional
from telegram import Update
from telegram.ext import ContextTypes


class BaseHandler(ABC):
    """Базовый класс для обработчиков"""

    def __init__(self, next_handler: Optional['BaseHandler'] = None):
        self._next = next_handler

    async def handle(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
        """
        Обрабатывает запрос
        Returns: True если обработано, False если нужно передать дальше
        """
        if self.can_handle(update):
            await self.process(update, context)
            return True
        elif self._next:
            return await self._next.handle(update, context)
        return False

    @abstractmethod
    def can_handle(self, update: Update) -> bool:
        """Проверяет, может ли обработчик обработать запрос"""
        pass

    @abstractmethod
    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает запрос"""
        pass