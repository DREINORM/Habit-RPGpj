def complete_habit(user, habit, active_quests):
    xp_earned = habit.complete(user)

    if xp_earned is False:
        return False

    for quest in active_quests:
        quest.update_progress(habit, xp_earned)

        if quest.check_completion():
            quest.complete(user)

    return xp_earned
