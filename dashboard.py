import streamlit as st
import requests
import pandas as pd
import plotly.express as px

API_BASE = "http://127.0.0.1:8000"

BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Finance Dashboard", layout="wide")
st.title("📊 Project Finance Dashboard")

# --- Sidebar: Data Entry ---
st.sidebar.header("Manage Data")

# Add Project
with st.sidebar.expander("➕ Add Project"):
    name = st.text_input("Project Name")
    budget = st.number_input("Budget", min_value=0.0, step=100.0)
    start = st.date_input("Start Date")
    end = st.date_input("End Date")
    if st.button("Create Project"):
        resp = requests.post(f"{BASE_URL}/projects/", json={
            "name": name,
            "budget_total": budget,
            "start_date": str(start),
            "end_date": str(end)
        })
        if resp.status_code == 200:
            st.success("✅ Project created!")
        else:
            st.error("❌ Failed to create project")

# Delete Project
with st.sidebar.expander("🗑️ Delete Project"):
    projects = requests.get(f"{BASE_URL}/projects/").json()
    if projects:
        proj_map = {f"{p['id']} - {p['name']}": p["id"] for p in projects}
        project_choice = st.selectbox("Select Project to Delete", list(proj_map.keys()))
        if st.button("Delete Selected Project"):
            proj_id = proj_map[project_choice]
            resp = requests.delete(f"{BASE_URL}/projects/{proj_id}")
            if resp.status_code == 200:
                st.success(f"✅ Project {project_choice} deleted!")
            else:
                st.error("❌ Failed to delete project")
    else:
        st.info("No projects available to delete.")

# Add Category
with st.sidebar.expander("➕ Add Category"):
    cat_name = st.text_input("Category Name")
    cat_type = st.selectbox("Type", ["expense", "income"])
    if st.button("Create Category"):
        resp = requests.post(f"{BASE_URL}/categories/", json={
            "name": cat_name,
            "type": cat_type
        })
        if resp.status_code == 200:
            st.success("✅ Category created!")
        else:
            st.error("❌ Failed to create category")

# Add Transaction
with st.sidebar.expander("➕ Add Transaction"):
    amount = st.number_input("Amount", min_value=0.0, step=50.0)
    desc = st.text_input("Description")
    date = st.date_input("Date")
    # Pick project
    projects = requests.get(f"{BASE_URL}/projects/").json()
    project_id = None
    if projects:
        proj_map = {f"{p['id']} - {p['name']}": p["id"] for p in projects}
        proj_choice = st.selectbox("Project", list(proj_map.keys()))
        project_id = proj_map[proj_choice]
    # Pick category
    categories = requests.get(f"{BASE_URL}/categories/").json()
    category_id = None
    if categories:
        cat_map = {f"{c['id']} - {c['name']}": c["id"] for c in categories}
        cat_choice = st.selectbox("Category", list(cat_map.keys()))
        category_id = cat_map[cat_choice]

    if st.button("Create Transaction"):
        resp = requests.post(f"{BASE_URL}/transactions/", json={
            "amount": amount,
            "description": desc,
            "date": str(date),
            "project_id": project_id,
            "category_id": category_id
        })
        if resp.status_code == 200:
            st.success("✅ Transaction created!")
        else:
            st.error("❌ Failed to create transaction")

# --- Category Summary ---
st.markdown("## Expenses by Category")
resp = requests.get(f"{BASE_URL}/transactions/summary/by-category")
if resp.status_code == 200 and resp.json():
    data = resp.json()
    fig = px.pie(data, names="category", values="total", title="By Category")
    st.plotly_chart(fig, use_container_width=True, key="category_chart")

    st.markdown("**Breakdown:**")
    for row in data:
        st.write(f"- {row['category']}: {row['total']} spent")
else:
    st.info("No category data yet.")


