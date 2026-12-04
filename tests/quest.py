
class Quest:
    def __init__(self, name, category, difficulty, target, reward):
        self.name = name
        self.category = category
        self.difficulty = difficulty
        self.target = target
        self.reward = reward
        self.progress = 0
        self.is_completed = False
        