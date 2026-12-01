"""Telegram бот для записи к мастеру
Клиент выбирает услугу день и время
Мастер получает заявку
Клиент получает напоминание за 24 часа до записи
"""
import asyncio
import os
import sqlite3
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

TOKEN = os.getenv("BOT_TOKEN", "")      # токен от BotFather
OWNER_ID = int(os.getenv("OWNER_ID", "0"))  # ваш Telegram ID куда приходят заявки

SERVICES = {"man": ("Маникюр", 1500), "ped": ("Педикюр", 2000), "des": ("Дизайн ногтей", 800)}
HOURS = [10, 12, 14, 16, 18]
DAYS_AHEAD = 3

db = sqlite3.connect("bookings.db")
db.execute(
    "CREATE TABLE IF NOT EXISTS bookings ("
    "id INTEGER PRIMARY KEY, chat_id INTEGER, service TEXT, slot TEXT, reminded INTEGER DEFAULT 0)"
)
db.commit()

dp = Dispatcher()


def kb(rows):
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=d)] for t, d in rows]
    )


@dp.message(CommandStart())
async def start(msg: Message):
    rows = [(f"{name}, {price} ₽", f"srv:{key}") for key, (name, price) in SERVICES.items()]
    await msg.answer("Здравствуйте! Выберите услугу:", reply_markup=kb(rows))


@dp.callback_query(F.data.startswith("srv:"))
async def choose_day(cb: CallbackQuery):
    key = cb.data.split(":")[1]
    today = datetime.now().date()
    rows = []
    for i in range(1, DAYS_AHEAD + 1):
        d = today + timedelta(days=i)
        rows.append((d.strftime("%d.%m"), f"day:{key}:{d.isoformat()}"))
    await cb.message.edit_text("Выберите день:", reply_markup=kb(rows))


@dp.callback_query(F.data.startswith("day:"))
async def choose_time(cb: CallbackQuery):
    _, key, day = cb.data.split(":")
    busy = {r[0] for r in db.execute("SELECT slot FROM bookings WHERE slot LIKE ?", (day + "%",))}
    rows = [(f"{h}:00", f"slot:{key}:{day}T{h:02d}:00") for h in HOURS if f"{day}T{h:02d}:00" not in busy]
    if not rows:
        await cb.message.edit_text("На этот день всё занято. Нажмите /start и выберите другой.")
        return
    await cb.message.edit_text("Выберите время:", reply_markup=kb(rows))


@dp.callback_query(F.data.startswith("slot:"))
async def book(cb: CallbackQuery):
    _, key, slot = cb.data.split(":", 2)
    if db.execute("SELECT 1 FROM bookings WHERE slot=?", (slot,)).fetchone():
        await cb.message.edit_text("Это время только что заняли. Нажмите /start.")
        return
    db.execute("INSERT INTO bookings (chat_id, service, slot) VALUES (?, ?, ?)", (cb.from_user.id, key, slot))
    db.commit()
    name = SERVICES[key][0]
    when = datetime.fromisoformat(slot).strftime("%d.%m в %H:%M")
    await cb.message.edit_text(f"Вы записаны: {name}, {when}. Напомню за сутки.")
    if OWNER_ID:
        who = cb.from_user.full_name
        await cb.bot.send_message(OWNER_ID, f"Новая запись: {name}, {when}\nКлиент: {who} (id {cb.from_user.id})")


async def reminders(bot: Bot):
    """Раз в минуту ищет записи до которых осталось меньше 24 часов"""
    while True:
        now = datetime.now().isoformat(timespec="minutes")
        limit = (datetime.now() + timedelta(hours=24)).isoformat(timespec="minutes")
        rows = db.execute(
            "SELECT id, chat_id, service, slot FROM bookings WHERE reminded=0 AND slot>=? AND slot<=?",
            (now, limit),
        ).fetchall()
        for bid, chat_id, key, slot in rows:
            when = datetime.fromisoformat(slot).strftime("%d.%m в %H:%M")
            await bot.send_message(chat_id, f"Напоминаю: завтра запись, {SERVICES[key][0]}, {when}.")
            db.execute("UPDATE bookings SET reminded=1 WHERE id=?", (bid,))
        db.commit()
        await asyncio.sleep(60)


async def main():
    bot = Bot(TOKEN)
    asyncio.create_task(reminders(bot))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
