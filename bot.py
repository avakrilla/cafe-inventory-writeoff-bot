import asyncio

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database import init_db

from handlers import registration, menu, records
from handlers import report_export
from reports import report_scheduler


async def main():
    await init_db()

    bot = Bot(token=BOT_TOKEN)

    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(registration.router)
    dp.include_router(menu.router)
    dp.include_router(report_export.router)
    dp.include_router(records.router)

    report_task = asyncio.create_task(
        report_scheduler(bot)
    )

    print("Бот Сплин запускается...")

    try:
        await dp.start_polling(bot)
    finally:
        report_task.cancel()

        try:
            await report_task
        except asyncio.CancelledError:
            pass

        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
