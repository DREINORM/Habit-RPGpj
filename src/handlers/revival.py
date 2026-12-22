from telebot import types

from src.quest import Quest
from src.database.database import create_quest, update_quest, update_user
from src.database.mapper import load_user_by_telegram_id

from .keyboards import create_main_menu


REVIVAL_QUEST_NAME = "__SYSTEM_REVIVAL_QUEST__"
REVIVAL_TARGET = 3

REVIVAL_TASKS = [
    "💧 Этап 1/3. Восстановление сил\n\n"
    "Выпей стакан воды и немного передохни.",

    "🏃 Этап 2/3. Возвращение энергии\n\n"
    "Сделай небольшую разминку или 10 приседаний.",

    "🧠 Этап 3/3. Возвращение к цели\n\n"
    "Составь план хотя бы из одного полезного дела на сегодня."
]


def send_revival_stage(bot, chat_id, quest):
    if quest.progress >= REVIVAL_TARGET:
        return

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            text="✅ Я выполнил испытание",
            callback_data=f"revive:{quest.progress}"
        )
    )

    bot.send_message(
        chat_id,
        REVIVAL_TASKS[quest.progress],
        reply_markup=markup
    )


def get_revival_quest(user):
    return next(
        (
            quest for quest in user.quests
            if quest.name == REVIVAL_QUEST_NAME
        ),
        None
    )


def ensure_revival_quest(user):
    quest = get_revival_quest(user)

    if quest is not None:
        if quest.is_completed:
            quest.progress = 0
            quest.is_completed = False
            update_quest(
                quest.id,
                progress=0,
                is_completed=False
            )
        return quest

    quest = Quest(
        name=REVIVAL_QUEST_NAME,
        category="любая",
        duration="короткий"
    )

    quest.target = REVIVAL_TARGET

    quest_id = create_quest(user.id, quest)

    if quest_id is None:
        return None

    quest.id = quest_id
    return quest


def send_death_screen(bot, chat_id, user):
    quest = ensure_revival_quest(user)

    if quest is None:
        bot.send_message(
            chat_id,
            "Не удалось создать квест воскрешения. Попробуй позже."
        )
        return

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            text="☠️ Испытание воскрешения",
            callback_data="revival_start"
        )
    )

    bot.send_message(
        chat_id,
        "💀 **Твой персонаж погиб!**\n\n"
        "❤️ Здоровье: 0/100\n\n"
        "Но это ещё не конец.\n"
        "Чтобы вернуться в мир живых, тебе предстоит "
        "пройти три этапа испытания.\n\n"
        f"⚔️ Прогресс: {quest.progress}/{REVIVAL_TARGET}",
        parse_mode="Markdown",
        reply_markup=markup
    )


def register_handlers(bot):

    @bot.callback_query_handler(
        func=lambda call: call.data == "revival_start"
    )
    def revival_start_callback(call):
        user = load_user_by_telegram_id(call.from_user.id)

        if user is None:
            bot.answer_callback_query(
                call.id,
                "Персонаж не найден!",
                show_alert=True
            )
            return

        if user.is_alive():
            bot.answer_callback_query(
                call.id,
                "Твой персонаж уже жив!"
            )
            return

        quest = ensure_revival_quest(user)

        if quest is None:
            bot.answer_callback_query(
                call.id,
                "Не удалось загрузить испытание.",
                show_alert=True
            )
            return

        bot.answer_callback_query(call.id)
        send_revival_stage(bot, call.message.chat.id, quest)

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("revive:")
    )
    def revival_progress_callback(call):
        user = load_user_by_telegram_id(call.from_user.id)

        if user is None:
            bot.answer_callback_query(
                call.id,
                "Персонаж не найден!",
                show_alert=True
            )
            return

        if user.is_alive():
            bot.answer_callback_query(
                call.id,
                "Ты уже воскрес!"
            )
            return

        quest = get_revival_quest(user)

        if quest is None:
            bot.answer_callback_query(
                call.id,
                "Квест воскрешения не найден.",
                show_alert=True
            )
            return

        try:
            stage = int(call.data.split(":")[1])
        except (ValueError, IndexError):
            bot.answer_callback_query(
                call.id,
                "Некорректный этап.",
                show_alert=True
            )
            return

        if stage != quest.progress:
            bot.answer_callback_query(
                call.id,
                "Этот этап уже пройден или недоступен.",
                show_alert=True
            )
            return

        quest.progress += 1

        if quest.progress >= REVIVAL_TARGET:
            quest.is_completed = True

            update_quest(
                quest.id,
                progress=quest.progress,
                is_completed=True
            )

            user.health = 30

            update_user(
                user.id,
                health=user.health
            )

            bot.answer_callback_query(
                call.id,
                "Испытание пройдено!"
            )

            bot.send_message(
                call.message.chat.id,
                "✨ **ВОСКРЕШЕНИЕ!**\n\n"
                "Ты преодолел все испытания и вернулся в мир живых!\n\n"
                "❤️ Здоровье: 30/100\n"
                "⚔️ Приключение продолжается!",
                parse_mode="Markdown",
                reply_markup=create_main_menu()
            )

            return

        update_quest(
            quest.id,
            progress=quest.progress
        )

        bot.answer_callback_query(
            call.id,
            "Этап пройден!"
        )

        bot.send_message(
            call.message.chat.id,
            f"✅ Испытание пройдено!\n"
            f"Прогресс: {quest.progress}/{REVIVAL_TARGET}"
        )

        send_revival_stage(bot, call.message.chat.id, quest)