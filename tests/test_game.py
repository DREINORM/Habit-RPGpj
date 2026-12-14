import unittest

from src.game import complete_habit
from src.users import User
from src.habit import Habit
from src.quest import Quest


class TestGame(unittest.TestCase):

    def setUp(self):
        self.user = User("Тестовый игрок")

        self.habit = Habit(
            "Чтение",
            "легкий",
            "учеба",
            "ежедневно",
            "полезная"
        )

        self.quest = Quest("Название квеста", "учеба", "короткий")

    def test_complete_habit(self):
        xp_before = self.user.xp

        result = complete_habit(
            self.user,
            self.habit,
            [self.quest]
        )

        self.assertIsInstance(result, int)
        self.assertNotEqual(result, False)
        self.assertGreater(self.user.xp, xp_before)

    def test_quest_progress_increases(self):
        complete_habit(self.user, self.habit, [self.quest])

        self.assertEqual(self.quest.progress, 1)

    def test_quest_completion_gives_gold(self):
        self.quest.progress = self.quest.target - 1
        gold_before = self.user.gold

        complete_habit(self.user, self.habit, [self.quest])

        self.assertTrue(self.quest.is_completed)
        self.assertEqual(
            self.user.gold,
            gold_before + self.quest.reward
        )

    def test_repeated_habit_completion(self):
        complete_habit(self.user, self.habit, [self.quest])

        xp_after_first = self.user.xp
        progress_after_first = self.quest.progress

        result = complete_habit(
            self.user,
            self.habit,
            [self.quest]
        )

        self.assertIs(result, False)
        self.assertEqual(self.user.xp, xp_after_first)
        self.assertEqual(self.quest.progress, progress_after_first)

    def test_category_mismatch(self):
        other_quest = Quest("Другой квест", "спорт", "короткий")

        complete_habit(
            self.user,
            self.habit,
            [other_quest]
        )

        self.assertEqual(other_quest.progress, 0)


if __name__ == "__main__":
    unittest.main()
