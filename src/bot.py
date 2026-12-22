
import os
from datetime import datetime, time
from apscheduler.schedulers.background import BackgroundScheduler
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
    delete_habit,
    create_quest,
    delete_quest,
    get_all_telegram_ids,
)
from src.database.mapper import load_user_by_telegram_id
from src.game import complete_habit
from src.habit import Habit
from src.quest import Quest
from src.shop import SHOP_ITEMS, buy_item, show_items


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env")

bot = telebot.TeleBot(BOT_TOKEN)

# =========================
# ВОСКРЕШЕНИЕ ПЕРСОНАЖА
# =========================

REVIVAL_QUEST_NAME = "__SYSTEM_REVIVAL_QUEST__"
REVIVAL_TARGET = 3

REVIVAL_TASKS = [
    "💧 Этап 1/3. Восстановление сил\n\n"
    "Выпей стакан воды и немного передохни.",

    "🏃 Этап 2/3. Возвращение энергии\n\n"
    "Сделай небольшую разминку или 10 приседаний.",

    "🧠 Этап 3/3. Возвращение к цели\n\n"
    "Составь план хотя бы из одного полезного дела на сегодня."
]


def send_revival_stage(chat_id, quest):
    """Показывает текущее испытание воскрешения."""

    if quest.progress >= REVIVAL_TARGET:
        return

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            text="✅ Я выполнил испытание",
            callback_data=f"revive:{quest.progress}"
        )
    )

    bot.send_message(
        chat_id,
        REVIVAL_TASKS[quest.progress],
        reply_markup=markup
    )

def get_revival_quest(user):
    """Находит специальный квест воскрешения."""
    return next(
        (
            quest for quest in user.quests
            if quest.name == REVIVAL_QUEST_NAME
        ),
        None
    )


def ensure_revival_quest(user):
    """Создаёт квест воскрешения, если его ещё нет."""
    quest = get_revival_quest(user)

    if quest is not None:
        return quest

    quest = Quest(
        name=REVIVAL_QUEST_NAME,
        category="любая",
        duration="короткий"
    )

    quest.target = REVIVAL_TARGET

    quest_id = create_quest(user.id, quest)

    if quest_id is None:
        return None

    quest.id = quest_id
    return quest


def send_death_screen(chat_id, user):
    """Показывает экран смерти и квест воскрешения."""
    quest = ensure_revival_quest(user)

    if quest is None:
        bot.send_message(
            chat_id,
            "Не удалось создать квест воскрешения. Попробуй позже."
        )
        return

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            text="☠️ Испытание воскрешения",
            callback_data="revival_start"
        )
    )

    bot.send_message(
        chat_id,
        "💀 **Твой персонаж погиб!**\n\n"
        "❤️ Здоровье: 0/100\n\n"
        "Но это ещё не конец.\n"
        "Чтобы вернуться в мир живых, тебе предстоит "
        "пройти три этапа испытания.\n\n"
        f"⚔️ Прогресс: {quest.progress}/{REVIVAL_TARGET}",
        parse_mode="Markdown",
        reply_markup=markup
    )
@bot.callback_query_handler(
    func=lambda call: call.data == "revival_start"
)
def revival_start_callback(call):
    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    if user.is_alive():
        bot.answer_callback_query(
            call.id,
            "Твой персонаж уже жив!"
        )
        return

    quest = ensure_revival_quest(user)

    if quest is None:
        bot.answer_callback_query(
            call.id,
            "Не удалось загрузить испытание.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)
    send_revival_stage(call.message.chat.id, quest)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("revive:")
)
def revival_progress_callback(call):
    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    if user.is_alive():
        bot.answer_callback_query(
            call.id,
            "Ты уже воскрес!"
        )
        return

    quest = get_revival_quest(user)

    if quest is None:
        bot.answer_callback_query(
            call.id,
            "Квест воскрешения не найден.",
            show_alert=True
        )
        return

    try:
        stage = int(call.data.split(":")[1])
    except (ValueError, IndexError):
        bot.answer_callback_query(
            call.id,
            "Некорректный этап.",
            show_alert=True
        )
        return

    # Защита от повторного нажатия старой кнопки
    if stage != quest.progress:
        bot.answer_callback_query(
            call.id,
            "Этот этап уже пройден или недоступен.",
            show_alert=True
        )
        return

    quest.progress += 1

    if quest.progress >= REVIVAL_TARGET:
        quest.is_completed = True

        update_quest(
            quest.id,
            progress=quest.progress,
            is_completed=True
        )

        user.health = 30

        update_user(
            user.id,
            health=user.health
        )

        bot.answer_callback_query(
            call.id,
            "Испытание пройдено!"
        )

        bot.send_message(
            call.message.chat.id,
            "✨ **ВОСКРЕШЕНИЕ!**\n\n"
            "Ты преодолел все испытания и вернулся в мир живых!\n\n"
            "❤️ Здоровье: 30/100\n"
            "⚔️ Приключение продолжается!",
            parse_mode="Markdown",
            reply_markup=create_main_menu()
        )

        return

    update_quest(
        quest.id,
        progress=quest.progress
    )

    bot.answer_callback_query(
        call.id,
        "Этап пройден!"
    )

    bot.send_message(
        call.message.chat.id,
        f"✅ Испытание пройдено!\n"
        f"Прогресс: {quest.progress}/{REVIVAL_TARGET}"
    )

    send_revival_stage(call.message.chat.id, quest)   
