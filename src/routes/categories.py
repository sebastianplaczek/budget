from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from typing import List
from src.database import get_db
from src.models.category import Category
from src.schemas.category import CategoryCreate, CategoryUpdate, Category as CategorySchema
from src.models.expense import Expense
from src.auth import get_current_user_dependency

# Set up templates
templates = Jinja2Templates(directory="templates")

router = APIRouter(
    prefix="/categories",
    tags=["categories"]
)


@router.post("/", response_model=CategorySchema, status_code=status.HTTP_201_CREATED)
async def create_category(category: CategoryCreate, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Create a new category."""
    db_category = Category(**category.dict())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)
    return db_category


@router.get("/", response_model=List[CategorySchema])
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Get list of categories."""
    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    return categories


@router.get("/{category_id}", response_model=CategorySchema)
async def get_category(category_id: int, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Get a specific category by ID."""
    stmt = select(Category).where(Category.id == category_id)
    result = await db.execute(stmt)
    category = result.scalar_one_or_none()
    
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return category


@router.put("/{category_id}", response_model=CategorySchema)
async def update_category(category_id: int, category_update: CategoryUpdate, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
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
async def delete_category(category_id: int, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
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


@router.get("/edit-form/{category_id}")
async def edit_category_form(category_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    """Serve the category edit form."""
    stmt = select(Category).where(Category.id == category_id)
    result = await db.execute(stmt)
    category = result.scalar_one_or_none()
    
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    
    return templates.TemplateResponse("components/category_edit_form.html", {
        "request": request,
        "category": category
    })


@router.post("/create-htmx", response_class=HTMLResponse)
async def create_category_htmx(category: CategoryCreate, request: Request, db: AsyncSession = Depends(get_db)):
    """Create a new category via HTMX and return updated category list."""
    # Create the new category
    db_category = Category(**category.dict())
    db.add(db_category)
    await db.commit()
    await db.refresh(db_category)
    
    # Get all categories to refresh the list
    stmt = select(Category)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    
    return templates.TemplateResponse("components/category_list_partial.html", {
        "request": request,
        "categories": categories
    })


@router.put("/update-htmx/{category_id}", response_class=HTMLResponse)
async def update_category_htmx(category_id: int, category_update: CategoryUpdate, request: Request, db: AsyncSession = Depends(get_db)):
    """Update a category via HTMX and return updated category list."""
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
    
    # Get all categories to refresh the list
    stmt = select(Category)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    
    return templates.TemplateResponse("components/category_list_partial.html", {
        "request": request,
        "categories": categories
    })


@router.delete("/{category_id}/delete", response_class=HTMLResponse)
async def delete_category_htmx(category_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    """Delete a category via HTMX and return updated category list."""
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
        # Return error message
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(
            "Nie można usunąć kategorii, ponieważ jest używana przez jeden lub więcej wydatków",
            status_code=400
        )
    
    # Delete the category
    await db.delete(db_category)
    await db.commit()
    
    # Get all categories to refresh the list
    stmt = select(Category)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    
    return templates.TemplateResponse("components/category_list_partial.html", {
        "request": request,
        "categories": categories
    })