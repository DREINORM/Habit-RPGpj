
from datetime import datetime
from unittest.mock import patch

import src.habit as habit_module
from src.habit import Habit


# Фиксируем время, чтобы тесты всегда давали одинаковый результат
class FrozenDateTime(datetime):
    current = datetime(2026, 11, 30, 12, 0)

    @classmethod
    def now(cls, tz=None):
        return cls.current


def set_date(year, month, day):
    FrozenDateTime.current = datetime(year, month, day, 12, 0)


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
    raise AssertionError("Ожидалась ошибка ValueError")


with patch.object(habit_module, "datetime", FrozenDateTime):

    # 1. Создание привычки
    habit = create_daily()

    assert habit.name == "Чтение"
    assert habit.completion_history == []
    assert habit.last_completed is None

    # 2. Ежедневная привычка
    habit = create_daily()

    assert habit.can_complete() is True
    assert habit.complete() is True
    assert len(habit.completion_history) == 1

    # Повторное выполнение в тот же день
    assert habit.can_complete() is False
    assert habit.complete() is False
    assert len(habit.completion_history) == 1

    # Следующий день
    set_date(2026, 12, 1)
    assert habit.can_complete() is True

    # 3. Привычка по выбранным дням
    set_date(2026, 11, 30)  # Понедельник
    habit = create_selected()

    assert habit.can_complete() is True
    assert habit.complete() is True

    # Повтор в понедельник
    assert habit.can_complete() is False

    # Вторник не выбран
    set_date(2026, 12, 1)
    assert habit.can_complete() is False

    # Среда выбрана
    set_date(2026, 12, 2)
    assert habit.can_complete() is True
    assert habit.complete() is True

    # Четверг не выбран
    set_date(2026, 12, 3)
    assert habit.can_complete() is False

    # Пятница выбрана
    set_date(2026, 12, 4)
    assert habit.can_complete() is True

    # 4. Еженедельная привычка
    set_date(2026, 11, 30)
    habit = create_weekly()

    assert habit.can_complete() is True
    assert habit.complete() is True

    # Повтор в той же неделе
    set_date(2026, 12, 2)
    assert habit.can_complete() is False

    # Следующая неделя
    set_date(2026, 12, 7)
    assert habit.can_complete() is True

    # 5. Переход через границу года
    set_date(2026, 12, 28)
    habit = create_weekly()

    assert habit.complete() is True

    # 3 января 2027 — всё ещё та же ISO-неделя
    set_date(2027, 1, 3)
    assert habit.can_complete() is False

    # 4 января — уже новая ISO-неделя
    set_date(2027, 1, 4)
    assert habit.can_complete() is True

    # 6. Проверка некорректных параметров
    expect_value_error(
        lambda: Habit("Тест", "неизвестно", "разум", "ежедневно", "полезная")
    )

    expect_value_error(
        lambda: Habit("Тест", "легкий", "неизвестно", "ежедневно", "полезная")
    )

    expect_value_error(
        lambda: Habit("Тест", "легкий", "разум", "ежедневно", "неизвестный")
    )

    expect_value_error(
        lambda: Habit("Тест", "легкий", "разум", "неправильно", "полезная")
    )

    # Дни обязательны для выбранных дней
    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "разум",
            "по выбранным дням", "полезная"
        )
    )

    # Пустой список
    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "разум",
            "по выбранным дням", "полезная", days=[]
        )
    )

    # Неверный тип дней
    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "разум",
            "по выбранным дням", "полезная", days="понедельник"
        )
    )

    # Неверные значения дней
    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "разум",
            "по выбранным дням", "полезная", days=[7]
        )
    )

    # Булево значение не должно считаться номером дня
    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "разум",
            "по выбранным дням", "полезная", days=[True]
        )
    )

    # Для ежедневной привычки дни не нужны
    expect_value_error(
        lambda: Habit(
            "Тест", "легкий", "разум",
            "ежедневно", "полезная", days=[0]
        )
    )


print("Все расширенные тесты Habit пройдены!")
