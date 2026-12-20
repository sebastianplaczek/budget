from pydantic import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Budget Tracker"
    DEBUG: bool = False
    DATABASE_URL: str = "sqlite+aiosqlite:///./budget.db"
    
    class Config:
        env_file = ".env"

settings = Settings()