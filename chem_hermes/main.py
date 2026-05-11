from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from core.database import init_db
from core.router import sse_wrapper

app = FastAPI(title="ChemHermes")

frontend_dir = Path(__file__).parent / "frontend"


@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/chat")
async def chat_endpoint(
    session_id: str = Query(...),
    msg: str = Query(...),
):
    return await sse_wrapper(session_id, msg)


@app.get("/")
async def root():
    return FileResponse(frontend_dir / "index.html")


app.mount("/", StaticFiles(directory=str(frontend_dir)), name="static")
