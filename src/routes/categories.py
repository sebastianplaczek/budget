from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from typing import List
from src.database import get_db
from src.models.category import Category
from src.schemas.category import CategoryCreate, CategoryUpdate, Category as CategorySchema
from src.models.expense import Expense

router = APIRouter(
    prefix="/categories",
    tags=["categories"]
)


@router.post("/", response_model=CategorySchema, status_code=status.HTTP_201_CREATED)
async def create_category(category: CategoryCreate, db: AsyncSession = Depends(get_db)):
    """Create a new category."""
    db_category = Category(**category.dict())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)
    return db_category


@router.get("/", response_model=List[CategorySchema])
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    """Get list of categories."""
    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    return categories


@router.get("/{category_id}", response_model=CategorySchema)
async def get_category(category_id: int, db: AsyncSession = Depends(get_db)):
    """Get a specific category by ID."""
    stmt = select(Category).where(Category.id == category_id)
    result = await db.execute(stmt)
    category = result.scalar_one_or_none()
    
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return category


@router.put("/{category_id}", response_model=CategorySchema)
async def update_category(category_id: int, category_update: CategoryUpdate, db: AsyncSession = Depends(get_db)):
    """Update an existing category."""
    # First, find the category
    stmt = select(Category).where(Category.id == category_id)
    result = await db.execute(stmt)
    db_category = result.scalar_one_or_none()
    
    if db_category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Update fields
    update_data = category_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_category, field, value)
    
    await db.commit()
    await db.refresh(db_category)
    return db_category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a category if it's not used by any expenses."""
    # First, check if category exists
    stmt = select(Category).where(Category.id == category_id)
    result = await db.execute(stmt)
    db_category = result.scalar_one_or_none()
    
    if db_category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Check if category is used by any expenses
    expense_stmt = select(func.count()).select_from(Expense).where(Expense.category_id == category_id)
    expense_result = await db.execute(expense_stmt)
    expense_count = expense_result.scalar()
    
    if expense_count > 0:
        raise HTTPException(
            status_code=400, 
            detail="Cannot delete category because it is used by one or more expenses"
        )
    
    # Delete the category
    await db.delete(db_category)
    await db.commit()
    return None