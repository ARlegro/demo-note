# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Note-Taking** - Markdown 기반 노트 작성 앱 백엔드 API

- 데스크탑 + 모바일 환경 지원
- Obsidian·Notion 스타일 UX 제공
- 핵심 목표: 노트 구조화, 빠른 검색, 공유, 멀티 디바이스 동기화, 파일 첨부, PDF Export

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

## Test-Driven Development (TDD)

**⚠️ CRITICAL: 이 프로젝트는 반드시 Test-Driven Development로 개발합니다.**

### TDD 필수 규칙 (위반 금지)

❌ **금지사항:**

- 테스트 없이 구현 코드를 먼저 작성하면 안 됩니다
- 테스트 실패를 확인하지 않고 구현하면 안 됩니다
- 구현 중에 테스트를 수정하면 안 됩니다

✅ **필수 순서:**

1. 🟥 RED: 테스트를 먼저 작성 (구현은 없음)
2. 🟥 RED: 테스트를 실행하여 실패 확인
3. 🟢 GREEN: 테스트를 통과시키는 최소한의 구현
4. 🟢 GREEN: 테스트를 실행하여 통과 확인
5. 🟦 REFACTORING: 코드 개선 (테스트는 여전히 통과)
6. 🟢 GREEN: 테스트를 재실행하며 여전히 통과 확인

### 기능 구현 시 절차

1. 먼저 질문: "~테스트를 작성할까요?"
2. 구현 전에 테스트를 먼저 작성
3. 구현 전에 테스트 실패를 확인
4. 테스트를 통과시키는 최소한의 구현만 수행
5. 구현 중에는 테스트를 절대 수정하지 않음

### 테스트 목표

- 커버리지 목표: 80% 이상

### 테스트 범위(중요)

현재는 SQLAlchemy `MappedAsDataclass` 기반 모델의 단순 필드/기본값 테스트는 유지보수 대비 효용이 낮다고 판단하여,
`tests/unit/models/` 경로의 테스트는 기본 테스트 실행에서 제외합니다.

- 기본 실행: `uv run pytest` 는 `tests/unit/models/` 를 무시합니다.
- 대신 서비스/리포지토리/통합(API) 테스트로 비즈니스 규칙과 계약을 검증합니다.
- DB 검증이 필요한 Repository 테스트는 `tests/integration/repositories/`에 추가하고, PostgreSQL이 없으면 자동으로 skip 됩니다.

## Environment Setup

1. Copy environment template: `cp .env.example .env`
2. Required environment variables in `.env`:
   - `DATABASE_URL`: PostgreSQL connection string
   - `SECRET_KEY`: Secret key for JWT/security

## Implementation Roadmap

**전체 설계 문서**: `docs/architecture.md` 참조

### Phase 1: MVP (4주)

- **Week 1**: 기반 구조 및 인증 (User 모델, JWT, 회원 가입/로그인 API)
- **Week 2**: 노트 CRUD 및 폴더 기본 (Note/Folder 모델, CRUD API, 태그, 버전 관리)
- **Week 3**: 폴더 계층 및 검색 (폴더 이동, 트리 조회, PostgreSQL FTS)
- **Week 4**: 휴지통 및 공유 링크 (Soft Delete, 복원, 토큰 기반 공유)

**Deliverables**: 인증, 노트/폴더 관리, 검색, 공유 링크 (30+ API, 커버리지 80%)

### Phase 2: 고급 기능 (3주)

- **Week 5**: 파일 첨부 (MinIO 연동, Presigned URL)
- **Week 6**: WebSocket 및 Celery (실시간 동기화, 배경 작업, 휴지통 자동 정리)
- **Week 7**: 태그 관리 및 고급 검색 (자동완성, 태그 변경, 검색 필터)

**Deliverables**: 파일 첨부, 실시간 동기화, 배경 작업, 고급 검색

### Phase 3: 최적화 및 확장 (2주)

- **Week 8**: 성능 최적화 (쿼리 최적화, Redis 캐싱, Cursor 페이지네이션, 부하 테스트)
- **Week 9**: Semantic Search (pgvector, Embedding, 하이브리드 검색, 문서화)

**Deliverables**: 성능 최적화, Semantic Search, 프로덕션 배포 준비

## Architecture

### Database Schema

**주요 테이블**:

