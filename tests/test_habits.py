
import unittest
from datetime import datetime
from unittest.mock import patch

import src.habit as habit_module
from src.habit import Habit
from src.users import User


class FrozenDateTime(datetime):
    current = datetime(2026, 11, 30, 12, 0)

    @classmethod
    def now(cls, tz=None):
        return cls.current


class TestHabit(unittest.TestCase):

    def setUp(self):
        FrozenDateTime.current = datetime(2026, 11, 30, 12, 0)

        self.patcher = patch.object(
            habit_module, "datetime", FrozenDateTime
        )
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def set_date(self, year, month, day):
        FrozenDateTime.current = datetime(year, month, day, 12, 0)

    def create_daily(self):
        return Habit("Чтение", "легкий", "разум", "ежедневно", "полезная")

    def create_weekly(self):
        return Habit("Уборка", "средний", "работа", "еженедельно", "полезная")

    def create_selected(self):
        return Habit(
            "Тренировка",
            "тяжелый",
            "спорт",
            "по выбранным дням",
            "полезная",
            days=[0, 2, 4]
        )

    # 1. Создание привычки

    def test_habit_creation(self):

        habit = self.create_daily()

        self.assertEqual(habit.name, "Чтение")
        self.assertEqual(habit.difficulty, "легкий")
        self.assertEqual(habit.category, "разум")
        self.assertEqual(habit.frequency, "ежедневно")
        self.assertEqual(habit.habit_type, "полезная")
        self.assertEqual(habit.completion_history, [])
        self.assertIsNone(habit.last_completed)
        self.assertIsNone(habit.days)

    # 2. Ежедневная привычка

    def test_daily_habit(self):
        habit = self.create_daily()
        user = User("Тестовый игрок")

        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)
        self.assertFalse(habit.can_complete())
        self.assertIs(habit.complete(user), False)

        self.set_date(2026, 12, 1)

        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)
        self.assertEqual(len(habit.completion_history), 2)

    # 3. Привычка по выбранным дням

    def test_selected_days_habit(self):
        habit = self.create_selected()
        user = User("Тестовый игрок")

        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)
        self.assertFalse(habit.can_complete())

        self.set_date(2026, 12, 1)
        self.assertFalse(habit.can_complete())

        self.set_date(2026, 12, 2)
        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)

        self.set_date(2026, 12, 4)
        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)

    # 4. Еженедельная привычка

    def test_weekly_habit(self):
        habit = self.create_weekly()
        user = User("Тестовый игрок")

        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)

        self.set_date(2026, 12, 2)
        self.assertFalse(habit.can_complete())

        self.set_date(2026, 12, 6)
        self.assertFalse(habit.can_complete())

        self.set_date(2026, 12, 7)
        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)

    # 5. Переход между ISO-годами

    def test_iso_year_transition(self):
        self.set_date(2026, 12, 28)

        habit = self.create_weekly()
        user = User("Тестовый игрок")

        self.assertGreater(habit.complete(user), 0)

        self.set_date(2027, 1, 3)
        self.assertFalse(habit.can_complete())

        self.set_date(2027, 1, 4)
        self.assertTrue(habit.can_complete())
        self.assertGreater(habit.complete(user), 0)

    # 6. Проверка неправильных параметров

    def test_invalid_parameters(self):
        invalid_habits = [
            lambda: Habit(
                "Тест", "неверная", "спорт", "ежедневно", "полезная"
            ),
            lambda: Habit(
                "Тест", "легкий", "неверная", "ежедневно", "полезная"
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт", "неверная", "полезная"
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт", "ежедневно", "неверный"
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт",
                "по выбранным дням", "полезная"
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт",
                "по выбранным дням", "полезная", days=[]
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт",
                "по выбранным дням", "полезная", days=[7]
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт",
                "по выбранным дням", "полезная", days=[True]
            ),
            lambda: Habit(
                "Тест", "легкий", "спорт",
                "по выбранным дням", "полезная", days="понедельник"
            )
        ]

        for create_habit in invalid_habits:
            with self.subTest(create_habit=create_habit):
                with self.assertRaises(ValueError):
                    create_habit()

    # 7. Проверка расчёта наград

    def test_reward_calculation(self):
        user = User("Игрок")
        habit = self.create_daily()

        expected_reward = int(
            user.get_required_xp()
            * 0.15
            * habit.TYPE_MULTIPLIERS[habit.habit_type]
            * habit.DIFFICULTY_MULTIPLIERS[habit.difficulty]
        )

        self.assertEqual(habit.calculate_reward(user), expected_reward)
        self.assertIsInstance(habit.calculate_reward(user), int)

    def test_difficulty_multipliers(self):
        user = User("Игрок")

        for difficulty in ["легкий", "средний", "тяжелый"]:
            with self.subTest(difficulty=difficulty):
                habit = Habit(
                    "Тест", difficulty, "спорт", "ежедневно", "полезная"
                )

                expected = int(
                    user.get_required_xp()
                    * 0.15
                    * habit.TYPE_MULTIPLIERS[habit.habit_type]
                    * habit.DIFFICULTY_MULTIPLIERS[difficulty]
                )

                self.assertEqual(habit.calculate_reward(user), expected)

    def test_habit_type_multipliers(self):
        user = User("Игрок")

        for habit_type in ["полезная", "плохая"]:
            with self.subTest(habit_type=habit_type):
                habit = Habit(
                    "Тест", "средний", "спорт", "ежедневно", habit_type
                )

                expected = int(
                    user.get_required_xp()
                    * 0.15
                    * habit.TYPE_MULTIPLIERS[habit_type]
                    * habit.DIFFICULTY_MULTIPLIERS["средний"]
                )

                self.assertEqual(habit.calculate_reward(user), expected)

    def test_reward_increases_with_level(self):
        rewards = []

        for level in [1, 10, 20]:
            user = User("Игрок")
            user.level = level

            habit = self.create_daily()
            rewards.append(habit.calculate_reward(user))

        self.assertLess(rewards[0], rewards[1])
        self.assertLess(rewards[1], rewards[2])

    # 8. Интеграция Habit + User

    def test_successful_completion_gives_xp(self):
        user = User("Игрок 1")
        habit = self.create_daily()

        initial_xp = user.xp
        expected_reward = habit.calculate_reward(user)

        result = habit.complete(user)

        self.assertGreater(result, 0)
        self.assertEqual(user.xp, initial_xp + expected_reward)
        self.assertEqual(len(habit.completion_history), 1)
        self.assertEqual(habit.last_completed, FrozenDateTime.now())

    def test_repeated_completion_does_not_give_xp(self):
        user = User("Игрок 1")
        habit = self.create_daily()

        habit.complete(user)

        previous_xp = user.xp
        previous_history_length = len(habit.completion_history)

        result = habit.complete(user)

        self.assertIs(result, False)
        self.assertEqual(user.xp, previous_xp)
        self.assertEqual(len(habit.completion_history), previous_history_length)

    def test_completion_can_level_up_user(self):
        user = User("Игрок 2")
        user.xp = user.get_required_xp() - 1

        habit = Habit(
            "Тест", "тяжелый", "спорт", "ежедневно", "полезная"
        )

        initial_level = user.level
        result = habit.complete(user)

        self.assertGreater(result, 0)
        self.assertGreater(user.level, initial_level)

    def test_dead_user_cannot_complete_habit(self):
        user = User("Мёртвый игрок")
        user.health = 0

        habit = self.create_daily()
        initial_xp = user.xp

        result = habit.complete(user)

        self.assertIs(result, False)
        self.assertEqual(user.xp, initial_xp)
        self.assertEqual(len(habit.completion_history), 0)
        self.assertIsNone(habit.last_completed)


if __name__ == "__main__":
    unittest.main()
