# Markdown Editor Backend

Python FastAPI 기반 마크다운 에디터 백엔드 API

## 기술 스택

- FastAPI
- PostgreSQL (asyncpg)
- uvicorn
- Python 3.13+

## 프로젝트 구조

```
app/
├── api/
│   └── v1/
│       └── endpoints/     # API 엔드포인트
├── core/                  # 핵심 기능 (DB, Security)
├── models/                # 데이터베이스 모델
├── schemas/               # Pydantic 스키마
└── services/              # 비즈니스 로직
```

## 설치 및 실행

### 1. 의존성 설치

```bash
uv sync
```

### 2. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일을 편집하여 실제 값으로 변경
```

### 3. 서버 실행

```bash
uv run uvicorn app.main:app --reload
```

서버는 http://localhost:8000 에서 실행됩니다.

## API 문서

서버 실행 후 다음 주소에서 API 문서를 확인할 수 있습니다:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
