from fastapi import APIRouter, Depends, HTTPException, Query, Form, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import update, delete
from typing import List, Optional
import logging

from src.database import get_db
from src.models.expense import Expense
from src.models.category import Category
from src.schemas.expense import ExpenseCreate, ExpenseUpdate
from src.auth import get_current_user_dependency

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/expenses", tags=["expenses"])

# Regular API endpoints
@router.get("/", response_model=List[dict])
async def get_expenses(
    skip: int = 0, 
    limit: int = 100, 
    category_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    user: bool = Depends(get_current_user_dependency)
):
    """Get all expenses with optional filtering by category."""
    try:
        query = select(Expense)
        if category_id:
            query = query.where(Expense.category_id == category_id)
        query = query.offset(skip).limit(limit)
        
        result = await db.execute(query)
        expenses = result.scalars().all()
        return [
            {
                "id": exp.id,
                "amount": float(exp.amount),
                "category_id": exp.category_id,
                "date": exp.date.isoformat() if exp.date else None,
                "description": exp.description
            }
            for exp in expenses
        ]
    except Exception as e:
        logger.error(f"Error fetching expenses: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_expense(expense: ExpenseCreate, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Create a new expense."""
    try:
        db_expense = Expense(**expense.dict())
        db.add(db_expense)
        await db.commit()
        await db.refresh(db_expense)
        
        return {
            "id": db_expense.id,
            "amount": float(db_expense.amount),
            "category_id": db_expense.category_id,
            "date": db_expense.date.isoformat() if db_expense.date else None,
            "description": db_expense.description
        }
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating expense: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{expense_id}", response_model=dict)
async def get_expense(expense_id: int, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Get a specific expense by ID."""
    try:
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        expense = result.scalar_one_or_none()
        
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
            
        return {
            "id": expense.id,
            "amount": float(expense.amount),
            "category_id": expense.category_id,
            "date": expense.date.isoformat() if expense.date else None,
            "description": expense.description
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching expense: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{expense_id}", response_model=dict)
async def update_expense(expense_id: int, expense_update: ExpenseUpdate, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Update an existing expense."""
    try:
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        existing_expense = result.scalar_one_or_none()
        
        if not existing_expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
            
        # Update fields
        for field, value in expense_update.dict(exclude_unset=True).items():
            setattr(existing_expense, field, value)
            
        await db.commit()
        await db.refresh(existing_expense)
        
        return {
            "id": existing_expense.id,
            "amount": float(existing_expense.amount),
            "category_id": existing_expense.category_id,
            "date": existing_expense.date.isoformat() if existing_expense.date else None,
            "description": existing_expense.description
        }
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating expense: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(expense_id: int, db: AsyncSession = Depends(get_db), user: bool = Depends(get_current_user_dependency)):
    """Delete an expense."""
    try:
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        expense = result.scalar_one_or_none()
        
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
            
        stmt = delete(Expense).where(Expense.id == expense_id)
        await db.execute(stmt)
        await db.commit()
        
        return  # 204 No Content
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting expense: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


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
        # Validate input
        if amount <= 0:
            return HTMLResponse(content="<div class='text-red-500'>Kwota musi być większa niż 0</div>")
        
        # Create new expense
        expense = Expense(
            amount=amount,
            category_id=category_id,
            date=date,
            description=description
        )
        db.add(expense)
        await db.commit()
        await db.refresh(expense)
        
        # Get category info for display
        stmt = select(Category).where(Category.id == category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()
        category_name = category.name if category else "Nieznana"
        category_color = category.color if category else "#cccccc"
        
        # Return HTML fragment for the new expense row
        html_fragment = f"""
        <tr id="expense-{expense.id}" class="hover:bg-gray-50 transition-colors duration-150">
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                {expense.date}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium" style="background-color: {category_color}20; color: {category_color}">
                    {category_name}
                </span>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {expense.description or '-'}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-right">
                <span class="text-lg font-semibold text-green-600">{float(expense.amount):.2f} zł</span>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                <div class="flex justify-end space-x-2">
                    <button hx-get="/expenses/{expense.id}/edit-form" 
                            hx-target="#edit-modal-content"
                            hx-trigger="click"
                            @click="$dispatch('open-edit-modal')"
                            class="text-indigo-600 hover:text-indigo-900">
                        Edytuj
                    </button>
                    <button hx-delete="/expenses/{expense.id}" 
                            hx-target="#expense-{expense.id}"
                            hx-confirm="Czy na pewno chcesz usunąć ten wydatek?"
                            class="text-red-600 hover:text-red-900">
                        Usuń
                    </button>
                </div>
            </td>
        </tr>
        """
        return HTMLResponse(content=html_fragment)
        
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating expense via HTMX: {str(e)}")
        return HTMLResponse(content=f"<div class='text-red-500'>Błąd podczas dodawania wydatku: {str(e)}</div>")


# HTMX endpoint for deleting expenses
@router.delete("/{expense_id}", response_class=HTMLResponse)
async def delete_expense_htmx(
    expense_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an expense via HTMX and return success confirmation.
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
        
        # Delete expense
        stmt = delete(Expense).where(Expense.id == expense_id)
        await db.execute(stmt)
        await db.commit()
        
        # Return empty response to remove the element
        return HTMLResponse(content="", status_code=200)
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting expense via HTMX: {str(e)}")
        return HTMLResponse(content=f"<div class='text-red-500'>Błąd podczas usuwania wydatku: {str(e)}</div>")


# HTMX endpoint for updating expenses
@router.put("/{expense_id}", response_class=HTMLResponse)
async def update_expense_htmx(
    expense_id: int,
    amount: float = Form(...),
    category_id: int = Form(...),
    date: str = Form(...),
    description: str = Form(""),
    db: AsyncSession = Depends(get_db)
):
    """
    Update an existing expense via HTMX form submission and return HTML fragment.
    """
    try:
        # Validate input
        if amount <= 0:
            return HTMLResponse(content="<div class='text-red-500'>Kwota musi być większa niż 0</div>")
        
        # Check if expense exists
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        existing_expense = result.scalar_one_or_none()
        
        if not existing_expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
            
        # Update fields
        existing_expense.amount = amount
        existing_expense.category_id = category_id
        existing_expense.date = date
        existing_expense.description = description
            
        await db.commit()
        await db.refresh(existing_expense)
        
        # Get updated category info for display
        stmt = select(Category).where(Category.id == category_id)
        result = await db.execute(stmt)
        category = result.scalar_one_or_none()
        category_name = category.name if category else "Nieznana"
        category_color = category.color if category else "#cccccc"
        
        # Return HTML fragment for the updated expense row
        html_fragment = f"""
        <tr id="expense-{existing_expense.id}" class="hover:bg-gray-50 transition-colors duration-150">
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                {existing_expense.date}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium" style="background-color: {category_color}20; color: {category_color}">
                    {category_name}
                </span>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {existing_expense.description or '-'}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-right">
                <span class="text-lg font-semibold text-green-600">{float(existing_expense.amount):.2f} zł</span>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                <div class="flex justify-end space-x-2">
                    <button hx-get="/expenses/{existing_expense.id}/edit-form" 
                            hx-target="#edit-modal-content"
                            hx-trigger="click"
                            @click="$dispatch('open-edit-modal')"
                            class="text-indigo-600 hover:text-indigo-900">
                        Edytuj
                    </button>
                    <button hx-delete="/expenses/{existing_expense.id}" 
                            hx-target="#expense-{existing_expense.id}"
                            hx-confirm="Czy na pewno chcesz usunąć ten wydatek?"
                            class="text-red-600 hover:text-red-900">
                        Usuń
                    </button>
                </div>
            </td>
        </tr>
        """
        return HTMLResponse(content=html_fragment)
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating expense via HTMX: {str(e)}")
        return HTMLResponse(content=f"<div class='text-red-500'>Błąd podczas aktualizacji wydatku: {str(e)}</div>")


# HTMX endpoint for getting edit form
@router.get("/{expense_id}/edit-form", response_class=HTMLResponse)
async def get_edit_form(expense_id: int, db: AsyncSession = Depends(get_db)):
    """
    Get the edit form for an expense.
    """
    try:
        # Get expense details
        stmt = select(Expense).where(Expense.id == expense_id)
        result = await db.execute(stmt)
        expense = result.scalar_one_or_none()
        
        if not expense:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found"
            )
            
        # Get all categories for dropdown
        stmt = select(Category)
        result = await db.execute(stmt)
        categories = result.scalars().all()
        
        # Generate options HTML
        options_html = ""
        for cat in categories:
            selected = "selected" if cat.id == expense.category_id else ""
            options_html += f'<option value="{cat.id}" {selected}>{cat.name}</option>\n'
        
        # Generate HTML form
        html_content = f"""
        <form id="edit-expense-form" 
              hx-put="/expenses/{expense.id}" 
              hx-target="#expense-{expense.id}" 
              hx-swap="outerHTML"
              class="space-y-4">
          <div class="mb-4">
            <label for="edit_amount" class="block text-gray-700 font-medium mb-2">Kwota (zł) *</label>
            <input type="number" 
                   id="edit_amount" 
                   name="amount" 
                   step="0.01"
                   value="{expense.amount}"
                   required
                   min="0.01"
                   class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500">
          </div>
          
          <div class="mb-4">
            <label for="edit_category_id" class="block text-gray-700 font-medium mb-2">Kategoria *</label>
            <select id="edit_category_id" 
                    name="category_id" 
                    required
                    class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500">
              <option value="">-- Wybierz kategorię --</option>
              {options_html}
            </select>
          </div>
          
          <div class="mb-4">
            <label for="edit_date" class="block text-gray-700 font-medium mb-2">Data *</label>
            <input type="date" 
                   id="edit_date" 
                   name="date" 
                   value="{expense.date}"
                   required
                   class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500">
          </div>
          
          <div class="mb-6">
            <label for="edit_description" class="block text-gray-700 font-medium mb-2">Opis</label>
            <textarea id="edit_description" 
                      name="description" 
                      rows="3"
                      maxlength="200"
                      class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500">{expense.description or ''}</textarea>
            <div class="text-gray-500 text-sm mt-1">Maksymalnie 200 znaków</div>
          </div>
          
          <div class="flex justify-end space-x-3">
            <button type="button" 
                    @click="$el.closest('[x-data]').__x.$data.open = false"
                    class="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50">
              Anuluj
            </button>
            <button type="submit"
                    class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-md transition duration-300">
              Zapisz zmiany
            </button>
          </div>
        </form>
        
        <script>
        // Add form submission handler
        document.getElementById('edit-expense-form').addEventListener('htmx:afterRequest', function(evt) {{
            if (evt.detail.successful) {{
                // Close modal on successful update
                const modal = evt.target.closest('[x-data]');
                if (modal) {{
                    modal.__x.$data.open = false;
                }}
            }} else {{
                console.error('Error updating expense:', evt.detail);
            }}
        }});
        </script>
        """
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        logger.error(f"Error generating edit form: {str(e)}")
        return HTMLResponse(content=f"<div class='text-red-500'>Błąd podczas ładowania formularza: {str(e)}</div>")