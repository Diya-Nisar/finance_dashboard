import smtplib
from email.mime.text import MIMEText
from sqlmodel import select, Session
from app.config import settings
from app.models import Project, Transaction
from sqlalchemy.sql import func


def compute_budget_alerts(session: Session):
    rows = session.exec(
        select(Project.id, Project.name, Project.budget_total, func.sum(Transaction.amount))
        .join(Transaction, Transaction.project_id == Project.id, isouter=True)
        .group_by(Project.id)
    ).all()
    alerts = []
    for pid, name, budget, spent in rows:
        spent = float(spent or 0)
        budget = float(budget or 0)
        if budget <= 0:
            status = "ℹ️ No Budget Set"
            percent_used = 0
        else:
            percent_used = (spent / budget) * 100
            if percent_used >= 100:
                status = "🚨 Over Budget"
            elif percent_used >= settings.ALERT_THRESHOLD:
                status = "⚠️ Near Budget Limit"
            else:
                status = "✅ Healthy"
        alerts.append({
            "project": name, "budget": budget, "spent": spent,
            "percent_used": round(percent_used, 2), "status": status
        })
    return alerts

def format_alert_email(alerts):
    if not alerts:
        return "No projects found."

    lines = ["Budget Alerts Summary\n"]
    for a in alerts:
        lines.append(
            f"- {a['project']}: Spent {a['spent']:.2f} / {a['budget']:.2f} "
            f"({a['percent_used']}%), Status: {a['status']}"
        )
    return "\n".join(lines)

def send_email(subject: str, body: str):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = settings.ALERT_FROM
    msg["To"] = settings.ALERT_TO

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.sendmail(settings.ALERT_FROM, settings.ALERT_TO.split(","), msg.as_string())
