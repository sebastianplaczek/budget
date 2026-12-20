from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    # Since we're now serving a template, we check for specific content
    assert "Budget Tracker" in response.text

def test_create_expense():
    response = client.post("/expenses")
    assert response.status_code == 200
    assert response.json() == {"message": "Expense created successfully"}