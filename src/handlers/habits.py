from datetime import datetime, time

from telebot import types

from src.database.database import (
    update_user,
    update_habit,
    create_habit_history,
    update_quest,
    delete_habit
)
from src.database.mapper import load_user_by_telegram_id
from src.game import complete_habit
from src.weather import get_sport_tip

from .keyboards import create_habits_menu
from .revival import send_death_screen


def get_habit_status(habit):
    if habit.frequency == "по выбранным дням":
        if datetime.now().weekday() not in (habit.days or []):
            return "💤 Сегодня не запланирована", False

    if not habit.can_complete():
        return "✅ Выполнена", False

    return "⏳ Ожидает выполнения", True


def send_habits_list(bot, chat_id, user):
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

    if any(habit.category == "спорт" for habit in user.habits):
        text += get_sport_tip()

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

        update_habit(
            habit.id,
            last_missed_check=datetime.combine(
                habit.last_missed_check,
                time.min
            )
        )

        for missed_date in new_missed_dates:
            if isinstance(missed_date, tuple):
                year, week = missed_date
                date_value = datetime.fromisocalendar(
                    year,
                    week,
                    7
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


def register_handlers(bot):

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
            send_death_screen(bot, message.chat.id, user)
            return

        damage = check_habit_penalties(user)

        if damage > 0:
            bot.send_message(
                message.chat.id,
                f"⚠️ Ты пропустил запланированные привычки!\n"
                f"💔 Получено урона: {damage} HP\n"
                f"❤️ Осталось здоровья: {user.health}/100"
            )

        if not user.is_alive():
            send_death_screen(bot, message.chat.id, user)
            return

        send_habits_list(bot, message.chat.id, user)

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

        markup.add(
            types.InlineKeyboardButton(
                text="✅ Да, удалить",
                callback_data=f"confirm_delete:{habit_id}"
            ),
            types.InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_delete"
            )
        )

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
            send_habits_list(bot, call.message.chat.id, updated_user)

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