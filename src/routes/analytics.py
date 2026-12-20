from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Any, Optional
from src.database import get_db
from src.services.analytics import AnalyticsService
from src.auth import get_current_user_dependency
import logging

router = APIRouter(prefix="/analytics", tags=["analytics"])

logger = logging.getLogger(__name__)


@router.get("/monthly-summary", response_model=List[Dict[str, Any]])
async def get_monthly_summary(
    user_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    user: bool = Depends(get_current_user_dependency)
):
    """
    Get monthly expense summaries aggregated by month.
    
    Args:
        user_id: Optional user ID to filter expenses
        db: AsyncSession - Database session dependency
        
    Returns:
        List of dictionaries containing month, year, and total amount
    """
    try:
        analytics_service = AnalyticsService(db)
        return await analytics_service.get_monthly_summary(user_id)
    except Exception as e:
        logger.error(f"Error fetching monthly summary: {str(e)}")
        raise


@router.get("/category-breakdown", response_model=List[Dict[str, Any]])
async def get_category_breakdown(
    user_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    user: bool = Depends(get_current_user_dependency)
):
    """
    Get percentage distribution of spending by category.
    
    Args:
        user_id: Optional user ID to filter expenses
        db: AsyncSession - Database session dependency
        
    Returns:
        List of dictionaries containing category info and spending percentage
    """
    try:
        analytics_service = AnalyticsService(db)
        return await analytics_service.get_category_breakdown(user_id)
    except Exception as e:
        logger.error(f"Error fetching category breakdown: {str(e)}")
        raise


@router.get("/trends", response_model=List[Dict[str, Any]])
async def get_spending_trends(
    months: int = Query(6, ge=1, le=24),
    user_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get spending trend analysis comparing spending over time periods.
    
    Args:
        months: Number of months to analyze (1-24)
        user_id: Optional user ID to filter expenses
        db: AsyncSession - Database session dependency
        
    Returns:
        List of dictionaries containing month and total spending for trend analysis
    """
    try:
        analytics_service = AnalyticsService(db)
        return await analytics_service.get_trend_analysis(months, user_id)
    except Exception as e:
        logger.error(f"Error fetching spending trends: {str(e)}")
        raise


@router.get("/statistics", response_model=Dict[str, Any])
async def get_expense_statistics(
    user_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get overall expense statistics.
    
    Args:
        user_id: Optional user ID to filter expenses
        db: AsyncSession - Database session dependency
        
    Returns:
        Dictionary containing various expense statistics
    """
    try:
        analytics_service = AnalyticsService(db)
        return await analytics_service.get_expense_statistics(user_id)
    except Exception as e:
        logger.error(f"Error fetching expense statistics: {str(e)}")
        raise