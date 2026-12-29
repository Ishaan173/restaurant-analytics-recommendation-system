"""One simple ledger, usable in SQLite or PostgreSQL. All money is whole INR."""
import os
import random
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

HOME = Path(__file__).resolve().parent
OUT = Path(os.getenv("LAB_DATA", HOME / "data"))
OUT.mkdir(parents=True, exist_ok=True)
URL = os.getenv("DATABASE_URL")
TODAY = date(2026, 7, 6)  # Simulated Monday. Keep demos reproducible.
MENU = {"Burger":120, "Pizza":300, "Wrap":140, "Pasta":200,
        "Fries":60, "Lemonade":50, "Brownie":80, "Salad":90}
OPENING = dict(zip(MENU, [85, 180, 75, 92, 45, 115, 50, 67]))
DAYS = 364

@contextmanager
def connection():
    if URL:
        import psycopg
        db = psycopg.connect(URL)
    else:
        db = sqlite3.connect(OUT / "restaurant.db", timeout=20)
    try:
        with db:
            yield db
    finally:
        db.close()

def insert(db, lines):
    placeholders = ",".join(["%s" if URL else "?"] * 6)
    with_cursor = db.cursor()
    with_cursor.executemany(f"INSERT INTO sales VALUES ({placeholders})", lines)
    with_cursor.close()

def synthetic():
    rng = random.Random(42)
    rows = []
    for i in range(DAYS):
        day = TODAY - timedelta(days=DAYS-i)
        count = 36 + (18 if day.weekday() >= 5 else 0) + i//35 + rng.randint(-6, 6)
        for j in range(count):
            receipt = f"R{i:03}-{j:03}"
            customer = rng.randint(1, 130) if rng.random() < .5 else rng.randint(131, 1700)
            main = rng.choices(list(MENU)[:4], weights=[4,3,2,1])[0]
            basket = [main]
            if rng.random() < (.74 if main == "Burger" else .12):
                basket.append("Fries")
            if rng.random() < (.68 if main == "Pizza" else .22):
                basket.append("Lemonade")
            if rng.random() < .18:
                basket.append("Brownie")
            if rng.random() < (.5 if main == "Pasta" else .09):
                basket.append("Salad")
            for dish in basket:
                qty = 2 if rng.random() < .14 else 1
                rows.append((receipt, day.isoformat(), customer, dish, qty, MENU[dish]))
    return rows

def initialize():
    with connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS sales (
            receipt TEXT, sold_on TEXT NOT NULL, customer INTEGER NOT NULL,
            dish TEXT, quantity INTEGER NOT NULL CHECK(quantity > 0),
            price INTEGER NOT NULL CHECK(price > 0), PRIMARY KEY(receipt, dish))""")
        if db.execute("SELECT COUNT(*) FROM sales").fetchone()[0] == 0:
            insert(db, synthetic())

def add_order(customer, dishes):
    receipt = "D" + uuid4().hex
    with connection() as db:
        # Serialize stock checks and sales even when two clients order together.
        if URL:
            db.execute("LOCK TABLE sales IN SHARE ROW EXCLUSIVE MODE")
        else:
            db.execute("BEGIN IMMEDIATE")
        sold = dict(db.execute("SELECT dish, SUM(quantity) FROM sales WHERE sold_on = '2026-07-06' GROUP BY dish"))
        if any(sold.get(d,0) >= OPENING[d] for d in dishes):
            raise ValueError("One of those dishes is sold out.")
        insert(db, [(receipt, TODAY.isoformat(), customer, d, 1, MENU[d]) for d in dishes])
    return receipt

if __name__ == "__main__":
    initialize()
    with connection() as db:
        print("SYNTHETIC | Restaurant Lab |", "PostgreSQL" if URL else "SQLite")
        print("Receipts:", db.execute("SELECT COUNT(DISTINCT receipt) FROM sales").fetchone()[0])
        for row in db.execute((HOME / "best_sellers.sql").read_text(encoding="utf-8-sig")):
            print(*row)
