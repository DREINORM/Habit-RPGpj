from telebot import types

from src.database.database import (
    delete_quest
)
from src.database.mapper import load_user_by_telegram_id

from .keyboards import create_quests_menu
from .revival import REVIVAL_QUEST_NAME, send_death_screen


def send_quests_list(bot, chat_id, user):
    visible_quests = [
        quest for quest in user.quests
        if quest.name != REVIVAL_QUEST_NAME
    ]

    if not visible_quests:
        bot.send_message(
            chat_id,
            "⚔️ У тебя пока нет квестов.\n"
            "Нажми кнопку ниже, чтобы создать первый!",
            reply_markup=create_quests_menu()
        )
        return

    text = "⚔️ Твои квесты: \n\n"
    markup = types.InlineKeyboardMarkup()

    for index, quest in enumerate(visible_quests, start=1):
        percent = quest.get_progress_percent()

        filled = round(percent / 10)
        progress_bar = "🟩" * filled + "⬜" * (10 - filled)

        status = "✅ Выполнен" if quest.is_completed else "⏳ В процессе"

        text += (
            f"{index}. **{quest.name}**\n"
            f"   {progress_bar} {percent}%\n"
            f"   🎯 Прогресс: {quest.progress}/{quest.target}\n"
            f"   📂 Категория: {quest.category}\n"
            f"   🪙 Награда: {quest.reward} золота\n"
            f"   Статус: {status}\n\n"
        )

        markup.add(
            types.InlineKeyboardButton(
                text=f"🗑️ Удалить: {quest.name}",
                callback_data=f"delete_quest:{quest.id}"
            )
        )

    bot.send_message(
        chat_id,
        text,
        parse_mode="Markdown",
        reply_markup=markup
    )

    bot.send_message(
        chat_id,
        "Управление квестами:",
        reply_markup=create_quests_menu()
    )


def register_handlers(bot):

    @bot.message_handler(
        func=lambda message: message.text == "⚔️ Квесты"
    )
    def quests(message):
        user = load_user_by_telegram_id(message.from_user.id)

        if user is None:
            bot.send_message(
                message.chat.id,
                "Персонаж не найден. Напиши /start."
            )
            return

        if not user.is_alive():
            send_death_screen(bot, message.chat.id, user)
            return

        send_quests_list(bot, message.chat.id, user)

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("delete_quest:")
    )
    def delete_quest_callback(call):
        quest_id = int(call.data.split(":")[1])
        user = load_user_by_telegram_id(call.from_user.id)

        if user is None:
            bot.answer_callback_query(
                call.id,
                "Персонаж не найден!",
                show_alert=True
            )
            return

        quest = next(
            (quest for quest in user.quests if quest.id == quest_id),
            None
        )

        if quest is None:
            bot.answer_callback_query(
                call.id,
                "Квест не найден!",
                show_alert=True
            )
            return

        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                text="✅ Да, удалить",
                callback_data=f"confirm_delete_quest:{quest_id}"
            ),
            types.InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_delete_quest"
            )
        )

        bot.answer_callback_query(call.id)

        bot.send_message(
            call.message.chat.id,
            f"⚠️ Ты действительно хочешь удалить квест «{quest.name}»?",
            reply_markup=markup
        )

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("confirm_delete_quest:")
    )
    def confirm_delete_quest_callback(call):
        quest_id = int(call.data.split(":")[1])
        user = load_user_by_telegram_id(call.from_user.id)

        if user is None:
            bot.answer_callback_query(
                call.id,
                "Персонаж не найден!",
                show_alert=True
            )
            return

        quest = next(
            (quest for quest in user.quests if quest.id == quest_id),
            None
        )

        if quest is None:
            bot.answer_callback_query(
                call.id,
                "Квест уже удалён!",
                show_alert=True
            )
            return

        quest_name = quest.name
        delete_quest(quest_id)

        bot.answer_callback_query(
            call.id,
            "Квест удалён!"
        )

        bot.edit_message_text(
            f"🗑️ Квест «{quest_name}» удалён.",
            call.message.chat.id,
            call.message.message_id
        )

        updated_user = load_user_by_telegram_id(call.from_user.id)

        if updated_user is not None:
            send_quests_list(bot, call.message.chat.id, updated_user)

    @bot.callback_query_handler(
        func=lambda call: call.data == "cancel_delete_quest"
    )
    def cancel_delete_quest_callback(call):
        bot.answer_callback_query(
            call.id,
            "Удаление отменено."
        )

        bot.edit_message_text(
            "❌ Удаление квеста отменено.",
            call.message.chat.id,
            call.message.message_id
        )