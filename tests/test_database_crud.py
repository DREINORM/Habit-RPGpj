
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker

from src.database import database
from src.database.database import update_habit, update_quest
from src.database.database import create_user, create_habit, get_habit
from src.habit import Habit    
class TestDatabaseCRUD(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        database.Base.metadata.create_all(self.engine)

        self.TestSessionLocal = sessionmaker(bind=self.engine)

        self.patcher = patch.object(
            database, "SessionLocal", self.TestSessionLocal
        )
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.engine.dispose()

    def make_habit(self):
        return SimpleNamespace(
            name="Читать книги",
            difficulty="средний",
            category="учеба",
            frequency="ежедневно",
            habit_type="полезная",
            days=[]
        )

    def make_quest(self):
        return SimpleNamespace(
            name="Прочитать 5 книг",
            category="учеба",
            duration="короткий",
            target=5,
            progress=0,
            xp_accumulated=0,
            is_completed=False
        )

    def create_test_user(self):
        return database.create_user("Misha", 200001)

    # USER TESTS

    def test_create_user(self):
        user_id = self.create_test_user()

        self.assertIsNotNone(user_id)
        user = database.get_user(user_id)
        self.assertEqual(user.name, "Misha")
        self.assertEqual(user.telegram_id, 200001)

    def test_get_user_by_telegram_id(self):
        user_id = self.create_test_user()

        user = database.get_user_by_telegram_id(200001)

        self.assertIsNotNone(user)
        self.assertEqual(user.id, user_id)

    def test_get_user_by_unknown_telegram_id(self):
        self.assertIsNone(database.get_user_by_telegram_id(999999999))

    # HABIT TESTS

    def test_create_habit(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        self.assertIsNotNone(habit_id)

        with self.TestSessionLocal() as session:
            habit = session.get(database.HabitModel, habit_id)
            self.assertEqual(habit.name, "Читать книги")
            self.assertEqual(habit.user_id, user_id)

    def test_create_habit_for_nonexistent_user(self):
        result = database.create_habit(999, self.make_habit())
        self.assertIsNone(result)

    def test_get_habit(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        habit = database.get_habit(habit_id)

        self.assertIsNotNone(habit)
        self.assertEqual(habit.id, habit_id)

    def test_get_nonexistent_habit(self):
        self.assertIsNone(database.get_habit(999))

    def test_get_user_habits(self):
        user_id = self.create_test_user()

        database.create_habit(user_id, self.make_habit())
        database.create_habit(user_id, self.make_habit())

        habits = database.get_user_habits(user_id)

        self.assertEqual(len(habits), 2)

    def test_delete_habit(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        self.assertTrue(database.delete_habit(habit_id))
        self.assertIsNone(database.get_habit(habit_id))

    def test_delete_nonexistent_habit(self):
        self.assertFalse(database.delete_habit(999))

    # QUEST TESTS

    def test_create_quest(self):
        user_id = self.create_test_user()
        quest_id = database.create_quest(user_id, self.make_quest())

        self.assertIsNotNone(quest_id)

        with self.TestSessionLocal() as session:
            quest = session.get(database.QuestModel, quest_id)
            self.assertEqual(quest.name, "Прочитать 5 книг")
            self.assertEqual(quest.user_id, user_id)

    def test_create_quest_for_nonexistent_user(self):
        result = database.create_quest(999, self.make_quest())
        self.assertIsNone(result)

    def test_get_quest(self):
        user_id = self.create_test_user()
        quest_id = database.create_quest(user_id, self.make_quest())

        quest = database.get_quest(quest_id)

        self.assertIsNotNone(quest)
        self.assertEqual(quest.id, quest_id)

    def test_get_user_quests(self):
        user_id = self.create_test_user()

        database.create_quest(user_id, self.make_quest())
        database.create_quest(user_id, self.make_quest())

        quests = database.get_user_quests(user_id)

        self.assertEqual(len(quests), 2)

    def test_delete_quest(self):
        user_id = self.create_test_user()
        quest_id = database.create_quest(user_id, self.make_quest())

        self.assertTrue(database.delete_quest(quest_id))
        self.assertIsNone(database.get_quest(quest_id))

    def test_delete_nonexistent_quest(self):
        self.assertFalse(database.delete_quest(999))

    # HABIT HISTORY TESTS

    def test_create_habit_history(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        history_id = database.create_habit_history(
            habit_id,
            datetime.now(timezone.utc),
            "completed",
            xp_earned=15,
            penalty=0
        )

        self.assertIsNotNone(history_id)

        history = database.get_habit_history(history_id)

        self.assertEqual(history.habit_id, habit_id)
        self.assertEqual(history.status, "completed")
        self.assertEqual(history.xp_earned, 15)

    def test_create_history_for_nonexistent_habit(self):
        result = database.create_habit_history(
            999,
            datetime.now(timezone.utc),
            "completed"
        )
        self.assertIsNone(result)

    def test_get_habit_history_list(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        for _ in range(3):
            database.create_habit_history(
                habit_id,
                datetime.now(timezone.utc),
                "completed",
                xp_earned=10
            )

        history = database.get_habit_history_list(habit_id)

        self.assertEqual(len(history), 3)

    def test_delete_habit_history(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        history_id = database.create_habit_history(
            habit_id,
            datetime.now(timezone.utc),
            "completed"
        )

        self.assertTrue(database.delete_habit_history(history_id))
        self.assertIsNone(database.get_habit_history(history_id))

    def test_delete_nonexistent_history(self):
        self.assertFalse(database.delete_habit_history(999))

    # CASCADE DELETE TESTS

    def test_delete_user_cascades_habits_and_quests(self):
        user_id = self.create_test_user()

        database.create_habit(user_id, self.make_habit())
        database.create_quest(user_id, self.make_quest())

        self.assertTrue(database.delete_user(user_id))

        with self.TestSessionLocal() as session:
            habits = session.scalars(
                select(database.HabitModel)
            ).all()

            quests = session.scalars(
                select(database.QuestModel)
            ).all()

            self.assertEqual(habits, [])
            self.assertEqual(quests, [])

    def test_delete_user_cascades_habit_history(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        database.create_habit_history(
            habit_id,
            datetime.now(timezone.utc),
            "completed"
        )

        database.delete_user(user_id)

        with self.TestSessionLocal() as session:
            history = session.scalars(
                select(database.HabitHistoryModel)
            ).all()

            self.assertEqual(history, [])

    def test_delete_habit_cascades_history(self):
        user_id = self.create_test_user()
        habit_id = database.create_habit(user_id, self.make_habit())

        database.create_habit_history(
            habit_id,
            datetime.now(timezone.utc),
            "completed"
        )

        self.assertTrue(database.delete_habit(habit_id))

        with self.TestSessionLocal() as session:
            history = session.scalars(
                select(database.HabitHistoryModel)
            ).all()

            self.assertEqual(history, [])

    def test_update_habit_name(self):
        user_id = self.create_test_user()
        habit = Habit("Чтение", "легкий", "учеба",
                      "ежедневно", "полезная")
        habit_id = create_habit(user_id, habit)

        result = update_habit(habit_id, name="Программирование")

        self.assertTrue(result)
        updated_habit = get_habit(habit_id)
        self.assertEqual(updated_habit.name, "Программирование")

    def test_update_habit_multiple_fields(self):
        user_id = self.create_test_user()
        habit = Habit("Чтение", "легкий", "учеба",
                      "ежедневно", "полезная")
        habit_id = create_habit(user_id, habit)

        result = update_habit(
            habit_id,
            name="Спорт",
            difficulty="тяжелый",
            category="спорт"
        )

        self.assertTrue(result)
        updated_habit = get_habit(habit_id)
        self.assertEqual(updated_habit.name, "Спорт")
        self.assertEqual(updated_habit.difficulty, "тяжелый")
        self.assertEqual(updated_habit.category, "спорт")

    def test_update_nonexistent_habit(self):
        result = update_habit(99999, name="Новое имя")
        self.assertFalse(result)

    def test_update_habit_forbidden_field(self):
        user_id = self.create_test_user()
        habit = Habit("Чтение", "легкий", "учеба",
                      "ежедневно", "полезная")
        habit_id = create_habit(user_id, habit)

        result = update_habit(habit_id, user_id=999)

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
