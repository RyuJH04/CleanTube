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


# 자막 관련 기능은 services/captions.py 로 분리됨
from app.services.captions import fetch_captions, get_captions_list  # noqa: F401

# 하위 호환: 기존 코드에서 get_captions 를 import 해도 동작하게
async def get_captions(video_id: str) -> list:
    return await get_captions_list(video_id)