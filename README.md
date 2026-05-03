# CleanTube

YouTube 영상의 유해 언어(욕설)를 자동으로 감지하고 음소거 + 자막 순화해서 보여주는 앱.

## 주요 기능

- YouTube 검색 / 인기 영상 / 자동완성
- **자막 추출** — 수동/자동 자막 모두 지원, 타임스탬프 포함
  - 우선 `youtube-transcript-api`, 실패 시 `yt-dlp` 폴백
  - JSON / SRT / TXT 파일로 자동 저장
  - 브라우저용 뷰어 페이지 제공
- 욕설 구간 감지 → 음소거 시간대 + 순화된 자막 반환

## 기술 스택

**백엔드**
- Python 3.11
- FastAPI / uvicorn
- httpx (YouTube Data API)
- youtube-transcript-api, yt-dlp (자막)

**프론트엔드**
- React Native + Expo
- 백엔드 API 호출로 영상 재생 + 음소거 제어

## 폴더 구조

```
cleantube/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 진입점, 정적 파일 마운트
│   │   ├── routers/
│   │   │   ├── search.py        # /api/search, /api/popular, /api/suggest
│   │   │   └── videos.py        # /api/video/{id}/captions, /analyze 등
│   │   └── services/
│   │       ├── youtube.py       # YouTube Data API 호출
│   │       ├── captions.py      # 자막 추출 + 파일 저장
│   │       └── filter.py        # 욕설 감지 + 순화
│   ├── requirements.txt
│   └── .env                     # YouTube API 키 (gitignore 됨)
└── frontend/
    ├── App.js
    └── src/
        ├── screens/             # HomeScreen, PlayerScreen
        └── services/api.js      # 백엔드 API 호출
```

## 시작하는 법

자세한 단계는 [`시작하는법.md`](./시작하는법.md) 참고.

### 백엔드

```bash
cd backend
python -m venv venv
venv\Scripts\activate.bat        # Windows cmd
# 또는: source venv/Scripts/activate   (Git Bash)
pip install -r requirements.txt
copy .env.example .env           # 그리고 YOUTUBE_API_KEY 입력
uvicorn app.main:app --reload
```

확인: <http://localhost:8000> → `{"status":"ok"}`

### 프론트엔드

```bash
cd frontend
npm install
npx expo start
```

QR 코드를 Expo Go 로 스캔하거나, `w` 를 눌러 브라우저에서 실행.

## API 엔드포인트

### 검색

| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/search?q=검색어` | YouTube 검색 |
| GET | `/api/popular` | 한국 인기 영상 |
| GET | `/api/suggest?q=검색어` | 검색어 자동완성 |

### 자막 / 분석

| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/api/video/{id}/captions` | 자막 JSON (타임스탬프 포함) |
| GET | `/api/video/{id}/captions.srt` | 자막 SRT 텍스트 |
| GET | `/api/video/{id}/captions.txt` | `[HH:MM:SS] 텍스트` 한 줄씩 |
| GET | `/api/video/{id}/captions/view` | 브라우저용 자막 뷰어 (HTML) |
| GET | `/api/video/{id}/captions/debug` | 진단 (사용 가능한 자막 목록 등) |
| GET | `/api/video/{id}/analyze` | 욕설 구간 + 순화 자막 |

`?lang=ko` 또는 `?lang=ko,en,ja` 쿼리로 우선 언어 지정 가능 (기본값 `ko,en`).

자막 파일은 `backend/captions/` 에 저장되며 `/captions/<파일명>` 으로도 접근 가능.

## 환경변수

`backend/.env` 에 다음 키 필요:

```
YOUTUBE_API_KEY=YOUR_KEY_HERE
```

YouTube Data API v3 키는 [Google Cloud Console](https://console.cloud.google.com/) 에서 발급.

## 개발 상태

- [x] YouTube 검색 / 인기 영상 / 자동완성
- [x] 자막 추출 (수동 + 자동, 타임스탬프 포함)
- [x] 자막 파일 저장 + 브라우저 뷰어
- [x] 욕설 키워드 매칭 (Phase 1)
- [ ] AI 기반 유해 표현 감지 (Phase 2 — KoBART / OpenAI)
- [ ] 프론트엔드 음소거 동기화
- [ ] 사용자 화이트/블랙리스트 단어 설정
