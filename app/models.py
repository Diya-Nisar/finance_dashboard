from typing import Optional
from datetime import date
from sqlmodel import SQLModel, Field, Relationship

# ---------- Project ----------
class ProjectBase(SQLModel):
    name: str
    budget_total: Optional[float] = 0.0
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class Project(ProjectBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    transactions: list["Transaction"] = Relationship(back_populates="project")

class ProjectCreate(ProjectBase):
    pass

class ProjectRead(ProjectBase):
    id: int

# ---------- Category ----------
class CategoryBase(SQLModel):
    name: str
    type: str = "expense"  # expense or income

class Category(CategoryBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    transactions: list["Transaction"] = Relationship(back_populates="category")

class CategoryCreate(CategoryBase):
    pass

class CategoryRead(CategoryBase):
    id: int

# ---------- Transaction ----------
class TransactionBase(SQLModel):
    date: date
    amount: float
    description: Optional[str] = None

class Transaction(TransactionBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: Optional[int] = Field(default=None, foreign_key="project.id")
    category_id: Optional[int] = Field(default=None, foreign_key="category.id")

    project: Optional[Project] = Relationship(back_populates="transactions")
    category: Optional[Category] = Relationship(back_populates="transactions")

class TransactionCreate(TransactionBase):
    project_id: Optional[int] = None
    category_id: Optional[int] = None

class TransactionRead(TransactionBase):
    id: int
    project_id: Optional[int]
    category_id: Optional[int]
