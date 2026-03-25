from abc import ABC, abstractmethod
from typing import Optional
from telegram import Update
from telegram.ext import ContextTypes


class BaseHandler(ABC):
    def __init__(self, next_handler: Optional['BaseHandler'] = None):
        self._next = next_handler

    async def handle(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
        if self.can_handle(update):
            await self.process(update, context)
            return True
        elif self._next:
            return await self._next.handle(update, context)
        return False

    @abstractmethod
    def can_handle(self, update: Update) -> bool:
        pass

    @abstractmethod
    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        pass