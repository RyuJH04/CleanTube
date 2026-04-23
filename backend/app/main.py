from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import videos, search

app = FastAPI(title="CleanTube API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router, prefix="/api")
app.include_router(videos.router, prefix="/api")

@app.get("/")
def root():
    return {"status": "ok", "message": "CleanTube API 서버 실행 중"}
