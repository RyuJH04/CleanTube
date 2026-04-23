"""
유해 언어 분석 서비스

Phase 1: 간단한 키워드 매칭
Phase 2: KoBART 모델로 교체 예정
"""

BAD_WORDS = ["씨발", "개새끼", "병신", "지랄", "미친놈", "꺼져", "죽어"]


async def analyze_captions(captions: list) -> dict:
    """
    자막 리스트를 받아서 유해 구간과 순화 자막 반환

    반환 형태:
    {
        "mute_intervals": [[start, end], [start, end], ...],
        "clean_subtitles": [{"start": 0, "end": 3, "text": "예쁜말"}, ...]
    }
    """
    mute_intervals = []
    clean_subtitles = []

    for caption in captions:
        start = caption.get("start", 0)
        end = caption.get("end", 0)
        text = caption.get("text", "")

        is_bad = any(word in text for word in BAD_WORDS)

        if is_bad:
            mute_intervals.append([start, end])
            clean_text = _clean_text(text)
            clean_subtitles.append({"start": start, "end": end, "text": clean_text})
        else:
            clean_subtitles.append({"start": start, "end": end, "text": text})

    return {
        "mute_intervals": mute_intervals,
        "clean_subtitles": clean_subtitles,
    }


def _clean_text(text: str) -> str:
    """욕설을 예쁜 말로 변환 (Phase 1: 단순 치환)"""
    replacements = {
        "씨발": "아이고",
        "개새끼": "이런",
        "병신": "어머",
        "지랄": "이런",
        "미친놈": "저런",
        "꺼져": "저리가",
        "죽어": "힘내",
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    return text
