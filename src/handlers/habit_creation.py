from src.database.database import (
    create_habit,
    get_user_by_telegram_id
)
from src.database.mapper import load_user_by_telegram_id
from src.habit import Habit

from .keyboards import create_main_menu
from .habits import send_habits_list
from .revival import send_death_screen


def register_handlers(bot):

    @bot.message_handler(
        func=lambda message: message.text == "➕ Добавить привычку"
    )
    def add_habit_start(message):
        user = load_user_by_telegram_id(message.from_user.id)

        if user is None:
            return

        if not user.is_alive():
            send_death_screen(bot, message.chat.id, user)
            return

        bot.send_message(
            message.chat.id,
            "➕ Создание привычки\n\n"
            "Введи название привычки:"
        )

        bot.register_next_step_handler(
            message,
            process_habit_name
        )

    @bot.message_handler(
        func=lambda message: message.text == "⬅️ Главное меню"
    )
    def back_to_menu(message):
        bot.send_message(
            message.chat.id,
            "🏠 Главное меню",
            reply_markup=create_main_menu()
        )

    def process_habit_name(message):
        name = (message.text or "").strip()

        if not name:
            bot.send_message(
                message.chat.id,
                "Название не может быть пустым. Попробуй ещё раз:"
            )

            bot.register_next_step_handler(
                message,
                process_habit_name
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери сложность:\n"
            "1. Лёгкая\n"
            "2. Средняя\n"
            "3. Тяжёлая"
        )

        bot.register_next_step_handler(
            message,
            process_habit_difficulty,
            name
        )

    def process_habit_difficulty(message, name):
        difficulties = {
            "1": "легкий",
            "2": "средний",
            "3": "тяжелый"
        }

        difficulty = difficulties.get((message.text or "").strip())

        if difficulty is None:
            bot.send_message(
                message.chat.id,
                "❌ Неверный выбор. Введи:\n"
                "1 — Лёгкая\n"
                "2 — Средняя\n"
                "3 — Тяжёлая"
            )

            bot.register_next_step_handler(
                message,
                process_habit_difficulty,
                name
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери категорию:\n"
            "1. Работа\n"
            "2. Учёба\n"
            "3. Спорт\n"
            "4. Творчество\n"
            "5. Разум"
        )

        bot.register_next_step_handler(
            message,
            process_habit_category,
            name,
            difficulty
        )

    def process_habit_category(message, name, difficulty):
        categories = {
            "1": "работа",
            "2": "учеба",
            "3": "спорт",
            "4": "творчество",
            "5": "разум"
        }

        category = categories.get((message.text or "").strip())

        if category is None:
            bot.send_message(
                message.chat.id,
                "❌ Неверный выбор. Введи число от 1 до 5."
            )

            bot.register_next_step_handler(
                message,
                process_habit_category,
                name,
                difficulty
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери частоту:\n"
            "1. Ежедневно\n"
            "2. Еженедельно\n"
            "3. По выбранным дням"
        )

        bot.register_next_step_handler(
            message,
            process_habit_frequency,
            name,
            difficulty,
            category
        )

    def process_habit_frequency(message, name, difficulty, category):
        frequencies = {
            "1": "ежедневно",
            "2": "еженедельно",
            "3": "по выбранным дням"
        }

        frequency = frequencies.get((message.text or "").strip())

        if frequency is None:
            bot.send_message(
                message.chat.id,
                "❌ Неверный выбор. Введи число от 1 до 3."
            )

            bot.register_next_step_handler(
                message,
                process_habit_frequency,
                name,
                difficulty,
                category
            )
            return

        if frequency == "по выбранным дням":
            bot.send_message(
                message.chat.id,
                "Выбери дни недели через запятую:\n\n"
                "0 — Понедельник\n"
                "1 — Вторник\n"
                "2 — Среда\n"
                "3 — Четверг\n"
                "4 — Пятница\n"
                "5 — Суббота\n"
                "6 — Воскресенье\n\n"
                "Например: 0, 2, 4"
            )

            bot.register_next_step_handler(
                message,
                process_habit_days,
                name,
                difficulty,
                category,
                frequency
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери тип привычки:\n"
            "1. Полезная\n"
            "2. Плохая"
        )

        bot.register_next_step_handler(
            message,
            process_habit_type,
            name,
            difficulty,
            category,
            frequency,
            None
        )

    def process_habit_days(message, name, difficulty, category, frequency):
        try:
            days = [
                int(day.strip())
                for day in message.text.split(",")
            ]

            if not days or any(day < 0 or day > 6 for day in days):
                raise ValueError

            if len(days) != len(set(days)):
                raise ValueError

        except (ValueError, AttributeError):
            bot.send_message(
                message.chat.id,
                "❌ Неверный формат!\n"
                "Введи уникальные числа от 0 до 6 через запятую.\n"
                "Например: 0, 2, 4"
            )

            bot.register_next_step_handler(
                message,
                process_habit_days,
                name,
                difficulty,
                category,
                frequency
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери тип привычки:\n"
            "1. Полезная\n"
            "2. Плохая"
        )

        bot.register_next_step_handler(
            message,
            process_habit_type,
            name,
            difficulty,
            category,
            frequency,
            days
        )

    def process_habit_type(
        message,
        name,
        difficulty,
        category,
        frequency,
        days
    ):
        habit_types = {
            "1": "полезная",
            "2": "плохая"
        }

        habit_type = habit_types.get((message.text or "").strip())

        if habit_type is None:
            bot.send_message(
                message.chat.id,
                "❌ Неверный выбор.\n"
                "1 — Полезная\n"
                "2 — Плохая"
            )

            bot.register_next_step_handler(
                message,
                process_habit_type,
                name,
                difficulty,
                category,
                frequency,
                days
            )
            return

        habit = Habit(
            name=name,
            difficulty=difficulty,
            category=category,
            frequency=frequency,
            habit_type=habit_type,
            days=days
        )

        user_model = get_user_by_telegram_id(message.from_user.id)

        if user_model is None:
            bot.send_message(
                message.chat.id,
                "Персонаж не найден. Напиши /start."
            )
            return

        create_habit(user_model.id, habit)

        bot.send_message(
            message.chat.id,
            f"🎉 Привычка «{name}» успешно создана!"
        )

        user = load_user_by_telegram_id(message.from_user.id)

        if user is not None:
            send_habits_list(bot, message.chat.id, user)