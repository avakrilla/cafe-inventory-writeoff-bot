import aiosqlite
from contextlib import asynccontextmanager

from config import DB_PATH

from datetime import datetime
import pytz

from config import TIMEZONE


@asynccontextmanager
async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON")

    try:
        yield db
    finally:
        await db.close()

async def init_db():
    async with get_db() as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS registration_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL UNIQUE,
                username TEXT,
                full_name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT
                    (datetime('now', 'localtime'))
            )
        """)

        await db.commit()

async def get_cafes():
    async with get_db() as db:
        async with db.execute("""
            SELECT id, name
            FROM cafes
            ORDER BY sort_order, id
        """) as cursor:
            return await cursor.fetchall()


async def get_cafe(cafe_id):
    async with get_db() as db:
        async with db.execute("""
            SELECT id, name
            FROM cafes
            WHERE id = ?
        """, (cafe_id,)) as cursor:
            return await cursor.fetchone()

async def get_user(telegram_id):
    async with get_db() as db:
        async with db.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,)
        ) as cursor:
            return await cursor.fetchone()


async def create_registration_request(user):
    username = f"@{user.username}" if user.username else None

    async with get_db() as db:
        await db.execute("""
            INSERT INTO registration_requests (
                telegram_id, username, full_name
            )
            VALUES (?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
        """, (user.id, username, user.full_name))

        await db.commit()


async def get_registration_request(telegram_id):
    async with get_db() as db:
        async with db.execute("""
            SELECT * FROM registration_requests
            WHERE telegram_id = ?
        """, (telegram_id,)) as cursor:
            return await cursor.fetchone()


async def approve_user(telegram_id):
    async with get_db() as db:
        async with db.execute("""
            SELECT telegram_id, username, full_name
            FROM registration_requests
            WHERE telegram_id = ?
        """, (telegram_id,)) as cursor:
            request = await cursor.fetchone()

        if request is None:
            return False

        await db.execute("""
            INSERT INTO users (telegram_id, username, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
        """, (
            request["telegram_id"],
            request["username"],
            request["full_name"]
        ))

        await db.execute("""
            DELETE FROM registration_requests
            WHERE telegram_id = ?
        """, (telegram_id,))

        await db.commit()
        return True


async def reject_user(telegram_id):
    async with get_db() as db:
        await db.execute("""
            DELETE FROM registration_requests
            WHERE telegram_id = ?
        """, (telegram_id,))
        await db.commit()


async def get_categories(form_code):
    async with get_db() as db:
        async with db.execute("""
            SELECT c.id, c.name
            FROM form_categories fc
            JOIN categories c ON c.id = fc.category_id
            JOIN forms f ON f.id = fc.form_id
            WHERE f.code = ?
            ORDER BY fc.sort_order
        """, (form_code,)) as cursor:
            return await cursor.fetchall()


async def get_products(form_code, category_id):
    async with get_db() as db:
        async with db.execute("""
            SELECT p.id, p.name, p.unit
            FROM form_products fp
            JOIN products p ON p.id = fp.product_id
            JOIN forms f ON f.id = fp.form_id
            WHERE f.code = ? AND fp.category_id = ?
            ORDER BY fp.sort_order
        """, (form_code, category_id)) as cursor:
            return await cursor.fetchall()


async def get_product(product_id):
    async with get_db() as db:
        async with db.execute("""
            SELECT id, name, unit
            FROM products
            WHERE id = ?
        """, (product_id,)) as cursor:
            return await cursor.fetchone()


async def save_record(user_id, form_code, product_id, quantity, cafe_id):
    created_at = datetime.now(
        pytz.timezone(TIMEZONE)
    ).strftime("%Y-%m-%d %H:%M:%S")

    async with get_db() as db:
        async with db.execute("""
            SELECT id
            FROM cafes
            WHERE id = ?
        """, (cafe_id,)) as cursor:
            cafe = await cursor.fetchone()

        if cafe is None:
            raise ValueError("Неизвестная кофейня")

        async with db.execute("""
            SELECT id
            FROM forms
            WHERE code = ?
        """, (form_code,)) as cursor:
            form = await cursor.fetchone()

        if form is None:
            raise ValueError("Неизвестная форма")

        async with db.execute("""
            SELECT 1
            FROM form_products
            WHERE form_id = ? AND product_id = ?
        """, (form["id"], product_id)) as cursor:
            allowed = await cursor.fetchone()

        if allowed is None:
            raise ValueError("Товар не относится к этой форме")

        await db.execute("""
            INSERT INTO records (
                user_id,
                form_id,
                product_id,
                quantity,
                created_at,
                cafe_id
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            form["id"],
            product_id,
            quantity,
            created_at,
            cafe_id
        ))

        await db.commit()


async def get_report_records(start_datetime, end_datetime):
    async with get_db() as db:
        async with db.execute("""
            SELECT
                r.created_at,
                u.username,
                u.full_name,
                f.code AS form_code,
                f.name AS form_name,
                p.name AS product_name,
                p.unit,
                r.quantity,
                r.cafe_id,
                c.name AS cafe_name
            FROM records r
            JOIN users u ON u.id = r.user_id
            JOIN forms f ON f.id = r.form_id
            JOIN products p ON p.id = r.product_id
            LEFT JOIN cafes c ON c.id = r.cafe_id
            WHERE r.created_at >= ?
              AND r.created_at < ?
            ORDER BY
                r.cafe_id,
                r.created_at,
                f.sort_order,
                p.name,
                u.full_name
        """, (start_datetime, end_datetime)) as cursor:
            return await cursor.fetchall()
