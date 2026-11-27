from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from database import (
    get_user,
    get_product,
    get_cafe,
    save_record,
    get_products,
)
from keyboards import products_keyboard, after_record_keyboard
from states import RecordStates

router = Router()


@router.callback_query(F.data.startswith("product:"))
async def product_handler(callback: CallbackQuery, state: FSMContext):
    user = await get_user(callback.from_user.id)

    if not user:
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    try:
        product_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректный товар.", show_alert=True)
        return

    product = await get_product(product_id)

    if not product:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    data = await state.get_data()
    cafe_id = data.get("cafe_id")
    cafe = await get_cafe(cafe_id) if cafe_id else None

    if (
        not data.get("form_code")
        or not data.get("category_id")
        or not cafe
    ):
        await callback.answer("Начни выбор заново.", show_alert=True)
        return

    await state.update_data(product_id=product_id)
    await state.set_state(RecordStates.waiting_quantity)

    await callback.message.edit_text(
        f"Товар: {product['name']}\n\n"
        f"Укажи количество в {product['unit']}."
    )

    await callback.answer()


@router.message(RecordStates.waiting_quantity)
async def quantity_handler(message: Message, state: FSMContext):
    user = await get_user(message.from_user.id)

    if not user:
        await state.clear()
        await message.answer("У тебя нет доступа.")
        return

    raw_quantity = (message.text or "").strip().replace(",", ".")

    try:
        quantity = float(raw_quantity)

        if quantity <= 0 or quantity > 1000000:
            raise ValueError

    except ValueError:
        await message.answer(
            "Нужно указать положительное число.\n"
            "Например: 3 или 250."
        )
        return

    data = await state.get_data()

    product_id = data.get("product_id")
    form_code = data.get("form_code")
    cafe_id = data.get("cafe_id")
    cafe = await get_cafe(cafe_id) if cafe_id else None

    if not product_id or not form_code or not cafe:
        await state.clear()
        await message.answer(
            "Что-то пошло не так. Начни сначала командой /start."
        )
        return

    product = await get_product(product_id)

    if not product:
        await state.clear()
        await message.answer("Товар не найден. Начни сначала.")
        return

    try:
        await save_record(
            user_id=user["id"],
            form_code=form_code,
            product_id=product_id,
            quantity=quantity,
            cafe_id=cafe_id
        )
    except ValueError as error:
        await state.clear()
        await message.answer(f"Не удалось сохранить запись: {error}")
        return

    quantity_text = f"{quantity:g}"

    await state.set_state(None)

    await message.answer(
        "Запись сохранена!\n\n"
        f"Кофейня: {cafe['name']}\n"
        f"{product['name']}\n"
        f"Количество: {quantity_text} {product['unit']}",
        reply_markup=after_record_keyboard()
    )


@router.callback_query(F.data == "record:again")
async def record_again(callback: CallbackQuery, state: FSMContext):
    user = await get_user(callback.from_user.id)

    if not user:
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    data = await state.get_data()

    form_code = data.get("form_code")
    category_id = data.get("category_id")
    cafe_id = data.get("cafe_id")
    cafe = await get_cafe(cafe_id) if cafe_id else None

    if not form_code or not category_id or not cafe:
        await callback.answer("Начни с выбора кофейни.", show_alert=True)
        return

    products = await get_products(form_code, category_id)

    if not products:
        await callback.answer("В этой категории больше нет товаров.", show_alert=True)
        return

    await callback.message.edit_text(
        "Выбери следующий товар:",
        reply_markup=products_keyboard(products)
    )

    await callback.answer()
