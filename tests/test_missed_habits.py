
from datetime import datetime
import src.habit as habit_module
from src.habit import Habit


class FrozenDateTime(datetime):
    current = None

    @classmethod
    def now(cls, tz=None):
        return cls.current


habit_module.datetime = FrozenDateTime


def set_date(year, month, day):
    FrozenDateTime.current = datetime(year, month, day)


def test_daily_missed():
    set_date(2026, 12, 1)
    habit = Habit("Чтение", "легкий", "разум", "ежедневно", "полезная")

    set_date(2026, 12, 3)
    missed = habit.get_missed_dates()

    assert len(missed) == 2
    assert missed[0] == datetime(2026, 12, 1).date()
    assert missed[1] == datetime(2026, 12, 2).date()

    # Повторная проверка не должна создавать дубликаты
    assert habit.get_missed_dates() == []

    print("Тест ежедневных пропусков пройден!")


def test_daily_completed():
    set_date(2026, 12, 1)
    habit = Habit("Чтение", "легкий", "разум", "ежедневно", "полезная")

    habit.completion_history.append(datetime(2026, 12, 1, 15, 0))

    set_date(2026, 12, 2)
    assert habit.get_missed_dates() == []

    print("Тест выполненной ежедневной привычки пройден!")


def test_selected_days():
    # 7 декабря 2026 года — понедельник
    set_date(2026, 12, 7)
    habit = Habit(
        "Тренировка",
        "средний",
        "спорт",
        "по выбранным дням",
        "полезная",
        days=[0, 2]  # Понедельник и среда
    )

    set_date(2026, 12, 10)
    missed = habit.get_missed_dates()

    assert len(missed) == 2
    assert missed[0] == datetime(2026, 12, 7).date()
    assert missed[1] == datetime(2026, 12, 9).date()

    print("Тест пропусков выбранных дней пройден!")


def test_weekly_missed():
    # Создали привычку в четверг
    set_date(2026, 12, 3)
    habit = Habit("Спорт", "тяжелый", "спорт", "еженедельно", "полезная")

    # 14 декабря — понедельник. Две недели уже закончились
    set_date(2026, 12, 14)
    missed = habit.get_missed_dates()

    assert len(missed) == 2
    assert missed[0] == (2026, 49)
    assert missed[1] == (2026, 50)

    print("Тест еженедельных пропусков пройден!")


def test_weekly_completed():
    set_date(2026, 12, 7)
    habit = Habit("Спорт", "средний", "спорт", "еженедельно", "полезная")

    # Выполнили привычку в понедельник
    habit.completion_history.append(datetime(2026, 12, 7, 15, 0))

    # Следующий понедельник
    set_date(2026, 12, 14)

    assert habit.get_missed_dates() == []

    print("Тест выполненной еженедельной привычки пройден!")


def run_tests():
    test_daily_missed()
    test_daily_completed()
    test_selected_days()
    test_weekly_missed()
    test_weekly_completed()

    print("\nВсе тесты пропущенных привычек пройдены!")


if __name__ == "__main__":
    run_tests()