- `users`: 사용자 계정 (UUID, email, password_hash, JWT 인증)
- `notes`: 마크다운 노트 (title, content_markdown, tags[], version, search_vector)
- `folders`: 폴더 계층 (parent_id, depth, 최대 10레벨)
- `share_links`: 공유 링크 (token, resource_type, expires_at)
- `files`: 파일 메타데이터 (object_key, MinIO/S3 경로)

**주요 인덱스**:

- FTS: `notes.search_vector` (GIN 인덱스)
- Tags: `notes.tags` (GIN 인덱스)
- Hierarchy: `folders.parent_id`, `folders.owner_id`

**상세 DDL 및 제약조건**: `docs/architecture.md` 참조

### API Endpoints (40+)

| 그룹   | 경로                  | 주요 엔드포인트                        |
| ------ | --------------------- | -------------------------------------- |
| 인증   | `/api/v1/auth`        | register, login, refresh, me           |
| 노트   | `/api/v1/notes`       | CRUD, trash, restore, permanent delete |
| 폴더   | `/api/v1/folders`     | CRUD, tree, move, restore              |
| 공유   | `/api/v1/share-links` | create, list, revoke, access           |
| 파일   | `/api/v1/files`       | upload, download URL, delete           |
| 검색   | `/api/v1/search`      | fulltext, semantic, autocomplete       |
| 태그   | `/api/v1/tags`        | list, rename                           |
| 실시간 | `/api/v1/ws`          | WebSocket 동기화                       |

**전체 API 명세**: `docs/architecture.md` 참조

### Domain Models

프로젝트의 핵심 도메인 모델:

#### 📄 Note (노트)

- 필드: noteId, ownerId, folderId, title, contentMarkdown, tags[], status (ACTIVE|TRASHED), visibility (PRIVATE|LINK|PUBLIC), createdAt, updatedAt, version, cursor
- 기본값: title 공백 허용, contentMarkdown="", tags=[], status=ACTIVE, visibility=PRIVATE
- 자동 저장: debounce 1.5s, throttle 5s
- 검색: Title LIKE/FTS, Content FTS, Tag 필터링, Semantic Search 옵션
- 삭제: Soft Delete → Trash → Hard Delete
- PDF Export 지원

#### 📁 Folder (폴더)

- 필드: folderId, ownerId, parentId, name, status, sortOrder, depth
- 기능: 중복 허용, 깊이 제한, Drag & Drop 이동, 전체 트리 이동 반영
- 삭제: 하위 노트/폴더 연쇄 TRASH

#### 🔗 Share Link (공유 링크)

- NOTE + FOLDER 공유
- Token 기반 public link
- visibility=LINK일 때 접근 허용
- expiresAt, revokedAt 지원

#### 🗂️ File (파일 저장)

- 원본 Binary는 S3 or Image CDN 저장
- DB에는 Key 경로만 저장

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

- **Backend**: FastAPI (web framework)
- **Database**: PostgreSQL with FTS/JSONB support
- **ORM**: SQLAlchemy 2.0 + asyncpg (async driver)
- **Storage**: MinIO Storage / ImageKit (for file storage)
- **Task Queue**: Celery (background tasks)
- **Configuration**: Pydantic Settings
- **Security**: Passlib (password hashing)
- **Server**: uvicorn (ASGI server)
- **Real-time**: WebSocket sync
- **Markdown**: Markdown engine for rendering
- **Python**: 3.13+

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

4. **서비스 레이어 DTO 규칙(중요)**
   - 서비스 메서드에서 **인자가 3개 이상** 필요하면, 반드시 **DTO/Schema 객체로 묶어서** 전달합니다.
   - 예: `create_note(owner_id, dto)`, `update_note(owner_id, note_id, dto)`
   - 목적: 시그니처 단순화, 확장 용이성, 테스트/호출부 일관성 유지

5. **서비스 반환 타입 규칙(중요)**
   - 서비스 레이어는 **ORM 엔티티를 그대로 반환하거나 clone해서 반환하지 않습니다.**
   - 서비스 레이어는 라우터와의 계약을 명확히 하기 위해 **Pydantic Schema(DTO)를 반환**합니다.
   - 라우터는 서비스가 반환한 Schema를 그대로 반환하고, `response_model`로 직렬화를 맡깁니다.

