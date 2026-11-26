import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Business Manager"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    
    # Database
    # Fallback to SQLite if DATABASE_URL is not provided or Postgres is not available
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./autobiz.db")
    
    # AI Keys
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    DEFAULT_LLM: str = os.getenv("GEMINI_MODEL", "gemini/gemini-3.8-flash")
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "")

    # Browser clients
    # CORS origins are provided as a comma‑separated list via the CORS_ORIGINS env var.
    # In production leave empty (or set to your Render frontend URL). The FastAPI startup
    # will split the string into a list; an empty string results in no allowed origins.
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "")

settings = Settings()
