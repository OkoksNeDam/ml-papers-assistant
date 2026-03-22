# src/bot/handlers/start_handler.py
"""Обработчик команды /start"""

from telegram import Update
from telegram.ext import ContextTypes

from src.bot.handlers.base_handler import BaseHandler


class StartHandler(BaseHandler):
    """Обработчик команды start"""

    def can_handle(self, update: Update) -> bool:
        return update.message and update.message.text == "/start"

    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        welcome_message = (
            f"👋 Привет, {user.first_name}!\n\n"
            "Я бот для поиска похожих статей в вашей базе.\n\n"
            "📁 Отправьте мне текстовый файл, и я найду похожие статьи.\n\n"
            "📝 Поддерживаемые форматы: .txt, .py, .json, .csv, .md\n\n"
            "⚡️ Максимальный размер файла: 20 MB"
        )
        await update.message.reply_text(welcome_message)