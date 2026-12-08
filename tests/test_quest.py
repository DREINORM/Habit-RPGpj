
import unittest

from src.quest import Quest
from src.habit import Habit
from src.users import User


def make_habit(category):
    return Habit(
        "Тестовая привычка",
        "легкий",
        category,
        "ежедневно",
        "полезная"
    )


class TestQuest(unittest.TestCase):

    def setUp(self):
        self.quest = Quest("Мой квест", "спорт", "короткий")
        self.habit = make_habit("спорт")
        self.user = User("Тестовый игрок")

    # Создание квеста
    def test_creation(self):
        self.assertEqual(self.quest.name, "Мой квест")
        self.assertEqual(self.quest.category, "спорт")
        self.assertEqual(self.quest.duration, "короткий")
        self.assertEqual(self.quest.target, 5)
        self.assertEqual(self.quest.reward, 20)

    # Ошибочная категория
    def test_invalid_category(self):
        with self.assertRaises(ValueError):
            Quest("Квест", "музыка", "короткий")

    # Ошибочная продолжительность
    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            Quest("Квест", "спорт", "очень длинный")

    # Успешное обновление прогресса
    def test_update_progress(self):
        result = self.quest.update_progress(self.habit, 10)

        self.assertTrue(result)
        self.assertEqual(self.quest.progress, 1)
        self.assertEqual(self.quest.xp_accumulated, 10)

    # Несовпадение категорий
    def test_wrong_category(self):
        habit = make_habit("учеба")

        result = self.quest.update_progress(habit, 10)

        self.assertFalse(result)
        self.assertEqual(self.quest.progress, 0)
        self.assertEqual(self.quest.xp_accumulated, 0)

    # Категория "любая"
    def test_any_category(self):
        quest = Quest("Квест", "любая", "короткий")

        result = quest.update_progress(self.habit, 10)

        self.assertTrue(result)
        self.assertEqual(quest.progress, 1)

    # Процент выполнения
    def test_progress_percent(self):
        self.quest.progress = 2

        self.assertEqual(self.quest.get_progress_percent(), 40)

    # Расчёт бонусного XP
    def test_calculate_exp(self):
        self.quest.progress = 2
        self.quest.xp_accumulated = 20

        self.assertEqual(self.quest.calculate_EXP(), 50)

    # Расчёт XP при нулевом прогрессе
    def test_zero_progress_exp(self):
        self.assertEqual(self.quest.calculate_EXP(), 0)

    # Завершение квеста и получение награды
    def test_complete_quest(self):
        self.quest.progress = self.quest.target
        self.quest.xp_accumulated = 50

        result = self.quest.complete(self.user)

        self.assertTrue(result)
        self.assertEqual(self.user.gold, 20)
        self.assertEqual(self.user.level, 3)
        self.assertEqual(self.user.xp, 12)
        self.assertTrue(self.quest.is_completed)

    # Нельзя получить награду дважды
    def test_complete_twice(self):
        self.quest.progress = self.quest.target
        self.quest.xp_accumulated = 50

        self.quest.complete(self.user)
        result = self.quest.complete(self.user)

        self.assertFalse(result)
        self.assertEqual(self.user.gold, 20)
        self.assertEqual(self.user.level, 3)
        self.assertEqual(self.user.xp, 12)

    # Нельзя завершить незаконченный квест
    def test_incomplete_quest(self):
        result = self.quest.complete(self.user)

        self.assertFalse(result)
        self.assertEqual(self.user.gold, 0)
        self.assertEqual(self.user.xp, 0)

    # Проверка завершения квеста через update_progress
    def test_completion_through_progress(self):
        for _ in range(self.quest.target):
            self.quest.update_progress(self.habit, 10)

        self.assertEqual(self.quest.progress, 5)
        self.assertTrue(self.quest.check_completion())

    # Проверка выдачи награды после достижения цели
    def test_reward_after_progress_completion(self):
        for _ in range(self.quest.target):
            self.quest.update_progress(self.habit, 10)

        result = self.quest.complete(self.user)

        self.assertTrue(result)
        self.assertEqual(self.user.gold, 20)
        self.assertEqual(self.user.level, 3)
        self.assertEqual(self.user.xp, 12)
        self.assertTrue(self.quest.is_completed)

    # Нельзя увеличивать прогресс после завершения квеста
    def test_no_progress_after_completion(self):
        self.quest.progress = self.quest.target
        self.quest.complete(self.user)

        result = self.quest.update_progress(self.habit, 10)

        self.assertFalse(result)
        self.assertEqual(self.quest.progress, 5)

    # Нельзя получить награду за несовпадающую категорию
    def test_no_reward_for_wrong_category(self):
        habit = make_habit("учеба")

        for _ in range(self.quest.target):
            self.quest.update_progress(habit, 10)

        result = self.quest.complete(self.user)

        self.assertFalse(result)
        self.assertEqual(self.user.gold, 0)
        self.assertEqual(self.user.xp, 0)

    # Проверка, что прогресс не превышает цель
    def test_progress_does_not_exceed_target(self):
        for _ in range(self.quest.target + 3):
            self.quest.update_progress(self.habit, 10)

        self.assertLessEqual(self.quest.progress, self.quest.target)

    # Проверка всех вариантов продолжительности
    def test_all_durations(self):
        quests = [
            Quest("Короткий", "спорт", "короткий"),
            Quest("Средний", "спорт", "средний"),
            Quest("Длинный", "спорт", "длинный")
        ]

        self.assertEqual(quests[0].target, 5)
        self.assertEqual(quests[1].target, 10)
        self.assertEqual(quests[2].target, 20)

        self.assertEqual(quests[0].reward, 20)
        self.assertEqual(quests[1].reward, 60)
        self.assertEqual(quests[2].reward, 150)

    # Проверка нормализации входных данных
    def test_input_normalization(self):
        quest = Quest("Тест", " СПОРТ ", " КОРОТКИЙ ")

        self.assertEqual(quest.category, "спорт")
        self.assertEqual(quest.duration, "короткий")

    # Проверка нескольких привычек для категории "любая"
    def test_any_category_multiple_habits(self):
        quest = Quest("Любой квест", "любая", "короткий")

        categories = ["спорт", "учеба", "работа", "разум", "творчество"]

        for category in categories:
            result = quest.update_progress(make_habit(category), 10)
            self.assertTrue(result)

        self.assertEqual(quest.progress, 5)
        self.assertEqual(quest.xp_accumulated, 50)

    # Неподходящая категория не добавляет XP
    def test_wrong_category_does_not_add_xp(self):
        quest = Quest("Учеба", "учеба", "короткий")

        result = quest.update_progress(make_habit("спорт"), 100)

        self.assertFalse(result)
        self.assertEqual(quest.xp_accumulated, 0)

    # Проверка разных значений XP за привычки
    def test_different_xp_rewards(self):
        self.quest.update_progress(self.habit, 10)
        self.quest.update_progress(self.habit, 20)
        self.quest.update_progress(self.habit, 30)

        self.assertEqual(self.quest.xp_accumulated, 60)
        self.assertEqual(self.quest.progress, 3)
        self.assertEqual(self.quest.calculate_EXP(), 100)

    # Проверка достижения цели ровно на последнем действии
    def test_exact_completion_boundary(self):
        for _ in range(self.quest.target - 1):
            self.quest.update_progress(self.habit, 10)

        self.assertFalse(self.quest.check_completion())

        self.quest.update_progress(self.habit, 10)

        self.assertTrue(self.quest.check_completion())
        self.assertEqual(self.quest.progress, self.quest.target)

    # Проверка повторного завершения квеста
    def test_completion_state(self):
        for _ in range(self.quest.target):
            self.quest.update_progress(self.habit, 10)

        self.assertTrue(self.quest.complete(self.user))
        self.assertTrue(self.quest.is_completed)

        self.assertFalse(self.quest.complete(self.user))
        self.assertEqual(self.user.gold, 20)

    # Проверка независимости прогресса разных квестов
    def test_independent_quests(self):
        quest1 = Quest("Спорт", "спорт", "короткий")
        quest2 = Quest("Учеба", "учеба", "короткий")

        quest1.update_progress(make_habit("спорт"), 15)
        quest2.update_progress(make_habit("спорт"), 15)

        self.assertEqual(quest1.progress, 1)
        self.assertEqual(quest2.progress, 0)

        self.assertEqual(quest1.xp_accumulated, 15)
        self.assertEqual(quest2.xp_accumulated, 0)

    # Проверка прогресса после завершения
    def test_completed_quest_rejects_all_updates(self):
        for _ in range(self.quest.target):
            self.quest.update_progress(self.habit, 10)

        self.quest.complete(self.user)

        result = self.quest.update_progress(self.habit, 50)

        self.assertFalse(result)
        self.assertEqual(self.quest.progress, self.quest.target)
        self.assertEqual(self.quest.xp_accumulated, 50)

    # Завершение одного квеста не влияет на другой
    def test_completing_one_quest_does_not_affect_another(self):
        quest1 = Quest("Первый", "спорт", "короткий")
        quest2 = Quest("Второй", "спорт", "короткий")

        for _ in range(quest1.target):
            quest1.update_progress(self.habit, 10)

        quest1.complete(self.user)

        self.assertTrue(quest1.is_completed)
        self.assertFalse(quest2.is_completed)
        self.assertEqual(quest2.progress, 0)


if __name__ == "__main__":
    unittest.main()
