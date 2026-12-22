from telebot import types


def create_main_menu():
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    profile_button = types.KeyboardButton("👤 Профиль")
    habits_button = types.KeyboardButton("📋 Привычки")
    quests_button = types.KeyboardButton("⚔️ Квесты")
    shop_button = types.KeyboardButton("🛒 Магазин")

    keyboard.add(
        profile_button,
        habits_button,
        quests_button,
        shop_button
    )

    return keyboard


def create_habits_menu():
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.add(
        types.KeyboardButton("➕ Добавить привычку"),
        types.KeyboardButton("⬅️ Главное меню")
    )

    return keyboard


def create_quests_menu():
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.add(
        types.KeyboardButton("➕ Создать квест"),
        types.KeyboardButton("⬅️ Главное меню")
    )

    return keyboard