
import os
from datetime import datetime

import telebot
from telebot import types
from dotenv import load_dotenv

from src.database.database import (
    create_user,
    get_user_by_telegram_id,
    create_habit,
    update_user,
    update_habit,
    create_habit_history,
    update_quest,
    delete_habit
)
from src.database.mapper import load_user_by_telegram_id
from src.game import complete_habit
from src.habit import Habit


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env")

bot = telebot.TeleBot(BOT_TOKEN)


def create_main_menu():
    """Создаёт главное меню бота."""
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    profile_button = types.KeyboardButton("👤 Профиль")
    habits_button = types.KeyboardButton("📋 Привычки")
    quests_button = types.KeyboardButton("⚔️ Квесты")
    shop_button = types.KeyboardButton("🛒 Магазин")
    add_habit_button = types.KeyboardButton("➕ Добавить привычку")

    keyboard.add(
        profile_button,
        habits_button,
        quests_button,
        shop_button,
        add_habit_button
    )

    return keyboard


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
        f"👤 **{user.name}**\n\n"
        f"⭐ Уровень: {user.level}\n"
        f"✨ Опыт: {user.xp}/{required_xp}\n"
        f"❤️ Здоровье: {user.health}/100\n"
        f"🪙 Золото: {user.gold}"
    )

    bot.send_message(
        message.chat.id,
        text,
        parse_mode="Markdown"
    )


def get_habit_status(habit):
    """Возвращает статус привычки и возможность её выполнить."""
    if habit.frequency == "по выбранным дням":
        if datetime.now().weekday() not in (habit.days or []):
            return "💤 Сегодня не запланирована", False

    if not habit.can_complete():
        return "✅ Выполнена", False

    return "⏳ Ожидает выполнения", True


def send_habits_list(chat_id, user):
    """Отправляет список привычек с кнопками выполнения и удаления."""
    if not user.habits:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(types.KeyboardButton("➕ Добавить привычку"))
        markup.add(types.KeyboardButton("⬅️ Главное меню"))

        bot.send_message(
            chat_id,
            "📋 У тебя пока нет привычек.\n"
            "Нажми кнопку ниже, чтобы создать первую!",
            reply_markup=markup
        )
        return

    text = "📋 Твои привычки:\n\n"
    markup = types.InlineKeyboardMarkup()

    for index, habit in enumerate(user.habits, start=1):
        status, can_complete = get_habit_status(habit)

        text += (
            f"{index}. {habit.name}\n"
            f"   🎯 Сложность: {habit.difficulty}\n"
            f"   📂 Категория: {habit.category}\n"
            f"   🔄 Частота: {habit.frequency}\n"
            f"   Тип: {habit.habit_type}\n"
            f"   Статус: {status}\n\n"
        )

        if can_complete:
            markup.add(
                types.InlineKeyboardButton(
                    text=f"✅ Выполнить: {habit.name}",
                    callback_data=f"complete_habit:{habit.id}"
                )
            )

        markup.add(
            types.InlineKeyboardButton(
                text=f"🗑️ Удалить: {habit.name}",
                callback_data=f"delete_habit:{habit.id}"
            )
        )

    bot.send_message(
        chat_id,
        text,
        reply_markup=markup
    )


