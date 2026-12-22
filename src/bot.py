import os

import telebot
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler

from src.handlers.start import register_handlers as register_start_handlers
from src.handlers.habits import register_handlers as register_habit_handlers
from src.handlers.quests import register_handlers as register_quest_handlers
from src.handlers.shop import register_handlers as register_shop_handlers
from src.handlers.revival import register_handlers as register_revival_handlers
from src.handlers.habit_creation import (
    register_handlers as register_habit_creation_handlers,
)
from src.handlers.quest_creation import (
    register_handlers as register_quest_creation_handlers,
)

from src.services.reminders import send_habit_reminders


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env")

bot = telebot.TeleBot(BOT_TOKEN)


register_revival_handlers(bot)
register_start_handlers(bot)
register_habit_handlers(bot)
register_quest_handlers(bot)
register_shop_handlers(bot)
register_habit_creation_handlers(bot)
register_quest_creation_handlers(bot)


if __name__ == "__main__":
    scheduler = BackgroundScheduler()

    scheduler.add_job(
        send_habit_reminders,
        args=[bot],
        trigger="cron",
        hour=12,
        minute=0,
        id="daily_habit_reminders",
        replace_existing=True,
    )

    scheduler.start()

    print("Habit RPG bot is running...")
    bot.infinity_polling()
