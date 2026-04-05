from telegram import Update
from telegram.ext import ContextTypes

from src.bot.services.bot_service import BotService
from src.collectors.arxiv_collector import ArxivCategoryCollector
from src.config.config_schema import config
from src.core.models.article import Article
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class URLHandler:
    def __init__(self, bot_service: BotService):
        self._bot_service = bot_service

    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        logger.info("Started handling url")

        message = update.message
        query_url = message.text

        arxiv_url = ArxivCategoryCollector.arxiv_to_pdf_url(query_url)
        pdf_bytes = ArxivCategoryCollector.download_pdf(arxiv_url)
        content = ""
        if pdf_bytes:
            content = ArxivCategoryCollector.extract_text_from_pdf(pdf_bytes)

        if content == "":
            logger.error("Cant extract text from this url")
            await message.reply_text("Cant extract text from this url")

        query_article = Article.create(
            title=query_url,
            text=content,
            source="User Upload",
        )

        results = self._bot_service.search(query_article, limit=config.search.default_limit)

        if results:
            response = "🔍 Found articles:\n\n"

            for i, result in enumerate(results, 1):
                title = result.get('title', 'No title')
                score = result.get('score', 0)
                matched_chunks = result.get('matched_chunks', 0)
                authors = result.get('authors', [])
                date = result.get('date', '')
                arxiv_url = result.get('arxiv_url', '')

                if len(title) > 60:
                    title = title[:60] + "..."

                response += f"{i}. {title}\n"
                response += f"   📊 Score: {score:.4f}\n"
                response += f"   📑 Matched chunks: {matched_chunks}\n"
                response += f"   🔗 URL: ({arxiv_url})\n"

                if authors:
                    authors_str = ', '.join(authors[:2])
                    if len(authors) > 2:
                        authors_str += f" and {len(authors) - 2} more"
                    response += f"   👥 Authors: {authors_str}\n"

                if date:
                    response += f"   📅 Date: {date[:10]}\n"

                response += "\n"

            await message.edit_text(response)
            logger.info(f"Found {len(results)} similar articles for articles {arxiv_url}")

            for result in results:
                logger.info(f"  - {result.get('title', 'No title')} (score: {result.get('score', 0):.4f})")

            context.user_data['search_results'] = results
            context.user_data['query_text'] = content

        else:
            await message.edit_text(
                "❌ No similar articles found"
            )