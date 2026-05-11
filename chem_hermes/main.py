import os
import logging
from fastapi import FastAPI, Query, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from core.database import init_db
from core.router import sse_wrapper

app = FastAPI(
    title="ChemHermes",
    description="AI Chemistry Assistant with 3D Molecular Visualization",
    version="1.0.0",
)

frontend_dir = Path(__file__).parent / "frontend"

logger = logging.getLogger(__name__)


@app.on_event("startup")
def startup():
    init_db()
    logger.info("ChemHermes started successfully")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ChemHermes"}


@app.get("/api/chat")
async def chat_endpoint(
    session_id: str = Query(..., min_length=1, max_length=256),
    msg: str = Query(..., min_length=1, max_length=2000),
):
    if not session_id or not msg:
        raise HTTPException(status_code=400, detail="session_id and msg are required")
    return await sse_wrapper(session_id, msg)


@app.get("/")
async def root():
    return FileResponse(frontend_dir / "index.html")


app.mount("/", StaticFiles(directory=str(frontend_dir)), name="static")
