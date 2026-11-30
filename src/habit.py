
from datetime import datetime
from src.users import User
class Habit:
    def __init__(self, name, difficulty, category, frequency, habit_type, days=None):
        self.name = name
        self.difficulty = difficulty.strip().lower()
        self.category = category.strip().lower()
        self.frequency = frequency.strip().lower()
        self.habit_type = habit_type.strip().lower()
        self.created_at = datetime.now()
        self.completion_history = []
        self.last_completed = None

        if self.difficulty not in ["легкий", "средний", "тяжелый"]:
            raise ValueError("Неизвестная сложность")

        if self.category not in ["работа", "учеба", "спорт", "творчество", "разум"]:
            raise ValueError("Неизвестная категория")

        if self.habit_type not in ["полезная", "плохая"]:
            raise ValueError("Неизвестный тип привычки")

        if self.frequency not in ["ежедневно", "еженедельно", "по выбранным дням"]:
            raise ValueError("Неправильный ввод")

        if self.frequency == "по выбранным дням":
            if days is None:
                raise ValueError("Необходимо выбрать дни недели")

            if not isinstance(days, list):
                raise ValueError("Дни недели должны быть списком")

            if not days:
                raise ValueError("Список дней не может быть пустым")

            if any(type(day) != int for day in days):
                raise ValueError("Только целые числа!")

            if any(day < 0 or day > 6 for day in days):
                raise ValueError("Такого дня нет")

        elif self.frequency in ["ежедневно", "еженедельно"]:
            if days is not None:
                raise ValueError("Не нужно указывать дни недели")
        
        self.days = days

    DIFFICULTY_MULTIPLIERS = {
        "легкий": 0.8,
        "средний": 1.0,
        "тяжелый": 1.5
    }

    TYPE_MULTIPLIERS = {
        "полезная": 1.0,
        "плохая": 0.5
    }

    def can_complete(self):
        today = datetime.now()

        if self.frequency == "ежедневно":
            if self.last_completed is None:
                return True

            if today.date() != self.last_completed.date():
                return True

            return False

        elif self.frequency == "по выбранным дням":
            if today.weekday() not in self.days:
                return False

            if self.last_completed is None:
                return True

            if today.date() != self.last_completed.date():
                return True

            return False

        elif self.frequency == "еженедельно":
            if self.last_completed is None:
                return True

            if today.isocalendar()[:2] > self.last_completed.isocalendar()[:2]:
                return True

            return False
        
    def complete(self, user):
        if not self.can_complete():
            return False
        reward = self.calculate_reward(user)
        
        today = datetime.now()
        self.completion_history.append(today)
        self.last_completed = today

        user.add_xp(reward)

        return True
     

    def calculate_reward(self, user):
        return int(user.get_required_xp() * 0.15 * self.TYPE_MULTIPLIERS[self.habit_type] * self.DIFFICULTY_MULTIPLIERS[self.difficulty])
