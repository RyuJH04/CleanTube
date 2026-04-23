"""
YouTube 자막 가져오기 서비스

우선순위:
1. youtube-transcript-api  (가볍고 빠름, 수동/자동 자막 구분 가능)
2. yt-dlp                   (폴백, 위에서 실패하면 시도)

가져온 자막은 backend/captions/{video_id}_{lang}.{json,srt,txt} 로 자동 저장되고,
/captions/<파일명> URL 로 브라우저에서도 열어볼 수 있습니다.
"""

import os
import sys
import json
import asyncio
import subprocess
import tempfile
import traceback
from pathlib import Path
from typing import Iterable


def _log(msg: str):
    """uvicorn 콘솔에 바로 찍힘"""
    print(f"[captions] {msg}", file=sys.stderr, flush=True)

CAPTIONS_DIR = Path(__file__).resolve().parents[2] / "captions"
CAPTIONS_DIR.mkdir(exist_ok=True)


# ---------- 포맷 유틸 ----------

def fmt_timestamp(seconds: float) -> str:
    """0.0 -> '00:00:00,000' (SRT 스타일)"""
    if seconds is None or seconds < 0:
        seconds = 0
    total_ms = int(round(seconds * 1000))
    h, rem = divmod(total_ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def to_srt(captions: list) -> str:
    lines = []
    for i, c in enumerate(captions, 1):
        lines.append(str(i))
        lines.append(f"{fmt_timestamp(c['start'])} --> {fmt_timestamp(c['end'])}")
        lines.append(c["text"])
        lines.append("")
    return "\n".join(lines)


def to_plain(captions: list) -> str:
    return "\n".join(f"[{c['timestamp']}] {c['text']}" for c in captions)


def _save_files(video_id: str, lang: str, captions: list) -> dict:
    base = CAPTIONS_DIR / f"{video_id}_{lang}"
    base.with_suffix(".json").write_text(
        json.dumps(captions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    base.with_suffix(".srt").write_text(to_srt(captions), encoding="utf-8")
    base.with_suffix(".txt").write_text(to_plain(captions), encoding="utf-8")
    return {
        "json": f"/captions/{video_id}_{lang}.json",
        "srt":  f"/captions/{video_id}_{lang}.srt",
        "txt":  f"/captions/{video_id}_{lang}.txt",
    }


# ---------- 1순위: youtube-transcript-api ----------

def _get_transcript_list(video_id: str):
    """0.6.x 와 1.x 양쪽 API 를 다 지원"""
    from youtube_transcript_api import YouTubeTranscriptApi
    # 1.x: instance method .list(video_id)
    if hasattr(YouTubeTranscriptApi, "list") and not hasattr(YouTubeTranscriptApi, "list_transcripts"):
        return YouTubeTranscriptApi().list(video_id)
    # 1.x 에서 둘 다 있을 수도 있음 → 신 API 우선
    try:
        return YouTubeTranscriptApi().list(video_id)
    except Exception:
        pass
    # 0.6.x: classmethod
    return YouTubeTranscriptApi.list_transcripts(video_id)


def _fetch_via_transcript_api(video_id: str, languages: list):
    from youtube_transcript_api import (
        NoTranscriptFound,
        TranscriptsDisabled,
    )
    # VideoUnavailable 은 버전에 따라 없을 수도 있음
    try:
        from youtube_transcript_api import VideoUnavailable
    except ImportError:
        class VideoUnavailable(Exception):
            pass

    try:
        transcript_list = _get_transcript_list(video_id)
    except TranscriptsDisabled:
        raise RuntimeError("이 영상은 자막이 꺼져 있습니다 (업로더가 비활성화)")
    except VideoUnavailable:
        raise RuntimeError("영상을 찾을 수 없거나 비공개 상태입니다")

    transcript = None
    # (1) 수동 자막 우선
    try:
        transcript = transcript_list.find_manually_created_transcript(languages)
    except (NoTranscriptFound, AttributeError):
        pass
    # (2) 자동 생성 자막
    if transcript is None:
        try:
            transcript = transcript_list.find_generated_transcript(languages)
        except (NoTranscriptFound, AttributeError):
            pass
    # (3) 범용 find_transcript (1.x 에서 권장)
    if transcript is None:
        try:
            transcript = transcript_list.find_transcript(languages)
        except (NoTranscriptFound, AttributeError):
            pass
    # (4) 요청 언어에 없으면 아무 자막이나 + 가능하면 ko 로 번역
    if transcript is None:
        for t in transcript_list:
            transcript = t
            break
        if transcript is not None and "ko" in languages:
            try:
                if getattr(transcript, "is_translatable", False):
                    transcript = transcript.translate("ko")
            except Exception:
                pass

    if transcript is None:
        raise RuntimeError("사용 가능한 자막이 없습니다")

    raw = transcript.fetch()

    # 0.6.x 는 list[dict], 1.0+ 는 FetchedTranscript 객체 — 둘 다 처리
    if hasattr(raw, "snippets"):
        entries = raw.snippets
    elif hasattr(raw, "to_raw_data"):
        entries = raw.to_raw_data()
    else:
        entries = raw

    captions = []
    for entry in entries:
        if hasattr(entry, "text"):
            text = entry.text
            start = entry.start
            duration = entry.duration
        else:
            text = entry.get("text", "")
            start = entry.get("start", 0) or 0
            duration = entry.get("duration", 0) or 0

        text = (text or "").replace("\n", " ").strip()
        if not text:
            continue
        end = start + duration
        captions.append({
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(duration, 3),
            "text": text,
            "timestamp": fmt_timestamp(start),
        })

    return {
        "captions": captions,
        "language": transcript.language_code,
        "language_name": transcript.language,
        "is_generated": transcript.is_generated,
    }


# ---------- 2순위: yt-dlp 폴백 ----------

def _fetch_via_ytdlp(video_id: str, languages: list):
    url = f"https://www.youtube.com/watch?v={video_id}"
    lang_param = ",".join(languages) if languages else "ko,en"

    with tempfile.TemporaryDirectory() as tmpdir:
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang", lang_param,
            "--sub-format", "json3",
            "--output", os.path.join(tmpdir, "%(id)s"),
            url,
        ]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=60
            )
        except FileNotFoundError:
            raise RuntimeError("yt-dlp 가 설치되어 있지 않습니다 (pip install yt-dlp)")
        except subprocess.TimeoutExpired:
            raise RuntimeError("yt-dlp 타임아웃 (60초 초과)")

        if proc.returncode != 0:
            raise RuntimeError(f"yt-dlp 실패: {(proc.stderr or '')[:300]}")

        # 다운로드된 자막 파일 찾기 (수동 자막 우선, 그다음 자동)
        files = sorted(f for f in os.listdir(tmpdir) if f.endswith(".json3"))
        if not files:
            raise RuntimeError("yt-dlp 가 자막 파일을 내려받지 못했습니다")

        # 수동 자막 (파일명에 'auto' 안 들어간 것) 우선
        manual = [f for f in files if ".auto." not in f and "-orig" not in f]
        chosen = manual[0] if manual else files[0]
        is_generated = chosen not in manual

        # 파일명 포맷: {video_id}.{lang}.json3 또는 {video_id}.{lang}-orig.json3
        parts = chosen.split(".")
        lang = parts[-2] if len(parts) >= 3 else "unknown"
        lang = lang.replace("-orig", "")

        with open(os.path.join(tmpdir, chosen), "r", encoding="utf-8") as f:
            data = json.load(f)

        captions = []
        for event in data.get("events", []):
            start_ms = event.get("tStartMs", 0) or 0
            dur_ms = event.get("dDurationMs", 0) or 0
            segs = event.get("segs", []) or []
            text = "".join(s.get("utf8", "") for s in segs).strip()
            text = text.replace("\n", " ")
            if not text:
                continue
            start = start_ms / 1000
            end = (start_ms + dur_ms) / 1000
            captions.append({
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(dur_ms / 1000, 3),
                "text": text,
                "timestamp": fmt_timestamp(start),
            })

        return {
            "captions": captions,
            "language": lang,
            "language_name": lang,
            "is_generated": is_generated,
        }


# ---------- 공용 진입점 ----------

async def fetch_captions(
    video_id: str,
    languages: Iterable[str] = ("ko", "en"),
) -> dict:
    """자막 가져오고 파일로 저장까지. 실패하면 RuntimeError."""
    langs = [l for l in languages if l]
    errors = []

    # 1순위
    _log(f"fetch start video={video_id} langs={langs}")
    try:
        data = await asyncio.to_thread(_fetch_via_transcript_api, video_id, langs)
        source = "youtube-transcript-api"
        _log(f"OK via youtube-transcript-api ({data.get('language')}, auto={data.get('is_generated')})")
    except Exception as e:
        errors.append(f"youtube-transcript-api: {e!r}")
        _log(f"youtube-transcript-api FAILED: {e!r}")
        traceback.print_exc(file=sys.stderr)
        # 2순위
        try:
            data = await asyncio.to_thread(_fetch_via_ytdlp, video_id, langs)
            source = "yt-dlp"
            _log(f"OK via yt-dlp ({data.get('language')}, auto={data.get('is_generated')})")
        except Exception as e2:
            errors.append(f"yt-dlp: {e2!r}")
            _log(f"yt-dlp FAILED: {e2!r}")
            traceback.print_exc(file=sys.stderr)
            raise RuntimeError("자막 가져오기 실패 — " + " | ".join(errors))

    captions = data["captions"]
    lang = data["language"]

    if not captions:
        raise RuntimeError("자막은 찾았지만 내용이 비어 있습니다")

    files = _save_files(video_id, lang, captions)

    return {
        "video_id": video_id,
        "language": lang,
        "language_name": data["language_name"],
        "is_generated": data["is_generated"],
        "source": source,
        "count": len(captions),
        "captions": captions,
        "files": files,
        "saved_dir": str(CAPTIONS_DIR),
    }


async def get_captions_list(
    video_id: str,
    languages: Iterable[str] = ("ko", "en"),
) -> list:
    """호환용: captions 리스트만 반환 (filter.analyze_captions 가 기대하는 형태)"""
    result = await fetch_captions(video_id, languages)
    return result["captions"]


# ---------- 진단 ----------

def _debug_sync(video_id: str) -> dict:
    """설치 상태 + 사용 가능한 자막 목록 진단"""
    report = {"video_id": video_id, "checks": []}

    # youtube-transcript-api 상태
    try:
        import youtube_transcript_api as yta  # noqa: F401
        try:
            from importlib.metadata import version as _pkgver
            v = _pkgver("youtube-transcript-api")
        except Exception:
            v = "?"
        report["youtube_transcript_api"] = {"installed": True, "version": v}
    except Exception as e:
        report["youtube_transcript_api"] = {"installed": False, "error": repr(e)}

    # yt-dlp 버전
    try:
        p = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True, timeout=10)
        report["yt_dlp"] = {"installed": p.returncode == 0, "version": p.stdout.strip() or p.stderr.strip()}
    except Exception as e:
        report["yt_dlp"] = {"installed": False, "error": repr(e)}

    # 사용 가능한 자막 목록 (youtube-transcript-api)
    if report.get("youtube_transcript_api", {}).get("installed"):
        try:
            tl = _get_transcript_list(video_id)
            available = []
            for t in tl:
                available.append({
                    "language": getattr(t, "language", "?"),
                    "code": getattr(t, "language_code", "?"),
                    "is_generated": getattr(t, "is_generated", None),
                    "is_translatable": getattr(t, "is_translatable", None),
                })
            report["available_transcripts"] = available
        except Exception as e:
            report["available_transcripts_error"] = f"{type(e).__name__}: {e}"

    # yt-dlp 로 목록 조회
    try:
        p = subprocess.run(
            ["yt-dlp", "--list-subs", "--skip-download",
             f"https://www.youtube.com/watch?v={video_id}"],
            capture_output=True, text=True, timeout=30,
        )
        report["yt_dlp_list_subs"] = {
            "returncode": p.returncode,
            "stdout_tail": (p.stdout or "")[-1500:],
            "stderr_tail": (p.stderr or "")[-800:],
        }
    except Exception as e:
        report["yt_dlp_list_subs_error"] = repr(e)

    return report


async def debug_video(video_id: str) -> dict:
    return await asyncio.to_thread(_debug_sync, video_id)
