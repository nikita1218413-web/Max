"""Модуль работы с базой данных SQLite"""
import aiosqlite
from config import DATABASE_PATH


async def init_db():
    """Инициализация базы данных и создание таблиц"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Таблица пользователей
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_banned INTEGER DEFAULT 0
            )
        """)

        # Таблица заметок
        await db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT,
                media_url TEXT,
                media_type TEXT,
                is_done INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Таблица перечней (списков)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS lists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # Таблица элементов перечня
        await db.execute("""
            CREATE TABLE IF NOT EXISTS list_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                list_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                is_done INTEGER DEFAULT 0,
                position INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (list_id) REFERENCES lists(id) ON DELETE CASCADE
            )
        """)

        await db.commit()


async def register_user(user_id: int, username: str = None, first_name: str = None):
    """Регистрация нового пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT OR IGNORE INTO users (user_id, username, first_name)
            VALUES (?, ?, ?)
        """, (user_id, username, first_name))
        await db.commit()


async def get_user(user_id: int):
    """Получить информацию о пользователе"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return await cursor.fetchone()


async def is_user_banned(user_id: int) -> bool:
    """Проверка бана пользователя"""
    user = await get_user(user_id)
    if user:
        return bool(user["is_banned"])
    return False


# === ЗАМЕТКИ ===

async def create_note(user_id: int, title: str, content: str = None,
                      media_url: str = None, media_type: str = None) -> int:
    """Создать заметку, вернуть её ID"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO notes (user_id, title, content, media_url, media_type)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, title, content, media_url, media_type))
        await db.commit()
        return cursor.lastrowid


async def get_note(note_id: int):
    """Получить заметку по ID"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        return await cursor.fetchone()


async def get_user_notes(user_id: int, limit: int = 50, offset: int = 0):
    """Получить все заметки пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM notes WHERE user_id = ?
            ORDER BY updated_at DESC LIMIT ? OFFSET ?
        """, (user_id, limit, offset))
        return await cursor.fetchall()


async def update_note(note_id: int, title: str = None, content: str = None):
    """Обновить заметку"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        if title:
            await db.execute("""
                UPDATE notes SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
            """, (title, note_id))
        if content is not None:
            await db.execute("""
                UPDATE notes SET content = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
            """, (content, note_id))
        await db.commit()


async def update_note_media(note_id: int, media_url: str, media_type: str):
    """Обновить медиа заметки"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            UPDATE notes SET media_url = ?, media_type = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (media_url, media_type, note_id))
        await db.commit()


async def toggle_note_done(note_id: int) -> bool:
    """Переключить статус выполнения заметки"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("SELECT is_done FROM notes WHERE id = ?", (note_id,))
        row = await cursor.fetchone()
        if row:
            new_status = 0 if row[0] else 1
            await db.execute("""
                UPDATE notes SET is_done = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
            """, (new_status, note_id))
            await db.commit()
            return bool(new_status)
    return False


async def delete_note(note_id: int):
    """Удалить заметку"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        await db.commit()


async def search_notes(user_id: int, query: str):
    """Поиск по заметкам пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        search_pattern = f"%{query}%"
        cursor = await db.execute("""
            SELECT * FROM notes WHERE user_id = ?
            AND (title LIKE ? OR content LIKE ?)
            ORDER BY updated_at DESC
        """, (user_id, search_pattern, search_pattern))
        return await cursor.fetchall()


# === ПЕРЕЧНИ (СПИСКИ) ===

async def create_list(user_id: int, title: str) -> int:
    """Создать перечень"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO lists (user_id, title) VALUES (?, ?)
        """, (user_id, title))
        await db.commit()
        return cursor.lastrowid


async def get_list(list_id: int):
    """Получить перечень по ID"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM lists WHERE id = ?", (list_id,))
        return await cursor.fetchone()


async def get_user_lists(user_id: int):
    """Получить все перечни пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM lists WHERE user_id = ?
            ORDER BY updated_at DESC
        """, (user_id,))
        return await cursor.fetchall()


async def delete_list(list_id: int):
    """Удалить перечень и все его элементы"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM list_items WHERE list_id = ?", (list_id,))
        await db.execute("DELETE FROM lists WHERE id = ?", (list_id,))
        await db.commit()


async def update_list_title(list_id: int, title: str):
    """Обновить название перечня"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            UPDATE lists SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?
        """, (title, list_id))
        await db.commit()


async def add_list_item(list_id: int, text: str) -> int:
    """Добавить элемент в перечень"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Получаем следующую позицию
        cursor = await db.execute(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM list_items WHERE list_id = ?",
            (list_id,)
        )
        row = await cursor.fetchone()
        position = row[0]

        cursor = await db.execute("""
            INSERT INTO list_items (list_id, text, position) VALUES (?, ?, ?)
        """, (list_id, text, position))
        await db.commit()
        return cursor.lastrowid


async def get_list_items(list_id: int):
    """Получить элементы перечня"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM list_items WHERE list_id = ?
            ORDER BY position ASC
        """, (list_id,))
        return await cursor.fetchall()


async def toggle_list_item(item_id: int) -> bool:
    """Переключить статус элемента перечня"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("SELECT is_done FROM list_items WHERE id = ?", (item_id,))
        row = await cursor.fetchone()
        if row:
            new_status = 0 if row[0] else 1
            await db.execute("UPDATE list_items SET is_done = ? WHERE id = ?", (new_status, item_id))
            await db.commit()
            return bool(new_status)
    return False


async def delete_list_item(item_id: int):
    """Удалить элемент перечня"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM list_items WHERE id = ?", (item_id,))
        await db.commit()


# === АДМИН-ФУНКЦИИ ===

async def get_all_users(limit: int = 100, offset: int = 0):
    """Получить всех пользователей"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM users ORDER BY registered_at DESC LIMIT ? OFFSET ?
        """, (limit, offset))
        return await cursor.fetchall()


async def get_stats():
    """Получить статистику"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        users_count = await (await db.execute("SELECT COUNT(*) FROM users")).fetchone()
        notes_count = await (await db.execute("SELECT COUNT(*) FROM notes")).fetchone()
        lists_count = await (await db.execute("SELECT COUNT(*) FROM lists")).fetchone()
        return {
            "users": users_count[0],
            "notes": notes_count[0],
            "lists": lists_count[0]
        }


async def ban_user(user_id: int):
    """Забанить пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
        await db.commit()


async def unban_user(user_id: int):
    """Разбанить пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
        await db.commit()
