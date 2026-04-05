from telegram import Update
from telegram.ext import ContextTypes

from src.bot.handlers.base_handler import BaseHandler


class StartHandler(BaseHandler):
    def can_handle(self, update: Update) -> bool:
        return update.message and update.message.text == "/start"

    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        welcome_message = (
            f"👋 Hello, {user.first_name}!\n\n"
            "I am a bot for searching similar ML articles.\n\n"
            "How to use me?\n\n"
            "📁 Send me the article in PDF or TXT format and I will send you a list of similar ones. \n\n"
            "🔗 You can also send me a link to the origin article.\n\n"
            "📝 Additionally, you can send me a rough description of what kind of article you would like to find.\n\n"
        )
        await update.message.reply_text(welcome_message)
