from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select, func, join
from typing import List, Optional
from datetime import date
from app.db import get_session
from app.models import Transaction, TransactionCreate, TransactionRead, Category
from app.models import Project
from fastapi import HTTPException
from fastapi import BackgroundTasks, HTTPException
from app.utils.alerts import compute_budget_alerts, format_alert_email, send_email
from app.config import settings
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
import math




router = APIRouter(prefix="/transactions", tags=["transactions"])

# List transactions (with filters)
@router.get("/", response_model=List[TransactionRead])
def get_transactions(
    session: Session = Depends(get_session),
    project_id: Optional[int] = None,
    category_id: Optional[int] = None,
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    query = select(Transaction)
    if project_id:
        query = query.where(Transaction.project_id == project_id)
    if category_id:
        query = query.where(Transaction.category_id == category_id)
    if date_from:
        query = query.where(Transaction.date >= date_from)
    if date_to:
        query = query.where(Transaction.date <= date_to)
    return session.exec(query).all()

# Add new transaction
@router.post("/", response_model=TransactionRead)
def create_transaction(transaction: TransactionCreate, session: Session = Depends(get_session)):
    db_tx = Transaction.from_orm(transaction)
    session.add(db_tx)
    session.commit()
    session.refresh(db_tx)
    return db_tx

# Expenses grouped by category (with category names)
@router.get("/summary/by-category")
def summary_by_category(session: Session = Depends(get_session)):
    results = session.exec(
        select(Category.name, func.sum(Transaction.amount))
        .join(Category, Category.id == Transaction.category_id)
        .group_by(Category.name)
    ).all()
    return [{"category": name, "total": total} for name, total in results]

@router.get("/summary/by-month")
def summary_by_month(session: Session = Depends(get_session)):
    results = session.exec(
        select(
            func.strftime("%Y-%m", Transaction.date).label("month"),
            func.sum(Transaction.amount).label("total")
        ).group_by("month")
        .order_by("month")
    ).all()
    return [{"month": m, "total": total} for m, total in results]



# Expenses grouped by day
@router.get("/summary/by-day")
def summary_by_day(session: Session = Depends(get_session)):
    results = session.exec(
        select(
            func.strftime("%Y-%m-%d", Transaction.date).label("day"),
            func.sum(Transaction.amount).label("total")
        )
        .group_by("day")
        .order_by("day")
    ).all()
    return [{"day": d, "total": total} for d, total in results]


# Project vs Budget
@router.get("/summary/project-vs-budget")
def project_vs_budget(session: Session = Depends(get_session)):
    results = session.exec(
        select(
            Project.name,
            Project.budget_total,
            func.coalesce(func.sum(Transaction.amount), 0)
        )
        .join(Transaction, Transaction.project_id == Project.id, isouter=True)
        .group_by(Project.id)
    ).all()

    return [
        {"project": name, "budget": budget, "spent": spent}
        for name, budget, spent in results
    ]



@router.delete("/{transaction_id}")
def delete_transaction(transaction_id: int, session: Session = Depends(get_session)):
    tx = session.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    session.delete(tx)
    session.commit()
    return {"ok": True, "message": f"Transaction {transaction_id} deleted"}


# Budget alerts (threshold warnings)
@router.get("/summary/budget-alerts")
def budget_alerts(session: Session = Depends(get_session)):
    results = session.exec(
        select(Project.id, Project.name, Project.budget_total, func.sum(Transaction.amount))
        .join(Transaction, isouter=True)
        .group_by(Project.id)
    ).all()

    alerts = []
    for project_id, name, budget, spent in results:
        spent = spent or 0  # handle None
        if budget and budget > 0:
            percent_used = (spent / budget) * 100
            if percent_used >= 100:
                status = "🚨 Over Budget"
            elif percent_used >= 80:
                status = "⚠️ Near Budget Limit"
            else:
                status = "✅ Healthy"
        else:
            status = "ℹ️ No Budget Set"

        alerts.append({
            "project": name,
            "budget": budget,
            "spent": spent,
            "status": status
        })

    return alerts


@router.get("/summary/budget-alerts")
def budget_alerts(session: Session = Depends(get_session)):
    return compute_budget_alerts(session)

@router.post("/alerts/send")
def send_budget_alerts(background: BackgroundTasks, session: Session = Depends(get_session)):
    alerts = compute_budget_alerts(session)
    # filter to only concerning ones (near/over) for the email body
    concerning = [a for a in alerts if "Near" in a["status"] or "Over" in a["status"]]
    if not concerning:
        # still send a “healthy” digest if you want; here we short-circuit
        raise HTTPException(status_code=200, detail="No alerts to send. All projects healthy.")

    subject = "Project Budget Alerts"
    body = format_alert_email(concerning)
    background.add_task(send_email, subject, body)   # non-blocking
    return {"ok": True, "message": f"Email queued to {settings.ALERT_TO}", "count": len(concerning)}





@router.get("/summary/forecast")
def forecast_per_project(session: Session = Depends(get_session)):
    results = session.exec(
        select(Project.id, Project.name, Project.budget_total, func.min(Transaction.date), func.max(Transaction.date), func.sum(Transaction.amount))
        .join(Transaction, Transaction.project_id == Project.id, isouter=True)
        .group_by(Project.id)
    ).all()

    forecasts = []
    for pid, name, budget, start, end, spent in results:
        spent = float(spent or 0)
        budget = float(budget or 0)
        if spent == 0 or budget == 0:
            forecasts.append({
                "project": name,
                "budget": budget,
                "spent": spent,
                "avg_daily_spend": 0,
                "forecast_exhaustion": None,
                "status": "ℹ️ Not enough data"
            })
            continue

        # Duration of spending period
        days = max((end - start).days + 1, 1)
        avg_daily = spent / days
        remaining = budget - spent

        if avg_daily <= 0 or remaining <= 0:
            status = "🚨 Already over budget"
            forecast_date = None
        else:
            est_days = int(remaining / avg_daily)
            forecast_date = (datetime.today() + timedelta(days=est_days)).date()
            status = "📉 Forecast available"

        forecasts.append({
            "project": name,
            "budget": budget,
            "spent": spent,
            "avg_daily_spend": round(avg_daily, 2),
            "forecast_exhaustion": str(forecast_date) if forecast_date else None,
            "status": status
        })

    return forecasts

@router.get("/summary/forecast-regression")
def forecast_regression(session: Session = Depends(get_session)):
    projects = session.exec(select(Project)).all()
    forecasts = []

    for project in projects:
        txs = session.exec(
            select(Transaction.date, Transaction.amount).where(Transaction.project_id == project.id)
        ).all()

        if not txs or not project.budget_total:
            forecasts.append({
                "project": project.name,
                "budget": project.budget_total,
                "spent": 0,
                "forecast_exhaustion": None,
                "method": "regression",
                "status": "ℹ️ Not enough data"
            })
            continue

        df = pd.DataFrame(txs, columns=["date", "amount"])
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["cumulative"] = df["amount"].cumsum()
        df["days"] = (df["date"] - df["date"].min()).dt.days

        if len(df) < 5:
            forecasts.append({
                "project": project.name,
                "budget": project.budget_total,
                "spent": df["amount"].sum(),
                "forecast_exhaustion": None,
                "method": "regression",
                "status": "ℹ️ Not enough data for regression"
            })
            continue

        X = df[["days"]].values
        y = df["cumulative"].values

        model = LinearRegression()
        model.fit(X, y)

        slope = model.coef_[0]
        intercept = model.intercept_

        if slope <= 0:
            forecast_date = None
            status = "✅ No growth in spend (safe)"
        else:
            days_to_budget = (project.budget_total - intercept) / slope
            if days_to_budget <= 0:
                forecast_date = None
                status = "🚨 Already over budget"
            else:
                forecast_date = (df["date"].min() + pd.Timedelta(days=math.ceil(days_to_budget))).date()
                status = "📉 Forecast available"

        forecasts.append({
            "project": project.name,
            "budget": project.budget_total,
            "spent": df["amount"].sum(),
            "slope": round(slope, 2),
            "forecast_exhaustion": str(forecast_date) if forecast_date else None,
            "method": "regression",
            "status": status
        })

    return forecasts







@router.get("/summary/forecast-merged")
def forecast_merged(session: Session = Depends(get_session)):
    projects = session.exec(select(Project)).all()
    forecasts = []

    for project in projects:
        txs = session.exec(
            select(Transaction.date, Transaction.amount).where(Transaction.project_id == project.id)
        ).all()

        if not txs or not project.budget_total or project.budget_total == 0:
            forecasts.append({
                "project": project.name,
                "budget": project.budget_total,
                "spent": 0,
                "cashflow_forecast": None,
                "regression_forecast": None,
                "status": "ℹ️ Not enough data"
            })
            continue

        # 🔹 Convert properly to list of tuples
        df = pd.DataFrame([(t[0], t[1]) for t in txs], columns=["date", "amount"])
        df = df.sort_values("date")
        df["date"] = pd.to_datetime(df["date"])
        df["cumulative"] = df["amount"].cumsum()

        spent = float(df["cumulative"].iloc[-1])

        # ---------------- CASHFLOW forecast (simple avg daily spend) ----------------
        days = (df["date"].max() - df["date"].min()).days + 1
        avg_daily = spent / days if days > 0 else 0
        cashflow_date = None
        if avg_daily > 0:
            days_left = int((project.budget_total - spent) / avg_daily)
            cashflow_date = (df["date"].max() + pd.Timedelta(days=days_left)).date()

        # ---------------- REGRESSION forecast ----------------
        regression_date = None
        status = "ℹ️ Regression not enough data"
        if len(df) >= 2:
            df["days"] = (df["date"] - df["date"].min()).dt.days
            X = df[["days"]].values
            y = df["cumulative"].values

            model = LinearRegression()
            model.fit(X, y)
            slope = model.coef_[0]
            intercept = model.intercept_

            if slope > 0:
                days_to_budget = int((project.budget_total - intercept) / slope)
                regression_date = (df["date"].min() + pd.Timedelta(days=days_to_budget)).date()
                status = "📉 Forecast available" if days_to_budget > 0 else "🚨 Over budget"
            else:
                status = "✅ Spending flat / safe"

        forecasts.append({
            "project": project.name,
            "budget": project.budget_total,
            "spent": spent,
            "cashflow_forecast": str(cashflow_date) if cashflow_date else None,
            "regression_forecast": str(regression_date) if regression_date else None,
            "status": status
        })

    return {"ok": True, "forecasts": forecasts}
