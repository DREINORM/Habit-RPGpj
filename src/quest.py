from src.habit import Habit
from src.users import User
class Quest:
    def __init__(self, name, category, duration):
        self.name = name
        self.category = category.strip().lower()
        self.duration = duration.strip().lower
        self.target = self.QUESTS_TARGET[self.duration]
        self.reward = self.QUESTS_REWARD[self.duration]
        self.progress = 0
        self.is_completed = False
        self.xp_accumulated = 0

        if self.category not in ["работа", "учеба", "спорт", "творчество", "разум", "любая"]:
            raise ValueError("Неизвестная категория")

        if self.duration not in ["короткий", "средний", "длинный"]:
            raise ValueError("Неизвестная продолжительность")

        
    QUESTS_TARGET = {
        "короткий": 5,
        "средний": 10,
        "длинный": 20 
        }

    QUESTS_REWARD = {
        "короткий": 20
        "средний": 60
        "длинный": 150
        }


    def check_completion(self):
        if self.is_completed:
            return False
        
        if self.progress == self.target:
            self.is_completed = True 
            return True
        return False


    def update_progress(self, habit, xp_earned):
        if self.check_completion():
            return False

        if self.category == habit.category or self.category == "любая":
            self.progress += 1
            self.xp_accumulated += xp_earned
            return True

        return False


    def get_progress_percent(self):
        return int(self.progress * 100 / self.target)   


    def calculate_EXP(self):
        if self.progress == 0:
            return 0
        return int(self.xp_accumulated / self.progress * self.target)

    
    def complete(self,user):
        if self.check_completion():
            user.add_gold(self.reward)
            user.add_xp(self.calculate_EXP())

            return True
        
        return False



