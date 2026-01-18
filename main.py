import asyncio
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

# =======================
# Настройки
# =======================
TOKEN = "8503858003:AAGviZilwuloLEhFUuq4CN5YzN-GIcxiQSU"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# =======================
# База данных SQLite
# =======================
db = sqlite3.connect("bot.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    text TEXT,
    time TEXT,
    done INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    text TEXT,
    date TEXT
)
""")
db.commit()

# =======================
# Клавиатура
# =======================
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📋 Задачи")],
        [KeyboardButton(text="📂 Список задач")],
        [KeyboardButton(text="📝 Отчёты"), KeyboardButton(text="👤 Профиль")]
    ],
    resize_keyboard=True
)

# =======================
# /start
# =======================
@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "Привет! 🤖\nЯ бот для задач и напоминаний.\n\n"
        "Используй кнопки ниже:",
        reply_markup=main_kb
    )

# =======================
# Добавление задачи
# =======================
@dp.message(F.text == "📋 Задачи")
async def tasks_menu(message: Message):
    await message.answer(
        "Напиши задачу в формате:\n"
        "`Текст задачи | 2026-01-18 18:00`\n\n"
        "Пример:\nСделать отчёт | 2026-01-18 20:00",
        parse_mode="Markdown"
    )

@dp.message(F.text.contains("|"))
async def add_task(message: Message):
    uid = message.from_user.id
    try:
        text, time_str = map(str.strip, message.text.split("|"))
        remind_time = datetime.strptime(time_str, "%Y-%m-%d %H:%M")

        cursor.execute(
            "INSERT INTO tasks (user_id, text, time) VALUES (?, ?, ?)",
            (uid, text, remind_time.isoformat())
        )
        db.commit()

        await message.answer("✅ Задача сохранена и добавлена!")

        asyncio.create_task(reminder(uid, text, remind_time))

    except Exception:
        await message.answer("❌ Неверный формат. Используй `Текст задачи | ГГГГ-ММ-ДД ЧЧ:ММ`")

# =======================
# Напоминание
# =======================
async def reminder(uid, text, remind_time):
    seconds = (remind_time - datetime.now()).total_seconds()
    if seconds > 0:
        await asyncio.sleep(seconds)
        await bot.send_message(
            uid,
            f"⏰ Напоминание!\n\n{text}\n\nНапиши `выполнил`"
        )

# =======================
# Список задач
# =======================
@dp.message(F.text == "📂 Список задач")
async def task_list(message: Message):
    uid = message.from_user.id

    cursor.execute(
        "SELECT id, text, time, done FROM tasks WHERE user_id = ?",
        (uid,)
    )
    rows = cursor.fetchall()

    if not rows:
        await message.answer("📭 У тебя пока нет задач")
        return

    text = "📂 Твои задачи:\n\n"
    for i, task in enumerate(rows, 1):
        status = "✅" if task[3] else "⏳"
        time = datetime.fromisoformat(task[2]).strftime("%Y-%m-%d %H:%M")
        text += f"{i}. {status} {task[1]} — {time}\n"

    await message.answer(text)

# =======================
# Отметить задачу выполненной
# =======================
@dp.message(F.text.lower() == "выполнил")
async def complete_task(message: Message):
    uid = message.from_user.id

    cursor.execute(
        "SELECT id FROM tasks WHERE user_id = ? AND done = 0 ORDER BY time LIMIT 1",
        (uid,)
    )
    task = cursor.fetchone()

    if not task:
        await message.answer("❌ Нет активных задач")
        return

    cursor.execute(
        "UPDATE tasks SET done = 1 WHERE id = ?",
        (task[0],)
    )
    db.commit()

    await message.answer("🎉 Задача отмечена выполненной!")

# =======================
# Отчёты
# =======================
@dp.message(F.text == "📝 Отчёты")
async def reports_menu(message: Message):
    await message.answer("Напиши текст отчёта:")

@dp.message(F.text & ~F.text.startswith(("📋","📂","📝","👤")))
async def add_report(message: Message):
    uid = message.from_user.id
    cursor.execute(
        "INSERT INTO reports (user_id, text, date) VALUES (?, ?, ?)",
        (uid, message.text, datetime.now().isoformat())
    )
    db.commit()
    await message.answer("📝 Отчёт сохранён")

# =======================
# Профиль
# =======================
@dp.message(F.text == "👤 Профиль")
async def profile(message: Message):
    uid = message.from_user.id

    cursor.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id = ?",
        (uid,)
    )
    total = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id = ? AND done = 1",
        (uid,)
    )
    done = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM reports WHERE user_id = ?",
        (uid,)
    )
    rep = cursor.fetchone()[0]

    await message.answer(
        f"👤 Профиль\n\n"
        f"📋 Всего задач: {total}\n"
        f"✅ Выполнено: {done}\n"
        f"📝 Отчётов: {rep}"
    )

# =======================
# Запуск
# =======================
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
