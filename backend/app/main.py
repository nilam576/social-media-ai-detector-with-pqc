"""
DeepQShield - FastAPI Main Application Server
AI-Assisted Synthetic Image Forensics under Social-Media Transformations with Post-Quantum Secure Evidence Packaging.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.config import APP_TITLE, APP_VERSION, API_PREFIX
from backend.app.database import init_db
from backend.app.routers.models_router import router as models_router
from backend.app.routers.analysis_router import router as analysis_router
from backend.app.routers.crypto_router import router as crypto_router
from backend.app.routers.vault_router import router as vault_router
from backend.app.routers.social_router import router as social_router
from backend.app.routers.signature_lab_router import router as sig_router
from backend.app.routers.blind_signature_router import router as blind_router
from backend.app.routers.benchmarks_router import router as bench_router
from backend.app.routers.reports_router import router as reports_router
from backend.app.routers.quantum_router import router as quantum_router
from backend.app.routers.system_router import router as system_router

# Initialize SQLite database schema
init_db()

app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description="Automated AI Forensics and Post-Quantum Evidence Packaging Platform"
)

# CORS Middleware for local frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all versioned API routers
app.include_router(models_router, prefix=API_PREFIX)
app.include_router(analysis_router, prefix=API_PREFIX)
app.include_router(crypto_router, prefix=API_PREFIX)
app.include_router(vault_router, prefix=API_PREFIX)
app.include_router(social_router, prefix=API_PREFIX)
app.include_router(sig_router, prefix=API_PREFIX)
app.include_router(blind_router, prefix=API_PREFIX)
app.include_router(bench_router, prefix=API_PREFIX)
app.include_router(reports_router, prefix=API_PREFIX)
app.include_router(quantum_router, prefix=API_PREFIX)
app.include_router(system_router, prefix=API_PREFIX)



import os
from fastapi.responses import FileResponse

frontend_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frontend", "dist")
assets_dir = os.path.join(frontend_dist, "assets")

if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "DeepQShield-API-Gateway",
        "version": APP_VERSION
    }


if os.path.exists(frontend_dist):
    @app.get("/{full_path:path}")
    def serve_frontend_spa(full_path: str = ""):
        target_file = os.path.join(frontend_dist, full_path)
        if full_path and os.path.isfile(target_file):
            return FileResponse(target_file)
        index_file = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {
            "platform": APP_TITLE,
            "version": APP_VERSION,
            "api_docs": "/docs",
            "api_prefix": API_PREFIX
        }
else:
    @app.get("/")
    def root():
        return {
            "platform": APP_TITLE,
            "version": APP_VERSION,
            "api_docs": "/docs",
            "api_prefix": API_PREFIX
        }