@bot.message_handler(
    func=lambda message: message.text == "📋 Привычки"
)
def habits(message):
    user = load_user_by_telegram_id(message.from_user.id)

    if user is None:
        bot.send_message(
            message.chat.id,
            "Персонаж не найден. Напиши /start."
        )
        return

    send_habits_list(message.chat.id, user)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("delete_habit:")
)
def delete_habit_callback(call):
    habit_id = int(call.data.split(":")[1])

    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    habit = next(
        (habit for habit in user.habits if habit.id == habit_id),
        None
    )

    if habit is None:
        bot.answer_callback_query(
            call.id,
            "Привычка не найдена!",
            show_alert=True
        )
        return

    markup = types.InlineKeyboardMarkup()

    confirm_button = types.InlineKeyboardButton(
        text="✅ Да, удалить",
        callback_data=f"confirm_delete:{habit_id}"
    )

    cancel_button = types.InlineKeyboardButton(
        text="❌ Отмена",
        callback_data="cancel_delete"
    )

    markup.add(confirm_button, cancel_button)

    bot.answer_callback_query(call.id)

    bot.send_message(
        call.message.chat.id,
        f"⚠️ Ты действительно хочешь удалить привычку «{habit.name}»?",
        reply_markup=markup
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("confirm_delete:")
)
def confirm_delete_habit(call):
    habit_id = int(call.data.split(":")[1])

    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    habit = next(
        (habit for habit in user.habits if habit.id == habit_id),
        None
    )

    if habit is None:
        bot.answer_callback_query(
            call.id,
            "Привычка уже удалена!",
            show_alert=True
        )
        return

    habit_name = habit.name

    delete_habit(habit_id)

    bot.answer_callback_query(
        call.id,
        "Привычка удалена!"
    )

    bot.edit_message_text(
        f"🗑️ Привычка «{habit_name}» удалена.",
        call.message.chat.id,
        call.message.message_id
    )

    updated_user = load_user_by_telegram_id(call.from_user.id)

    if updated_user is not None:
        send_habits_list(call.message.chat.id, updated_user)


@bot.callback_query_handler(
    func=lambda call: call.data == "cancel_delete"
)
def cancel_delete_habit(call):
    bot.answer_callback_query(
        call.id,
        "Удаление отменено."
    )

    bot.edit_message_text(
        "❌ Удаление привычки отменено.",
        call.message.chat.id,
        call.message.message_id
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("complete_habit:")
)
def complete_habit_callback(call):
    habit_id = int(call.data.split(":")[1])

    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    habit = next(
        (habit for habit in user.habits if habit.id == habit_id),
        None
    )

    if habit is None:
        bot.answer_callback_query(
            call.id,
            "Привычка не найдена!",
            show_alert=True
        )
        return

    xp_earned = complete_habit(user, habit, user.quests)

    if xp_earned is False:
        bot.answer_callback_query(
            call.id,
            "Эту привычку сейчас выполнить нельзя!",
            show_alert=True
        )
        return

    update_user(
        user.id,
        level=user.level,
        xp=user.xp,
        gold=user.gold,
        health=user.health
    )

    update_habit(
        habit.id,
        last_completed=habit.last_completed
    )

    create_habit_history(
        habit.id,
        habit.last_completed,
        "completed",
        xp_earned=xp_earned
    )

    for quest in user.quests:
        update_quest(
            quest.id,
            progress=quest.progress,
            xp_accumulated=quest.xp_accumulated,
            is_completed=quest.is_completed
        )

    bot.answer_callback_query(
        call.id,
        "Привычка выполнена! 🎉"
    )

    bot.send_message(
        call.message.chat.id,
        f"🎉 Привычка «{habit.name}» выполнена!\n"
        f"✨ Получено опыта: {xp_earned}\n"
        f"⭐ Уровень: {user.level}\n"
        f"🪙 Золото: {user.gold}"
    )


@bot.message_handler(
    func=lambda message: message.text == "⚔️ Квесты"
)
def quests(message):
    bot.send_message(
        message.chat.id,
        "Раздел квестов скоро появится!"
    )


@bot.message_handler(
    func=lambda message: message.text == "🛒 Магазин"
)
def shop(message):
    bot.send_message(
        message.chat.id,
        "Магазин скоро появится!"
    )


@bot.message_handler(
    func=lambda message: message.text == "➕ Добавить привычку"
)
def add_habit_start(message):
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
    name = message.text.strip()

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

    difficulty = difficulties.get(message.text.strip())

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

    category = categories.get(message.text.strip())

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

    frequency = frequencies.get(message.text.strip())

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

    except ValueError:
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

    habit_type = habit_types.get(message.text.strip())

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
        f"🎉 Привычка «{name}» успешно создана!",
        reply_markup=create_main_menu()
    )


if __name__ == "__main__":
    print("Habit RPG bot is running...")
    bot.infinity_polling()
