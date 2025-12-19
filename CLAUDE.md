# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Markdown Editor Backend - FastAPI 기반 마크다운 에디터 백엔드 API (데스크탑 및 모바일 지원)

## Package Management

This project uses **uv** (not pip) for dependency management.

```bash
# Install dependencies
uv sync

# Add new package
uv add package-name

# Run commands with uv
uv run <command>
```

## Development Commands

```bash
# Run development server with hot reload
uv run uvicorn app.main:app --reload

# Run server (production-like)
uv run uvicorn app.main:app

# Type checking
uv run mypy app/
```

Server runs at: http://localhost:8000
- API docs (Swagger): http://localhost:8000/docs
- API docs (ReDoc): http://localhost:8000/redoc

## Environment Setup

1. Copy environment template: `cp .env.example .env`
2. Required environment variables in `.env`:
   - `DATABASE_URL`: PostgreSQL connection string
   - `SECRET_KEY`: Secret key for JWT/security

## Architecture

### Database Layer

- **ORM**: SQLAlchemy 2.0 with async support (asyncpg driver)
- **Connection**: `app/core/database.py`
  - `engine`: async SQLAlchemy engine with `echo=True` for SQL logging
  - `async_session_maker`: session factory with `expire_on_commit=False`
  - `create_db_and_tables()`: creates all registered tables from Base.metadata
  - `get_session()`: async generator for dependency injection
- **Models**: All models must inherit from `app/models/base.py::Base` (DeclarativeBase)
- **URL Format**: Uses `postgresql+asyncpg://` driver prefix
- **Fallback config**: If `DATABASE_URL` not set, constructs from individual env vars (DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME)

### Configuration

- **Settings**: `app/config.py` uses pydantic-settings BaseSettings
- Loads from `.env` file (case-sensitive)
- `settings` singleton exported for app-wide use

### Project Structure

```
app/
├── api/v1/endpoints/    # API route handlers (versioned)
├── core/                # Core utilities (database, security)
├── models/              # SQLAlchemy models (inherit from Base)
├── schemas/             # Pydantic schemas for request/response
├── services/            # Business logic layer
├── config.py            # Application settings
└── main.py              # FastAPI app entrypoint
```

### Tech Stack

- FastAPI (web framework)
- SQLAlchemy 2.0 + asyncpg (async ORM + PostgreSQL driver)
- Pydantic Settings (configuration)
- Passlib (password hashing)
- uvicorn (ASGI server)
- Python 3.13+

## Development Guidelines

### 코드 스타일 & 퀄리티

1. **타입 힌트 필수**
   - 모든 함수 파라미터와 반환 타입에 타입 힌트 작성
2. **포맷터는 하나로 통일**
   - 프로젝트 전체에서 일관된 포맷터 사용

### 폴더/레이어 규칙

1. **라우터에서 비즈니스 로직 직접 구현 금지**
   - API 라우터는 요청/응답 처리만 담당
   - 비즈니스 로직은 서비스 레이어로 위임

2. **서비스는 비즈니스 개념 기준으로 분리**
   - 예: `NoteService`, `FolderService`, `UserService` 등
   - 한 서비스가 너무 커지면 서브 서비스로 분할

3. **Repository는 오로지 DB 접근만**
   - SQL/ORM 관련 코드만 존재
   - 비즈니스 규칙/검증은 서비스에서 처리

### FastAPI 엔드포인트 작성 규칙

1. **response_model 필수**
   - `@router.get("/notes", response_model=List[NoteResponse])`
   - DB 모델이나 내부 도메인 객체를 그대로 return하지 말고, 응답용 스키마를 별도 정의

2. **요청/응답 스키마 분리**
   - `NoteCreate`, `NoteUpdate`, `NoteResponse` 처럼 쓰임새에 따라 나눔
   - 클라이언트에 노출되면 안 되는 필드는 절대 Response 스키마에 넣지 않기

3. **의존성 주입(Depends) 활용**
   - DB 세션, 현재 유저, 공통 검증 로직은 Depends로 주입
   - 예: `def get_current_user(...)`, `def get_db_session(...)`

4. **예외 처리**
   - 라우터 안에서 HTTPException을 직접 던지되, 공통 패턴은 헬퍼 함수/모듈로 추출

### Pydantic / 데이터 모델링 규칙

1. **Pydantic BaseModel 상속**
   - 모든 요청/응답 DTO는 BaseModel 기반
   - `model_config`에서 `from_attributes = True` 등 공통 설정 사용

2. **도메인 객체 vs 스키마 분리**
   - ORM 모델(`models/`)과 API 스키마(`schemas/`)를 절대 섞지 않기

3. **검증 로직 위치**
   - 단순 형식/값(valid range) 검사는 Pydantic validator로 처리
   - 비즈니스 규칙("노트는 반드시 폴더 하나에 속해야 한다" 등)은 서비스 레이어에서 처리

### 설정/환경 변수 규칙

1. **설정은 전부 .env + Settings 객체로 관리**
   - 예: `app/config.py`에서 BaseSettings 기반 Settings 정의
   - 코드 내부에서는 `settings.DATABASE_URL`처럼만 접근, `os.getenv` 직접 사용 금지

### 네이밍 & 문서화 규칙

1. **함수 이름은 "무엇을 하는지"가 드러나게**
   - `do_task` 같은 애매한 이름 금지
   - 예: `create_note`, `rename_folder`, `get_recent_notes`

2. **Docstring 규칙**
   - 서비스/복잡한 함수에는 최소 한 줄 docstring
   - "왜 이런 방식으로 구현했는지"가 중요한 부분은 주석으로 남기기 (무엇보단 왜에 집중)

## Notes

- SQL query logging is enabled by default (`echo=True` in engine)
- Database sessions use `expire_on_commit=False` for better async performance
- All database operations should be async
