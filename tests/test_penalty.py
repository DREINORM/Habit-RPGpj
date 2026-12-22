from datetime import datetime, timedelta

from src.habit import Habit
from src.users import User


def test_easy_penalty():
    user = User("Test")
    habit = Habit("Чтение", "легкий", "разум", "ежедневно", "полезная")
    habit.created_at = datetime.now() - timedelta(days=2)

    habit.calculate_penalty(user)

    assert user.health == 90
    print("Тест лёгкого штрафа пройден!")


def test_medium_penalty():
    user = User("Test")
    habit = Habit("Учёба", "средний", "учеба", "ежедневно", "полезная")
    habit.created_at = datetime.now() - timedelta(days=2)

    habit.calculate_penalty(user)

    assert user.health == 80
    print("Тест среднего штрафа пройден!")


def test_hard_penalty():
    user = User("Test")
    habit = Habit("Тренировка", "тяжелый", "спорт", "ежедневно", "полезная")
    habit.created_at = datetime.now() - timedelta(days=2)

    habit.calculate_penalty(user)

    assert user.health == 60
    print("Тест тяжёлого штрафа пройден!")


def test_multiple_missed_days():
    user = User("Test")
    habit = Habit("Чтение", "средний", "разум", "ежедневно", "полезная")
    habit.created_at = datetime.now() - timedelta(days=4)

    habit.calculate_penalty(user)

    assert user.health == 60
    print("Тест нескольких ежедневных пропусков пройден!")


def test_no_missed_days():
    user = User("Test")
    habit = Habit("Чтение", "средний", "разум", "ежедневно", "полезная")

    habit.calculate_penalty(user)

    assert user.health == 100
    print("Тест отсутствия пропусков пройден!")


def test_dead_user():
    user = User("Test")
    user.health = 0

    habit = Habit("Чтение", "тяжелый", "разум", "ежедневно", "полезная")
    habit.created_at = datetime.now() - timedelta(days=2)

    habit.calculate_penalty(user)

    assert user.health == 0
    print("Тест мёртвого персонажа пройден!")


def test_selected_days_penalty():
    user = User("Test")
    habit = Habit(
        "Спорт", "средний", "спорт", "по выбранным дням", "полезная", days=[0, 2]
    )

    today = datetime.now().date()

    # Находим последние прошедшие понедельник и среду
    previous_monday = today - timedelta(days=(today.weekday() - 0) % 7 or 7)
    previous_wednesday = today - timedelta(days=(today.weekday() - 2) % 7 or 7)

    earliest = min(previous_monday, previous_wednesday)

    habit.created_at = datetime.combine(earliest, datetime.min.time())
    habit.last_missed_check = earliest - timedelta(days=1)

    habit.calculate_penalty(user)

    assert user.health == 80
    print("Тест пропусков выбранных дней пройден!")


def test_selected_days_one_missed():
    user = User("Test")
    today = datetime.now().date()

    # Выбираем только вчерашний день недели
    selected_day = (today - timedelta(days=1)).weekday()

    habit = Habit(
        "Учёба",
        "средний",
        "учеба",
        "по выбранным дням",
        "полезная",
        days=[selected_day],
    )

    yesterday = today - timedelta(days=1)
    habit.created_at = datetime.combine(yesterday, datetime.min.time())
    habit.last_missed_check = yesterday - timedelta(days=1)

    habit.calculate_penalty(user)

    assert user.health == 90
    print("Тест одного пропуска выбранного дня пройден!")


def get_previous_sunday(today):
    days_back = (today.weekday() + 1) % 7

    if days_back == 0:
        days_back = 7

    return today - timedelta(days=days_back)


def test_weekly_penalty():
    user = User("Test")
    habit = Habit("Чтение", "средний", "разум", "еженедельно", "полезная")

    today = datetime.now().date()
    latest_sunday = get_previous_sunday(today)

    habit.created_at = datetime.combine(
        latest_sunday - timedelta(days=14), datetime.min.time()
    )
    habit.last_missed_check = latest_sunday - timedelta(days=14)

    habit.calculate_penalty(user)

    assert user.health == 80
    print("Тест еженедельных пропусков пройден!")


def test_weekly_one_completed():
    user = User("Test")
    habit = Habit("Учёба", "средний", "учеба", "еженедельно", "полезная")

    today = datetime.now().date()
    latest_sunday = get_previous_sunday(today)

    previous_sunday = latest_sunday - timedelta(days=7)

    habit.created_at = datetime.combine(
        latest_sunday - timedelta(days=14), datetime.min.time()
    )
    habit.last_missed_check = latest_sunday - timedelta(days=14)

    # Предыдущая неделя была выполнена
    habit.completion_history.append(
        datetime.combine(previous_sunday, datetime.min.time())
    )

    habit.calculate_penalty(user)

    assert user.health == 90
    print("Тест выполненной еженедельной привычки пройден!")


if __name__ == "__main__":
    test_easy_penalty()
    test_medium_penalty()
    test_hard_penalty()
    test_multiple_missed_days()
    test_no_missed_days()
    test_dead_user()
    test_selected_days_penalty()
    test_selected_days_one_missed()
    test_weekly_penalty()
    test_weekly_one_completed()

    print("\nВсе тесты штрафов пройдены!")
