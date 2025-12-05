import httpx
import os
from typing import Dict, Any

class LLMService:
    def __init__(self):
        # URL API Ollama
        self.api_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        # Модель по умолчанию
        self.model = os.getenv("OLLAMA_MODEL", "mistral")
        
        print(f"LLM сервис инициализирован (модель: {self.model})")

    async def ask_question(self, question: str) -> Dict[str, Any]:
        """Отправляет вопрос в Ollama"""
        
        try:
            # Подготовка запроса к Ollama
            prompt = f"Ответь на вопрос кратко и точно. 2-3 предложения.Избегай избыточных объяснений и лишних деталей.\n\nВопрос: {question}\n\nОтвет:"
            
            async with httpx.AsyncClient(timeout=180.0) as client:
                response = await client.post(
                    f"{self.api_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False # Получить весь ответ сразу
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    answer = result.get("response", "").strip()
                    
                    return {
                        "answer": answer,
                        "model_used": self.model
                    }
                else:
                    return {
                        "answer": f"Ошибка сервиса: {response.status_code}",
                        "error": "Ошибка подключения к Ollama"
                    }
                    
        except Exception as e:
            return {
                "answer": f"Ошибка: {str(e)}",
                "error": str(e)
            }
