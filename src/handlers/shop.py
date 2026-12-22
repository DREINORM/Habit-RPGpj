from telebot import types

from src.database.database import update_user
from src.database.mapper import load_user_by_telegram_id
from src.shop import SHOP_ITEMS, buy_item

from .revival import send_death_screen


def send_shop(bot, chat_id):
    text = "🛒 **Магазин Habit RPG**\n\n"
    markup = types.InlineKeyboardMarkup()

    for index, (name, item) in enumerate(SHOP_ITEMS.items()):
        price = item["price"]

        if item["effect"] == "heal":
            description = f"❤️ Восстанавливает {item['value']} HP"
        else:
            description = f"✨ Даёт {item['value']} XP"

        text += (
            f"**{name}**\n"
            f"{description}\n"
            f"🪙 Цена: {price} золота\n\n"
        )

        markup.add(
            types.InlineKeyboardButton(
                text=f"Купить: {name}",
                callback_data=f"shop_buy:{index}"
            )
        )

    bot.send_message(
        chat_id,
        text,
        parse_mode="Markdown",
        reply_markup=markup
    )


def register_handlers(bot):

    @bot.message_handler(
        func=lambda message: message.text == "🛒 Магазин"
    )
    def shop(message):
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

        send_shop(bot, message.chat.id)

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("shop_buy:")
    )
    def shop_buy_callback(call):
        user = load_user_by_telegram_id(call.from_user.id)

        if user is None:
            bot.answer_callback_query(
                call.id,
                "Персонаж не найден!",
                show_alert=True
            )
            return

        if not user.is_alive():
            bot.answer_callback_query(
                call.id,
                "Мёртвый персонаж не может пользоваться магазином!",
                show_alert=True
            )
            return

        try:
            index = int(call.data.split(":")[1])
            item_names = list(SHOP_ITEMS.keys())
            item_name = item_names[index]
        except (ValueError, IndexError):
            bot.answer_callback_query(
                call.id,
                "Некорректный товар!",
                show_alert=True
            )
            return

        item = SHOP_ITEMS[item_name]

        if item["effect"] == "heal":
            if user.health <= 0:
                bot.answer_callback_query(
                    call.id,
                    "Мёртвого персонажа нельзя лечить!",
                    show_alert=True
                )
                return

            if user.health >= 100:
                bot.answer_callback_query(
                    call.id,
                    "У тебя уже полное здоровье!",
                    show_alert=True
                )
                return

        if user.gold < item["price"]:
            bot.answer_callback_query(
                call.id,
                "Недостаточно золота!",
                show_alert=True
            )
            return

        if buy_item(user, item_name):
            update_user(
                user.id,
                level=user.level,
                xp=user.xp,
                gold=user.gold,
                health=user.health
            )

            bot.answer_callback_query(
                call.id,
                "Покупка успешна!"
            )

            bot.send_message(
                call.message.chat.id,
                f"✅ Ты приобрёл: {item_name}\n\n"
                f"❤️ Здоровье: {user.health}/100\n"
                f"✨ Уровень: {user.level}\n"
                f"Опыт: {user.xp}\n"
                f"🪙 Золото: {user.gold}"
            )
        else:
            bot.answer_callback_query(
                call.id,
                "Не удалось совершить покупку!",
                show_alert=True
            )