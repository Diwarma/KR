from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # База данных
    database_url: str = "sqlite:///./qa_database.db"
    
    # LLM конфигурация (OpenAI)
    openai_api_key: str = ""
    llm_model: str = "gpt-3.5-turbo"
    
    # Настройки веб-сервера
    app_host: str = "0.0.0.0"
    app_port: int = 3000
    debug: bool = True

settings = Settings()
