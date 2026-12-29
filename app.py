"""Run one local server. Each accepted demo order updates the dashboard and reports."""
import json
from contextlib import asynccontextmanager
from threading import Lock
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from analysis import read_sales, export, forecast, summarize
from store import HOME, OUT, TODAY, URL, MENU, initialize, add_order

lock = Lock()

def records(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso"))

def refresh(app, sales):
    prediction = app.state.prediction
    tables = export(sales, prediction)
    people = tables["customers"]
    groups = people.groupby("segment", as_index=False).agg(
        customers=("customer","count"), rate=("return_pct","first"), sample=("past_sample","first"))
    today = sales[sales.sold_on == TODAY.isoformat()]
    app.state.summary = {
        "database":"PostgreSQL" if URL else "SQLite", "menu":MENU,
        "orders":int(sales.receipt.nunique()), "revenue":int(sales.revenue.sum()),
        "today":int(today.revenue.sum()), "new_orders":int(today.receipt.nunique()),
        "ranking":records(tables["menu"]), "groups":records(groups),
        "pairs":records(tables["pairs"]), "stock":records(tables["stock"]),
        "week":records(tables["forecast"]), "errors":prediction[1], "method":prediction[2],
        "forecast":int(prediction[0].forecast.sum())}

@asynccontextmanager
async def lifespan(app):
    initialize()
    sales = read_sales()
    app.state.prediction = forecast(sales)  # Fixed at the start of our demo week.
    refresh(app, sales)
    yield

app = FastAPI(title="Restaurant Lab | Synthetic sales", lifespan=lifespan)

@app.get("/")
def dashboard():
    return FileResponse(HOME / "dashboard.html")

@app.get("/summary")
def summary():
    return app.state.summary

class Order(BaseModel):
    customer: int = Field(default=1, ge=1, le=1700)
    dishes: list[str] = Field(min_length=1, max_length=len(MENU))

@app.post("/orders", status_code=201)
def place(order: Order):
    if len(set(order.dishes)) != len(order.dishes) or set(order.dishes) - MENU.keys():
        raise HTTPException(422,"Select different dishes from the menu.")
    with lock:
        try:
            receipt = add_order(order.customer, order.dishes)
        except ValueError as exc:
            raise HTTPException(409,str(exc)) from exc
        refresh(app, read_sales())
    return {"receipt":receipt, "inr":sum(MENU[d] for d in order.dishes)}

@app.get("/report")
def report():
    return FileResponse(OUT / "report.txt", media_type="text/plain", filename="synthetic-sales.txt")
