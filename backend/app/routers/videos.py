from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response, HTMLResponse, PlainTextResponse

from app.services.captions import fetch_captions, to_srt, to_plain, debug_video
from app.services.filter import analyze_captions

router = APIRouter(tags=["videos"])


def _parse_langs(lang: str | None) -> tuple:
    if not lang:
        return ("ko", "en")
    return tuple(x.strip() for x in lang.split(",") if x.strip())


@router.get("/video/{video_id}/captions")
async def captions(video_id: str, lang: str | None = Query(None, description="우선 언어, 콤마 구분. 예: 'ko' 또는 'ko,en,ja'")):
    """자막 가져오기 (JSON/SRT/TXT 파일로도 backend/captions/ 에 자동 저장)

    응답 예:
    {
      "video_id": "...",
      "language": "ko",
      "is_generated": false,
      "source": "youtube-transcript-api",
      "count": 120,
      "captions": [{"start": 0.0, "end": 2.5, "text": "...", "timestamp": "00:00:00,000"}, ...],
      "files": {"srt": "/captions/...", "txt": "/captions/...", "json": "/captions/..."}
    }
    """
    try:
        return await fetch_captions(video_id, languages=_parse_langs(lang))
    except RuntimeError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"예상치 못한 오류: {e}")


@router.get("/video/{video_id}/captions.srt", response_class=PlainTextResponse)
async def captions_srt(video_id: str, lang: str | None = Query(None)):
    """자막을 SRT 텍스트로 바로 반환 (브라우저에서 열면 텍스트로 보임)"""
    try:
        result = await fetch_captions(video_id, languages=_parse_langs(lang))
    except RuntimeError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return Response(
        content=to_srt(result["captions"]),
        media_type="text/plain; charset=utf-8",
    )


@router.get("/video/{video_id}/captions.txt", response_class=PlainTextResponse)
async def captions_txt(video_id: str, lang: str | None = Query(None)):
    """타임스탬프 + 텍스트만 한 줄씩 나열한 평문"""
    try:
        result = await fetch_captions(video_id, languages=_parse_langs(lang))
    except RuntimeError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return Response(
        content=to_plain(result["captions"]),
        media_type="text/plain; charset=utf-8",
    )


@router.get("/video/{video_id}/captions/view", response_class=HTMLResponse)
async def captions_view(video_id: str, lang: str | None = Query(None)):
    """자막을 브라우저에서 보기 좋게 테이블로 표시"""
    try:
        r = await fetch_captions(video_id, languages=_parse_langs(lang))
    except RuntimeError as e:
        raise HTTPException(status_code=404, detail=str(e))

    rows = "\n".join(
        f'<tr><td class="ts"><a href="https://youtu.be/{video_id}?t={int(c["start"])}" target="_blank">{c["timestamp"]}</a></td>'
        f'<td>{_escape(c["text"])}</td></tr>'
        for c in r["captions"]
    )
    kind = "자동 생성" if r["is_generated"] else "수동 업로드"
    html = f"""<!DOCTYPE html>
<html lang="ko"><head>
<meta charset="utf-8">
<title>자막 · {video_id}</title>
<style>
  body {{ font-family: -apple-system, "Segoe UI", sans-serif; max-width: 900px; margin: 2em auto; padding: 0 1em; color: #222; }}
  h1 {{ font-size: 1.3em; border-bottom: 1px solid #ddd; padding-bottom: .4em; }}
  .meta {{ color: #555; margin-bottom: 1.5em; font-size: .9em; line-height: 1.7; }}
  .meta code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
  .meta a {{ margin-right: .8em; }}
  table {{ border-collapse: collapse; width: 100%; }}
  td {{ padding: 6px 10px; border-bottom: 1px solid #eee; vertical-align: top; }}
  td.ts {{ width: 110px; font-family: ui-monospace, Consolas, monospace; white-space: nowrap; }}
  td.ts a {{ color: #888; text-decoration: none; }}
  td.ts a:hover {{ color: #0066cc; text-decoration: underline; }}
</style></head>
<body>
<h1>자막 · {video_id}</h1>
<div class="meta">
  언어 <code>{r["language"]}</code> ({_escape(r["language_name"])}) ·
  <b>{kind}</b> · {r["count"]}개 · 출처 <code>{r["source"]}</code><br>
  다운로드:
  <a href="{r["files"]["srt"]}" target="_blank">SRT</a>
  <a href="{r["files"]["txt"]}" target="_blank">TXT</a>
  <a href="{r["files"]["json"]}" target="_blank">JSON</a>
  · 저장 위치: <code>{_escape(r["saved_dir"])}</code>
</div>
<table><tbody>
{rows}
</tbody></table>
</body></html>"""
    return HTMLResponse(content=html)


@router.get("/video/{video_id}/captions/debug")
async def captions_debug(video_id: str):
    """어떤 자막이 있는지, 라이브러리는 잘 설치돼 있는지 진단"""
    return await debug_video(video_id)


@router.get("/video/{video_id}/analyze")
async def analyze_video(video_id: str, lang: str | None = Query(None)):
    """자막 → 욕설 구간 분석 + 순화 자막 반환"""
    try:
        result = await fetch_captions(video_id, languages=_parse_langs(lang))
    except RuntimeError as e:
        raise HTTPException(status_code=404, detail=str(e))
    try:
        analysis = await analyze_captions(result["captions"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"분석 실패: {e}")
    return {
        "video_id": video_id,
        "language": result["language"],
        "is_generated": result["is_generated"],
        "source": result["source"],
        "mute_intervals": analysis["mute_intervals"],
        "clean_subtitles": analysis["clean_subtitles"],
        "files": result["files"],
    }


def _escape(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
