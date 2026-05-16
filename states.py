"""Состояния FSM для бота"""


class UserStates:
    """Перечисление состояний пользователя"""
    # Заметки
    WAITING_NOTE_TITLE = "waiting_note_title"
    WAITING_NOTE_CONTENT = "waiting_note_content"
    EDITING_NOTE_TITLE = "editing_note_title"
    EDITING_NOTE_CONTENT = "editing_note_content"
    WAITING_MEDIA = "waiting_media"
    SHARING_NOTE = "sharing_note"
    SEARCHING = "searching"

    # Перечни
    WAITING_LIST_TITLE = "waiting_list_title"
    ADDING_LIST_ITEM = "adding_list_item"
    RENAMING_LIST = "renaming_list"

    # Админ
    ADMIN_BANNING = "admin_banning"
    ADMIN_UNBANNING = "admin_unbanning"
    ADMIN_BROADCASTING = "admin_broadcasting"
