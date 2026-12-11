

SHOP_ITEMS = {
    "Малое зелье здоровья": {
        "price": 20,
        "effect": "heal",
        "value": 25
    },
    "Большое зелье здоровья": {
        "price": 40,
        "effect": "heal",
        "value": 50
    },
    "Малый эликсир опыта": {
        "price": 35,
        "effect": "xp",
        "value": 15
    },
    "Большое зелье опыта": {
        "price": 75,
        "effect": "xp",
        "value": 35
    }

}

def show_items():
    items_text = ""
    for name, item in SHOP_ITEMS.items():
        price = item["price"]
        items_text += f"{name} - {price} золота\n"
    return items_text

def apply_effect(user, item):
    if item["effect"] == "xp":
        user.add_xp(item["value"])
    elif item["effect"] == "heal":
        user.heal(item["value"])
    return False
def buy_item(user, item_name):
    item = SHOP_ITEMS[item_name]
    if user.spend_gold(item["price"]):
        apply_effect(user, item)
    else:
        return False
    return True