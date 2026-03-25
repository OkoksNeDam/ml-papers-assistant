import os
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from src.bot.services.bot_service import BotService
from src.config.config_schema import config
from src.core.models.article import Article
from src.utils.pdf_extractor import PDFTextExtractor
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class DocumentHandler:
    def __init__(self, bot_service: BotService):
        self._bot_service = bot_service

    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        message = update.message
        document = message.document
        user = update.effective_user

        logger.info(f"User {user.id} send file: {document.file_name}")

        if document.file_size > self._bot_service.max_file_size:
            await message.reply_text(
                f"File is very heavy!\n"
                f"Max size: {self._bot_service.max_file_size // (1024 * 1024)} MB"
            )
            return

        file_name = document.file_name
        file_ext = os.path.splitext(file_name)[1].lower()
        if file_ext not in self._bot_service.allowed_extensions:
            supported = ', '.join(self._bot_service.allowed_extensions)
            await message.reply_text(
                f"Unsupported file format: {file_ext}\n\n"
                f"Allowed extensions: {supported}"
            )
            return

        processing_msg = await message.reply_text(
            f"📥 **Got file:** {file_name}\n"
            f"📏 **Size:** {document.file_size // 1024} KB\n"
            f"🔄 **Processing...**",
            parse_mode=ParseMode.MARKDOWN
        )

        file_path = None

        try:
            file = await document.get_file()
            file_path = os.path.join(self._bot_service.temp_dir, file_name)
            await file.download_to_drive(file_path)

            if file_ext == '.pdf':
                content = PDFTextExtractor.extract_text(file_path)
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

            if not content.strip():
                await processing_msg.edit_text(
                    "❌ File is empty"
                )
                return
            query_article = Article.create(
                title=file_name,
                text=content,
                source="User Upload",
                metadata={"file_name": file_name, "file_size": document.file_size}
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

                await processing_msg.edit_text(response)
                logger.info(f"Found {len(results)} similar articles for file {file_name}")

                for result in results:
                    logger.info(f"  - {result.get('title', 'No title')} (score: {result.get('score', 0):.4f})")

                context.user_data['search_results'] = results
                context.user_data['query_text'] = content
                context.user_data['query_file_name'] = file_name

            else:
                await processing_msg.edit_text(
                    "❌ No similar articles found"
                )

        except UnicodeDecodeError as e:
            await processing_msg.edit_text(
                f"❌ File encoding error: {e}\n\n"
            )
            logger.error(f"File encoding error: {file_name}")

        except Exception as e:
            logger.error(f"Error while processing file {file_name}: {e}")
            await processing_msg.edit_text(
                f"❌ Error while processing file: {e}\n\n"
            )

        finally:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"TMP file was deleted: {file_path}")