6. **예외 처리 규칙(중요)**
   - 라우터에서 `try/except`로 도메인 예외를 HTTP로 변환하지 않습니다.
   - 서비스는 도메인 예외를 raise 하고, FastAPI 전역 예외 핸들러에서 일괄적으로 HTTP 응답으로 매핑합니다.
   - 전역 핸들러 등록 위치: `app/main.py`에서 `app/core/exception_handlers.py::register_exception_handlers(app)` 호출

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
   - `app/config.py`에서 BaseSettings 기반 Settings 정의
   - 코드 내부에서는 `settings.DATABASE_URL`처럼만 접근, `os.getenv` 직접 사용 금지

### 네이밍 & 문서화 규칙

1. **함수 이름은 "무엇을 하는지"가 드러나게**

   - `do_task` 같은 애매한 이름 금지
   - 예: `create_note`, `rename_folder`, `get_recent_notes`

2. **Docstring 규칙**
   - 서비스/복잡한 함수에는 최소 한 줄 docstring
   - "왜 이런 방식으로 구현했는지"가 중요한 부분은 주석으로 남기기 (무엇보단 왜에 집중)

### 서비스 코드 구조 규칙 (간단 핵심)

원칙

- 서비스 메서드 내부에서 if 문을 반복하지 말고,
- 검증/업데이트 로직을 무조건 private 함수로 분리한다.

필수 패턴

- 조회 + 권한/상태 확인
- `async def _get_note_for_owner(...)`

단일 필드 업데이트 묶기

- def \_apply_updates(...)

목표 형태

- 서비스 공개 메서드는 아래처럼 간단해야 함:

```python
note = await self._get_note_for_owner(...)
self._apply_updates(note, payload)
return await repo.update(note)
```

금지

- 서비스 메서드 내부에 if/else 여러 줄 쓰는 구조 금지
- 동일 검증 로직을 반복 작성 금지

### 응답 언어

**모든 응답과 문서는 한글로 작성합니다.**

## Core Features

### Markdown Editor

- 헤더 자동 입력
- 스타일링 툴바
- Real-time preview

### Tag 시스템

- Tag 생성/삭제
- Tag 클릭 시 필터링
- 대소문자 구분 없음

### 🗑️ Trash 기능

- Soft delete → Trash 화면에서 관리
- restore 기능
- hard 삭제 배치

### 🔍 검색

- FTS 기반
- 상대 시간 표시 (예: 5m, 3h, 날짜 등)

## Future Expansion

- Calendar 연동
- Semantic Search embedding 적용
- 팀/ACL 기능 추가

## Development Workflow

### TDD 기반 개발 시작

```bash
# 1. Week 1부터 시작
# Week 1 Task 1.1: User 모델 테스트 작성
# 파일: tests/unit/models/test_user.py

# 2. TDD 사이클
# RED → GREEN → REFACTOR 순서 엄수
uv run pytest tests/unit/models/test_user.py  # RED: 실패 확인
# 구현: app/models/user.py
uv run pytest tests/unit/models/test_user.py  # GREEN: 통과 확인
# 리팩토링 후 재테스트

# 3. 커버리지 확인
uv run pytest --cov=app --cov-report=html --cov-report=term
```

### 데이터베이스 마이그레이션

```bash
# PostgreSQL 실행 (Docker)
docker run -d --name postgres \
  -e POSTGRES_USER=user \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=note_taking \
  -p 5432:5432 postgres:16

# Alembic 초기화 (이미 완료된 경우 생략)
alembic init alembic

# 마이그레이션 생성
alembic revision --autogenerate -m "Add users table"

# 마이그레이션 적용
alembic upgrade head

# 롤백
alembic downgrade -1
```

### Phase 2+ 추가 서비스

```bash
# MinIO (파일 스토리지)
docker run -d --name minio \
  -p 9000:9000 -p 9001:9001 \
  -e "MINIO_ROOT_USER=admin" \
  -e "MINIO_ROOT_PASSWORD=admin123" \
  minio/minio server /data --console-address ":9001"

# Redis (Celery 브로커 & 캐싱)
docker run -d --name redis -p 6379:6379 redis

# Celery Worker
uv run celery -A app.tasks.celery_app worker --loglevel=info

# Celery Beat (스케줄 작업)
uv run celery -A app.tasks.celery_app beat --loglevel=info
```

## Notes

- SQL query logging is enabled by default (`echo=True` in engine)
- Database sessions use `expire_on_commit=False` for better async performance
- All database operations should be async
- **전체 아키텍처 및 구현 태스크**: `docs/architecture.md` 참조
- **현재 진행 상황**: Phase 1 Week 1 시작 전 (TDD 준비 완료)