# =========================
# КЛАВИАТУРЫ
# =========================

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

    keyboard.add(
        profile_button,
        habits_button,
        quests_button,
        shop_button
    )

    return keyboard


def create_habits_menu():
    """Создаёт клавиатуру раздела привычек."""
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.add(
        types.KeyboardButton("➕ Добавить привычку"),
        types.KeyboardButton("⬅️ Главное меню")
    )

    return keyboard


def create_quests_menu():
    """Создаёт клавиатуру раздела квестов."""
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.add(
        types.KeyboardButton("➕ Создать квест"),
        types.KeyboardButton("⬅️ Главное меню")
    )

    return keyboard


# =========================
# СТАРТ И ПРОФИЛЬ
# =========================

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


# =========================
# ПРИВЫЧКИ
# =========================

def get_habit_status(habit):
    """Возвращает статус привычки и возможность её выполнить."""
    if habit.frequency == "по выбранным дням":
        if datetime.now().weekday() not in (habit.days or []):
            return "💤 Сегодня не запланирована", False

    if not habit.can_complete():
        return "✅ Выполнена", False

    return "⏳ Ожидает выполнения", True

def send_habit_reminders():
    """Отправляет пользователям напоминания о невыполненных привычках."""

    for telegram_id in get_all_telegram_ids():
        user = load_user_by_telegram_id(telegram_id)

        if user is None:
            continue

        pending_habits = [
            habit for habit in user.habits
            if habit.can_complete()
        ]

        if not pending_habits:
            continue

        habits_text = "\n".join(
            f"• {habit.name}"
            for habit in pending_habits
        )

        bot.send_message(
            telegram_id,
            "⏰ Напоминание о привычках!\n\n"
            f"{habits_text}\n\n"
            "Не забудь выполнить их сегодня 💪"
        )

