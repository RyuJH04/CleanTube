from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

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

# 저장된 자막 파일을 브라우저에서 바로 열 수 있게 정적 서빙
# 예: http://localhost:8000/captions/VIDEOID_ko.srt
CAPTIONS_DIR = Path(__file__).resolve().parent.parent / "captions"
CAPTIONS_DIR.mkdir(exist_ok=True)
app.mount("/captions", StaticFiles(directory=str(CAPTIONS_DIR)), name="captions")


@app.get("/")
def root():
    return {"status": "ok", "message": "CleanTube API 서버 실행 중"}
