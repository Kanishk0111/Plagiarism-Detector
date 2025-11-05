from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, documents, analysis, corpus, reports

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(documents.router, prefix="/documents", tags=["Documents"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["Analysis"])
api_router.include_router(corpus.router, prefix="/corpus", tags=["Corpus"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
