"""Обработчики для работы с заметками"""
from maxapi import Dispatcher
from maxapi.types import MessageCallback, MessageCreated

from database import (
    create_note, get_note, get_user_notes, update_note,
    toggle_note_done, delete_note, search_notes, update_note_media,
    is_user_banned
)
from keyboards import (
    note_actions_keyboard, notes_list_keyboard, note_edit_keyboard,
    confirm_delete_keyboard, back_to_menu_keyboard, main_menu_keyboard
)

# Хранилище состояний пользователей (в памяти)
user_states: dict[int, dict] = {}


def get_state(user_id: int) -> dict:
    return user_states.get(user_id, {})


def set_state(user_id: int, state: str, data: dict = None):
    user_states[user_id] = {"state": state, "data": data or {}}


def clear_state(user_id: int):
    user_states.pop(user_id, None)


def register_notes_handlers(dp: Dispatcher):
    """Регистрация хендлеров заметок"""

    @dp.message_callback()
    async def on_callback(event: MessageCallback):
        """Обработка нажатий на инлайн-кнопки (заметки)"""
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

        # --- ГЛАВНОЕ МЕНЮ ---
        if payload == "main_menu":
            clear_state(user_id)
            await bot.send_message(
                chat_id=chat_id,
                text="🏠 Главное меню — выберите действие:",
                attachments=[main_menu_keyboard()]
            )
            return

        # --- МОИ ЗАМЕТКИ ---
        if payload == "my_notes":
            clear_state(user_id)
            notes = await get_user_notes(user_id)
            if not notes:
                await bot.send_message(
                    chat_id=chat_id,
                    text="📝 У вас пока нет заметок.\nНажмите «➕ Новая заметка» чтобы создать первую!",
                    attachments=[main_menu_keyboard()]
                )
                return

            notes_data = [dict(n) for n in notes]
            await bot.send_message(
                chat_id=chat_id,
                text=f"📝 Ваши заметки ({len(notes_data)} шт.):",
                attachments=[notes_list_keyboard(notes_data, page=0)]
            )
            return

        # --- ПАГИНАЦИЯ ЗАМЕТОК ---
        if payload.startswith("notes_page_"):
            page = int(payload.replace("notes_page_", ""))
            notes = await get_user_notes(user_id)
            notes_data = [dict(n) for n in notes]
            await bot.send_message(
                chat_id=chat_id,
                text=f"📝 Ваши заметки (стр. {page + 1}):",
                attachments=[notes_list_keyboard(notes_data, page=page)]
            )
            return

        # --- НОВАЯ ЗАМЕТКА ---
        if payload == "new_note":
            set_state(user_id, "waiting_note_title")
            await bot.send_message(
                chat_id=chat_id,
                text="📝 Введите заголовок для новой заметки:"
            )
            return

        # --- ПРОСМОТР ЗАМЕТКИ ---
        if payload.startswith("view_note_"):
            note_id = int(payload.replace("view_note_", ""))
            note = await get_note(note_id)
            if not note:
                await bot.send_message(chat_id=chat_id, text="❌ Заметка не найдена.")
                return

            status = "✅ Выполнено" if note["is_done"] else "📝 Активно"
            text = (
                f"📌 {note['title']}\n\n"
                f"{note['content'] or '(нет текста)'}\n\n"
                f"Статус: {status}\n"
                f"Создана: {note['created_at']}\n"
                f"Обновлена: {note['updated_at']}"
            )
            if note["media_url"]:
                text += f"\n📎 Прикреплён файл ({note['media_type']})"

            await bot.send_message(
                chat_id=chat_id,
                text=text,
                attachments=[note_actions_keyboard(note_id)]
            )
            return

        # --- РЕДАКТИРОВАНИЕ ---
        if payload.startswith("edit_note_"):
            note_id = int(payload.replace("edit_note_", ""))
            await bot.send_message(
                chat_id=chat_id,
                text="✏️ Что вы хотите изменить?",
                attachments=[note_edit_keyboard(note_id)]
            )
            return

        if payload.startswith("edit_title_"):
            note_id = int(payload.replace("edit_title_", ""))
            set_state(user_id, "editing_note_title", {"note_id": note_id})
            await bot.send_message(
                chat_id=chat_id,
                text="✏️ Введите новый заголовок:"
            )
            return

        if payload.startswith("edit_content_"):
            note_id = int(payload.replace("edit_content_", ""))
            set_state(user_id, "editing_note_content", {"note_id": note_id})
            await bot.send_message(
                chat_id=chat_id,
                text="✏️ Введите новый текст заметки:"
            )
            return

        # --- ПЕРЕКЛЮЧЕНИЕ СТАТУСА ---
        if payload.startswith("toggle_note_"):
            note_id = int(payload.replace("toggle_note_", ""))
            new_status = await toggle_note_done(note_id)
            status_text = "✅ Отмечено как выполненное!" if new_status else "📝 Отмечено как активное!"
            await bot.send_message(
                chat_id=chat_id,
                text=status_text,
                attachments=[note_actions_keyboard(note_id)]
            )
            return

        # --- ПРИКРЕПЛЕНИЕ МЕДИА ---
        if payload.startswith("media_note_"):
            note_id = int(payload.replace("media_note_", ""))
            set_state(user_id, "waiting_media", {"note_id": note_id})
            await bot.send_message(
                chat_id=chat_id,
                text="📎 Отправьте фото или файл для прикрепления к заметке:"
            )
            return

        # --- ПОДЕЛИТЬСЯ ---
        if payload.startswith("share_note_"):
            note_id = int(payload.replace("share_note_", ""))
            note = await get_note(note_id)
            if note:
                share_text = (
                    f"📌 {note['title']}\n\n"
                    f"{note['content'] or ''}\n\n"
                    f"— Отправлено через бот заметок"
                )
                await bot.send_message(
                    chat_id=chat_id,
                    text=(
                        "📤 Чтобы поделиться заметкой, перешлите следующее сообщение "
                        "в нужный чат или ЛС:\n\n"
                        f"{share_text}"
                    ),
                    attachments=[back_to_menu_keyboard()]
                )
            return

        # --- УДАЛЕНИЕ ---
        if payload.startswith("delete_note_"):
            note_id = int(payload.replace("delete_note_", ""))
            await bot.send_message(
                chat_id=chat_id,
                text="⚠️ Вы уверены что хотите удалить эту заметку?",
                attachments=[confirm_delete_keyboard("note", note_id)]
            )
            return

        if payload.startswith("confirm_del_note_"):
            note_id = int(payload.replace("confirm_del_note_", ""))
            await delete_note(note_id)
            await bot.send_message(
                chat_id=chat_id,
                text="🗑 Заметка удалена!",
                attachments=[main_menu_keyboard()]
            )
            return

        # --- ПОИСК ---
        if payload == "search":
            set_state(user_id, "searching")
            await bot.send_message(
                chat_id=chat_id,
                text="🔍 Введите текст для поиска по заметкам:"
            )
            return

    @dp.message_created()
    async def on_message(event: MessageCreated):
        """Обработка текстовых сообщений (для ввода данных)"""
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

        # --- СОЗДАНИЕ ЗАМЕТКИ: ЗАГОЛОВОК ---
        if current_state == "waiting_note_title":
            if not text:
                await bot.send_message(chat_id=chat_id, text="❌ Введите текстовый заголовок.")
                return
            set_state(user_id, "waiting_note_content", {"title": text})
            await bot.send_message(
                chat_id=chat_id,
                text="📄 Теперь введите текст заметки (или отправьте «-» чтобы пропустить):"
            )
            return

        # --- СОЗДАНИЕ ЗАМЕТКИ: ТЕКСТ ---
        if current_state == "waiting_note_content":
            title = data.get("title", "Без названия")
            content = text if text and text != "-" else None

            # Проверяем, есть ли фото/медиа
            media_url = None
            media_type = None
            if event.message.body and event.message.body.attachments:
                for att in event.message.body.attachments:
                    if hasattr(att, 'payload') and att.payload:
                        if hasattr(att.payload, 'url'):
                            media_url = att.payload.url
                            media_type = str(att.type)
                            break

            note_id = await create_note(user_id, title, content, media_url, media_type)
            clear_state(user_id)
            await bot.send_message(
                chat_id=chat_id,
                text=f"✅ Заметка «{title}» создана!",
                attachments=[note_actions_keyboard(note_id)]
            )
            return

        # --- РЕДАКТИРОВАНИЕ ЗАГОЛОВКА ---
        if current_state == "editing_note_title":
            note_id = data.get("note_id")
            if text:
                await update_note(note_id, title=text)
                clear_state(user_id)
                await bot.send_message(
                    chat_id=chat_id,
                    text="✅ Заголовок обновлён!",
                    attachments=[note_actions_keyboard(note_id)]
                )
            return

        # --- РЕДАКТИРОВАНИЕ ТЕКСТА ---
        if current_state == "editing_note_content":
            note_id = data.get("note_id")
            if text:
                await update_note(note_id, content=text)
                clear_state(user_id)
                await bot.send_message(
                    chat_id=chat_id,
                    text="✅ Текст заметки обновлён!",
                    attachments=[note_actions_keyboard(note_id)]
                )
            return

        # --- ПРИКРЕПЛЕНИЕ МЕДИА ---
        if current_state == "waiting_media":
            note_id = data.get("note_id")
            media_url = None
            media_type = None

            if event.message.body and event.message.body.attachments:
                for att in event.message.body.attachments:
                    if hasattr(att, 'payload') and att.payload:
                        if hasattr(att.payload, 'url'):
                            media_url = att.payload.url
                            media_type = str(att.type)
                            break

            if media_url:
                await update_note_media(note_id, media_url, media_type)
                clear_state(user_id)
                await bot.send_message(
                    chat_id=chat_id,
                    text="✅ Медиа прикреплено к заметке!",
                    attachments=[note_actions_keyboard(note_id)]
                )
            else:
                await bot.send_message(
                    chat_id=chat_id,
                    text="❌ Отправьте фото или файл."
                )
            return

        # --- ПОИСК ---
        if current_state == "searching":
            if not text:
                await bot.send_message(chat_id=chat_id, text="❌ Введите текст для поиска.")
                return
            results = await search_notes(user_id, text)
            clear_state(user_id)
            if not results:
                await bot.send_message(
                    chat_id=chat_id,
                    text=f"🔍 По запросу «{text}» ничего не найдено.",
                    attachments=[main_menu_keyboard()]
                )
                return

            results_data = [dict(r) for r in results]
            await bot.send_message(
                chat_id=chat_id,
                text=f"🔍 Найдено заметок: {len(results_data)}",
                attachments=[notes_list_keyboard(results_data, page=0)]
            )
            return
