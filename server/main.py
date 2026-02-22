"""
CultureVector Recipe Blog — FastAPI backend.

Drop-in replacement for the Node.js/Express server.
Uses the same MongoDB database & collections, same API contract.
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.middleware.sessions import SessionMiddleware

from config import settings
from database import connect_db, close_db, seed_admin

# Route modules
from routes.auth_routes import router as auth_router, google_router
from routes.tenant_routes import router as tenant_router
from routes.member_routes import router as member_router
from routes.recipe_routes import router as recipe_router
from routes.search_routes import router as search_router
from routes.comment_routes import router as comment_router
from routes.upload_routes import router as upload_router
from routes.feed_routes import router as feed_router


# ── Lifespan (startup / shutdown) ──

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_db()
    await seed_admin()
    print(f"FastAPI recipe blog running on http://localhost:{settings.port}")
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title="CultureVector Recipe Blog API",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    redirect_slashes=False,
)

# ── Middleware ──

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    max_age=7 * 24 * 60 * 60,  # 7 days
)

# ── Register routers ──

app.include_router(auth_router)
app.include_router(google_router)
app.include_router(tenant_router)
app.include_router(member_router)
app.include_router(recipe_router)
app.include_router(search_router)
app.include_router(comment_router)
app.include_router(upload_router)
app.include_router(feed_router)

# ── Static files & SPA fallback ──

PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"

# Mount uploads directory for serving uploaded images
if PUBLIC_DIR.is_dir():
    uploads_dir = PUBLIC_DIR / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# Serve specific static assets (js, css, images) by exact patterns
@app.get("/app.js", include_in_schema=False)
async def serve_app_js():
    return FileResponse(str(PUBLIC_DIR / "app.js"))

@app.get("/styles.css", include_in_schema=False)
async def serve_styles_css():
    return FileResponse(str(PUBLIC_DIR / "styles.css"))

@app.get("/index.html", include_in_schema=False)
async def serve_index_html():
    return FileResponse(str(PUBLIC_DIR / "index.html"))

@app.get("/", include_in_schema=False)
async def serve_root():
    return FileResponse(str(PUBLIC_DIR / "index.html"))


# SPA fallback — serve index.html for any path that
# doesn't match an API route or a known static file.
@app.get("/{full_path:path}", include_in_schema=False)
async def spa_fallback(full_path: str):
    # If it looks like a real static file in public/, serve it
    requested = PUBLIC_DIR / full_path
    if requested.is_file():
        return FileResponse(str(requested))
    # Otherwise, SPA routing → index.html
    return FileResponse(str(PUBLIC_DIR / "index.html"))


# ── Entry point ──

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.debug,
    )
