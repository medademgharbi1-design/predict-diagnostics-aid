import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

backend_dir = Path(__file__).resolve().parents[1]
load_dotenv(backend_dir.parent / ".env")
load_dotenv(backend_dir / ".env")

from .routes.predict import router as predict_router
from .routes.rag_chat import router as rag_router


origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
    if origin.strip()
]

app = FastAPI(title="Motor Health RAG Platform", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(predict_router)
app.include_router(rag_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

