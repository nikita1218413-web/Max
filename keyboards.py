"""Клавиатуры и кнопки для бота"""
from maxapi.types import CallbackButton, ButtonsPayload
from maxapi.types.attachments.attachment import Attachment


def make_keyboard(buttons: list[list[CallbackButton]]) -> Attachment:
    """Создаёт вложение с инлайн-клавиатурой"""
    return ButtonsPayload(buttons=buttons).pack()


def main_menu_keyboard() -> Attachment:
    """Главное меню бота"""
    return make_keyboard([
        [CallbackButton(text="📝 Мои заметки", payload="my_notes")],
        [CallbackButton(text="📋 Мои перечни", payload="my_lists")],
        [CallbackButton(text="➕ Новая заметка", payload="new_note")],
        [CallbackButton(text="➕ Новый перечень", payload="new_list")],
        [CallbackButton(text="🔍 Поиск", payload="search")],
    ])


def note_actions_keyboard(note_id: int) -> Attachment:
    """Кнопки действий для заметки"""
    return make_keyboard([
        [
            CallbackButton(text="✏️ Редактировать", payload=f"edit_note_{note_id}"),
            CallbackButton(text="✅/❌ Статус", payload=f"toggle_note_{note_id}"),
        ],
        [
            CallbackButton(text="📎 Медиа", payload=f"media_note_{note_id}"),
            CallbackButton(text="📤 Поделиться", payload=f"share_note_{note_id}"),
        ],
        [
            CallbackButton(text="🗑 Удалить", payload=f"delete_note_{note_id}"),
            CallbackButton(text="◀️ Назад", payload="my_notes"),
        ],
    ])


def note_edit_keyboard(note_id: int) -> Attachment:
    """Кнопки редактирования заметки"""
    return make_keyboard([
        [CallbackButton(text="📝 Изменить заголовок", payload=f"edit_title_{note_id}")],
        [CallbackButton(text="📄 Изменить текст", payload=f"edit_content_{note_id}")],
        [CallbackButton(text="◀️ Назад", payload=f"view_note_{note_id}")],
    ])


def notes_list_keyboard(notes: list[dict], page: int = 0, per_page: int = 5) -> Attachment:
    """Список заметок с пагинацией"""
    buttons = []
    start = page * per_page
    end = start + per_page
    page_notes = notes[start:end]

    for note in page_notes:
        status = "✅" if note["is_done"] else "📝"
        title = note["title"][:30]
        buttons.append(
            [CallbackButton(text=f"{status} {title}", payload=f"view_note_{note['id']}")]
        )

    # Навигация
    nav_buttons = []
    if page > 0:
        nav_buttons.append(CallbackButton(text="⬅️ Назад", payload=f"notes_page_{page - 1}"))
    if end < len(notes):
        nav_buttons.append(CallbackButton(text="➡️ Далее", payload=f"notes_page_{page + 1}"))
    if nav_buttons:
        buttons.append(nav_buttons)

    buttons.append([CallbackButton(text="🏠 Меню", payload="main_menu")])
    return make_keyboard(buttons)


def list_actions_keyboard(list_id: int) -> Attachment:
    """Кнопки действий для перечня"""
    return make_keyboard([
        [
            CallbackButton(text="➕ Добавить пункт", payload=f"add_item_{list_id}"),
            CallbackButton(text="✏️ Переименовать", payload=f"rename_list_{list_id}"),
        ],
        [
            CallbackButton(text="📤 Поделиться", payload=f"share_list_{list_id}"),
            CallbackButton(text="🗑 Удалить", payload=f"delete_list_{list_id}"),
        ],
        [CallbackButton(text="◀️ Назад", payload="my_lists")],
    ])


def list_items_keyboard(items: list[dict], list_id: int) -> Attachment:
    """Элементы перечня с возможностью отметки"""
    buttons = []
    for item in items:
        status = "✅" if item["is_done"] else "⬜"
        buttons.append([
            CallbackButton(
                text=f"{status} {item['text'][:35]}",
                payload=f"toggle_item_{item['id']}"
            ),
            CallbackButton(text="🗑", payload=f"del_item_{item['id']}_{list_id}"),
        ])

    buttons.append([
        CallbackButton(text="➕ Добавить", payload=f"add_item_{list_id}"),
        CallbackButton(text="⚙️ Настройки", payload=f"list_settings_{list_id}"),
    ])
    buttons.append([CallbackButton(text="🏠 Меню", payload="main_menu")])
    return make_keyboard(buttons)


def lists_menu_keyboard(lists: list[dict]) -> Attachment:
    """Список перечней"""
    buttons = []
    for lst in lists:
        buttons.append(
            [CallbackButton(text=f"📋 {lst['title'][:35]}", payload=f"view_list_{lst['id']}")]
        )
    buttons.append([CallbackButton(text="🏠 Меню", payload="main_menu")])
    return make_keyboard(buttons)


def confirm_delete_keyboard(entity_type: str, entity_id: int) -> Attachment:
    """Подтверждение удаления"""
    return make_keyboard([
        [
            CallbackButton(text="✅ Да, удалить", payload=f"confirm_del_{entity_type}_{entity_id}"),
            CallbackButton(text="❌ Отмена", payload=f"view_{entity_type}_{entity_id}"),
        ]
    ])


def back_to_menu_keyboard() -> Attachment:
    """Кнопка возврата в меню"""
    return make_keyboard([[CallbackButton(text="🏠 Меню", payload="main_menu")]])


def admin_keyboard() -> Attachment:
    """Админ-панель"""
    return make_keyboard([
        [CallbackButton(text="📊 Статистика", payload="admin_stats")],
        [CallbackButton(text="👥 Пользователи", payload="admin_users")],
        [CallbackButton(text="🚫 Забанить", payload="admin_ban")],
        [CallbackButton(text="✅ Разбанить", payload="admin_unban")],
        [CallbackButton(text="📢 Рассылка", payload="admin_broadcast")],
        [CallbackButton(text="🏠 Меню", payload="main_menu")],
    ])
