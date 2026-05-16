"""Точка входа бота для мессенджера MAX
Бот заметок и перечней с поддержкой медиа, поиска, шаринга и админ-панели.
"""
import asyncio
import logging
import sys

from maxapi import Bot, Dispatcher
from maxapi.types import MessageCreated

from config import BOT_TOKEN, ADMIN_ID
from database import init_db, register_user, is_user_banned
from keyboards import main_menu_keyboard, admin_keyboard
from handlers.start import register_start_handlers
from handlers.notes import register_notes_handlers
from handlers.lists import register_lists_handlers
from handlers.admin import register_admin_handlers

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout
)
logger = logging.getLogger(__name__)


async def main():
    """Запуск бота"""
    logger.info("Инициализация бота...")

    # Инициализируем БД
    await init_db()
    logger.info("База данных инициализирована.")

    # Создаём бота и диспетчер
    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()

    # Регистрируем все хендлеры
    register_start_handlers(dp)
    register_notes_handlers(dp)
    register_lists_handlers(dp)
    register_admin_handlers(dp)

    # Обработка текстовых команд
    @dp.message_created()
    async def on_command(event: MessageCreated):
        """Обработка текстовых команд /menu, /help, /admin"""
        text = event.message.body.text if event.message.body else None
        if not text:
            return

        chat_id, user_id = event.get_ids()
        if not user_id:
            return

        command = text.strip().split()[0].lower() if text.strip() else ""

        if command == "/admin" and user_id == ADMIN_ID:
            await bot.send_message(
                chat_id=chat_id,
                text="🔧 Панель администратора",
                attachments=[admin_keyboard()]
            )
            return

        if command == "/menu":
            await register_user(
                user_id,
                event.message.sender.username if event.message.sender else None,
                event.message.sender.first_name if event.message.sender else None
            )
            if await is_user_banned(user_id):
                await bot.send_message(
                    chat_id=chat_id,
                    text="⛔ Вы заблокированы."
                )
                return
            await bot.send_message(
                chat_id=chat_id,
                text="🏠 Главное меню:",
                attachments=[main_menu_keyboard()]
            )
            return

        if command == "/help":
            help_text = (
                "📖 Справка по боту\n\n"
                "Команды:\n"
                "/start — Запуск бота\n"
                "/menu — Главное меню\n"
                "/help — Эта справка\n"
                "/admin — Панель администратора\n\n"
                "Возможности:\n"
                "📝 Создание заметок с текстом и медиа\n"
                "📋 Перечни (чек-листы)\n"
                "✅ Отметка выполненных заметок/пунктов\n"
                "🔍 Поиск по заметкам\n"
                "📤 Поделиться заметкой\n"
                "✏️ Редактирование и удаление\n"
            )
            await bot.send_message(
                chat_id=chat_id,
                text=help_text,
                attachments=[main_menu_keyboard()]
            )
            return

    # Запускаем polling
    logger.info("Бот запущен! Ожидание сообщений...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
