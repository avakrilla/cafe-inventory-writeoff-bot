from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def registration_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Да, давай знакомиться",
                callback_data="registration:yes"
            )
        ]
    ])


def approval_keyboard(telegram_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Впустить",
                callback_data=f"approve:{telegram_id}"
            ),
            InlineKeyboardButton(
                text="Не впускать",
                callback_data=f"reject:{telegram_id}"
            )
        ]
    ])


def main_menu(cafes, show_reports=False):
    keyboard = []

    for cafe in cafes:
        keyboard.append([
            InlineKeyboardButton(
                text=cafe["name"],
                callback_data=f"cafe:{cafe['id']}"
            )
        ])

    if show_reports:
        keyboard.append([
            InlineKeyboardButton(
                text="📊 Посмотреть отчёт",
                callback_data="report:menu"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def forms_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Срок годности",
                callback_data="form:expiry"
            )
        ],
        [
            InlineKeyboardButton(
                text="Ошибка приготовления",
                callback_data="form:mistake"
            )
        ],
        [
            InlineKeyboardButton(
                text="Питание персонала",
                callback_data="form:staff_food"
            )
        ],
        [
            InlineKeyboardButton(
                text="К выбору кофейни",
                callback_data="back:menu"
            )
        ]
    ])


def report_period_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="За день",
                callback_data="report:day"
            )
        ],
        [
            InlineKeyboardButton(
                text="За месяц",
                callback_data="report:month"
            )
        ],
        [
            InlineKeyboardButton(
                text="За год",
                callback_data="report:year"
            )
        ],
        [
            InlineKeyboardButton(
                text="В главное меню",
                callback_data="back:menu"
            )
        ]
    ])


def categories_keyboard(categories, form_code):
    keyboard = []

    for category in categories:
        keyboard.append([
            InlineKeyboardButton(
                text=category["name"],
                callback_data=f"category:{form_code}:{category['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            text="К выбору кофейни",
            callback_data="back:menu"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def products_keyboard(products):
    keyboard = []

    for product in products:
        keyboard.append([
            InlineKeyboardButton(
                text=product["name"],
                callback_data=f"product:{product['id']}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            text="К категориям",
            callback_data="back:categories"
        )
    ])

    keyboard.append([
        InlineKeyboardButton(
            text="К выбору кофейни",
            callback_data="back:menu"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def after_record_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Добавить ещё",
                callback_data="record:again"
            )
        ],
        [
            InlineKeyboardButton(
                text="К выбору кофейни",
                callback_data="back:menu"
            )
        ]
    ])
