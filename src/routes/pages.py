from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from src.database import get_db
from src.services.analytics import AnalyticsService
from src.models.expense import Expense
from src.models.category import Category
from sqlalchemy.future import select
from datetime import date
from src.auth import get_current_user_dependency

router = APIRouter(tags=["pages"])

# Set up templates
templates = Jinja2Templates(directory="templates")


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request, db: AsyncSession = Depends(get_db), user: bool = get_current_user_dependency):
    """Render the main dashboard page with expense form and analytics charts."""
    # Get categories for the form
    result = await db.execute(select(Category))
    categories = result.scalars().all()
    
    # Get recent expenses
    result = await db.execute(select(Expense).order_by(Expense.created_at.desc()).limit(10))
    expenses = result.scalars().all()
    
    # Get analytics data
    analytics_service = AnalyticsService(db)
    monthly_summary = await analytics_service.get_monthly_summary()
    category_breakdown = await analytics_service.get_category_breakdown()
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "categories": categories,
        "expenses": expenses,
        "monthly_summary": monthly_summary,
        "category_breakdown": category_breakdown
    })