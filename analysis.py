"""The five questions. Run with python analysis.py to export a fresh snapshot."""
from datetime import timedelta
from itertools import permutations
from collections import Counter
import pandas as pd
from store import TODAY, MENU, OPENING, OUT, initialize, connection

def read_sales():
    with connection() as db:
        rows = db.execute("SELECT receipt,sold_on,customer,dish,quantity,price FROM sales ORDER BY receipt,dish").fetchall()
    sales = pd.DataFrame(rows, columns="receipt sold_on customer dish quantity price".split())
    sales["sold_on"] = pd.to_datetime(sales.sold_on)
    sales["revenue"] = sales.price * sales.quantity
    return sales

def customers(sales, end):
    # Count each receipt once, even when it has multiple dishes.
    table = sales.groupby("customer").agg(last=("sold_on","max"), visits=("receipt","nunique"),
                                          spend=("revenue","sum"))
    table["days_away"] = (end - table["last"]).dt.days
    table["segment"] = "Occasional"
    table.loc[table.visits == 1, "segment"] = "First visit"
    table.loc[(table.visits >= 5) & (table.days_away <= 14), "segment"] = "Regular"
    table.loc[table.days_away > 30, "segment"] = "Inactive"
    return table

def return_rates(sales):
    # Take a snapshot 30 days ago. Then check who really came back.
    end = pd.Timestamp(TODAY)
    cutoff = end - pd.Timedelta(days=30)
    past = customers(sales[sales.sold_on <= cutoff], cutoff)
    past["returned"] = past.index.isin(sales.loc[sales.sold_on > cutoff, "customer"])
    rates = past.groupby("segment").returned.agg(["mean","size"])
    current = customers(sales, end).join(rates, on="segment")
    current["return_pct"] = (100 * current["mean"]).round(1)
    return current.drop(columns="mean").rename(columns={"size":"past_sample"}).reset_index()

def pairings(sales):
    singles, pairs = Counter(), Counter()
    for basket in sales.groupby("receipt").dish.agg(list):
        singles.update(basket)
        pairs.update(permutations(basket, 2))
    n = sales.receipt.nunique()
    rows = []
    for (a,b), count in pairs.items():
        if count < 30:
            continue
        chance = count / singles[a]
        lift = chance / (singles[b] / n)
        if lift >= 1.10:
            rows.append([a,b,count,round(100*chance,1),round(lift,2)])
    return pd.DataFrame(rows, columns=["dish","suggestion","together","confidence_pct","lift"]).sort_values(
        ["dish","confidence_pct","lift"], ascending=[True,False,False])

def stock(sales):
    start = pd.Timestamp(TODAY)
    recent = sales[(sales.sold_on < start) & (sales.sold_on >= start-pd.Timedelta(days=28))]
    avg = recent.groupby("dish").quantity.sum() / 28
    sold = sales[sales.sold_on == start].groupby("dish").quantity.sum()
    rows = []
    for dish in MENU:
        left = OPENING[dish] - int(sold.get(dish,0))
        rate = float(avg.get(dish,0))
        days = round(left/rate,2) if rate else None
        rows.append([dish,left,round(rate,2),days,"Reorder" if left <= 3*rate else "OK"])
    return pd.DataFrame(rows, columns=["dish","portions_left","per_day","days_left","action"]).sort_values("days_left")

def forecast(sales, use_xgb=True):
    # Each input looks back at least 7 days, so all 7 days can be predicted at once.
    daily = sales[sales.sold_on < pd.Timestamp(TODAY)].groupby("sold_on").revenue.sum()
    grid = daily.reindex(pd.date_range(daily.index.min(), periods=len(daily)+7))
    x = pd.DataFrame({"weekday":grid.index.dayofweek}, index=grid.index)
    for lag in [7,14,21,28]:
        x[f"lag{lag}"] = grid.shift(lag)
    x["average"] = x.iloc[:,1:].mean(axis=1)
    x = x.dropna()
    y = grid.loc[x.index]
    if use_xgb:
        try:
            import xgboost as xgb
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            print("XGBoost unavailable. Using the two simple methods.", error)
            use_xgb = False

    def predict(at):
        week = x.iloc[at:at+7]
        result = {"Last week":week.lag7.to_numpy(), "4-week average":week.average.to_numpy()}
        if use_xgb:
            train = xgb.DMatrix(x.iloc[:at], label=y.iloc[:at], nthread=2)
            model = xgb.train({"objective":"reg:squarederror","max_depth":3,
                               "eta":0.07,"seed":42,"nthread":2}, train, num_boost_round=70)
            result["XGBoost"] = model.predict(xgb.DMatrix(week, nthread=2)).clip(min=0)
        return pd.DataFrame(result, index=week.index)

    # Four rolling validation weeks. No peeking at later receipts.
    stop = len(x)-7
    backtest = pd.concat([predict(i) for i in range(stop-28,stop,7)])
    errors = backtest.sub(y.loc[backtest.index], axis=0).abs().mean().round(2)
    best = errors.idxmin()
    week = predict(stop)
    week["forecast"] = week[best].round().astype(int)
    week.index.name = "day"
    return week.round(2).reset_index(), errors.to_dict(), best

def summarize(sales):
    totals = sales.groupby("dish", as_index=False).agg(portions=("quantity","sum"),revenue=("revenue","sum"))
    return totals.sort_values("portions", ascending=False)

def export(sales, prediction):
    week, errors, winner = prediction
    tables = {"sales":sales, "menu":summarize(sales), "customers":return_rates(sales),
              "pairs":pairings(sales), "stock":stock(sales), "forecast":week,
              "validation":pd.DataFrame({"method":errors.keys(),"daily_mae_inr":errors.values()})}
    for name, frame in tables.items():
        frame.to_csv(OUT / (name+".csv"), index=False)
    yesterday = pd.Timestamp(TODAY)-pd.Timedelta(days=1)
    recent = sales[sales.sold_on.between(yesterday-pd.Timedelta(days=6),yesterday)]
    live = sales[sales.sold_on == pd.Timestamp(TODAY)]
    report = [
        "RESTAURANT LAB | SYNTHETIC RECEIPTS | INR",
        f"Last complete week, 29 Jun - 5 Jul 2026: {recent.revenue.sum():,} INR from {recent.receipt.nunique():,} orders",
        f"Top dish that week by portions: {summarize(recent).iloc[0].dish}",
        f"Demo orders on 6 Jul: {live.receipt.nunique()} | Sales so far: {live.revenue.sum():,} INR",
        f"Forecast for 6-12 Jul, made before opening: {week.forecast.sum():,} INR ({winner})",
        "Reorder at 3 days or less: " + ", ".join(tables["stock"].query("action == 'Reorder'").dish),
        "Daily mean absolute errors on the four validation weeks: " + str(errors)]
    (OUT / "report.txt").write_text("\n".join(report), encoding="utf-8")
    return tables

if __name__ == "__main__":
    initialize()
    sales = read_sales()
    export(sales, forecast(sales))
    print((OUT / "report.txt").read_text(encoding="utf-8"))

