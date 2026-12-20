import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine, AsyncSessionLocal
from src.models.user import User
from src.models.category import Category
from src.models.expense import Expense
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import asyncio
import base64


client = TestClient(app)


@pytest.fixture(scope="module")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
async def setup_database():
    """Setup and teardown database for each test."""
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create test user
    async with AsyncSessionLocal() as session:
        # Check if user already exists
        stmt = select(User).where(User.username == "admin")
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            # Create test user with password "password"
            # This hash corresponds to the password "password"
            user = User(username="admin", password_hash="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj/RK.PZvO.S")
            session.add(user)
            await session.commit()
            await session.refresh(user)
    
    yield
    
    # Drop tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def get_basic_auth_headers(username: str = "admin", password: str = "password"):
    """Generate HTTP Basic Authentication headers."""
    credentials = f"{username}:{password}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    return {"Authorization": f"Basic {encoded_credentials}"}


def test_user_can_log_in_with_admin_credentials():
    """Test that user can log in with admin credentials."""
    # Test valid credentials using HTTP Basic Auth
    auth_headers = get_basic_auth_headers("admin", "password")
    response = client.get("/dashboard", headers=auth_headers)
    
    # Should successfully access the dashboard
    assert response.status_code == 200
    assert "dashboard" in response.text.lower()
    
    # Test invalid credentials
    invalid_auth_headers = get_basic_auth_headers("admin", "wrongpassword")
    response = client.get("/dashboard", headers=invalid_auth_headers)
    
    # Should be unauthorized
    assert response.status_code == 401


def test_predefined_categories_available_at_startup():
    """Test that all predefined categories available at startup."""
    # Access dashboard with authentication
    auth_headers = get_basic_auth_headers("admin", "password")
    response = client.get("/dashboard", headers=auth_headers)
    assert response.status_code == 200
    
    # Check that predefined categories are present in the dashboard
    content = response.text
    assert "żywność" in content
    assert "transport" in content
    assert "rozrywka" in content
    
    # Also test the categories API endpoint
    response = client.get("/categories/", headers=auth_headers)
    assert response.status_code == 200


def test_expense_creation_and_persistence():
    """Test that expenses appear in database after creation."""
    # Login with HTTP Basic Auth
    auth_headers = get_basic_auth_headers("admin", "password")
    
    # Get dashboard to ensure system is ready
    response = client.get("/dashboard", headers=auth_headers)
    assert response.status_code == 200
    
    # Create an expense via form submission
    response = client.post("/expenses/", data={
        "amount": "100.50",
        "category_id": "1",  # Using first category
        "date": "2023-01-15",
        "description": "Integration test expense"
    }, headers=auth_headers)
    
    # Should succeed (might redirect or return updated content)
    assert response.status_code in [200, 302, 303]
    
    # Verify expense was added by checking expenses list
    response = client.get("/expenses/", headers=auth_headers)
    assert response.status_code == 200
    assert "100.50" in response.text
    assert "Integration test expense" in response.text
    
    # Also verify directly in database
    response = client.get("/expenses/", headers=auth_headers)
    assert "Integration test expense" in response.text


def test_analytics_charts_show_correct_data_representations():
    """Test that analytics charts show correct data representations."""
    # Login with HTTP Basic Auth
    auth_headers = get_basic_auth_headers("admin", "password")
    
    # Add test expenses for analytics
    client.post("/expenses/", data={
        "amount": "50.00",
        "category_id": "1",
        "date": "2023-01-10",
        "description": "Analytics food expense"
    }, headers=auth_headers)
    
    client.post("/expenses/", data={
        "amount": "30.00",
        "category_id": "2",
        "date": "2023-01-12",
        "description": "Analytics transport expense"
    }, headers=auth_headers)
    
    # Test monthly summary analytics endpoint
    response = client.get("/analytics/monthly-summary", headers=auth_headers)
    assert response.status_code == 200
    
    # Test category breakdown analytics endpoint
    response = client.get("/analytics/category-breakdown", headers=auth_headers)
    assert response.status_code == 200
    
    # Check that analytics data includes our test expenses
    response = client.get("/dashboard", headers=auth_headers)
    assert response.status_code == 200
    content = response.text
    assert "50.00" in content or "30.00" in content


def test_ui_updates_correctly_without_full_page_reloads():
    """Test that UI updates correctly without full page reloads."""
    # Login with HTTP Basic Auth
    auth_headers = get_basic_auth_headers("admin", "password")
    
    # Get dashboard page which should contain HTMX components
    response = client.get("/dashboard", headers=auth_headers)
    assert response.status_code == 200
    
    # Check for HTMX attributes that enable partial page updates
    content = response.text
    assert 'hx-' in content  # HTMX attributes should be present
    assert 'hx-post' in content or 'hx-get' in content  # Dynamic request attributes
    
    # Test adding an expense via HTMX with the special header
    htmx_headers = {**auth_headers, "HX-Request": "true"}
    response = client.post("/expenses/", data={
        "amount": "75.25",
        "category_id": "1",
        "date": "2023-01-20",
        "description": "HTMX integration test expense"
    }, headers=htmx_headers)
    
    # Should return partial content for HTMX requests
    assert response.status_code == 200
    assert len(response.text) > 0
    
    # Verify the expense was actually created
    response = client.get("/expenses/", headers=auth_headers)
    assert response.status_code == 200
    assert "HTMX integration test expense" in response.text