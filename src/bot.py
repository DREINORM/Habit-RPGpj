
import os

import telebot
from dotenv import load_dotenv

from src.database.database import create_user, get_user_by_telegram_id

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env")

bot = telebot.TeleBot(BOT_TOKEN)


@bot.message_handler(commands=["start"])
def start(message):
    telegram_id = message.from_user.id

    user = get_user_by_telegram_id(telegram_id)

    if user is None:
        name = (
            message.from_user.first_name
            or message.from_user.username
            or "Игрок"
        )

        create_user(name, telegram_id)

        bot.send_message(
            message.chat.id,
            f"Привет, {name}! Добро пожаловать в Habit RPG!\n"
            "Твой персонаж успешно создан. 🎮"
        )
    else:
        bot.send_message(
            message.chat.id,
            "С возвращением в Habit RPG! 🎮"
        )


if __name__ == "__main__":
    print("Habit RPG bot is running...")
    bot.infinity_polling()
