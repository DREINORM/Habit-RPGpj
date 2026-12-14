
import unittest

from src.users import User
from src.shop import show_items, buy_item, SHOP_ITEMS


class TestShop(unittest.TestCase):

    def setUp(self):
        self.user = User("Тестовый игрок")
        self.user.gold = 100

    def test_show_items(self):
        items_text = show_items()

        for item_name, item in SHOP_ITEMS.items():
            self.assertIn(item_name, items_text)
            self.assertIn(str(item["price"]), items_text)

    def test_buy_xp_potion(self):
        item_name = "Малый эликсир опыта"
        initial_gold = self.user.gold
        initial_xp = self.user.xp

        result = buy_item(self.user, item_name)

        self.assertTrue(result)
        self.assertEqual(self.user.gold, initial_gold - SHOP_ITEMS[item_name]["price"])
        self.assertNotEqual(self.user.xp, initial_xp)

    def test_buy_health_potion(self):
        item_name = "Малое зелье здоровья"
        self.user.health = 50
        initial_gold = self.user.gold

        result = buy_item(self.user, item_name)

        self.assertTrue(result)
        self.assertEqual(self.user.gold, initial_gold - SHOP_ITEMS[item_name]["price"])
        self.assertEqual(self.user.health, 75)

    def test_not_enough_gold(self):
        self.user.gold = 5
        initial_health = self.user.health

        result = buy_item(self.user, "Малое зелье здоровья")

        self.assertFalse(result)
        self.assertEqual(self.user.gold, 5)
        self.assertEqual(self.user.health, initial_health)

    def test_unknown_item(self):
        initial_gold = self.user.gold

        result = buy_item(self.user, "Несуществующее зелье")

        self.assertFalse(result)
        self.assertEqual(self.user.gold, initial_gold)

    def test_health_cannot_exceed_100(self):
        self.user.health = 90

        result = buy_item(self.user, "Большое зелье здоровья")

        self.assertTrue(result)
        self.assertEqual(self.user.health, 100)
        
    def test_cannot_buy_healing_potion_at_full_health(self):
        self.user.health = 100
        initial_gold = self.user.gold

        result = buy_item(self.user, "Малое зелье здоровья")

        self.assertFalse(result)
        self.assertEqual(self.user.gold, initial_gold)
        self.assertEqual(self.user.health, 100)

if __name__ == "__main__":
    unittest.main()
