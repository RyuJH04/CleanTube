from fastapi import APIRouter, Query, HTTPException
from app.services.youtube import search_videos, get_popular_videos

router = APIRouter(tags=["search"])

@router.get("/search")
async def search(q: str = Query(..., description="검색어")):
    try:
        results = await search_videos(q)
        return {"items": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/popular")
async def popular():
    try:
        results = await get_popular_videos()
        return {"items": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/suggest")
async def suggest(q: str = Query(...)):
    import httpx, json, re
    url = "https://suggestqueries.google.com/complete/search"
    params = {"client": "firefox", "ds": "yt", "q": q, "hl": "ko"}
    async with httpx.AsyncClient() as client:
        res = await client.get(url, params=params, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(res.text)
    suggestions = data[1] if len(data) > 1 else []
    return {"suggestions": suggestions[:8]}