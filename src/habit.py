
from datetime import datetime, timedelta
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
        self.missed_history = []    
        self.last_missed_check = None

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
        if not user.is_alive():
            return False

        
        if not self.can_complete():
            return False
        reward = self.calculate_reward(user)
        
        today = datetime.now()
        self.completion_history.append(today)
        self.last_completed = today

        user.add_xp(reward)
        return reward
     

    def calculate_reward(self, user):
        return int(user.get_required_xp() * 0.15 * self.TYPE_MULTIPLIERS[self.habit_type] * self.DIFFICULTY_MULTIPLIERS[self.difficulty])

    def get_missed_dates(self):
        today = datetime.now().date()
        missed_dates = []

        if self.last_missed_check is None:
            check_date = self.created_at.date() + timedelta(days=1)
        else:
            check_date = self.last_missed_check + timedelta(days=1)
        while check_date < today:

            if self.frequency == "ежедневно":
                period_id = check_date

            elif self.frequency == "по выбранным дням":
                if check_date.weekday() not in self.days:
                    check_date += timedelta(days=1)
                    continue

                period_id = check_date

            elif self.frequency == "еженедельно":
                if check_date.weekday() != 6:
                    check_date += timedelta(days=1)
                    continue

                period_id = check_date.isocalendar()[:2]

            if self.frequency == "еженедельно":
                completed = any(
                    completion.isocalendar()[:2] == period_id
                    for completion in self.completion_history
                )
            else:
                completed = any(
                    completion.date() == period_id
                    for completion in self.completion_history
                )

            if not completed and period_id not in self.missed_history:
                missed_dates.append(period_id)

            check_date += timedelta(days=1)

        self.last_missed_check = today - timedelta(days=1)
        self.missed_history.extend(missed_dates)

        return missed_dates
        
    def calculate_penalty(self, user):
        missed = self.get_missed_dates()
        total_damage = 0

        if self.difficulty == "легкий":
            damage = 5
        elif self.difficulty == "средний":
            damage = 10
        else:
            damage = 20

        for _ in missed:
            user.take_damage(damage)
            total_damage += damage

        return total_damage