# --- Delete Category ---
st.markdown("### 🗑️ Delete Category")
resp = requests.get(f"{BASE_URL}/categories/")
if resp.status_code == 200 and resp.json():
    categories = resp.json()
    category_map = {f"{c['id']} - {c['name']}": c["id"] for c in categories}
    choice = st.selectbox("Select category to delete", list(category_map.keys()))
    if st.button("Delete Category"):
        cat_id = category_map[choice]
        del_resp = requests.delete(f"{BASE_URL}/categories/{cat_id}")
        if del_resp.status_code == 200:
            st.success(f"Deleted category {choice}")
        else:
            st.error("Error deleting category")
else:
    st.info("No categories found.")



# --- Monthly Summary ---
st.markdown("### Expenses by Month")
resp = requests.get(f"{BASE_URL}/transactions/summary/by-month")
if resp.status_code == 200 and resp.json():
    data = resp.json()
    import pandas as pd
    df = pd.DataFrame(data)

    # Make sure month is string (not datetime)
    df["month"] = df["month"].astype(str)

    # Bar + line combo, treat month as category
    fig = px.bar(df, x="month", y="total", title="Expenses by Month")
    fig.add_scatter(x=df["month"], y=df["total"], mode="lines+markers", name="Trend")

    # Force categorical axis so no timestamps
    fig.update_xaxes(type="category")

    st.plotly_chart(fig, use_container_width=True, key="month_chart")

    st.markdown("**Monthly totals:**")
    for row in data:
        st.write(f"- {row['month']}: {row['total']} spent")
else:
    st.info("No monthly data yet.")



# --- Daily Expenses (Line Graph) ---
st.markdown("### Expenses by Day")
resp = requests.get(f"{BASE_URL}/transactions/summary/by-day")
if resp.status_code == 200 and resp.json():
    data = resp.json()
    import pandas as pd
    df = pd.DataFrame(data)
    df["day"] = pd.to_datetime(df["day"])  # ensure proper date formatting

    fig = px.line(df, x="day", y="total", markers=True, title="Daily Expenses Trend")
    st.plotly_chart(fig, use_container_width=True, key="day_chart")

    st.markdown("**Daily totals:**")
    for row in data:
        st.write(f"- {row['day']}: {row['total']} spent")
else:
    st.info("No daily data yet.")


# --- Budget vs Actual ---
st.markdown("## Project Budgets vs Actual Spend")
resp = requests.get(f"{BASE_URL}/transactions/summary/project-vs-budget")
if resp.status_code == 200 and resp.json():
    data = resp.json()
    for d in data:
        d["remaining"] = d["budget"] - d["spent"]

    fig = px.bar(
        data,
        x="project",
        y=["spent", "remaining"],
        title="Budget vs Actual",
        barmode="group"
    )
    st.plotly_chart(fig, use_container_width=True, key="budget_chart")

    st.markdown("**Project overview:**")
    for row in data:
        st.write(
            f"- {row['project']}: Budget = {row['budget']}, "
            f"Spent = {row['spent']}, Remaining = {row['remaining']}"
        )
else:
    st.info("No project data yet.")

# --- Full Transactions Table ---
st.markdown("## 📋 All Transactions")
resp = requests.get(f"{BASE_URL}/transactions/")
if resp.status_code == 200 and resp.json():
    data = resp.json()
    df = pd.DataFrame(data)
    df = df.rename(columns={
        "id": "ID",
        "date": "Date",
        "amount": "Amount",
        "description": "Description",
        "project_id": "Project ID",
        "category_id": "Category ID"
    })
    st.dataframe(df, use_container_width=True)

    st.markdown("**Summary:**")
    st.write(f"- Total Transactions: {len(df)}")
    st.write(f"- Total Amount Spent: {df['Amount'].sum()}")
else:
    st.info("No transactions recorded yet.")


