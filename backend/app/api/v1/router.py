from fastapi import APIRouter
from backend.app.api.v1.endpoints import health, documents, reviews, analytics, export

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(documents.router)
api_router.include_router(reviews.router)
api_router.include_router(analytics.router)
api_router.include_router(export.router)
