from fastapi import FastAPI

from app.api.v1.router import api_router
from app.db.init_db import init_db


def create_app() -> FastAPI:
    app = FastAPI()

    @app.get("/")
    def home():
        return {"message": "FastAPI running in Docker"}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.on_event("startup")
    def on_startup():
        init_db()

    app.include_router(api_router)
    return app


app = create_app()

