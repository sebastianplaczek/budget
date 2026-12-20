from pydantic_settings import SettingsConfigDict
from pydantic import BaseModel

class Settings(BaseModel):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    
    APP_NAME: str = "Budget Tracker"
    DEBUG: bool = False
    DATABASE_URL: str = "sqlite+aiosqlite:///./budget.db"

settings = Settings()