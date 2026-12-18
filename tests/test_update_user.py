
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database import database
from src.database.database import create_user, update_user, get_user


class TestUpdateUser(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        database.Base.metadata.create_all(self.engine)

        self.TestSessionLocal = sessionmaker(bind=self.engine)

        self.patcher = patch.object(
            database, "SessionLocal", self.TestSessionLocal
        )
        self.patcher.start()

        self.telegram_id = 100001
        self.user_id = database.create_user("Misha", self.telegram_id)

    def tearDown(self):
        self.patcher.stop()
        self.engine.dispose()

    def test_get_user_by_telegram_id(self):
        user = database.get_user_by_telegram_id(self.telegram_id)

        self.assertIsNotNone(user)
        self.assertEqual(user.id, self.user_id)
        self.assertEqual(user.name, "Misha")
        self.assertEqual(user.telegram_id, self.telegram_id)

    def test_get_user_by_unknown_telegram_id(self):
        self.assertIsNone(database.get_user_by_telegram_id(999999999))

    def test_telegram_id_is_unique(self):
        from sqlalchemy.exc import IntegrityError

        with self.assertRaises(IntegrityError):
            database.create_user("Another user", self.telegram_id)

    def test_update_one_field(self):
        result = database.update_user(self.user_id, name="Michael")

        self.assertTrue(result)

        user = database.get_user(self.user_id)
        self.assertEqual(user.name, "Michael")

    def test_update_multiple_fields(self):
        result = database.update_user(
            self.user_id,
            name="Michael",
            level=5,
            xp=100,
            gold=250,
            health=80
        )

        self.assertTrue(result)

        user = database.get_user(self.user_id)

        self.assertEqual(user.name, "Michael")
        self.assertEqual(user.level, 5)
        self.assertEqual(user.xp, 100)
        self.assertEqual(user.gold, 250)
        self.assertEqual(user.health, 80)

    def test_update_nonexistent_user(self):
        result = database.update_user(999, name="Michael")

        self.assertFalse(result)

    def test_update_without_fields(self):
        result = database.update_user(self.user_id)

        self.assertFalse(result)

    def test_update_forbidden_field(self):
        result = database.update_user(self.user_id, id=999)

        self.assertFalse(result)

        user = database.get_user(self.user_id)
        self.assertEqual(user.id, self.user_id)

    def test_update_with_unknown_field(self):
        result = database.update_user(self.user_id, nickname="Misha")

        self.assertFalse(result)

    def test_update_does_not_change_other_fields(self):
        result = database.update_user(self.user_id, gold=500)

        self.assertTrue(result)

        user = database.get_user(self.user_id)

        self.assertEqual(user.gold, 500)
        self.assertEqual(user.name, "Misha")
        self.assertEqual(user.level, 1)
        self.assertEqual(user.xp, 0)
        self.assertEqual(user.health, 100)

    def test_update_user_invalid_name(self):
        user_id = create_user("Michael", 100002)

        self.assertFalse(update_user(user_id, name=""))
        self.assertFalse(update_user(user_id, name="   "))

    def test_update_user_invalid_level(self):
        user_id = create_user("Michael", 100002)

        self.assertFalse(update_user(user_id, level=0))
        self.assertFalse(update_user(user_id, level=-1))

    def test_update_user_invalid_xp_and_gold(self):
        user_id = create_user("Michael", 100002)

        self.assertFalse(update_user(user_id, xp=-10))
        self.assertFalse(update_user(user_id, gold=-10))

    def test_update_user_invalid_health(self):
        user_id = create_user("Michael", 100002)

        self.assertFalse(update_user(user_id, health=-1))
        self.assertFalse(update_user(user_id, health=101))

    def test_update_user_invalid_types(self):
        user_id = create_user("Michael", 100002)

        self.assertFalse(update_user(user_id, level="five"))
        self.assertFalse(update_user(user_id, xp=1.5))
        self.assertFalse(update_user(user_id, health=True))


if __name__ == "__main__":
    unittest.main()
