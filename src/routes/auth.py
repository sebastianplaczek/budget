"""Authentication routes for login and logout."""

from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from src.database import get_db
from src.models.user import User
from src.auth import verify_password
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory="templates")


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Display the login page."""
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/login")
async def login(
    request: Request, 
    username: str = Form(...), 
    password: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user with username and password.
    
    Args:
        request: The incoming request
        username: The username provided by the user
        password: The password provided by the user
        db: Database session dependency
        
    Returns:
        RedirectResponse or HTMLResponse: Redirect to dashboard on success, 
                                           or login page with error on failure
    """
    try:
        # Find user by username
        result = await db.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        
        # Verify user exists and password is correct
        if not user or not verify_password(password, user.password_hash):
            logger.warning(f"Failed login attempt for username: {username}")
            return templates.TemplateResponse("login.html", {
                "request": request,
                "error": "Invalid username or password"
            })
            
        # Successful authentication - redirect to dashboard
        logger.info(f"Successful login for user: {username}")
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="user_authenticated", value="true", httponly=True)
        return response
        
    except Exception as e:
        logger.error(f"Error during login: {str(e)}")
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "An error occurred during login. Please try again."
        })


@router.post("/logout")
async def logout(request: Request):
    """
    Log out the current user by clearing authentication cookies.
    
    Args:
        request: The incoming request
        
    Returns:
        RedirectResponse: Redirect to login page
    """
    logger.info("User logged out")
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("user_authenticated")
    return response