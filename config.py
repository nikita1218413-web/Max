"""Конфигурация бота"""
import os

# Токен бота MAX
BOT_TOKEN = os.getenv("MAX_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# ID администратора (ваш user_id в MAX)
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

# Путь к базе данных SQLite
DATABASE_PATH = os.getenv("DATABASE_PATH", "bot_database.db")

# Максимальный размер заметки (символы)
MAX_NOTE_LENGTH = 4000

# Максимальное количество элементов в перечне
MAX_LIST_ITEMS = 50
