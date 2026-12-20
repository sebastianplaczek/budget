from fastapi import APIRouter, Depends, HTTPException, Query, Form, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import update, delete
from typing import List
from src.database import get_db
from src.models.expense import Expense
from src.models.category import Category
from src.schemas.expense import ExpenseCreate, ExpenseUpdate, ExpenseInDB
import logging
from datetime import datetime

router = APIRouter(prefix="/expenses", tags=["expenses"])

logger = logging.getLogger(__name__)


@router.post("/", response_model=ExpenseInDB, status_code=status.HTTP_201_CREATED)
async def create_expense(expense: ExpenseCreate, db: AsyncSession = Depends(get_db)):
    """
    Create a new expense.
    
    Args:
        expense: ExpenseCreate - The expense data to create
        db: AsyncSession - Database session dependency
        
    Returns:
        ExpenseInDB: The created expense
    """
    try:
        # Verify category exists
        stmt = select(Category).where(Category.id == expense.category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        
        # For simplicity, we're using user_id=1 as there's only one user (admin)
        db_expense = Expense(
            amount=expense.amount,
            user_id=1,
            category_id=expense.category_id,
            date=expense.date,
            description=expense.description
        )
        
        db.add(db_expense)
        await db.commit()
        await db.refresh(db_expense)
        
        return db_expense
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating expense: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create expense"
        )


@router.get("/", response_model=List[ExpenseInDB])
async def get_expenses(
    skip: int = 0,
    limit: int = Query(100, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a list of expenses with pagination.
    
    Args:
        skip: int - Number of records to skip
        limit: int - Maximum number of records to return (max 1000)
        db: AsyncSession - Database session dependency
        
    Returns:
        List[ExpenseInDB]: List of expenses
    """
    try:
        stmt = select(Expense).order_by(Expense.date.desc()).offset(skip).limit(limit)
        result = await db.execute(stmt)
        expenses = result.scalars().all()
        return expenses
    except Exception as e:
        logger.error(f"Error fetching expenses: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch expenses"
        )


@router.get("/{expense_id}", response_model=ExpenseInDB)
async def get_expense(expense_id: int, db: AsyncSession = Depends(get_db)):
    """
    Get a specific expense by ID.
    
    Args:
        expense_id: int - The ID of the expense to retrieve
        db: AsyncSession - Database session dependency
        
    Returns:
        ExpenseInDB: The requested expense
    """
    try:
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        expense = result.scalar_one_or_none()
        
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
            
        return expense
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching expense: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch expense"
        )


@router.put("/{expense_id}", response_model=ExpenseInDB)
async def update_expense(
    expense_id: int,
    expense_update: ExpenseUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update an existing expense.
    
    Args:
        expense_id: int - The ID of the expense to update
        expense_update: ExpenseUpdate - The updated expense data
        db: AsyncSession - Database session dependency
        
    Returns:
        ExpenseInDB: The updated expense
    """
    try:
        # Check if expense exists
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        existing_expense = result.scalar_one_or_none()
        
        if not existing_expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
        
        # Validate category if provided
        if expense_update.category_id is not None:
            stmt = select(Category).where(Category.id == expense_update.category_id)
            result = await db.execute(stmt)
            category = result.scalar_one_or_none()
            
            if not category:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Category not found"
                )
        
        # Prepare update data
        update_data = expense_update.dict(exclude_unset=True)
        
        # Remove None values
        update_data = {k: v for k, v in update_data.items() if v is not None}
        
        # Update expense
        if update_data:
            stmt = update(Expense).where(Expense.id == expense_id).values(**update_data)
            await db.execute(stmt)
            await db.commit()
        
        # Fetch updated expense
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        updated_expense = result.scalar_one_or_none()
        
        return updated_expense
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating expense: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update expense"
        )


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(expense_id: int, db: AsyncSession = Depends(get_db)):
    """
    Delete an expense.
    
    Args:
        expense_id: int - The ID of the expense to delete
        db: AsyncSession - Database session dependency
    """
    try:
        # Check if expense exists
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        expense = result.scalar_one_or_none()
        
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
        
        # Delete expense
        stmt = delete(Expense).where(Expense.id == expense_id)
        await db.execute(stmt)
        await db.commit()
        
        return None
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting expense: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete expense"
        )


# HTMX endpoint for creating expenses
@router.post("/create-htmx", response_class=HTMLResponse)
async def create_expense_htmx(
    amount: float = Form(...),
    category_id: int = Form(...),
    date: str = Form(...),
    description: str = Form(""),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new expense via HTMX form submission and return HTML fragment.
    """
    try:
        # Create new expense
        expense = Expense(
            amount=amount,
            category_id=category_id,
            date=date,
            description=description,
            created_at=datetime.now()
        )
        
        # Save to database
        db.add(expense)
        await db.commit()
        await db.refresh(expense)
        
        # Get category name for display
        stmt = select(Category).where(Category.id == category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()
        category_name = category.name if category else "Nieznana"
        
        # Return HTML fragment for the new expense
        html_content = f"""
        <div class="border-b border-gray-200 py-3">
            <div class="flex justify-between">
                <span class="font-medium">{amount:.2f} zł</span>
                <span class="text-gray-600">{category_name}</span>
                <span class="text-gray-600">{date}</span>
            </div>
            {f'<p class="text-gray-700 mt-1">{description}</p>' if description else ''}
        </div>
        """
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating expense via HTMX: {str(e)}")
        return HTMLResponse(content=f"<div class='text-red-500'>Błąd podczas dodawania wydatku: {str(e)}</div>")