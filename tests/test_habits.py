from datetime import datetime
from unittest.mock import patch

import src.habit as habit_module
from src.habit import Habit
from src.users import User


# Фиктивная дата для тестирования
class FrozenDateTime(datetime):
    current = datetime(2026, 11, 30, 12, 0)

    @classmethod
    def now(cls, tz=None):
        return cls.current


def set_date(year, month, day):
    FrozenDateTime.current = datetime(year, month, day, 12, 0)


# Функции для создания привычек
def create_daily():
    return Habit("Чтение", "легкий", "разум", "ежедневно", "полезная")


def create_weekly():
    return Habit("Уборка", "средний", "работа", "еженедельно", "полезная")


def create_selected():
    return Habit(
        "Тренировка",
        "тяжелый",
        "спорт",
        "по выбранным дням",
        "полезная",
        days=[0, 2, 4]
    )


def expect_value_error(callback):
    try:
        callback()
    except ValueError:
        return
    assert False, "Ожидалась ошибка ValueError"


with patch.object(habit_module, "datetime", FrozenDateTime):

    # 1. Проверка создания привычки
    habit = create_daily()

    assert habit.name == "Чтение"
    assert habit.difficulty == "легкий"
    assert habit.category == "разум"
    assert habit.frequency == "ежедневно"
    assert habit.habit_type == "полезная"
    assert habit.completion_history == []
    assert habit.last_completed is None
    assert habit.days is None

    print("Тесты создания привычки пройдены!")

    # 2. Проверка ежедневной привычки
    set_date(2026, 11, 30)

    habit = create_daily()
    user = User("Тестовый игрок")

    assert habit.can_complete() is True
    assert habit.complete(user) is True
    assert habit.can_complete() is False
    assert habit.complete(user) is False

    set_date(2026, 12, 1)

    assert habit.can_complete() is True
    assert habit.complete(user) is True

    assert len(habit.completion_history) == 2

    print("Тесты ежедневной привычки пройдены!")

    # 3. Проверка привычки по выбранным дням
    set_date(2026, 11, 30)

    habit = create_selected()
    user = User("Тестовый игрок")

    assert habit.can_complete() is True
    assert habit.complete(user) is True
    assert habit.can_complete() is False

    set_date(2026, 12, 1)

    assert habit.can_complete() is False

    set_date(2026, 12, 2)

    assert habit.can_complete() is True
    assert habit.complete(user) is True

    set_date(2026, 12, 4)

    assert habit.can_complete() is True
    assert habit.complete(user) is True

    print("Тесты выбранных дней пройдены!")

    # 4. Проверка еженедельной привычки
    set_date(2026, 11, 30)

    habit = create_weekly()
    user = User("Тестовый игрок")

    assert habit.can_complete() is True
    assert habit.complete(user) is True

    set_date(2026, 12, 2)

    assert habit.can_complete() is False

    set_date(2026, 12, 6)

    assert habit.can_complete() is False

    set_date(2026, 12, 7)

    assert habit.can_complete() is True
    assert habit.complete(user) is True

    print("Тесты еженедельной привычки пройдены!")

    # 5. Проверка перехода между ISO-годами
    set_date(2026, 12, 28)

    habit = create_weekly()
    user = User("Тестовый игрок")

    assert habit.complete(user) is True

    set_date(2027, 1, 3)

    assert habit.can_complete() is False

    set_date(2027, 1, 4)

    assert habit.can_complete() is True
    assert habit.complete(user) is True

    print("Тесты перехода между годами пройдены!")

    # 6. Проверка неправильных параметров
    expect_value_error(
        lambda: Habit("Тест", "неверная", "спорт", "ежедневно", "полезная")
    )

    expect_value_error(
        lambda: Habit("Тест", "легкий", "неверная", "ежедневно", "полезная")
    )

    expect_value_error(
        lambda: Habit("Тест", "легкий", "спорт", "неверная", "полезная")
    )

    expect_value_error(
        lambda: Habit("Тест", "легкий", "спорт", "ежедневно", "неверный")
    )

    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "спорт",
            "по выбранным дням", "полезная"
        )
    )

    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "спорт",
            "по выбранным дням", "полезная", days=[]
        )
    )

    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "спорт",
            "по выбранным дням", "полезная", days=[7]
        )
    )

    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "спорт",
            "по выбранным дням", "полезная", days=[True]
        )
    )

    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "спорт",
            "по выбранным дням", "полезная", days="понедельник"
        )
)

    print("Тесты проверки параметров пройдены!")

    # 7. Проверка расчёта наград
    user = User("Игрок")

    habit = create_daily()

    expected_reward = int(
        user.get_required_xp()
        * 0.15
        * habit.TYPE_MULTIPLIERS[habit.habit_type]
        * habit.DIFFICULTY_MULTIPLIERS[habit.difficulty]
    )

    assert habit.calculate_reward(user) == expected_reward
    assert isinstance(habit.calculate_reward(user), int)

    # Проверка разных уровней сложности
    for difficulty in ["легкий", "средний", "тяжелый"]:
        habit = Habit(
            "Тест", difficulty, "спорт", "ежедневно", "полезная"
        )

        expected = int(
            user.get_required_xp()
            * 0.15
            * habit.TYPE_MULTIPLIERS[habit.habit_type]
            * habit.DIFFICULTY_MULTIPLIERS[difficulty]
        )

        assert habit.calculate_reward(user) == expected

    # Проверка разных типов привычек
    for habit_type in ["полезная", "плохая"]:
        habit = Habit(
            "Тест", "средний", "спорт", "ежедневно", habit_type
        )

        expected = int(
            user.get_required_xp()
            * 0.15
            * habit.TYPE_MULTIPLIERS[habit_type]
            * habit.DIFFICULTY_MULTIPLIERS["средний"]
        )

        assert habit.calculate_reward(user) == expected

    # Проверка роста награды с уровнем
    rewards = []

    for level in [1, 10, 20]:
        user = User("Игрок")
        user.level = level

        habit = create_daily()
        rewards.append(habit.calculate_reward(user))

    assert rewards[0] < rewards[1] < rewards[2]

    print("Тесты расчёта наград пройдены!")

    # 8. Интеграционные тесты Habit + User

    # Успешное выполнение и начисление XP
    set_date(2026, 11, 30)

    user = User("Игрок 1")
    habit = create_daily()

    initial_xp = user.xp
    expected_reward = habit.calculate_reward(user)

    result = habit.complete(user)

    assert result is True
    assert user.xp == initial_xp + expected_reward
    assert len(habit.completion_history) == 1
    assert habit.last_completed == FrozenDateTime.now()

    # Повторное выполнение не должно начислять XP
    previous_xp = user.xp
    previous_history_length = len(habit.completion_history)

    result = habit.complete(user)

    assert result is False
    assert user.xp == previous_xp
    assert len(habit.completion_history) == previous_history_length

    # Проверка повышения уровня
    user = User("Игрок 2")
    user.xp = user.get_required_xp() - 1

    habit = Habit(
        "Тест", "тяжелый", "спорт", "ежедневно", "полезная"
    )

    initial_level = user.level

    result = habit.complete(user)

    assert result is True
    assert user.level > initial_level

    # Повторное выполнение не должно менять XP и историю
    previous_xp = user.xp
    previous_history_length = len(habit.completion_history)

    result = habit.complete(user)

    assert result is False
    assert user.xp == previous_xp
    assert len(habit.completion_history) == previous_history_length

    # Проверка выполнения привычки мёртвым персонажем
    user = User("Мёртвый игрок")
    user.health = 0

    habit = create_daily()

    initial_xp = user.xp

    result = habit.complete(user)

    assert result is False
    assert user.xp == initial_xp
    assert len(habit.completion_history) == 0
    assert habit.last_completed is None

    print("Интеграционные тесты Habit + User пройдены!")
    print("Тест мёртвого персонажа пройден!")


print("Все расширенные тесты Habit пройдены!")
