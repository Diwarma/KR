from fastapi import FastAPI, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel, Field
from datetime import datetime

from db import get_db, engine
from services.llm import LLMService
import models

# Создание таблиц в БД
models.Base.metadata.create_all(bind=engine) 

app = FastAPI(
    title="QA Service with LLM",
    description="API для ответов на вопросы с использованием языковых моделей"
)

llm = LLMService()

class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="Вопрос для LLM")

class QuestionResponse(BaseModel):
    id: int = Field(..., description="ID записи в БД")
    question: str = Field(..., description="Вопрос пользователя")
    answer: str = Field(..., description="Ответ от LLM")
    created_at: datetime = Field(..., description="Время создания")

@app.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest, db: Session = Depends(get_db)):
    try:
        # Получаем ответ от LLM
        llm_response = await llm_service.ask_question(request.question)
        
        # Сохраняем в БД
        db_qa = models.QAHistory(
            question=request.question,
            answer=llm_response["answer"]
        )
        db.add(db_qa)
        db.commit()
        db.refresh(db_qa)
        
        return QuestionResponse(
            id=db_qa.id,
            question=db_qa.question,
            answer=db_qa.answer,
            created_at=db_qa.created_at
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")

@app.get("/history", response_model=List[QuestionResponse])
async def get_qa_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db)
):
    try:
        qa_records = db.query(models.QAHistory) \
            .order_by(models.QAHistory.created_at.desc()) \
            .offset(skip) \
            .limit(limit) \
            .all()
        
        result = []
        for qa in qa_records:
            result.append(
                QuestionResponse(
                    id=qa.id,
                    question=qa.question,
                    answer=qa.answer,
                    created_at=qa.created_at
                )
            )
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Ошибка при загрузке истории")

@app.delete("/clear")
async def clear_database(db: Session = Depends(get_db)):
    try:
        count = db.query(models.QAHistory).count()
        db.query(models.QAHistory).delete()
        db.commit()
        return {"message": f"База очищена. Удалено {count} записей"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка очистки: {str(e)}")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "qa-llm-api"}