def send_habits_list(chat_id, user):
    """Отправляет список привычек и меню управления ими."""
    if not user.habits:
        bot.send_message(
            chat_id,
            "📋 У тебя пока нет привычек.\n"
            "Нажми кнопку ниже, чтобы создать первую!",
            reply_markup=create_habits_menu()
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

    bot.send_message(
        chat_id,
        "Управление привычками:",
        reply_markup=create_habits_menu()
    )

def check_habit_penalties(user):
    total_damage = 0

    for habit in user.habits:
        old_missed_history = set(habit.missed_history)

        damage = habit.calculate_penalty(user)
        total_damage += damage

        new_missed_dates = [
            missed_date
            for missed_date in habit.missed_history
            if missed_date not in old_missed_history
        ]

        # Сохраняем дату последней проверки
        update_habit(
            habit.id,
            last_missed_check=datetime.combine(
                habit.last_missed_check,
                time.min
            )
        )

        # Сохраняем каждый новый пропуск в историю
        for missed_date in new_missed_dates:
            if isinstance(missed_date, tuple):
                # Для еженедельной привычки используем воскресенье
                year, week = missed_date
                date_value = datetime.fromisocalendar(
                    year, week, 7
                )
            else:
                date_value = datetime.combine(
                    missed_date,
                    time.min
                )

            create_habit_history(
                habit.id,
                date_value,
                "missed",
                penalty=(
                    5 if habit.difficulty == "легкий"
                    else 10 if habit.difficulty == "средний"
                    else 20
                )
            )

    if total_damage > 0:
        update_user(
            user.id,
            health=user.health
        )

    return total_damage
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

    if not user.is_alive():
        send_death_screen(message.chat.id, user)
        return

    damage = check_habit_penalties(user)

    if damage > 0:
        bot.send_message(
            message.chat.id,
            f"⚠️ Ты пропустил запланированные привычки!\n"
            f"💔 Получено урона: {damage} HP\n"
            f"❤️ Осталось здоровья: {user.health}/100"
        )

    # Если штраф убил персонажа — запускаем воскрешение
    if not user.is_alive():
        send_death_screen(message.chat.id, user)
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
    if not user.is_alive():
        bot.answer_callback_query(
            call.id,
            "Ты погиб! Сначала пройди испытание воскрешения.",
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


# =========================
# КВЕСТЫ
# =========================



def send_quests_list(chat_id, user):
    """Отправляет список обычных квестов пользователя."""

    visible_quests = [
        quest for quest in user.quests
        if quest.name != REVIVAL_QUEST_NAME
    ]

    if not visible_quests:
        bot.send_message(
            chat_id,
            "⚔️ У тебя пока нет квестов.\n"
            "Нажми кнопку ниже, чтобы создать первый!",
            reply_markup=create_quests_menu()
        )
        return

    text = "⚔️ **Твои квесты:**\n\n"
    markup = types.InlineKeyboardMarkup()

    for index, quest in enumerate(visible_quests, start=1):
        percent = quest.get_progress_percent()

        filled = round(percent / 10)
        progress_bar = "🟩" * filled + "⬜" * (10 - filled)

        status = "✅ Выполнен" if quest.is_completed else "⏳ В процессе"

        text += (
            f"{index}. **{quest.name}**\n"
            f"   {progress_bar} {percent}%\n"
            f"   🎯 Прогресс: {quest.progress}/{quest.target}\n"
            f"   📂 Категория: {quest.category}\n"
            f"   🪙 Награда: {quest.reward} золота\n"
            f"   Статус: {status}\n\n"
        )

        markup.add(
            types.InlineKeyboardButton(
                text=f"🗑️ Удалить: {quest.name}",
                callback_data=f"delete_quest:{quest.id}"
            )
        )

    bot.send_message(
        chat_id,
        text,
        parse_mode="Markdown",
        reply_markup=markup
    )

    bot.send_message(
        chat_id,
        "Управление квестами:",
        reply_markup=create_quests_menu()
    )



@bot.message_handler(
    func=lambda message: message.text == "⚔️ Квесты"
)
def quests(message):
    user = load_user_by_telegram_id(message.from_user.id)

    if user is None:
        bot.send_message(
            message.chat.id,
            "Персонаж не найден. Напиши /start."
        )
        return
    if not user.is_alive():
        send_death_screen(message.chat.id, user)
        return
    send_quests_list(message.chat.id, user)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("delete_quest:")
)
def delete_quest_callback(call):
    quest_id = int(call.data.split(":")[1])

    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    quest = next(
        (quest for quest in user.quests if quest.id == quest_id),
        None
    )

    if quest is None:
        bot.answer_callback_query(
            call.id,
            "Квест не найден!",
            show_alert=True
        )
        return

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            text="✅ Да, удалить",
            callback_data=f"confirm_delete_quest:{quest_id}"
        ),
        types.InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="cancel_delete_quest"
        )
    )

    bot.answer_callback_query(call.id)

    bot.send_message(
        call.message.chat.id,
        f"⚠️ Ты действительно хочешь удалить квест «{quest.name}»?",
        reply_markup=markup
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("confirm_delete_quest:")
)
def confirm_delete_quest_callback(call):
    quest_id = int(call.data.split(":")[1])

    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return

    quest = next(
        (quest for quest in user.quests if quest.id == quest_id),
        None
    )

    if quest is None:
        bot.answer_callback_query(
            call.id,
            "Квест уже удалён!",
            show_alert=True
        )
        return

    quest_name = quest.name

    delete_quest(quest_id)

    bot.answer_callback_query(
        call.id,
        "Квест удалён!"
    )

    bot.edit_message_text(
        f"🗑️ Квест «{quest_name}» удалён.",
        call.message.chat.id,
        call.message.message_id
    )

    updated_user = load_user_by_telegram_id(call.from_user.id)

    if updated_user is not None:
        send_quests_list(call.message.chat.id, updated_user)


