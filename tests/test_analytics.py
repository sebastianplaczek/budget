from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine, AsyncSessionLocal
from src.models.user import User
from src.models.category import Category
from src.models.expense import Expense
from sqlalchemy.future import select
import pytest
from datetime import date

client = TestClient(app)


@pytest.mark.asyncio
async def test_get_monthly_summary():
    # Test empty database returns empty list
    response = client.get("/analytics/monthly-summary")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_category_breakdown():
    # Test empty database returns empty list
    response = client.get("/analytics/category-breakdown")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_spending_trends():
    # Test with default months parameter
    response = client.get("/analytics/trends")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_get_expense_statistics():
    # Test empty database returns zero statistics
    response = client.get("/analytics/statistics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_expenses"] == 0
    assert data["expense_count"] == 0
    assert data["average_expense"] == 0
    assert data["highest_expense"] == 0


# Integration tests with sample data
@pytest.mark.asyncio
async def test_analytics_with_sample_data():
    # Create sample data for testing
    async with AsyncSessionLocal() as db:
        # Create a user
        user = User(username="testuser", password_hash="hashed_password")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        # Create categories
        food_category = Category(name="żywność", color="#FF6384")
        transport_category = Category(name="transport", color="#36A2EB")
        db.add_all([food_category, transport_category])
        await db.commit()
        await db.refresh(food_category)
        await db.refresh(transport_category)
        
        # Create expenses
        expense1 = Expense(
            amount=100.0,
            user_id=user.id,
            category_id=food_category.id,
            date=date(2023, 1, 15),
            description="Groceries"
        )
        expense2 = Expense(
            amount=50.0,
            user_id=user.id,
            category_id=transport_category.id,
            date=date(2023, 1, 20),
            description="Bus ticket"
        )
        expense3 = Expense(
            amount=75.0,
            user_id=user.id,
            category_id=food_category.id,
            date=date(2023, 2, 5),
            description="Restaurant"
        )
        db.add_all([expense1, expense2, expense3])
        await db.commit()
    
    # Test monthly summary
    response = client.get("/analytics/monthly-summary")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2  # Two months of data
    
    # Should have January and February data
    january_data = [item for item in data if item["month"] == 1 and item["year"] == 2023]
    february_data = [item for item in data if item["month"] == 2 and item["year"] == 2023]
    assert len(january_data) == 1
    assert len(february_data) == 1
    assert january_data[0]["total"] == 150.0  # 100 + 50
    assert february_data[0]["total"] == 75.0
    
    # Test category breakdown
    response = client.get("/analytics/category-breakdown")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2  # Two categories
    
    # Food category should have 175.0 (100 + 75)
    food_data = [item for item in data if item["category"] == "żywność"]
    assert len(food_data) == 1
    assert food_data[0]["amount"] == 175.0
    assert food_data[0]["percentage"] == 70.0  # 175 / 250 * 100
    
    # Transport category should have 50.0
    transport_data = [item for item in data if item["category"] == "transport"]
    assert len(transport_data) == 1
    assert transport_data[0]["amount"] == 50.0
    assert transport_data[0]["percentage"] == 20.0  # 50 / 250 * 100
    
    # Test trends with 3 months
    response = client.get("/analytics/trends?months=3")
    assert response.status_code == 200
    data = response.json()
    # Should contain our two months of data
    assert len(data) >= 2
    
    # Test statistics
    response = client.get("/analytics/statistics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_expenses"] == 225.0  # 100 + 50 + 75
    assert data["expense_count"] == 3
    assert data["average_expense"] == 75.0  # 225 / 3
    assert data["highest_expense"] == 100.0


@pytest.mark.asyncio
async def test_analytics_filtering_by_user():
    # Test that analytics can be filtered by user_id
    response = client.get("/analytics/monthly-summary?user_id=1")
    assert response.status_code == 200
    
    response = client.get("/analytics/category-breakdown?user_id=1")
    assert response.status_code == 200
    
    response = client.get("/analytics/trends?user_id=1")
    assert response.status_code == 200
    
    response = client.get("/analytics/statistics?user_id=1")
    assert response.status_code == 200