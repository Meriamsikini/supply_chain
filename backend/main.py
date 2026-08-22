from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import analytics, dashboard, datasource, delivery, forecast, inventory, monitoring
from services.data_service import get_model_metrics, get_orders, get_web_traffic
from services.ml_service import get_delay_model, get_forecast_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_orders()
    get_web_traffic()
    get_model_metrics()
    get_delay_model()
    get_forecast_model()
    yield


app = FastAPI(title="Supply Chain BI API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(forecast.router, prefix="/api/forecast", tags=["Forecast"])
app.include_router(delivery.router, prefix="/api/delivery", tags=["Delivery"])
app.include_router(inventory.router, prefix="/api/inventory", tags=["Inventory"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(monitoring.router,  prefix="/api/monitoring",  tags=["Monitoring"])
app.include_router(datasource.router, prefix="/api/datasource", tags=["DataSource"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
