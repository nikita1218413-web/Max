"""Обработчики для работы с перечнями (списками)"""
import aiosqlite

from maxapi import Dispatcher
from maxapi.types import MessageCallback, MessageCreated

from config import DATABASE_PATH, MAX_LIST_ITEMS
from database import (
    create_list, get_list, get_user_lists, delete_list,
    update_list_title, add_list_item, get_list_items,
    toggle_list_item, delete_list_item, is_user_banned
)
from keyboards import (
    list_actions_keyboard, list_items_keyboard, lists_menu_keyboard,
    confirm_delete_keyboard, main_menu_keyboard, back_to_menu_keyboard
)
from handlers.notes import get_state, set_state, clear_state


def register_lists_handlers(dp: Dispatcher):
    """Регистрация хендлеров перечней"""

    @dp.message_callback()
    async def on_list_callback(event: MessageCallback):
        """Обработка нажатий на кнопки перечней"""
        callback = event.callback
        user_id = callback.user.user_id
        payload = callback.payload
        bot = event.bot

        if not payload:
            return

        chat_id = event.message.recipient.chat_id if event.message else None
        if not chat_id:
            return

        if await is_user_banned(user_id):
            return

        # --- МОИ ПЕРЕЧНИ ---
        if payload == "my_lists":
            clear_state(user_id)
            lists = await get_user_lists(user_id)
            if not lists:
                await bot.send_message(
                    chat_id=chat_id,
                    text="📋 У вас пока нет перечней.\nНажмите «➕ Новый перечень» чтобы создать!",
                    attachments=[main_menu_keyboard()]
                )
                return

            lists_data = [dict(l) for l in lists]
            await bot.send_message(
                chat_id=chat_id,
                text=f"📋 Ваши перечни ({len(lists_data)} шт.):",
                attachments=[lists_menu_keyboard(lists_data)]
            )
            return

        # --- НОВЫЙ ПЕРЕЧЕНЬ ---
        if payload == "new_list":
            set_state(user_id, "waiting_list_title")
            await bot.send_message(
                chat_id=chat_id,
                text="📋 Введите название нового перечня:"
            )
            return

        # --- ПРОСМОТР ПЕРЕЧНЯ ---
        if payload.startswith("view_list_"):
            list_id = int(payload.replace("view_list_", ""))
            lst = await get_list(list_id)
            if not lst:
                await bot.send_message(chat_id=chat_id, text="❌ Перечень не найден.")
                return

            items = await get_list_items(list_id)
            items_data = [dict(item) for item in items]

            if not items_data:
                text = (
                    f"📋 {lst['title']}\n\n"
                    "Перечень пуст. Добавьте первый пункт!"
                )
                await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    attachments=[list_actions_keyboard(list_id)]
                )
            else:
                done_count = sum(1 for item in items_data if item["is_done"])
                text = (
                    f"📋 {lst['title']}\n"
                    f"Выполнено: {done_count}/{len(items_data)}\n"
                )
                await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    attachments=[list_items_keyboard(items_data, list_id)]
                )
            return

        # --- ДОБАВИТЬ ПУНКТ ---
        if payload.startswith("add_item_"):
            list_id = int(payload.replace("add_item_", ""))
            set_state(user_id, "adding_list_item", {"list_id": list_id})
            await bot.send_message(
                chat_id=chat_id,
                text="➕ Введите текст нового пункта перечня:"
            )
            return

        # --- ПЕРЕКЛЮЧЕНИЕ СТАТУСА ЭЛЕМЕНТА ---
        if payload.startswith("toggle_item_"):
            item_id = int(payload.replace("toggle_item_", ""))
            await toggle_list_item(item_id)

            # Находим list_id для обновления отображения
            async with aiosqlite.connect(DATABASE_PATH) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(
                    "SELECT list_id FROM list_items WHERE id = ?", (item_id,)
                )
                row = await cursor.fetchone()

            if row:
                list_id = row["list_id"]
                lst = await get_list(list_id)
                items = await get_list_items(list_id)
                items_data = [dict(item) for item in items]
                done_count = sum(1 for item in items_data if item["is_done"])
                text = (
                    f"📋 {lst['title']}\n"
                    f"Выполнено: {done_count}/{len(items_data)}\n"
                )
                await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    attachments=[list_items_keyboard(items_data, list_id)]
                )
            return

        # --- УДАЛИТЬ ЭЛЕМЕНТ ---
        if payload.startswith("del_item_"):
            parts = payload.replace("del_item_", "").split("_")
            item_id = int(parts[0])
            list_id = int(parts[1])
            await delete_list_item(item_id)

            # Обновляем отображение
            lst = await get_list(list_id)
            items = await get_list_items(list_id)
            items_data = [dict(item) for item in items]

            if not items_data:
                await bot.send_message(
                    chat_id=chat_id,
                    text=f"📋 {lst['title']}\n\nПеречень пуст.",
                    attachments=[list_actions_keyboard(list_id)]
                )
            else:
                done_count = sum(1 for item in items_data if item["is_done"])
                text = (
                    f"📋 {lst['title']}\n"
                    f"Выполнено: {done_count}/{len(items_data)}\n"
                )
                await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    attachments=[list_items_keyboard(items_data, list_id)]
                )
            return

        # --- НАСТРОЙКИ ПЕРЕЧНЯ ---
        if payload.startswith("list_settings_"):
            list_id = int(payload.replace("list_settings_", ""))
            await bot.send_message(
                chat_id=chat_id,
                text="⚙️ Настройки перечня:",
                attachments=[list_actions_keyboard(list_id)]
            )
            return

        # --- ПЕРЕИМЕНОВАТЬ ПЕРЕЧЕНЬ ---
        if payload.startswith("rename_list_"):
            list_id = int(payload.replace("rename_list_", ""))
            set_state(user_id, "renaming_list", {"list_id": list_id})
            await bot.send_message(
                chat_id=chat_id,
                text="✏️ Введите новое название перечня:"
            )
            return

        # --- ПОДЕЛИТЬСЯ ПЕРЕЧНЕМ ---
        if payload.startswith("share_list_"):
            list_id = int(payload.replace("share_list_", ""))
            lst = await get_list(list_id)
            if lst:
                items = await get_list_items(list_id)
                items_text = ""
                for item in items:
                    status = "✅" if item["is_done"] else "⬜"
                    items_text += f"\n{status} {item['text']}"

                share_text = (
                    f"📋 {lst['title']}\n"
                    f"{items_text}\n\n"
                    f"— Отправлено через бот заметок"
                )
                await bot.send_message(
                    chat_id=chat_id,
                    text=(
                        "📤 Перешлите следующее сообщение в нужный чат:\n\n"
                        f"{share_text}"
                    ),
                    attachments=[back_to_menu_keyboard()]
                )
            return

        # --- УДАЛИТЬ ПЕРЕЧЕНЬ ---
        if payload.startswith("delete_list_"):
            list_id = int(payload.replace("delete_list_", ""))
            await bot.send_message(
                chat_id=chat_id,
                text="⚠️ Вы уверены? Все пункты перечня будут удалены!",
                attachments=[confirm_delete_keyboard("list", list_id)]
            )
            return

        if payload.startswith("confirm_del_list_"):
            list_id = int(payload.replace("confirm_del_list_", ""))
            await delete_list(list_id)
            await bot.send_message(
                chat_id=chat_id,
                text="🗑 Перечень удалён!",
                attachments=[main_menu_keyboard()]
            )
            return

    @dp.message_created()
    async def on_list_message(event: MessageCreated):
        """Обработка текстовых сообщений для перечней"""
        chat_id, user_id = event.get_ids()
        bot = event.bot

        if not user_id:
            return

        if await is_user_banned(user_id):
            return

        state = get_state(user_id)
        if not state:
            return

        current_state = state.get("state")
        data = state.get("data", {})
        text = event.message.body.text if event.message.body else None

        # --- СОЗДАНИЕ ПЕРЕЧНЯ ---
        if current_state == "waiting_list_title":
            if not text:
                await bot.send_message(chat_id=chat_id, text="❌ Введите текстовое название.")
                return
            list_id = await create_list(user_id, text)
            clear_state(user_id)
            await bot.send_message(
                chat_id=chat_id,
                text=f"✅ Перечень «{text}» создан! Добавьте пункты:",
                attachments=[list_actions_keyboard(list_id)]
            )
            return

        # --- ДОБАВЛЕНИЕ ПУНКТА ---
        if current_state == "adding_list_item":
            list_id = data.get("list_id")
            if not text:
                await bot.send_message(chat_id=chat_id, text="❌ Введите текст пункта.")
                return

            items = await get_list_items(list_id)
            if len(items) >= MAX_LIST_ITEMS:
                clear_state(user_id)
                await bot.send_message(
                    chat_id=chat_id,
                    text=f"❌ Максимум {MAX_LIST_ITEMS} пунктов в перечне!",
                    attachments=[list_actions_keyboard(list_id)]
                )
                return

            await add_list_item(list_id, text)
            # Остаёмся в режиме добавления для удобства
            await bot.send_message(
                chat_id=chat_id,
                text="✅ Пункт добавлен! Введите следующий или нажмите кнопку:",
                attachments=[back_to_menu_keyboard()]
            )
            return

        # --- ПЕРЕИМЕНОВАНИЕ ---
        if current_state == "renaming_list":
            list_id = data.get("list_id")
            if text:
                await update_list_title(list_id, text)
                clear_state(user_id)
                await bot.send_message(
                    chat_id=chat_id,
                    text="✅ Название обновлено!",
                    attachments=[list_actions_keyboard(list_id)]
                )
            return
