
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from config import OWNER_ID, REPORT_ACCESS_USER_ID
from database import (
    get_user,
    get_cafes,
    create_registration_request,
    get_registration_request,
    approve_user,
    reject_user,
)
from keyboards import (
    registration_keyboard,
    approval_keyboard,
    main_menu,
)

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message):
    user = message.from_user

    if user is None:
        return

    db_user = await get_user(user.id)

    if db_user:
        cafes = await get_cafes()

        await message.answer(
            f"Привет, {user.first_name}!\n\nВыбирай, что будем записывать.",
            reply_markup=main_menu(
                cafes,
                show_reports=(user.id == REPORT_ACCESS_USER_ID)
            )
        )
        return

    request = await get_registration_request(user.id)

    if request:
        await message.answer(
            "Твоя заявка уже у Сплин. Ждём решения!"
        )
        return

    await message.answer(
        "Я тебя не знаю. Ты хочешь со мной познакомиться?",
        reply_markup=registration_keyboard()
    )


@router.callback_query(F.data == "registration:yes")
async def registration_yes(callback: CallbackQuery):
    user = callback.from_user

    if await get_user(user.id):
        cafes = await get_cafes()

        await callback.message.edit_text(
            "Мы уже знакомы! Выбирай, что будем записывать.",
            reply_markup=main_menu(
                cafes,
                show_reports=(user.id == REPORT_ACCESS_USER_ID)
            )
        )
        await callback.answer()
        return

    await create_registration_request(user)

    username = f"@{user.username}" if user.username else "нет username"

    await callback.message.edit_text(
        "Заявка отправлена. Теперь ждём решения Сплин."
    )

    try:
        await callback.bot.send_message(
            OWNER_ID,
            "Постучался новый зуммер!\n\n"
            f"Имя: {user.full_name}\n"
            f"Username: {username}\n"
            f"Telegram ID: {user.id}\n\n"
            "Впускаем?",
            reply_markup=approval_keyboard(user.id)
        )
    except Exception:
        await callback.message.answer(
            "Заявка сохранена, но не удалось уведомить Сплин. "
            "Попробуй немного позже."
        )

    await callback.answer()


@router.callback_query(F.data.startswith("approve:"))
async def approve_handler(callback: CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("Это не для тебя.", show_alert=True)
        return

    telegram_id = int(callback.data.split(":")[1])

    success = await approve_user(telegram_id)

    if not success:
        await callback.message.edit_text(
            "Заявка уже обработана или не найдена."
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "Новый зуммер добавлен в базу."
    )

    await callback.bot.send_message(
        telegram_id,
        "Мне сказали, что мне можно с тобой общаться. "
        "Набери ещё раз /start, чтобы начать."
    )

    await callback.answer("Пользователь добавлен!")


@router.callback_query(F.data.startswith("reject:"))
async def reject_handler(callback: CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("Это не для тебя.", show_alert=True)
        return

    telegram_id = int(callback.data.split(":")[1])

    await reject_user(telegram_id)

    await callback.message.edit_text(
        "Заявка отклонена. Пользователь не добавлен."
    )

    try:
        await callback.bot.send_message(
            telegram_id,
            "Пока мне не разрешили с тобой общаться."
        )
    except Exception:
        pass

    await callback.answer("Заявка отклонена.")
