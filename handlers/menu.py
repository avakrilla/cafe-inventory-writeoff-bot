
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from config import REPORT_ACCESS_USER_ID
from database import get_user, get_cafes, get_cafe, get_categories, get_products
from keyboards import (
    main_menu,
    forms_keyboard,
    categories_keyboard,
    products_keyboard,
)

router = Router()


async def authorized(callback):
    return await get_user(callback.from_user.id)


@router.callback_query(F.data.startswith("cafe:"))
async def cafe_handler(callback: CallbackQuery, state: FSMContext):
    if not await authorized(callback):
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    try:
        cafe_id = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кофейня.", show_alert=True)
        return

    cafe = await get_cafe(cafe_id)

    if not cafe:
        await callback.answer("Кофейня не найдена.", show_alert=True)
        return

    await state.clear()
    await state.update_data(cafe_id=cafe_id)

    await callback.message.edit_text(
        f"Кофейня: {cafe['name']}\n\n"
        "Что будем списывать?",
        reply_markup=forms_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("form:"))
async def form_handler(callback: CallbackQuery, state: FSMContext):
    if not await authorized(callback):
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    data = await state.get_data()
    cafe_id = data.get("cafe_id")

    if not cafe_id or not await get_cafe(cafe_id):
        await callback.answer(
            "Сначала выбери кофейню.",
            show_alert=True
        )
        return

    form_code = callback.data.split(":")[1]
    categories = await get_categories(form_code)

    if not categories:
        await callback.answer("Категории не найдены.", show_alert=True)
        return

    await state.update_data(form_code=form_code)

    await callback.message.edit_text(
        "Выбери категорию:",
        reply_markup=categories_keyboard(categories, form_code)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("category:"))
async def category_handler(callback: CallbackQuery, state: FSMContext):
    if not await authorized(callback):
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    data = await state.get_data()
    cafe_id = data.get("cafe_id")

    if not cafe_id or not await get_cafe(cafe_id):
        await callback.answer("Сначала выбери кофейню.", show_alert=True)
        return

    try:
        _, form_code, category_id = callback.data.split(":")
        category_id = int(category_id)
    except (ValueError, IndexError):
        await callback.answer("Некорректная категория.", show_alert=True)
        return

    products = await get_products(form_code, category_id)

    if not products:
        await callback.answer("В этой категории нет товаров.", show_alert=True)
        return

    await state.update_data(
        form_code=form_code,
        category_id=category_id
    )

    await callback.message.edit_text(
        "Выбери товар:",
        reply_markup=products_keyboard(products)
    )
    await callback.answer()


@router.callback_query(F.data == "back:menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    if not await authorized(callback):
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    await state.clear()
    cafes = await get_cafes()

    await callback.message.edit_text(
        "Выбери кофейню:",
        reply_markup=main_menu(
            cafes,
            show_reports=(callback.from_user.id == REPORT_ACCESS_USER_ID)
        )
    )
    await callback.answer()


@router.callback_query(F.data == "back:categories")
async def back_to_categories(callback: CallbackQuery, state: FSMContext):
    if not await authorized(callback):
        await callback.answer("У тебя нет доступа.", show_alert=True)
        return

    data = await state.get_data()
    form_code = data.get("form_code")
    cafe_id = data.get("cafe_id")

    if not form_code or not cafe_id or not await get_cafe(cafe_id):
        await callback.answer("Начни с выбора кофейни.", show_alert=True)
        return

    categories = await get_categories(form_code)

    await callback.message.edit_text(
        "Выбери категорию:",
        reply_markup=categories_keyboard(categories, form_code)
    )
    await callback.answer()
