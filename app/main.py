from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.core.database import engine
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.invitations import router as invitation_router
from app.api.v1.endpoints.organizations import router as organization_router
from app.api.v1.endpoints.knowledge_bases import router as knowledge_bases
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.rag import router as rag_router
from app.api.v1.endpoints.conversations import router as conversation_router
from app.api.v1.endpoints.messages import router as message_router
from app.api.v1.endpoints.research import router as research_router
from app.api.v1.endpoints.evaluation import router as evaluation_router

app = FastAPI(
    title="Enterprise Intelligence Hub",
    description="Multi-Tenant Agentic AI SaaS Platform",
    version="1.0.0"
)

origins = ["http://localhost:3000","http://127.0.0.1:3000",]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router,prefix="/api/v1")
app.include_router(invitation_router, prefix="/api/v1")
app.include_router(organization_router,prefix="/api/v1")
app.include_router(knowledge_bases,prefix="/api/v1")
app.include_router(documents_router,prefix="/api/v1")
app.include_router( rag_router, prefix="/api/v1",)
app.include_router(conversation_router, prefix="/api/v1")
app.include_router(message_router, prefix="/api/v1")
app.include_router(research_router, prefix="/api/v1")
app.include_router(evaluation_router, prefix="/api/v1")
@app.get("/api/health")
async def health_check():
    return {
        "success": True,
        "message": "EIH Backend is running",
        "service": "Enterprise Intelligence Hub"
    }


@app.get("/api/health/database")
def database_health_check():

    try:
        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {
            "success": True,
            "database": "PostgreSQL",
            "message": "Database connection successful"
        }

    except Exception:
        return {
            "success": False,
            "message": "Database connection failed"
        }