from src.quest import Quest

from src.database.database import (
    create_quest,
    get_user_by_telegram_id
)

from .keyboards import create_quests_menu


def register_handlers(bot):

    @bot.message_handler(
        func=lambda message: message.text == "➕ Создать квест"
    )
    def add_quest_start(message):
        bot.send_message(
            message.chat.id,
            "⚔️ Создание квеста\n\n"
            "Введи название квеста:"
        )

        bot.register_next_step_handler(
            message,
            process_quest_name
        )

    def process_quest_name(message):
        name = (message.text or "").strip()

        if not name:
            bot.send_message(
                message.chat.id,
                "❌ Название не может быть пустым. Попробуй ещё раз:"
            )

            bot.register_next_step_handler(
                message,
                process_quest_name
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери категорию квеста:\n"
            "1. Работа\n"
            "2. Учёба\n"
            "3. Спорт\n"
            "4. Творчество\n"
            "5. Разум\n"
            "6. Любая"
        )

        bot.register_next_step_handler(
            message,
            process_quest_category,
            name
        )

    def process_quest_category(message, name):
        categories = {
            "1": "работа",
            "2": "учеба",
            "3": "спорт",
            "4": "творчество",
            "5": "разум",
            "6": "любая"
        }

        category = categories.get((message.text or "").strip())

        if category is None:
            bot.send_message(
                message.chat.id,
                "❌ Неверный выбор. Введи число от 1 до 6."
            )

            bot.register_next_step_handler(
                message,
                process_quest_category,
                name
            )
            return

        bot.send_message(
            message.chat.id,
            "Выбери продолжительность квеста:\n"
            "1. Короткий — 5 выполнений\n"
            "2. Средний — 10 выполнений\n"
            "3. Длинный — 20 выполнений"
        )

        bot.register_next_step_handler(
            message,
            process_quest_duration,
            name,
            category
        )

    def process_quest_duration(message, name, category):
        durations = {
            "1": "короткий",
            "2": "средний",
            "3": "длинный"
        }

        duration = durations.get((message.text or "").strip())

        if duration is None:
            bot.send_message(
                message.chat.id,
                "❌ Неверный выбор. Введи число от 1 до 3."
            )

            bot.register_next_step_handler(
                message,
                process_quest_duration,
                name,
                category
            )
            return

        quest = Quest(
            name=name,
            category=category,
            duration=duration
        )

        user_model = get_user_by_telegram_id(
            message.from_user.id
        )

        if user_model is None:
            bot.send_message(
                message.chat.id,
                "Персонаж не найден. Напиши /start."
            )
            return

        create_quest(user_model.id, quest)

        bot.send_message(
            message.chat.id,
            f"🎉 Квест «{quest.name}» успешно создан!\n\n"
            f"📂 Категория: {quest.category}\n"
            f"🎯 Цель: {quest.target} выполнений\n"
            f"🪙 Награда: {quest.reward} золота",
            reply_markup=create_quests_menu()
        )