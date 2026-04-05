from telegram import Message
from telegram.ext import filters

from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class ArxivURLFilter(filters.MessageFilter):
    def filter(self, message: Message) -> bool:
        text = message.text
        try:
            return self.__is_arxiv_link(text)
        except Exception as e:
            logger.error(f"Error while processing users url: {e}")
            return False

    @staticmethod
    def __is_arxiv_link(text) -> bool:
        return text.strip().startswith('https://arxiv.org')
