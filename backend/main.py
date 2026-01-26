# GPU-Z Web Monitor - FastAPI Main Application
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import uvicorn

from backend.config import settings
from backend.api import gpu


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    docs_url=f"{settings.API_PREFIX}/docs"
)

# Mount static files
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# Template configuration
templates = Jinja2Templates(directory="frontend/templates")

# Register routes
app.include_router(gpu.router, prefix=settings.API_PREFIX)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    print(f"Running {settings.APP_NAME} on http://localhost:{settings.PORT}")
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False
    )
