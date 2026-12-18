
import unittest
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import mapper
from src.database.database import (
    Base,
    UserModel,
    HabitModel,
    HabitHistoryModel,
    QuestModel,
)


class TestMapper(unittest.TestCase):

    def setUp(self):
        # Отдельная временная БД для каждого теста
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        Base.metadata.create_all(self.engine)

        self.SessionTest = sessionmaker(bind=self.engine)

        # Подменяем фабрику сессий в mapper
        self.old_session_local = mapper.SessionLocal
        mapper.SessionLocal = self.SessionTest

    def tearDown(self):
        mapper.SessionLocal = self.old_session_local
        self.engine.dispose()

    def test_user_model_to_object(self):
        user_model = UserModel(
            id=1,
            name="Michael",
            level=5,
            xp=20,
            gold=100,
            health=80,
            telegram_id=300003
        )

        user = mapper.user_model_to_object(user_model)

        self.assertEqual(user.name, "Michael")
        self.assertEqual(user.level, 5)
        self.assertEqual(user.xp, 20)
        self.assertEqual(user.gold, 100)
        self.assertEqual(user.health, 80)

    def test_habit_model_to_object(self):
        created_at = datetime(2026, 12, 1)
        completed_at = datetime(2026, 12, 15, 12)
        missed_at = datetime(2026, 12, 16)

        habit_model = HabitModel(
            id=1,
            user_id=1,
            name="Чтение",
            difficulty="легкий",
            category="учеба",
            frequency="ежедневно",
            habit_type="полезная",
            created_at=created_at,
            last_completed=completed_at,
            last_missed_check=missed_at,
            days=None,
        )

        habit_model.habit_history = [
            HabitHistoryModel(
                date=completed_at,
                status="completed",
                xp_earned=5,
                penalty=0,
            ),
            HabitHistoryModel(
                date=missed_at,
                status="missed",
                xp_earned=0,
                penalty=5,
            ),
        ]

        habit = mapper.habit_model_to_object(habit_model)

        self.assertEqual(habit.name, "Чтение")
        self.assertEqual(habit.created_at, created_at)
        self.assertEqual(habit.last_completed, completed_at)
        self.assertEqual(habit.last_missed_check, missed_at.date())
        self.assertEqual(habit.completion_history, [completed_at])
        self.assertEqual(habit.missed_history, [missed_at.date()])

    def test_quest_model_to_object(self):
        quest_model = QuestModel(
            id=1,
            user_id=1,
            name="Прочитать книгу",
            category="учеба",
            duration="короткий",
            target=5,
            progress=3,
            xp_accumulated=40,
            is_completed=False,
        )

        quest = mapper.quest_model_to_object(quest_model)

        self.assertEqual(quest.name, "Прочитать книгу")
        self.assertEqual(quest.category, "учеба")
        self.assertEqual(quest.duration, "короткий")
        self.assertEqual(quest.target, 5)
        self.assertEqual(quest.progress, 3)
        self.assertEqual(quest.xp_accumulated, 40)
        self.assertFalse(quest.is_completed)

    def test_load_user_with_habits_and_quests(self):
        with self.SessionTest.begin() as session:
            user_model = UserModel(
                name="Michael",
                level=3,
                xp=15,
                gold=50,
                health=90,
                telegram_id = 300003
            )

            user_model.habits.append(
                HabitModel(
                    name="Чтение",
                    difficulty="легкий",
                    category="учеба",
                    frequency="ежедневно",
                    habit_type="полезная",
                    days=None,
                )
            )

            user_model.quests.append(
                QuestModel(
                    name="Учиться",
                    category="учеба",
                    duration="короткий",
                    target=5,
                    progress=2,
                    xp_accumulated=30,
                    is_completed=False,
                )
            )

            session.add(user_model)
            session.flush()
            user_id = user_model.id

        user = mapper.load_user(user_id)

        self.assertEqual(user.name, "Michael")
        self.assertEqual(user.level, 3)
        self.assertEqual(user.xp, 15)
        self.assertEqual(user.gold, 50)
        self.assertEqual(user.health, 90)

        self.assertEqual(len(user.habits), 1)
        self.assertEqual(user.habits[0].name, "Чтение")

        self.assertEqual(len(user.quests), 1)
        self.assertEqual(user.quests[0].name, "Учиться")
        self.assertEqual(user.quests[0].progress, 2)

    def test_load_nonexistent_user(self):
        user = mapper.load_user(999999)

        self.assertIsNone(user)


if __name__ == "__main__":
    unittest.main()
