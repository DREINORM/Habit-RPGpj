from src.database.database import get_all_telegram_ids
from src.database.mapper import load_user_by_telegram_id
from src.weather import get_sport_tip


def send_habit_reminders(bot):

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

        if any(habit.category == "спорт" for habit in pending_habits):
            habits_text += "\n\n" + get_sport_tip()

        try:
            bot.send_message(
                telegram_id,
                "⏰ Напоминание о привычках!\n\n"
                f"{habits_text}\n\n"
                "Не забудь выполнить их сегодня 💪"
            )
        except Exception as e:
            print(f"Не отправилось {telegram_id}: {e}")