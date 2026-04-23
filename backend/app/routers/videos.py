from fastapi import APIRouter, HTTPException
from app.services.youtube import get_captions
from app.services.filter import analyze_captions

router = APIRouter(tags=["videos"])

@router.get("/video/{video_id}/captions")
async def captions(video_id: str):
    """자막 원본 반환"""
    try:
        data = await get_captions(video_id)
        return {"video_id": video_id, "captions": data, "count": len(data)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/video/{video_id}/analyze")
async def analyze_video(video_id: str):
    try:
        captions = await get_captions(video_id)
        result = await analyze_captions(captions)
        return {
            "video_id": video_id,
            "mute_intervals": result["mute_intervals"],
            "clean_subtitles": result["clean_subtitles"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))