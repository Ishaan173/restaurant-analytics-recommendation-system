"""Lesson 1. This runs with plain Python, even without internet."""
import sqlite3
from pathlib import Path

folder = Path(__file__).resolve().parent
db = sqlite3.connect(":memory:")  # A fresh practice table on each run.
db.execute("CREATE TABLE sales (receipt INTEGER, dish TEXT, quantity INTEGER, price INTEGER)")
sales = [
    (1, "Burger", 2, 120),
    (1, "Fries", 1, 60),
    (2, "Pizza", 1, 300),
    (3, "Burger", 1, 120),
    (3, "Fries", 1, 60),
]
db.executemany("INSERT INTO sales VALUES (?, ?, ?, ?)", sales)
query = (folder / "best_sellers.sql").read_text(encoding="utf-8-sig")
print("\nPRACTICE CAFE | 3 synthetic receipts | prices in INR\n")
for dish, units, revenue in db.execute(query):
    print(f"{dish:10}  {units} portions   Rs {revenue}")
print("\nAll sales: Rs", db.execute("SELECT SUM(quantity * price) FROM sales").fetchone()[0])
db.close()
