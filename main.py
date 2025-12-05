from fastapi import FastAPI, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel, Field
from datetime import datetime

from db import get_db, engine
from services.llm import LLMService
import models


from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import os

        
# Создание таблиц в БД
models.Base.metadata.create_all(bind=engine) 

app = FastAPI(
    title="QA Service with LLM",
    description="API для ответов на вопросы с использованием языковых моделей"
)

@app.get("/", response_class=HTMLResponse)
async def read_root():
    # Проверяем существование файла
    if os.path.exists("GIHTTP.html"):
        with open("GIHTTP.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    else:
        return HTMLResponse(content="<h1>API работает!</h1><p>Файл GIHTTP.html не найден</p>", status_code=200)
        
        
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
        llm_response = await llm.ask_question(request.question)
        
        print(f"[MAIN] Ответ от LLM: {llm_response}")
        
        # Проверяем, есть ли ошибка в ответе
        if "error" in llm_response or "Ошибка" in llm_response.get("answer", ""):
            # Возвращаем ответ с ошибкой, но всё равно сохраняем в БД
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
                answer=llm_response["answer"],  # Возвращаем реальную ошибку
                created_at=db_qa.created_at
            )
        
        # Если ошибок нет, сохраняем нормальный ответ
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
            answer=llm_response["answer"],
            created_at=db_qa.created_at
        )
        
    except Exception as e:
        import traceback
        print(f"[MAIN] Критическая ошибка: {e}")
        print(f"[MAIN] Трейсбэк: {traceback.format_exc()}")
        
        db.rollback()
        # Возвращаем ошибку с деталями
        raise HTTPException(status_code=500, detail={
            "error": str(e),
            "traceback": traceback.format_exc(),
            "message": "Внутренняя ошибка сервера"
        })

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
