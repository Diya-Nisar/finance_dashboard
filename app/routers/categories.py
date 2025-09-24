from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from typing import List
from app.db import get_session
from app.models import Category, CategoryCreate, CategoryRead
from fastapi import HTTPException

router = APIRouter(prefix="/categories", tags=["categories"])

# List categories
@router.get("/", response_model=List[CategoryRead])
def get_categories(session: Session = Depends(get_session)):
    return session.exec(select(Category)).all()

# Add category
@router.post("/", response_model=CategoryRead)
def create_category(category: CategoryCreate, session: Session = Depends(get_session)):
    db_category = Category.from_orm(category)
    session.add(db_category)
    session.commit()
    session.refresh(db_category)
    return db_category


@router.delete("/{category_id}")
def delete_category(category_id: int, session: Session = Depends(get_session)):
    category = session.get(Category, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    # Delete all transactions linked to this category
    transactions = session.exec(select(Transaction).where(Transaction.category_id == category_id)).all()
    for tx in transactions:
        session.delete(tx)

    session.delete(category)
    session.commit()
    return {"ok": True, "message": f"Category {category_id} deleted"}