# --- Delete Transaction ---
st.markdown("### 🗑️ Delete Transaction")
resp = requests.get(f"{BASE_URL}/transactions/")
if resp.status_code == 200 and resp.json():
    transactions = resp.json()
    tx_map = {
        f"{t['id']} - {t['date']} - {t['amount']} ({t.get('description','')})": t["id"]
        for t in transactions
    }
    choice = st.selectbox("Select transaction to delete", list(tx_map.keys()))
    if st.button("Delete Transaction"):
        tx_id = tx_map[choice]
        del_resp = requests.delete(f"{BASE_URL}/transactions/{tx_id}")
        if del_resp.status_code == 200:
            st.success(f"Deleted transaction {choice}")
        else:
            st.error("Error deleting transaction")
else:
    st.info("No transactions found.")


# --- Budget Alerts ---
st.markdown("### 🚨 Budget Alerts")
resp = requests.get(f"{BASE_URL}/transactions/summary/budget-alerts")
if resp.status_code == 200 and resp.json():
    alerts = resp.json()
    for alert in alerts:
        if "Over Budget" in alert["status"]:
            st.error(
                f"{alert['project']}: Spent {alert['spent']} of {alert['budget']} → {alert['status']}"
            )
        elif "Near Budget" in alert["status"]:
            st.warning(
                f"{alert['project']}: Spent {alert['spent']} of {alert['budget']} → {alert['status']}"
            )
        else:
            st.success(
                f"{alert['project']}: Spent {alert['spent']} of {alert['budget']} → {alert['status']}"
            )
else:
    st.info("No project data yet.")




API_URL = "http://127.0.0.1:8000"  # FastAPI backend


# --- Cashflow Forecast ---
st.markdown("### 🔮 Cashflow Forecast per Project")
resp = requests.get(f"{BASE_URL}/transactions/summary/forecast")
if resp.status_code == 200 and resp.json():
    data = resp.json()
    import pandas as pd
    df = pd.DataFrame(data)

    st.dataframe(df[["project", "budget", "spent", "avg_daily_spend", "forecast_exhaustion", "status"]],
                 use_container_width=True)

    # Optional: highlight statuses
    for row in data:
        if row["status"].startswith("🚨"):
            st.error(f"{row['project']}: Over budget (spent {row['spent']} / {row['budget']})")
        elif row["status"].startswith("📉"):
            st.warning(f"{row['project']}: Budget may exhaust by {row['forecast_exhaustion']}")
        else:
            st.info(f"{row['project']}: Not enough data to forecast")
else:
    st.info("No forecast data yet.")






# --------------------
# Regression Forecast Section
# --------------------
st.subheader("🔮 Regression Forecast per Project")

resp = requests.get(f"{API_URL}/transactions/summary/forecast-regression")
if resp.status_code == 200:
    forecasts = resp.json()
    if forecasts:
        df_reg = pd.DataFrame(forecasts)
        st.table(df_reg[["project", "budget", "spent", "slope", "forecast_exhaustion", "status"]])
        for f in forecasts:
            if f["forecast_exhaustion"]:
                st.warning(f"{f['project']}: Forecast exhaustion by {f['forecast_exhaustion']}")
            else:
                st.info(f"{f['project']}: {f['status']}")
    else:
        st.info("No regression forecast data yet.")
else:
    st.error("Could not fetch regression forecast data.")





# 📊 Forecasts (Cashflow + Regression)
st.subheader("📊 Forecasts (Cashflow + Regression)")
try:
    response = requests.get(f"{API_BASE}/transactions/summary/forecast-merged")
    if response.status_code == 200:
        data = response.json()
        if data.get("ok"):
            forecasts = pd.DataFrame(data["forecasts"])
            st.dataframe(forecasts)

            # Optional: add a chart showing budget vs spent
            fig = px.bar(forecasts, x="project", y="spent", color="status",
                         title="Project Spend vs Budget")
            fig.add_scatter(x=forecasts["project"], y=forecasts["budget"],
                            mode="lines+markers", name="Budget")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No forecast data available.")
    else:
        st.error(f"API error: {response.status_code}")
except Exception as e:
    st.error(f"Error fetching merged forecast: {e}")
