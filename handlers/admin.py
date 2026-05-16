"""Админ-панель бота"""
from maxapi import Dispatcher
from maxapi.types import MessageCallback, MessageCreated

from config import ADMIN_ID
from database import get_stats, get_all_users, ban_user, unban_user
from keyboards import admin_keyboard, main_menu_keyboard
from handlers.notes import get_state, set_state, clear_state


def register_admin_handlers(dp: Dispatcher):
    """Регистрация хендлеров админ-панели"""

    @dp.message_callback()
    async def on_admin_callback(event: MessageCallback):
        """Обработка кнопок админ-панели"""
        callback = event.callback
        user_id = callback.user.user_id
        payload = callback.payload
        bot = event.bot

        if not payload:
            return

        chat_id = event.message.recipient.chat_id if event.message else None
        if not chat_id:
            return

        # Проверка доступа
        if user_id != ADMIN_ID:
            return

        # --- СТАТИСТИКА ---
        if payload == "admin_stats":
            stats = await get_stats()
            text = (
                "📊 Статистика бота\n\n"
                f"👥 Пользователей: {stats['users']}\n"
                f"📝 Заметок: {stats['notes']}\n"
                f"📋 Перечней: {stats['lists']}\n"
            )
            await bot.send_message(
                chat_id=chat_id,
                text=text,
                attachments=[admin_keyboard()]
            )
            return

        # --- СПИСОК ПОЛЬЗОВАТЕЛЕЙ ---
        if payload == "admin_users":
            users = await get_all_users(limit=20)
            if not users:
                await bot.send_message(
                    chat_id=chat_id,
                    text="👥 Пользователей пока нет.",
                    attachments=[admin_keyboard()]
                )
                return

            text = "👥 Пользователи (последние 20):\n\n"
            for user in users:
                banned = "🚫" if user["is_banned"] else "✅"
                text += (
                    f"{banned} ID: {user['user_id']} — "
                    f"{user['first_name'] or 'Нет имени'} "
                    f"(@{user['username'] or 'нет'})\n"
                )

            await bot.send_message(
                chat_id=chat_id,
                text=text,
                attachments=[admin_keyboard()]
            )
            return

        # --- ЗАБАНИТЬ ---
        if payload == "admin_ban":
            set_state(user_id, "admin_banning")
            await bot.send_message(
                chat_id=chat_id,
                text="🚫 Введите ID пользователя для блокировки:"
            )
            return

        # --- РАЗБАНИТЬ ---
        if payload == "admin_unban":
            set_state(user_id, "admin_unbanning")
            await bot.send_message(
                chat_id=chat_id,
                text="✅ Введите ID пользователя для разблокировки:"
            )
            return

        # --- РАССЫЛКА ---
        if payload == "admin_broadcast":
            set_state(user_id, "admin_broadcasting")
            await bot.send_message(
                chat_id=chat_id,
                text="📢 Введите текст для рассылки всем пользователям:"
            )
            return

    @dp.message_created()
    async def on_admin_message(event: MessageCreated):
        """Обработка текстовых сообщений для админ-действий"""
        chat_id, user_id = event.get_ids()
        bot = event.bot

        if not user_id or user_id != ADMIN_ID:
            return

        state = get_state(user_id)
        if not state:
            return

        current_state = state.get("state")
        text = event.message.body.text if event.message.body else None

        # --- БАН ---
        if current_state == "admin_banning":
            if not text or not text.strip().isdigit():
                await bot.send_message(
                    chat_id=chat_id,
                    text="❌ Введите корректный числовой ID."
                )
                return
            target_id = int(text.strip())
            await ban_user(target_id)
            clear_state(user_id)
            await bot.send_message(
                chat_id=chat_id,
                text=f"🚫 Пользователь {target_id} заблокирован!",
                attachments=[admin_keyboard()]
            )
            return

        # --- РАЗБАН ---
        if current_state == "admin_unbanning":
            if not text or not text.strip().isdigit():
                await bot.send_message(
                    chat_id=chat_id,
                    text="❌ Введите корректный числовой ID."
                )
                return
            target_id = int(text.strip())
            await unban_user(target_id)
            clear_state(user_id)
            await bot.send_message(
                chat_id=chat_id,
                text=f"✅ Пользователь {target_id} разблокирован!",
                attachments=[admin_keyboard()]
            )
            return

        # --- РАССЫЛКА ---
        if current_state == "admin_broadcasting":
            if not text:
                await bot.send_message(
                    chat_id=chat_id,
                    text="❌ Введите текст для рассылки."
                )
                return

            users = await get_all_users(limit=10000)
            sent = 0
            failed = 0
            for user in users:
                if not user["is_banned"]:
                    try:
                        await bot.send_message(
                            user_id=user["user_id"],
                            text=f"📢 Сообщение от администрации:\n\n{text}"
                        )
                        sent += 1
                    except Exception:
                        failed += 1

            clear_state(user_id)
            await bot.send_message(
                chat_id=chat_id,
                text=f"📢 Рассылка завершена!\n✅ Отправлено: {sent}\n❌ Ошибок: {failed}",
                attachments=[admin_keyboard()]
            )
            return
