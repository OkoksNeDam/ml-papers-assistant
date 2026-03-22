"""Обработчик документов"""

import os
import logging
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from src.bot.services.bot_service import BotService
from src.core.models.article import Article

logger = logging.getLogger(__name__)


class DocumentHandler:
    """Обработчик документов"""

    def __init__(self, bot_service: BotService):
        self._bot_service = bot_service

    async def process(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обрабатывает отправленный документ"""
        message = update.message
        document = message.document
        user = update.effective_user

        logger.info(f"Пользователь {user.id} отправил файл: {document.file_name}")

        # Проверка размера
        if document.file_size > self._bot_service.max_file_size:
            await message.reply_text(
                f"❌ Файл слишком большой!\n"
                f"Максимальный размер: {self._bot_service.max_file_size // (1024 * 1024)} MB"
            )
            return

        # Проверка расширения
        file_name = document.file_name
        file_ext = os.path.splitext(file_name)[1].lower()
        if file_ext not in self._bot_service.allowed_extensions:
            supported = ', '.join(self._bot_service.allowed_extensions)
            await message.reply_text(
                f"❌ Неподдерживаемый формат файла: {file_ext}\n\n"
                f"Поддерживаемые форматы: {supported}"
            )
            return

        # Сообщение о начале обработки
        processing_msg = await message.reply_text(
            f"📥 **Получен файл:** {file_name}\n"
            f"📏 **Размер:** {document.file_size // 1024} KB\n"
            f"🔄 **Обрабатываю...**",
            parse_mode=ParseMode.MARKDOWN
        )

        file_path = None

        try:
            # Скачивание файла
            file = await document.get_file()
            file_path = os.path.join(self._bot_service.temp_dir, file_name)
            await file.download_to_drive(file_path)

            # Чтение содержимого
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            if not content.strip():
                await processing_msg.edit_text(
                    "❌ Файл пуст. Пожалуйста, отправьте файл с текстом."
                )
                return

            # Создание статьи-запроса
            query_article = Article.create(
                title=file_name,
                text=content,
                source="User Upload",
                metadata={"file_name": file_name, "file_size": document.file_size}
            )

            # Поиск похожих статей
            results = self._bot_service.search(query_article, limit=5)

            # Формирование ответа с названиями
            if results:
                response = "🔍 **Найденные статьи:**\n\n"

                for i, result in enumerate(results, 1):
                    article_id = result.get('article_id', 'N/A')
                    title = result.get('title', 'No title')  # <- БЕРЕМ НАЗВАНИЕ
                    score = result.get('score', 0)
                    matched_chunks = result.get('matched_chunks', 0)
                    authors = result.get('authors', [])
                    date = result.get('date', '')

                    # Ограничиваем длину названия
                    if len(title) > 60:
                        title = title[:60] + "..."

                    response += f"**{i}. {title}**\n"
                    response += f"   📊 **Score:** `{score:.4f}`\n"
                    response += f"   📑 **Совпадений:** {matched_chunks}\n"
                    response += f"   🆔 **ID:** `{article_id}`\n"

                    if authors:
                        authors_str = ', '.join(authors[:2])
                        if len(authors) > 2:
                            authors_str += f" и еще {len(authors) - 2}"
                        response += f"   👥 **Авторы:** {authors_str}\n"

                    if date:
                        response += f"   📅 **Дата:** {date[:10]}\n"

                    response += "\n"

                response += "---\n_Чтобы посмотреть детали статьи, используйте:_\n"
                response += "`python scripts/view_stats.py --article-id \"arxiv_xxx\"`"

                await processing_msg.edit_text(response, parse_mode=ParseMode.MARKDOWN)
                logger.info(f"Найдено {len(results)} похожих статей для файла {file_name}")

                # Выводим названия в консоль для отладки
                for result in results:
                    logger.info(f"  - {result.get('title', 'No title')} (score: {result.get('score', 0):.4f})")

                if results:
                    # Отправляем краткий ответ с топ-3 статьями
                    brief_response = "🔍 **Найденные статьи:**\n\n"
                    for i, result in enumerate(results[:3], 1):
                        brief_response += f"{i}. **{result.get('title', 'Unknown')[:60]}**\n"
                        brief_response += f"   📊 Score: `{result.get('score', 0):.4f}`\n"
                        brief_response += f"   📑 Совпадений: {result.get('matched_chunks', 0)}\n\n"

                    brief_response += "---\n💡 **Хотите увидеть, где именно совпали тексты?**\n"
                    brief_response += "Нажмите на кнопку ниже, чтобы получить PDF с выделениями."

                    await processing_msg.edit_text(brief_response, parse_mode=ParseMode.MARKDOWN)

                    # Создаем inline кнопки для каждой статьи
                    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

                    keyboard = []
                    for result in results[:3]:
                        keyboard.append([
                            InlineKeyboardButton(
                                text=f"📄 {result.get('title', 'Unknown')[:40]}...",
                                callback_data=f"report_{result.get('article_id')}"
                            )
                        ])

                    reply_markup = InlineKeyboardMarkup(keyboard)
                    await processing_msg.edit_reply_markup(reply_markup=reply_markup)

                    # Сохраняем результаты в context.user_data для последующего использования
                    context.user_data['search_results'] = results
                    context.user_data['query_text'] = content
                    context.user_data['query_file_name'] = file_name

            else:
                await processing_msg.edit_text(
                    "❌ **Похожих статей не найдено.**\n\n"
                    "Возможные причины:\n"
                    "• База данных пуста\n"
                    "• Тема файла не соответствует загруженным статьям\n"
                    "• Порог сходства слишком высокий\n\n"
                    "**Загрузите статьи в базу:**\n"
                    "`python scripts/download_arxiv.py --categories cs.LG --max-per-category 20`\n\n"
                    "**Проверьте статистику:**\n"
                    "`python scripts/view_stats.py`",
                    parse_mode=ParseMode.MARKDOWN
                )

        except UnicodeDecodeError:
            await processing_msg.edit_text(
                f"❌ **Ошибка кодировки файла.**\n\n"
                f"Файл {file_name} не может быть прочитан как текстовый.\n"
                f"Пожалуйста, сохраните файл в кодировке UTF-8 и попробуйте снова."
            )
            logger.error(f"Ошибка кодировки файла: {file_name}")

        except Exception as e:
            logger.error(f"Ошибка при обработке файла {file_name}: {e}")
            await processing_msg.edit_text(
                f"❌ **Произошла ошибка при обработке файла.**\n\n"
                f"Ошибка: {str(e)[:200]}\n\n"
                f"Пожалуйста, попробуйте снова или отправьте другой файл."
            )

        finally:
            # Удаление временного файла
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Временный файл удален: {file_path}")
