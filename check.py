"""Run in a temporary practice database. Never write to the user's ledger."""
import os
import tempfile
from pathlib import Path
import atexit

sandbox = tempfile.TemporaryDirectory()
atexit.register(sandbox.cleanup)
os.environ["LAB_DATA"] = sandbox.name
os.environ.pop("DATABASE_URL",None)

from store import initialize, add_order, TODAY, OPENING
from analysis import read_sales, stock, pairings, forecast, return_rates, export
initialize()
initialize()
before = read_sales()
assert before.receipt.nunique() == 16664
assert not before.duplicated(["receipt","dish"]).any()
assert before.revenue.sum() == 4782190
assert before.groupby("dish").quantity.sum().idxmax() == "Burger"
assert before.groupby("dish").revenue.sum().idxmax() == "Pizza"
assert pairings(before).query("dish == 'Burger'").iloc[0].suggestion == "Fries"
assert return_rates(before).return_pct.between(0,100).all()
week, errors, method = forecast(before)
assert len(week) == 7 and week.forecast.min() > 0
assert method == min(errors, key=errors.get)
add_order(1, ["Burger","Fries"])
after = read_sales()
assert after.revenue.sum() - before.revenue.sum() == 180
assert stock(after).set_index("dish").loc["Fries","portions_left"] == OPENING["Fries"]-1
assert forecast(after, False)[1]["Last week"] == errors["Last week"]
export(after, (week,errors,method))
assert "180 INR" in (Path(sandbox.name)/"report.txt").read_text()
print("PASS | sales, stock, customers, pairing, forecast and report")
print("Daily MAE in INR:", errors)

