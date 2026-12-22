from src.database.database import (
    create_user,
    get_user_by_telegram_id
)
from src.database.mapper import load_user_by_telegram_id

from .keyboards import create_main_menu


def register_handlers(bot):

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

            text = (
                f"Привет, {name}! 🎮\n"
                "Твой персонаж успешно создан!"
            )
        else:
            text = "С возвращением в Habit RPG! 🎮"

        bot.send_message(
            message.chat.id,
            text,
            reply_markup=create_main_menu()
        )

    @bot.message_handler(
        func=lambda message: message.text == "👤 Профиль"
    )
    def profile(message):
        user = load_user_by_telegram_id(message.from_user.id)

        if user is None:
            bot.send_message(
                message.chat.id,
                "Персонаж не найден. Напиши /start."
            )
            return

        required_xp = user.get_required_xp()

        text = (
            f"👤 {user.name}\n\n"
            f"⭐ Уровень: {user.level}\n"
            f"✨ Опыт: {user.xp}/{required_xp}\n"
            f"❤️ Здоровье: {user.health}/100\n"
            f"🪙 Золото: {user.gold}"
        )

        bot.send_message(
            message.chat.id,
            text
        )