"""
REST API сервер для геокодирования адресов Москвы.
Предоставляет эндпоинт POST /geocode для геокодирования адресов.
"""
import os
import sys
from typing import List, Optional

# Добавляем путь к корню проекта
project_root = os.path.dirname(__file__)
sys.path.insert(0, project_root)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.advanced_geocoder import AdvancedGeocoder

# Инициализация FastAPI приложения
app = FastAPI(
    title="Geocoding Moscow API",
    description="REST API для геокодирования адресов Москвы на основе OpenStreetMap",
    version="1.0.0"
)

# Настройка CORS для работы с фронтендом
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене следует указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Глобальная переменная для геокодера
geocoder: Optional[AdvancedGeocoder] = None


class GeocodeRequest(BaseModel):
    """Модель запроса для геокодирования."""
    address: str = Field(..., description="Текстовый адрес для геокодирования", example="Москва, Арбат, 1")


class GeocodeObject(BaseModel):
    """Модель объекта результата геокодирования."""
    locality: str = Field(..., description="Населённый пункт")
    street: str = Field(..., description="Название улицы")
    number: str = Field(..., description="Номер дома")
    lon: float = Field(..., description="Долгота")
    lat: float = Field(..., description="Широта")
    score: float = Field(..., description="Оценка релевантности (0-1)", ge=0.0, le=1.0)


class GeocodeResponse(BaseModel):
    """Модель ответа геокодирования."""
    searched_address: str = Field(..., description="Исходный запрос")
    objects: List[GeocodeObject] = Field(..., description="Список найденных объектов")


def get_geocoder() -> AdvancedGeocoder:
    """
    Инициализирует и возвращает геокодер (singleton).
    
    Returns:
        AdvancedGeocoder: Экземпляр геокодера
    """
    global geocoder
    
    if geocoder is None:
        # Путь к файлу с данными
        default_data_path = os.path.join(
            os.path.dirname(__file__),
            'data',
            'final_norm.csv'
        )
        
        data_path = os.getenv('GEOCODER_DATA_PATH', default_data_path)
        
        if not os.path.exists(data_path):
            raise FileNotFoundError(
                f"Файл с данными не найден: {data_path}\n"
                "Убедитесь, что файл data/final_norm.csv существует."
            )
        
        print(f"Загрузка данных из {data_path}...")
        geocoder = AdvancedGeocoder(data_path)
        print("✅ Геокодер инициализирован успешно!")
    
    return geocoder


@app.on_event("startup")
async def startup_event():
    """Инициализация геокодера при старте приложения."""
    try:
        get_geocoder()
    except Exception as e:
        print(f"⚠️  Предупреждение: Не удалось загрузить геокодер при старте: {e}")
        print("Геокодер будет инициализирован при первом запросе.")


@app.get("/")
async def root():
    """Корневой эндпоинт с информацией об API."""
    return {
        "message": "Geocoding Moscow API",
        "version": "1.0.0",
        "endpoints": {
            "POST /geocode": "Геокодирование адреса",
            "GET /health": "Проверка здоровья сервиса",
            "GET /docs": "Документация API (Swagger)"
        }
    }


@app.get("/health")
async def health():
    """Эндпоинт для проверки здоровья сервиса."""
    try:
        # Проверяем, что геокодер доступен
        gc = get_geocoder()
        return {
            "status": "healthy",
            "geocoder_loaded": gc is not None,
            "buildings_count": len(gc.buildings) if gc else 0
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@app.post("/geocode", response_model=GeocodeResponse)
async def geocode_address(request: GeocodeRequest) -> GeocodeResponse:
    """
    Геокодирует текстовый адрес Москвы.
    
    Args:
        request: Запрос с текстовым адресом
        
    Returns:
        GeocodeResponse: Результаты геокодирования
        
    Raises:
        HTTPException: При ошибках геокодирования
    """
    try:
        # Получаем геокодер
        gc = get_geocoder()
        
        # Геокодируем адрес
        # Используем улучшенный алгоритм с параметрами по умолчанию
        results = gc.geocode(
            request.address,
            max_results=10,  # Возвращаем до 10 результатов
            min_score=0.3    # Минимальный score для включения в результаты
        )
        
        # Преобразуем результаты в формат ответа
        return GeocodeResponse(
            searched_address=results['searched_address'],
            objects=[
                GeocodeObject(
                    locality=obj.get('locality', 'Москва'),
                    street=obj.get('street', ''),
                    number=obj.get('number', ''),
                    lon=obj['lon'],
                    lat=obj['lat'],
                    score=obj['score']
                )
                for obj in results['objects']
            ]
        )
    
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка: файл с данными не найден. {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка при геокодировании: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    
    # Параметры запуска из переменных окружения
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    
    print(f"🚀 Запуск API сервера на http://{host}:{port}")
    print(f"📚 Документация доступна по адресу http://{host}:{port}/docs")
    
    uvicorn.run(
        "api:app",
        host=host,
        port=port,
        reload=False,  # Для продакшена лучше False
        log_level="info"
    )

