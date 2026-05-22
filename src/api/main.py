from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes_categories import router as categories_router
from src.api.routes_chatbot import router as chatbot_router
from src.api.routes_forecast import router as forecast_router
from src.api.routes_health import router as health_router
from src.api.routes_insights import router as insights_router
from src.api.routes_kpis import router as kpis_router

app = FastAPI(title="Fashion Demand Forecasting API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(kpis_router)
app.include_router(categories_router)
app.include_router(forecast_router)
app.include_router(insights_router)
app.include_router(chatbot_router)
