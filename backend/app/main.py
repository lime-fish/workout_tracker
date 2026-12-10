from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.openapi_docs import API_DESCRIPTION, OPENAPI_TAGS
from app.routers import (
    achievements,
    analytics,
    auth,
    exercises,
    favorites,
    muscle_groups,
    plans,
    workouts,
)
from app.seed import seed_db

seed_db()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Workout Tracker API",
    version="1.0.0",
    description=API_DESCRIPTION,
    openapi_tags=OPENAPI_TAGS,
)

app.include_router(analytics.router)
app.include_router(achievements.router)
app.include_router(auth.router)
app.include_router(auth.profile_router)
app.include_router(muscle_groups.router)
app.include_router(plans.router)
app.include_router(workouts.router)
app.include_router(exercises.router)
app.include_router(favorites.router)


@app.get(
    "/api/health",
    tags=["Служебное"],
    summary="Проверить доступность API",
    response_description="Сервис доступен",
)
def health():
    """Возвращает `{"status": "ok"}`. Авторизация не нужна."""
    return {"status": "ok"}


# Раздача собранного фронтенда (если есть frontend/dist)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    async def spa_fallback(path: str):
        """Отдаёт index.html для всех не-API путей (Vue Router history mode)."""
        if (
            path.startswith("api")
            or path == "docs"
            or path == "openapi.json"
            or path.startswith("docs/")
            or path.startswith("openapi.json")
            or path == "favicon.ico"
        ):
            raise HTTPException(status_code=404)
        return FileResponse(FRONTEND_DIST / "index.html")
