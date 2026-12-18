
import unittest
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.database import (
    Base,
    UserModel,
    HabitModel,
    HabitHistoryModel,
    QuestModel,
)


class TestDatabaseRelationships(unittest.TestCase):

    def setUp(self):
        # Отдельная временная база для тестов
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)

        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_user_habit_history_relationship(self):
        user = UserModel(name="TestUser", telegram_id=400001)

        habit = HabitModel(
            name="Чтение",
            difficulty="легкий",
            category="разум",
            frequency="ежедневно",
            habit_type="полезная",
            user=user,
        )

        history_1 = HabitHistoryModel(
            date=datetime(2026, 12, 16, 20, 0),
            status="completed",
            xp_earned=15,
            penalty=0,
            habit=habit,
        )

        history_2 = HabitHistoryModel(
            date=datetime(2026, 12, 17, 20, 0),
            status="missed",
            xp_earned=0,
            penalty=10,
            habit=habit,
        )

        self.session.add(user)
        self.session.commit()

        self.session.expire_all()

        saved_user = self.session.get(UserModel, user.id)

        # Проверяем связь User -> Habit
        self.assertEqual(len(saved_user.habits), 1)

        saved_habit = saved_user.habits[0]

        self.assertEqual(saved_habit.name, "Чтение")
        self.assertEqual(saved_habit.user.id, saved_user.id)

        # Проверяем связь Habit -> HabitHistory
        self.assertEqual(len(saved_habit.habit_history), 2)

        self.assertEqual(
            {record.status for record in saved_habit.habit_history},
            {"completed", "missed"},
        )

        self.assertEqual(
            sum(record.xp_earned for record in saved_habit.habit_history),
            15,
        )

    def test_user_quest_relationship(self):
        user = UserModel(name="TestUser", telegram_id=400002)

        quest_1 = QuestModel(
            name="Спортивный марафон",
            category="спорт",
            duration="короткий",
            target=5,
            progress=2,
            xp_accumulated=30,
            is_completed=False,
            user=user,
        )

        quest_2 = QuestModel(
            name="Читатель",
            category="разум",
            duration="средний",
            target=10,
            progress=10,
            xp_accumulated=150,
            is_completed=True,
            user=user,
        )

        self.session.add(user)
        self.session.commit()

        self.session.expire_all()

        saved_user = self.session.get(UserModel, user.id)

        # Проверяем связь User -> Quest
        self.assertEqual(len(saved_user.quests), 2)

        saved_quests = saved_user.quests

        self.assertEqual(
            {quest.name for quest in saved_quests},
            {"Спортивный марафон", "Читатель"},
        )

        # Проверяем данные квестов
        active_quest = next(
            quest for quest in saved_quests
            if quest.name == "Спортивный марафон"
        )

        completed_quest = next(
            quest for quest in saved_quests
            if quest.name == "Читатель"
        )

        self.assertEqual(active_quest.progress, 2)
        self.assertFalse(active_quest.is_completed)

        self.assertEqual(completed_quest.progress, 10)
        self.assertTrue(completed_quest.is_completed)

        # Проверяем обратную связь Quest -> User
        for quest in saved_quests:
            self.assertEqual(quest.user.id, saved_user.id)


if __name__ == "__main__":
    unittest.main()
