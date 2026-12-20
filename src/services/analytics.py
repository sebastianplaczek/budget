"""
Analytics service for generating budget analytics data.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, date
from sqlalchemy import func, extract
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.expense import Expense
from src.models.category import Category


class AnalyticsService:
    """Service for generating analytics data from expenses."""

    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def get_monthly_summary(self, user_id: int = None) -> List[Dict[str, Any]]:
        """
        Calculate monthly expense summaries aggregated by month.
        
        Args:
            user_id: Optional user ID to filter expenses
            
        Returns:
            List of dictionaries containing month, year, and total amount
        """
        query = select(
            extract('year', Expense.date).label('year'),
            extract('month', Expense.date).label('month'),
            func.sum(Expense.amount).label('total')
        ).select_from(Expense)
        
        if user_id is not None:
            query = query.where(Expense.user_id == user_id)
            
        query = query.group_by(
            extract('year', Expense.date),
            extract('month', Expense.date)
        ).order_by(
            extract('year', Expense.date),
            extract('month', Expense.date)
        )
        
        result = await self.db_session.execute(query)
        rows = result.fetchall()
        
        return [
            {
                "year": int(row.year),
                "month": int(row.month),
                "total": float(row.total)
            }
            for row in rows
        ]

    async def get_category_breakdown(self, user_id: int = None) -> List[Dict[str, Any]]:
        """
        Get percentage distribution of spending by category.
        
        Args:
            user_id: Optional user ID to filter expenses
            
        Returns:
            List of dictionaries containing category info and spending percentage
        """
        # First get total spending
        total_query = select(func.sum(Expense.amount)).select_from(Expense)
        if user_id is not None:
            total_query = total_query.where(Expense.user_id == user_id)
            
        total_result = await self.db_session.execute(total_query)
        total_amount = total_result.scalar() or 0
        
        if total_amount == 0:
            return []
        
        # Then get spending by category
        query = select(
            Category.name,
            Category.color,
            func.sum(Expense.amount).label('amount')
        ).select_from(Expense).join(Category).group_by(Category.id, Category.name, Category.color)
        
        if user_id is not None:
            query = query.where(Expense.user_id == user_id)
            
        query = query.order_by(func.sum(Expense.amount).desc())
        
        result = await self.db_session.execute(query)
        rows = result.fetchall()
        
        return [
            {
                "category": row.name,
                "color": row.color or "#CCCCCC",
                "amount": float(row.amount),
                "percentage": round(float(row.amount) / float(total_amount) * 100, 2)
            }
            for row in rows
        ]

    async def get_trend_analysis(self, months: int = 6, user_id: int = None) -> List[Dict[str, Any]]:
        """
        Get trend analysis comparing spending over time periods.
        
        Args:
            months: Number of months to analyze
            user_id: Optional user ID to filter expenses
            
        Returns:
            List of dictionaries containing month and total spending for trend analysis
        """
        current_year = datetime.now().year
        current_month = datetime.now().month
        
        # Calculate the starting month/year
        start_month = current_month - months + 1
        start_year = current_year
        if start_month <= 0:
            start_year -= 1
            start_month += 12
            
        query = select(
            extract('year', Expense.date).label('year'),
            extract('month', Expense.date).label('month'),
            func.sum(Expense.amount).label('total')
        ).select_from(Expense)
        
        # Filter by date range
        query = query.where(
            (extract('year', Expense.date) > start_year) |
            (
                (extract('year', Expense.date) == start_year) &
                (extract('month', Expense.date) >= start_month)
            )
        )
        
        if user_id is not None:
            query = query.where(Expense.user_id == user_id)
            
        query = query.group_by(
            extract('year', Expense.date),
            extract('month', Expense.date)
        ).order_by(
            extract('year', Expense.date),
            extract('month', Expense.date)
        )
        
        result = await self.db_session.execute(query)
        rows = result.fetchall()
        
        return [
            {
                "year": int(row.year),
                "month": int(row.month),
                "total": float(row.total)
            }
            for row in rows
        ]

    async def get_expense_statistics(self, user_id: int = None) -> Dict[str, Any]:
        """
        Get overall expense statistics.
        
        Args:
            user_id: Optional user ID to filter expenses
            
        Returns:
            Dictionary containing various expense statistics
        """
        # Total expenses
        total_query = select(func.sum(Expense.amount)).select_from(Expense)
        if user_id is not None:
            total_query = total_query.where(Expense.user_id == user_id)
        total_result = await self.db_session.execute(total_query)
        total_amount = total_result.scalar() or 0
        
        # Count of expenses
        count_query = select(func.count(Expense.id)).select_from(Expense)
        if user_id is not None:
            count_query = count_query.where(Expense.user_id == user_id)
        count_result = await self.db_session.execute(count_query)
        count = count_result.scalar() or 0
        
        # Average expense amount
        avg_query = select(func.avg(Expense.amount)).select_from(Expense)
        if user_id is not None:
            avg_query = avg_query.where(Expense.user_id == user_id)
        avg_result = await self.db_session.execute(avg_query)
        average = avg_result.scalar() or 0
        
        # Highest expense
        max_query = select(func.max(Expense.amount)).select_from(Expense)
        if user_id is not None:
            max_query = max_query.where(Expense.user_id == user_id)
        max_result = await self.db_session.execute(max_query)
        maximum = max_result.scalar() or 0
        
        return {
            "total_expenses": float(total_amount),
            "expense_count": count,
            "average_expense": float(average),
            "highest_expense": float(maximum)
        }


# Helper functions for creating service instances
async def get_analytics_service(db_session: AsyncSession) -> AnalyticsService:
    """Factory function to create AnalyticsService instance."""
    return AnalyticsService(db_session)