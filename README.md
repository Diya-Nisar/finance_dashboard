# Finance Dashboard

A finance analytics dashboard with:

* Project & category management
* Expense tracking
* Alerts via email (threshold breaches)
* Forecasting (cashflow + regression trend)
* Interactive dashboard built with **Streamlit**

---

## ⚙️ Setup Instructions

### 1. Clone / Open the Project

```bash
cd C:\Users\DIYA\Desktop\project\finance-app
```

---

### 2. Activate Virtual Environment

```bash
.\.venv\Scripts\activate
```

---

### 3. Install Dependencies (if needed)

```bash
pip install -r requirements.txt
```

> If you don’t have `requirements.txt`, install manually:

```bash
pip install fastapi uvicorn streamlit sqlmodel sqlalchemy pandas numpy scikit-learn
```

---

## 🚀 Running the Application

### **Backend (FastAPI)**

Run in terminal:

```bash
uvicorn app.main:app --reload
```

* Swagger UI → [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* ReDoc → [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

This serves all APIs for projects, categories, transactions, and forecasts.

---

### **Frontend (Streamlit Dashboard)**

Open **another terminal** and run:

```bash
cd C:\Users\DIYA\Desktop\project\finance-app
.\.venv\Scripts\activate
streamlit run dashboard.py
```

* Dashboard → [http://localhost:8501](http://localhost:8501)

This gives the user-facing analytics UI.

---

## 🗄️ Tech Stack

* **Frontend**: Streamlit (will later migrate to React + TypeScript)
* **Backend**: FastAPI (Python)
* **Database**: SQLite with SQLModel ORM
* **ML Models**: Cashflow average forecasting, Linear Regression (scikit-learn)
* **Visualization**: Streamlit + Matplotlib/Altair
* **Alerts**: SMTP email notifications (Gmail App Passwords)

---

## 📂 Project Structure

```
finance-app/
│── app/
│   ├── main.py              # FastAPI entry point
│   ├── models.py            # SQLModel ORM definitions
│   ├── database.py          # Database session
│   └── routers/
│       ├── projects.py      # Project APIs
│       ├── categories.py    # Category APIs
│       └── transactions.py  # Transactions + Forecast APIs
│
│── dashboard.py             # Streamlit frontend
│── requirements.txt         # Dependencies
│── README.md                # Instructions
```

---

## 🔮 Forecasting Logic

1. **Cashflow Forecast**: Based on average daily spend until now.
2. **Regression Forecast**: Uses `LinearRegression` from scikit-learn on cumulative spend vs. time.
3. **Alerts**: If projected exhaustion < threshold days, sends an email alert.

