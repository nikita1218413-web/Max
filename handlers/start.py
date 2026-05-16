"""Обработчик команды /start и главного меню"""
from maxapi import Bot, Dispatcher
from maxapi.types import BotStarted, MessageCreated

from database import register_user, is_user_banned
from keyboards import main_menu_keyboard


def register_start_handlers(dp: Dispatcher):
    """Регистрация хендлеров стартового меню"""

    @dp.bot_started()
    async def on_bot_started(event: BotStarted):
        """Обработка нажатия кнопки «Начать» (запуск бота)"""
        user = event.from_user
        user_id = user.user_id

        # Регистрируем пользователя
        await register_user(user_id, user.username, user.first_name)

        # Проверяем бан
        if await is_user_banned(user_id):
            await event.bot.send_message(
                chat_id=event.chat_id,
                text="⛔ Вы заблокированы и не можете пользоваться ботом."
            )
            return

        welcome_text = (
            f"👋 Привет, {user.first_name or 'друг'}!\n\n"
            "Я — бот для заметок и перечней. Вот что я умею:\n\n"
            "📝 Заметки — создавай, редактируй, прикрепляй фото\n"
            "📋 Перечни — составляй списки с чекбоксами\n"
            "🔍 Поиск — ищи по своим заметкам\n"
            "📤 Поделиться — отправляй заметки друзьям\n"
            "✅ Статусы — отмечай выполненное\n\n"
            "Выбери действие:"
        )

        await event.bot.send_message(
            chat_id=event.chat_id,
            text=welcome_text,
            attachments=[main_menu_keyboard()]
        )
