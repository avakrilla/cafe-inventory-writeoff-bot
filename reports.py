import asyncio
from datetime import datetime, time, timedelta

import pytz

from config import OWNER_ID, TIMEZONE, REPORT_HOUR, REPORT_MINUTE
from database import get_db, get_cafes


MOSCOW = pytz.timezone(TIMEZONE)

FORM_TITLES = {
    "expiry": "📦 СРОК ГОДНОСТИ",
    "mistake": "🔥 ОШИБКА ПРИГОТОВЛЕНИЯ",
    "staff_food": "🍽 ПИТАНИЕ ПЕРСОНАЛА",
}


def format_quantity(value):
    if value == int(value):
        return str(int(value))
    return f"{value:g}"


async def get_daily_records(report_date):
    start = f"{report_date.isoformat()} 00:00:00"
    end = f"{(report_date + timedelta(days=1)).isoformat()} 00:00:00"

    async with get_db() as db:
        async with db.execute("""
            SELECT
                r.cafe_id,
                c.name AS cafe_name,
                f.code AS form_code,
                p.name AS product_name,
                p.unit AS unit,
                u.username AS username,
                u.full_name AS full_name,
                SUM(r.quantity) AS total_quantity
            FROM records r
            JOIN forms f ON f.id = r.form_id
            JOIN products p ON p.id = r.product_id
            JOIN users u ON u.id = r.user_id
            LEFT JOIN cafes c ON c.id = r.cafe_id
            WHERE r.created_at >= ?
              AND r.created_at < ?
            GROUP BY
                r.cafe_id,
                f.id,
                p.id,
                u.id
            ORDER BY
                r.cafe_id,
                f.sort_order,
                p.sort_order,
                u.full_name
        """, (start, end)) as cursor:
            return await cursor.fetchall()


def build_report(report_date, records, cafes):
    lines = [
        "Твои зуммеры вчера снова что-то насписывали!",
        "",
        f"Отчёт за {report_date.strftime('%d.%m.%Y')}",
    ]

    if not cafes:
        lines.extend(["", "В базе пока нет зарегистрированных кофеен."])
        return "\n".join(lines)

    for cafe in cafes:
        cafe_id = cafe["id"]
        cafe_name = cafe["name"]

        cafe_records = [
            record for record in records
            if record["cafe_id"] == cafe_id
        ]

        lines.extend([
            "",
            "━━━━━━━━━━━━━━━━━━",
            f"☕ {cafe_name}",
            "━━━━━━━━━━━━━━━━━━",
        ])

        if not cafe_records:
            lines.append("За этот день ничего не списывали.")
            continue

        grouped = {}

        for record in cafe_records:
            grouped.setdefault(record["form_code"], []).append(record)

        for form_code, form_records in grouped.items():
            title = FORM_TITLES.get(form_code, form_code.upper())

            lines.extend(["", title, ""])

            for record in form_records:
                quantity = format_quantity(record["total_quantity"])
                username = record["username"] or record["full_name"]

                lines.append(
                    f"{record['product_name']} — "
                    f"{quantity} {record['unit']}"
                )
                lines.append(f"  списал(а) {username}")
                lines.append("")

    return "\n".join(lines).strip()


async def send_daily_report(bot, report_date=None):
    if report_date is None:
        report_date = datetime.now(MOSCOW).date() - timedelta(days=1)

    records = await get_daily_records(report_date)
    cafes = await get_cafes()

    report = build_report(report_date, records, cafes)

    await bot.send_message(OWNER_ID, report)

    print(
        f"Ежедневный отчёт отправлен за {report_date}: "
        f"{len(records)} групп записей, "
        f"{len(cafes)} кофеен"
    )


async def report_scheduler(bot):
    print("Планировщик ежедневных отчётов запущен.")

    while True:
        now = datetime.now(MOSCOW)

        target = MOSCOW.localize(
            datetime.combine(
                now.date(),
                time(REPORT_HOUR, REPORT_MINUTE)
            )
        )

        if now >= target:
            target += timedelta(days=1)

        delay = (target - now).total_seconds()

        print(
            f"Следующий отчёт: "
            f"{target.strftime('%d.%m.%Y %H:%M:%S %Z')}"
        )

        await asyncio.sleep(delay)

        try:
            await send_daily_report(bot)
        except Exception as error:
            print(f"Ошибка отправки ежедневного отчёта: {error}")
