from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./qa_database.db"
    
    # Настройки веб-сервера
    app_host: str = "0.0.0.0"
    app_port: int = 3000
    debug: bool = True

    class Config:
        env_file = ".env"

# Создаем экземпляр настроек
settings = Settings()

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}  # Для SQLite в многопоточной среде
)

# Сессии для работы с БД
SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine
)

Base = declarative_base()

def get_db():
    """
    Создает сессию для каждого HTTP запроса.
    """
    db = SessionLocal()
    try:
        yield db # Отдаём сессию БД
    finally:
        db.close()
