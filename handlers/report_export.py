import calendar
from datetime import datetime, timedelta

import traceback
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, BufferedInputFile
from aiogram.fsm.context import FSMContext

from config import REPORT_ACCESS_USER_ID
from database import get_user, get_report_records, get_cafes
from keyboards import report_period_keyboard, main_menu
from states import ReportStates
from report_pdf import build_report_pdf

router = Router()


PERIODS = {
    "day": {
        "prompt": "Введи дату в формате ДД.ММ.ГГГГ\nНапример: 26.11.2026",
        "format": "%d.%m.%Y",
    },
    "month": {
        "prompt": "Введи месяц в формате ММ.ГГГГ\nНапример: 11.2026",
        "format": "%m.%Y",
    },
    "year": {
        "prompt": "Введи год в формате ГГГГ\nНапример: 2026",
        "format": "%Y",
    },
}


async def report_access(user_id):
    if user_id != REPORT_ACCESS_USER_ID:
        return False

    return bool(await get_user(user_id))


@router.callback_query(F.data == "report:menu")
async def report_menu(callback: CallbackQuery, state: FSMContext):
    if not await report_access(callback.from_user.id):
        await callback.answer("Отчёты пока недоступны.", show_alert=True)
        return

    await state.clear()
    await state.set_state(ReportStates.waiting_period)

    await callback.message.edit_text(
        "За какой период сформировать отчёт?",
        reply_markup=report_period_keyboard()
    )
    await callback.answer()


@router.callback_query(
    ReportStates.waiting_period,
    F.data.in_({"report:day", "report:month", "report:year"})
)
async def choose_report_period(
    callback: CallbackQuery,
    state: FSMContext
):
    if not await report_access(callback.from_user.id):
        await callback.answer("Отчёты пока недоступны.", show_alert=True)
        return

    period = callback.data.split(":")[1]
    await state.update_data(report_period=period)
    await state.set_state(ReportStates.waiting_date)

    await callback.message.edit_text(PERIODS[period]["prompt"])
    await callback.answer()


@router.message(ReportStates.waiting_date)
async def receive_report_date(message: Message, state: FSMContext):
    user_id = message.from_user.id

    if not await report_access(user_id):
        await state.clear()
        await message.answer("Отчёты пока недоступны.")
        return

    data = await state.get_data()
    period = data.get("report_period")

    if period not in PERIODS:
        await state.clear()
        await message.answer("Начни формирование отчёта заново через меню.")
        return

    raw_date = (message.text or "").strip()

    try:
        selected = datetime.strptime(
            raw_date,
            PERIODS[period]["format"]
        )

        # Проверяем, что строка полностью соответствует формату.
        if selected.strftime(PERIODS[period]["format"]) != raw_date:
            raise ValueError

    except ValueError:
        await message.answer(
            "Не получилось распознать дату. Проверь формат и попробуй ещё раз.\n\n"
            + PERIODS[period]["prompt"]
        )
        return

    if period == "day":
        start = selected
        end = start + timedelta(days=1)
        period_title = f"За {selected.strftime('%d.%m.%Y')}"
        filename = f"report_{selected.strftime('%Y-%m-%d')}.pdf"

    elif period == "month":
        start = selected.replace(day=1)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)

        period_title = f"За {selected.strftime('%m.%Y')}"
        filename = f"report_{selected.strftime('%Y-%m')}.pdf"

    else:
        start = selected.replace(month=1, day=1)
        end = start.replace(year=start.year + 1)

        period_title = f"За {selected.year} год"
        filename = f"report_{selected.year}.pdf"

    start_str = start.strftime("%Y-%m-%d %H:%M:%S")
    end_str = end.strftime("%Y-%m-%d %H:%M:%S")

    await message.answer("Собираю отчёт, подожди немного...")

    try:
        records = await get_report_records(start_str, end_str)
        cafes = await get_cafes()
        pdf_bytes = build_report_pdf(period_title, records, cafes)

        document = BufferedInputFile(
            pdf_bytes,
            filename=filename
        )

        await message.answer_document(
            document,
            caption=f"Отчёт по списаниям. {period_title}."
        )

    except Exception:
        traceback.print_exc()
        await message.answer(
            "Не удалось сформировать отчёт. Подробности записаны в журнал."
        )

    finally:
        await state.clear()

    cafes = await get_cafes()

    await message.answer(
        "Что будем делать дальше?",
        reply_markup=main_menu(cafes, show_reports=True)
    )
