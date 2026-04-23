import os
import httpx
from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
BASE_URL = "https://www.googleapis.com/youtube/v3"


def _format_item(item: dict) -> dict:
    """YouTube API 응답을 앱에서 쓸 형태로 정리"""
    s = item["snippet"]
    vid = item["id"]
    if isinstance(vid, dict):
        vid = vid.get("videoId", "")
    return {
        "video_id": vid,
        "title": s["title"],
        "channel": s["channelTitle"],
        "thumbnail": s["thumbnails"].get("medium", s["thumbnails"].get("default", {})).get("url", ""),
        "published_at": s["publishedAt"],
    }


async def search_videos(query: str) -> list:
    params = {
        "part": "snippet",
        "type": "video",
        "maxResults": 50,
        "q": query,
        "relevanceLanguage": "ko",
        "key": YOUTUBE_API_KEY,
    }
    async with httpx.AsyncClient() as client:
        res = await client.get(f"{BASE_URL}/search", params=params)
        data = res.json()
    return [_format_item(i) for i in data.get("items", [])]


async def get_popular_videos() -> list:
    params = {
        "part": "snippet",
        "chart": "mostPopular",
        "regionCode": "KR",
        "maxResults": 20,
        "key": YOUTUBE_API_KEY,
    }
    async with httpx.AsyncClient() as client:
        res = await client.get(f"{BASE_URL}/videos", params=params)
        data = res.json()
    items = data.get("items", [])
    result = []
    for i in items:
        item = _format_item(i)
        item["video_id"] = i["id"]
        result.append(item)
    return result


import subprocess, json, os, tempfile

async def get_captions(video_id: str) -> list:
    """
    yt-dlp로 자막 가져오기
    반환: [{"start": 0.0, "end": 3.5, "text": "안녕하세요"}, ...]
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # 자막 파일 다운로드 (영상 다운로드 없이)
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang", "ko,en",
            "--sub-format", "json3",
            "--output", os.path.join(tmpdir, "%(id)s"),
            url
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # 다운로드된 자막 파일 찾기
        captions = []
        for fname in os.listdir(tmpdir):
            if fname.endswith(".json3"):
                fpath = os.path.join(tmpdir, fname)
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                # json3 포맷 파싱
                for event in data.get("events", []):
                    start_ms = event.get("tStartMs", 0)
                    dur_ms = event.get("dDurationMs", 0)
                    segs = event.get("segs", [])
                    text = "".join(s.get("utf8", "") for s in segs).strip()
                    text = text.replace("\n", " ")
                    if text:
                        captions.append({
                            "start": round(start_ms / 1000, 2),
                            "end": round((start_ms + dur_ms) / 1000, 2),
                            "text": text,
                        })
                break  # 첫 번째 자막 파일만 사용
        
        return captions