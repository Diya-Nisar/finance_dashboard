from sqlmodel import SQLModel, create_engine, Session

# SQLite database (creates finance.db in your project folder)
DATABASE_URL = "sqlite:///./finance.db"

# This is the engine that main.py is trying to import
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

# Helper for dependency injection (used later in CRUD)
def get_session():
    with Session(engine) as session:
        yield session
