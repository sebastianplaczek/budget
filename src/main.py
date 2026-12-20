from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from src.database import Base, engine, AsyncSessionLocal
from src.routes import expenses, categories, analytics
from src.models.category import Category
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from contextlib import asynccontextmanager
import os

PREDEFINED_CATEGORIES = [
    {"name": "żywność", "color": "#FF6384"},
    {"name": "transport", "color": "#36A2EB"},
    {"name": "rozrywka", "color": "#FFCE56"},
]

async def seed_categories(db: AsyncSession):
    """Seed predefined categories if they don't exist."""
    for cat_data in PREDEFINED_CATEGORIES:
        # Check if category already exists
        stmt = select(Category).where(Category.name == cat_data["name"])
        result = await db.execute(stmt)
        existing_category = result.scalar_one_or_none()
        
        if not existing_category:
            db_category = Category(**cat_data)
            db.add(db_category)
    
    await db.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables and seed categories
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Seed predefined categories
    async with AsyncSessionLocal() as db:
        await seed_categories(db)
    
    yield
    # Shutdown: Nothing to do here

app = FastAPI(
    title="Budget Tracker",
    description="Personal budget management application",
    version="0.1.0",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Set up templates
templates = Jinja2Templates(directory="templates")

# Include routers
app.include_router(expenses.router)
app.include_router(categories.router)
app.include_router(analytics.router)

# Health check endpoint
@app.get("/health")
def health_check():
    return {"status": "ok"}

# Serve the main page
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# API route to create expenses with HTMX support
@app.post("/expenses", response_class=HTMLResponse)
async def create_expense(
    request: Request,
    amount: float = Form(...),
    category_id: int = Form(...),
    date: str = Form(...),
    description: str = Form("")
):
    # For now, just return a simple HTML fragment to demonstrate HTMX functionality
    # In a real implementation, this would save to the database and return actual expense data
    html_content = f"""
    <div class="border-b border-gray-200 py-2">
        <div class="flex justify-between">
            <span class="font-medium">${amount:.2f}</span>
            <span class="text-gray-600">Category {category_id}</span>
            <span class="text-gray-600">{date}</span>
        </div>
        <p class="text-gray-700 mt-1">{description}</p>
    </div>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)