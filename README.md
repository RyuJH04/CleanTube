# CleanTube

유튜브 유해 언어 필터링 앱

## 프로젝트 구조

```
cleantube/
├── backend/          # Python FastAPI 서버
│   └── app/
│       ├── main.py
│       ├── routers/  # API 라우터
│       └── services/ # 비즈니스 로직
└── frontend/         # React Native 앱
    └── src/
        ├── screens/  # 화면 컴포넌트
        ├── components/
        └── services/ # API 호출
```

## 시작하기

### 1. Python 설치 (백엔드)
https://www.python.org/downloads/ 에서 Python 3.11 설치

### 2. 백엔드 실행
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. 프론트엔드 실행
```bash
cd frontend
npm install
npx expo start
```

## 환경변수 설정
`backend/.env` 파일에 API 키를 넣어야 합니다. `.env.example` 참고.
