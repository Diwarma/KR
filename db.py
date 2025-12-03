from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from conf import settings

# Создаем движок для подключения к БД
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}  # Для SQLite в многопоточной среде
)

# Фабрика сессий для работы с БД
SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine
)

# Базовый класс для всех моделей
Base = declarative_base()

def get_db():
    """
    Dependency для получения сессии БД.
    Создает сессию для каждого HTTP запроса.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