@bot.callback_query_handler(
    func=lambda call: call.data == "cancel_delete_quest"
)
def cancel_delete_quest_callback(call):
    bot.answer_callback_query(
        call.id,
        "Удаление отменено."
    )

    bot.edit_message_text(
        "❌ Удаление квеста отменено.",
        call.message.chat.id,
        call.message.message_id
    )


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


# =========================
# МАГАЗИН
# =========================


def send_shop(chat_id):
    """Отображает товары магазина."""

    text = "🛒 **Магазин Habit RPG**\n\n"

    markup = types.InlineKeyboardMarkup()

    for index, (name, item) in enumerate(SHOP_ITEMS.items()):
        price = item["price"]

        if item["effect"] == "heal":
            description = f"❤️ Восстанавливает {item['value']} HP"
        else:
            description = f"✨ Даёт {item['value']} XP"

        text += (
            f"**{name}**\n"
            f"{description}\n"
            f"🪙 Цена: {price} золота\n\n"
        )

        markup.add(
            types.InlineKeyboardButton(
                text=f"Купить: {name}",
                callback_data=f"shop_buy:{index}"
            )
        )

    bot.send_message(
        chat_id,
        text,
        parse_mode="Markdown",
        reply_markup=markup
    )


@bot.message_handler(
    func=lambda message: message.text == "🛒 Магазин"
)
def shop(message):
    user = load_user_by_telegram_id(message.from_user.id)

    if user is None:
        bot.send_message(
            message.chat.id,
            "Персонаж не найден. Напиши /start."
        )
        return
    if not user.is_alive():
        send_death_screen(message.chat.id, user)
        return
    
    send_shop(message.chat.id)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("shop_buy:")
)
def shop_buy(call):
    user = load_user_by_telegram_id(call.from_user.id)

    if user is None:
        bot.answer_callback_query(
            call.id,
            "Персонаж не найден!",
            show_alert=True
        )
        return
    if not user.is_alive():
        bot.answer_callback_query(
            call.id,
            "Мёртвый персонаж не может пользоваться магазином!",
            show_alert=True
        )
        return
    try:
        index = int(call.data.split(":")[1])
        item_names = list(SHOP_ITEMS.keys())
        item_name = item_names[index]
    except (ValueError, IndexError):
        bot.answer_callback_query(
            call.id,
            "Некорректный товар!",
            show_alert=True
        )
        return

    item = SHOP_ITEMS[item_name]

    # Проверяем возможность лечения
    if item["effect"] == "heal":
        if user.health <= 0:
            bot.answer_callback_query(
                call.id,
                "Мёртвого персонажа нельзя лечить!",
                show_alert=True
            )
            return

        if user.health >= 100:
            bot.answer_callback_query(
                call.id,
                "У тебя уже полное здоровье!",
                show_alert=True
            )
            return

    # Проверяем количество золота
    if user.gold < item["price"]:
        bot.answer_callback_query(
            call.id,
            "Недостаточно золота!",
            show_alert=True
        )
        return

    # Покупаем товар
    if buy_item(user, item_name):
        update_user(
            user.id,
            level=user.level,
            xp=user.xp,
            gold=user.gold,
            health=user.health
        )

        bot.answer_callback_query(
            call.id,
            "Покупка успешна!"
        )

        bot.send_message(
            call.message.chat.id,
            f"✅ Ты приобрёл: {item_name}\n\n"
            f"❤️ Здоровье: {user.health}/100\n"
            f"✨ Уровень: {user.level}\n"
            f"Опыт: {user.xp}\n"
            f"🪙 Золото: {user.gold}"
        )
    else:
        bot.answer_callback_query(
            call.id,
            "Не удалось совершить покупку!",
            show_alert=True
        )


# =========================
# СОЗДАНИЕ ПРИВЫЧЕК
# =========================

@bot.message_handler(
    func=lambda message: message.text == "➕ Добавить привычку"
)
def add_habit_start(message):
    user = load_user_by_telegram_id(message.from_user.id)

    if user is None:
        return

    if not user.is_alive():
        send_death_screen(message.chat.id, user)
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
        send_habits_list(message.chat.id, user)


# =========================
# ЗАПУСК
# =========================

if __name__ == "__main__":
    scheduler = BackgroundScheduler()

    scheduler.add_job(
        send_habit_reminders,
        trigger="cron",
        hour=12,
        minute=0,
        id="daily_habit_reminders",
        replace_existing=True
    )

    scheduler.start()

    print("Habit RPG bot is running...")
    bot.infinity_polling()