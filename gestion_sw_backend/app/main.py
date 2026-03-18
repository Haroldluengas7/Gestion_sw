from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from contextlib import asynccontextmanager
import time

from app.core.database import engine, Base
from app.middleware.audit import AuditMiddleware
from app.middleware.rate_limiter import RateLimiterMiddleware
from app.api.routes import auth, usuarios, riesgos, sprint, auditoria, incidentes

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Crear tablas al iniciar
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(
    title="Sistema de Gestión SW - ISO 27001",
    description="Backend con controles de seguridad ISO/IEC 27001",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# ── Middleware (orden importa: primero se ejecuta el último registrado) ──────
app.add_middleware(AuditMiddleware)          # RNF-S04 Registro de auditoría
app.add_middleware(RateLimiterMiddleware)    # RNF-S07 Protección brute force

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],  # Solo Angular dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth.router,       prefix="/api/auth",       tags=["Autenticación"])
app.include_router(usuarios.router,   prefix="/api/usuarios",   tags=["Usuarios"])
app.include_router(riesgos.router,    prefix="/api/riesgos",    tags=["Gestión de Riesgos"])
app.include_router(sprint.router,     prefix="/api/sprint",     tags=["Sprint Backlog"])
app.include_router(auditoria.router,  prefix="/api/auditoria",  tags=["Auditoría"])
app.include_router(incidentes.router, prefix="/api/incidentes", tags=["Incidentes ITIL"])

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "sistema": "ISO 27001 Compliant"}
