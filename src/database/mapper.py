
from src.users import User
from src.habit import Habit
from src.quest import Quest
from src.database.database import (
    SessionLocal,
    UserModel,
    HabitModel,
    HabitHistoryModel,
    QuestModel,
)


def user_model_to_object(user_model):
    if user_model is None:
        return None

    user = User(user_model.name)
    user.level = user_model.level
    user.xp = user_model.xp
    user.gold = user_model.gold
    user.health = user_model.health
    user.id = user_model.id
    return user


def habit_model_to_object(habit_model):
    if habit_model is None:
        return None

    habit = Habit(
        name=habit_model.name,
        difficulty=habit_model.difficulty,
        category=habit_model.category,
        frequency=habit_model.frequency,
        habit_type=habit_model.habit_type,
        days=habit_model.days or None,
    )

    habit.created_at = habit_model.created_at
    habit.last_completed = habit_model.last_completed
    habit.last_missed_check = (
        habit_model.last_missed_check.date()
        if habit_model.last_missed_check is not None
        else None
    )

    for record in habit_model.habit_history:
        if record.status == "completed":
            habit.completion_history.append(record.date)

        elif record.status == "missed":
            if habit.frequency == "еженедельно":
                habit.missed_history.append(
                    record.date.isocalendar()[:2]
                )
            else:
                habit.missed_history.append(record.date.date())
    habit.id = habit_model.id
    return habit


def quest_model_to_object(quest_model):
    if quest_model is None:
        return None

    quest = Quest(
        name=quest_model.name,
        category=quest_model.category,
        duration=quest_model.duration,
    )

    quest.target = quest_model.target
    quest.progress = quest_model.progress
    quest.xp_accumulated = quest_model.xp_accumulated
    quest.is_completed = quest_model.is_completed
    quest.id = quest_model.id
    return quest


def load_user(user_id):
    with SessionLocal() as session:
        user_model = session.get(UserModel, user_id)

        if user_model is None:
            return None

        user = user_model_to_object(user_model)
        user.habits = [
            habit_model_to_object(habit)
            for habit in user_model.habits
        ]
        user.quests = [
            quest_model_to_object(quest)
            for quest in user_model.quests
        ]

        return user


def load_user_by_telegram_id(telegram_id):
    from src.database.database import get_user_by_telegram_id

    user_model = get_user_by_telegram_id(telegram_id)

    if user_model is None:
        return None

    return load_user(user_model.id)
