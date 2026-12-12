from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import Base, engine
import models  # noqa: F401
from routes.auth import router as auth_router
from routes.documents import router as documents_router
from routes.exports import router as exports_router
from routes.qa import router as qa_router
from routes.rag import router as rag_router
from routes.transactions import router as transactions_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FinDoc AI API",
    description="AI-Powered Financial Document Intelligence using Hybrid RAG and SQL",
    version=settings.app_version,
)

allowed_origins = [
    origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(transactions_router)
app.include_router(rag_router)
app.include_router(qa_router)
app.include_router(exports_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health-check endpoint to verify the backend is running."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }
