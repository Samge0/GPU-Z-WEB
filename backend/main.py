# GPU-Z Web Monitor - FastAPI Main Application
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import uvicorn

from backend.config import settings
from backend.api import gpu, history


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events"""
    # Startup
    if settings.ENABLE_SCHEDULER:
        from backend.services.scheduler_service import SchedulerService
        scheduler_service = SchedulerService()
        await scheduler_service.start()
        # Store in app state for shutdown
        app.state.scheduler = scheduler_service
        print("Scheduler service started")
    yield
    # Shutdown
    if hasattr(app.state, 'scheduler') and app.state.scheduler:
        app.state.scheduler.stop()
        print("Scheduler service stopped")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    docs_url=f"{settings.API_PREFIX}/docs",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# Template configuration
templates = Jinja2Templates(directory="frontend/templates")

# Register routes
app.include_router(gpu.router, prefix=settings.API_PREFIX)
app.include_router(history.router, prefix=settings.API_PREFIX)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/gpu/{gpu_id}", response_class=HTMLResponse)
async def gpu_detail(request: Request, gpu_id: int):
    """GPU detail page with historical charts"""
    return templates.TemplateResponse("gpu_detail.html", {
        "request": request,
        "gpu_id": gpu_id
    })


if __name__ == "__main__":
    print(f"Running {settings.APP_NAME} on http://localhost:{settings.PORT}")
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False
    )
