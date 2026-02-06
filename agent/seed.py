import os
import random
import sqlite3
from datetime import date, timedelta
from faker import Faker

fake = Faker()

PRODUCTS = [
    "Wireless Mouse", "Mechanical Keyboard", "USB-C Hub", "Laptop Stand",
    "Noise Cancelling Headphones", "Webcam", "Portable SSD", "Monitor 27in",
    "Ergonomic Chair", "Desk Lamp", "Smartwatch", "Bluetooth Speaker",
]
CITIES = ["Tashkent", "Samarkand", "Bukhara", "Andijan", "Namangan", "Fergana", "Nukus"]
PAYMENTS = ["card", "cash", "click", "payme", "bank_transfer"]
STATUSES = ["paid", "pending", "refunded", "cancelled", "shipped", "delivered"]

def seed_if_needed(db_path: str, target_rows: int = 800) -> None:
    if os.path.exists(db_path) and os.path.getsize(db_path) > 0:
        return

    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_date TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_city TEXT NOT NULL,
                product TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total_amount REAL NOT NULL,
                payment_method TEXT NOT NULL,
                status TEXT NOT NULL
            );
            """
        )

        start = date.today() - timedelta(days=120)

        rows = []
        for _ in range(target_rows):
            d = start + timedelta(days=random.randint(0, 120))
            qty = random.randint(1, 5)
            price = round(random.uniform(10, 500), 2)
            total = round(qty * price, 2)
            rows.append(
                (
                    d.isoformat(),
                    fake.name(),
                    fake.email(),
                    random.choice(CITIES),
                    random.choice(PRODUCTS),
                    qty,
                    price,
                    total,
                    random.choice(PAYMENTS),
                    random.choice(STATUSES),
                )
            )

        cur.executemany(
            """
            INSERT INTO orders (
                order_date, customer_name, customer_email, customer_city,
                product, quantity, unit_price, total_amount, payment_method, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            rows,
        )
        conn.commit()
