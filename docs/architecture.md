# Note-Taking 백엔드 아키텍처 설계 문서

> 이 문서는 Note-Taking 프로젝트의 전체 아키텍처, API 설계, 데이터베이스 스키마, 그리고 단계별 구현 계획을 포함합니다.

## 목차

1. [데이터베이스 스키마](#1-데이터베이스-스키마)
2. [API 엔드포인트](#2-api-엔드포인트-전체-목록)
3. [Phase별 구현 태스크](#3-phase별-구현-태스크-상세-목록)
4. [주요 Deliverables](#4-주요-deliverables-요약)
5. [프로젝트 구조](#5-프로젝트-구조-최종)
6. [환경 변수 설정](#6-환경-변수-설정)
7. [개발 시작 가이드](#7-개발-시작-가이드)

---

## 1. 데이터베이스 스키마

### 1.1 타입 정의

```sql
-- Enum 타입 정의
CREATE TYPE folder_status AS ENUM ('ACTIVE', 'TRASHED');
CREATE TYPE note_status AS ENUM ('ACTIVE', 'TRASHED');
CREATE TYPE visibility_type AS ENUM ('PRIVATE', 'LINK', 'PUBLIC');
CREATE TYPE resource_type AS ENUM ('NOTE', 'FOLDER');
CREATE TYPE permission_type AS ENUM ('VIEW', 'EDIT');
```

### 1.2 Users 테이블

```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 인덱스
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_is_active ON users(is_active);
```

### 1.3 Folders 테이블

```sql
CREATE TABLE folders (
    folder_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    parent_id UUID REFERENCES folders(folder_id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    status folder_status DEFAULT 'ACTIVE',
    visibility visibility_type DEFAULT 'PRIVATE',
    sort_order INTEGER DEFAULT 0,
    depth INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    trashed_at TIMESTAMPTZ,

    CONSTRAINT chk_depth CHECK (depth >= 0 AND depth <= 10),
    CONSTRAINT chk_not_self_parent CHECK (folder_id != parent_id)
);

-- 인덱스
CREATE INDEX idx_folders_owner ON folders(owner_id);
CREATE INDEX idx_folders_parent ON folders(parent_id);
CREATE INDEX idx_folders_status ON folders(status);
CREATE INDEX idx_folders_owner_status ON folders(owner_id, status);
CREATE INDEX idx_folders_trashed_at ON folders(trashed_at) WHERE trashed_at IS NOT NULL;
```

### 1.4 Notes 테이블

```sql
CREATE TABLE notes (
    note_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    folder_id UUID REFERENCES folders(folder_id) ON DELETE SET NULL,
    title VARCHAR(500) DEFAULT '',
    content_markdown TEXT DEFAULT '',
    tags TEXT[] DEFAULT '{}',
    status note_status DEFAULT 'ACTIVE',
    visibility visibility_type DEFAULT 'PRIVATE',
    version INTEGER DEFAULT 1,
    cursor_pos INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    trashed_at TIMESTAMPTZ,

    -- Full-Text Search용 tsvector 컬럼
    search_vector tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(content_markdown, '')), 'B')
    ) STORED
);

-- 인덱스
CREATE INDEX idx_notes_owner ON notes(owner_id);
CREATE INDEX idx_notes_folder ON notes(folder_id);
CREATE INDEX idx_notes_status ON notes(status);
CREATE INDEX idx_notes_owner_status ON notes(owner_id, status);
CREATE INDEX idx_notes_updated ON notes(updated_at DESC);
CREATE INDEX idx_notes_trashed_at ON notes(trashed_at) WHERE trashed_at IS NOT NULL;
CREATE INDEX idx_notes_search ON notes USING GIN(search_vector);
CREATE INDEX idx_notes_tags ON notes USING GIN(tags);
```

### 1.5 Share Links 테이블

```sql
CREATE TABLE share_links (
    link_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resource_type resource_type NOT NULL,
    resource_id UUID NOT NULL,
    token VARCHAR(64) UNIQUE NOT NULL,
    permission permission_type DEFAULT 'VIEW',
    created_by UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT chk_expires_future CHECK (expires_at IS NULL OR expires_at > created_at)
);

-- 인덱스
CREATE UNIQUE INDEX idx_share_links_token ON share_links(token);
CREATE INDEX idx_share_links_resource ON share_links(resource_type, resource_id);
CREATE INDEX idx_share_links_created_by ON share_links(created_by);
CREATE INDEX idx_share_links_expires ON share_links(expires_at) WHERE expires_at IS NOT NULL;
```

### 1.6 Files 테이블

```sql
CREATE TABLE files (
    file_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    note_id UUID NOT NULL REFERENCES notes(note_id) ON DELETE CASCADE,
    owner_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    object_key VARCHAR(500) NOT NULL,
    filename VARCHAR(255) NOT NULL,
    mime_type VARCHAR(100),
    size_bytes BIGINT,
    uploaded_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT chk_size_positive CHECK (size_bytes > 0)
);

-- 인덱스
CREATE INDEX idx_files_note ON files(note_id);
CREATE INDEX idx_files_owner ON files(owner_id);
CREATE INDEX idx_files_uploaded ON files(uploaded_at DESC);
```

### 1.7 마이그레이션 순서

```bash
# Alembic 초기화
alembic init alembic

# 마이그레이션 파일 생성
alembic revision --autogenerate -m "Initial schema: users, folders, notes, share_links, files"

# 마이그레이션 적용
alembic upgrade head

# 롤백 (필요 시)
alembic downgrade -1
```

---

## 2. API 엔드포인트 전체 목록

### 2.1 인증 (Authentication) - `/api/v1/auth`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| POST | `/auth/register` | 회원 가입 | No |
| POST | `/auth/login` | 로그인 | No |
| POST | `/auth/refresh` | 토큰 갱신 | Yes |
| POST | `/auth/logout` | 로그아웃 | Yes |
| GET | `/auth/me` | 현재 사용자 정보 | Yes |

### 2.2 노트 (Notes) - `/api/v1/notes`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| GET | `/notes` | 노트 목록 조회 | Yes |
| GET | `/notes/{note_id}` | 노트 상세 조회 | Yes |
| POST | `/notes` | 노트 생성 | Yes |
| PATCH | `/notes/{note_id}` | 노트 수정 | Yes |
| DELETE | `/notes/{note_id}` | 노트 삭제 (Soft) | Yes |
| POST | `/notes/{note_id}/restore` | 노트 복원 | Yes |
| DELETE | `/notes/{note_id}/permanent` | 노트 영구 삭제 | Yes |
| GET | `/notes/trash` | 휴지통 목록 | Yes |

### 2.3 폴더 (Folders) - `/api/v1/folders`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| GET | `/folders` | 폴더 목록/트리 조회 | Yes |
| GET | `/folders/{folder_id}` | 폴더 상세 조회 | Yes |
| POST | `/folders` | 폴더 생성 | Yes |
| PATCH | `/folders/{folder_id}` | 폴더 수정 (이름/부모) | Yes |
| DELETE | `/folders/{folder_id}` | 폴더 삭제 (연쇄) | Yes |
| POST | `/folders/{folder_id}/restore` | 폴더 복원 | Yes |
| GET | `/folders/{folder_id}/notes` | 폴더 내 노트 목록 | Yes |

### 2.4 공유 링크 (Share Links) - `/api/v1/share-links`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| POST | `/share-links` | 공유 링크 생성 | Yes |
| GET | `/share-links` | 내 공유 링크 목록 | Yes |
| GET | `/share-links/{link_id}` | 공유 링크 상세 | Yes |
| DELETE | `/share-links/{link_id}` | 공유 링크 취소 | Yes |
| GET | `/shared/{token}` | 공유된 리소스 접근 | No |

### 2.5 파일 (Files) - `/api/v1/files`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| POST | `/files/upload` | 파일 업로드 | Yes |
| GET | `/files/{file_id}` | 파일 메타데이터 조회 | Yes |
| GET | `/files/{file_id}/url` | 파일 다운로드 URL 생성 | Yes |
| DELETE | `/files/{file_id}` | 파일 삭제 | Yes |
| GET | `/notes/{note_id}/files` | 노트의 파일 목록 | Yes |

### 2.6 검색 (Search) - `/api/v1/search`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| GET | `/search` | 통합 검색 | Yes |
| GET | `/search/autocomplete` | 태그 자동완성 | Yes |

### 2.7 태그 (Tags) - `/api/v1/tags`

| 메서드 | 경로 | 설명 | 인증 필요 |
|--------|------|------|----------|
| GET | `/tags` | 사용자의 모든 태그 목록 | Yes |
| POST | `/tags/rename` | 태그 일괄 변경 | Yes |

### 2.8 WebSocket - `/api/v1/ws`

| 프로토콜 | 경로 | 설명 | 인증 | 쿼리 파라미터 |
|---------|------|------|------|--------------|
| WebSocket | `/ws` | 실시간 동기화 연결 | Yes (token in query) | `token` |

---

## 3. Phase별 구현 태스크 상세 목록

### Phase 1: MVP (4주)

#### Week 1: 기반 구조 및 인증

**Task 1.1: User 모델 및 테이블 생성**
- [ ] TDD: User 모델 테스트 작성 (`tests/unit/models/test_user.py`)
- [ ] User 모델 구현 (`app/models/user.py`)
- [ ] Alembic 마이그레이션 생성 및 적용

**Task 1.2: 인증 시스템 구현**
- [ ] TDD: AuthService 테스트 작성 (`tests/unit/services/test_auth_service.py`)
- [ ] Security 헬퍼 구현 (`app/core/security.py`)
- [ ] AuthService 구현 (`app/services/auth_service.py`)
- [ ] UserRepository 구현 (`app/repositories/user_repository.py`)

**Task 1.3: 인증 API 엔드포인트**
- [ ] TDD: 인증 API 통합 테스트 (`tests/integration/api/test_auth_api.py`)
- [ ] Pydantic 스키마 정의 (`app/schemas/user.py`)
- [ ] API 라우터 구현 (`app/api/v1/endpoints/auth.py`)
- [ ] 의존성 주입 구현 (`app/core/dependencies.py`)

**Week 1 Deliverables**: ✅ User 모델, JWT 인증, 회원 가입/로그인 API, 테스트 커버리지 80%

---

#### Week 2: 노트 CRUD 및 폴더 기본 기능

**Task 2.1: Note 모델 및 Repository**
- [ ] TDD: Note 모델 테스트 (`tests/unit/models/test_note.py`)
- [ ] Note 모델 구현 (`app/models/note.py`)
- [ ] TDD: NoteRepository 테스트 (`tests/unit/repositories/test_note_repository.py`)
- [ ] NoteRepository 구현 (`app/repositories/note_repository.py`)
- [ ] Alembic 마이그레이션

**Task 2.2: NoteService 구현**
- [ ] TDD: NoteService 테스트 (`tests/unit/services/test_note_service.py`)
- [ ] NoteService 구현 (`app/services/note_service.py`)

**Task 2.3: 노트 API 엔드포인트**
- [ ] TDD: 노트 API 통합 테스트 (`tests/integration/api/test_notes_api.py`)
- [ ] Pydantic 스키마 (`app/schemas/note.py`)
- [ ] API 라우터 (`app/api/v1/endpoints/notes.py`)

**Task 2.4: Folder 모델 및 기본 CRUD**
- [ ] TDD: Folder 모델 테스트 (`tests/unit/models/test_folder.py`)
- [ ] Folder 모델 구현 (`app/models/folder.py`)
- [ ] TDD: FolderService 기본 기능 테스트 (`tests/unit/services/test_folder_service.py`)
- [ ] FolderService 기본 구현 (`app/services/folder_service.py`)
- [ ] API 라우터 (`app/api/v1/endpoints/folders.py`)
- [ ] Alembic 마이그레이션

**Week 2 Deliverables**: ✅ Note CRUD, 태그 정규화, 버전 충돌 처리, Folder 기본 CRUD, 테스트 커버리지 80%

---

#### Week 3: 폴더 계층 구조 및 검색

**Task 3.1: 폴더 계층 로직 구현**
- [ ] TDD: 폴더 이동 테스트
- [ ] FolderService 이동 로직 구현
- [ ] TDD: FolderRepository 재귀 쿼리 테스트
- [ ] FolderRepository 재귀 쿼리 구현

**Task 3.2: 폴더 트리 조회 쿼리**
- [ ] TDD: 폴더 트리 조회 테스트
- [ ] FolderRepository 트리 쿼리 구현
- [ ] API 엔드포인트 추가

**Task 3.3: PostgreSQL FTS 설정**
- [ ] Alembic 마이그레이션 확인
- [ ] FTS 쿼리 테스트

**Task 3.4: 검색 기능 구현**
- [ ] TDD: SearchService 테스트 (`tests/unit/services/test_search_service.py`)
- [ ] NoteRepository 검색 메서드 구현
- [ ] SearchService 구현 (`app/services/search_service.py`)
- [ ] API 엔드포인트 (`app/api/v1/endpoints/search.py`)

**Week 3 Deliverables**: ✅ 폴더 이동, 순환 참조 방지, 폴더 트리, 전문 검색(FTS), 테스트 커버리지 80%

---

#### Week 4: 휴지통 및 공유 링크

**Task 4.1: 휴지통 기능**
- [ ] TDD: 휴지통 관련 테스트
- [ ] NoteService 휴지통 메서드
- [ ] API 엔드포인트
- [ ] TDD: 폴더 삭제 연쇄 테스트
- [ ] FolderService 삭제 로직

**Task 4.2: ShareLink 모델 및 서비스**
- [ ] TDD: ShareLink 모델 테스트 (`tests/unit/models/test_share_link.py`)
- [ ] ShareLink 모델 구현 (`app/models/share_link.py`)
- [ ] TDD: ShareLinkService 테스트 (`tests/unit/services/test_share_link_service.py`)
- [ ] 토큰 생성 헬퍼 (`app/core/security.py`)
- [ ] ShareLinkService 구현 (`app/services/share_link_service.py`)
- [ ] Alembic 마이그레이션

**Task 4.3: 공유 링크 API**
- [ ] TDD: ShareLink API 통합 테스트 (`tests/integration/api/test_share_links_api.py`)
- [ ] Pydantic 스키마 (`app/schemas/share_link.py`)
- [ ] API 라우터 (`app/api/v1/endpoints/share_links.py`)

**Task 4.4: MVP 통합 테스트 및 버그 수정**
- [ ] E2E 테스트 작성 (`tests/e2e/test_mvp_workflow.py`)
- [ ] 전체 API 수동 테스트
- [ ] 버그 수정 및 리팩토링
- [ ] 테스트 커버리지 확인 (80% 이상)

**Week 4 Deliverables**: ✅ 휴지통, 공유 링크, MVP 통합, E2E 테스트, 테스트 커버리지 80%

---

### Phase 2: 고급 기능 (3주)

#### Week 5: 파일 첨부 및 스토리지

**Task 5.1: MinIO 연동**
- [ ] MinIO 로컬 설치 및 설정
- [ ] StorageClient 구현 (`app/utils/storage.py`)
- [ ] TDD: StorageClient 테스트 (`tests/unit/utils/test_storage.py`)
- [ ] 환경 변수 추가

**Task 5.2: File 모델 및 업로드 로직**
- [ ] TDD: File 모델 테스트 (`tests/unit/models/test_file.py`)
- [ ] File 모델 구현 (`app/models/file.py`)
- [ ] TDD: FileService 테스트 (`tests/unit/services/test_file_service.py`)
- [ ] FileService 구현 (`app/services/file_service.py`)
- [ ] Alembic 마이그레이션

**Task 5.3: 파일 API 엔드포인트**
- [ ] TDD: File API 통합 테스트 (`tests/integration/api/test_files_api.py`)
- [ ] Pydantic 스키마 (`app/schemas/file.py`)
- [ ] API 라우터 (`app/api/v1/endpoints/files.py`)

**Task 5.4: Presigned URL 생성**
- [ ] FileService에 Presigned URL 로직 추가
- [ ] 권한 체크
- [ ] URL 만료 시간 설정

**Week 5 Deliverables**: ✅ MinIO 연동, 파일 업로드/다운로드, Presigned URL, 파일 크기 제한(10MB), 테스트 커버리지 80%

---

#### Week 6: WebSocket 동기화 및 Celery

**Task 6.1: WebSocket ConnectionManager 구현**
- [ ] TDD: ConnectionManager 테스트 (`tests/unit/websocket/test_manager.py`)
- [ ] ConnectionManager 구현 (`app/websocket/manager.py`)

**Task 6.2: WebSocket 엔드포인트 및 이벤트 핸들러**
- [ ] WebSocket 엔드포인트 (`app/api/v1/endpoints/websocket.py`)
- [ ] 이벤트 핸들러 (`app/websocket/handlers.py`)
- [ ] NoteService에 WebSocket 통합
- [ ] TDD: WebSocket 통합 테스트 (`tests/integration/websocket/test_websocket.py`)

**Task 6.3: Celery 설정**
- [ ] Redis 설치
- [ ] Celery 앱 설정 (`app/tasks/celery_app.py`)
- [ ] 환경 변수 추가
- [ ] Celery worker 실행 명령

**Task 6.4: 휴지통 자동 정리 작업**
- [ ] TDD: Cleanup 작업 테스트 (`tests/unit/tasks/test_cleanup_tasks.py`)
- [ ] Cleanup 작업 구현 (`app/tasks/cleanup_tasks.py`)
- [ ] Celery Beat 스케줄 설정
- [ ] Celery Beat 실행 명령

**Task 6.5: PDF Export 기본 구현**
- [ ] PDF Export 작업 스켈레톤 (`app/tasks/export_tasks.py`)
- [ ] API 엔드포인트
- [ ] TDD: Export 작업 테스트 (`tests/unit/tasks/test_export_tasks.py`)

**Week 6 Deliverables**: ✅ WebSocket 실시간 동기화, Celery 배경 작업, 휴지통 자동 정리, PDF Export, 테스트 커버리지 80%

---

#### Week 7: 태그 관리 및 고급 검색

**Task 7.1: 태그 자동완성 API**
- [ ] TDD: 태그 자동완성 테스트 (`tests/integration/api/test_tags_api.py`)
- [ ] TagService 구현 (`app/services/tag_service.py`)
- [ ] API 엔드포인트 (`app/api/v1/endpoints/tags.py`)
- [ ] 자동완성 엔드포인트

**Task 7.2: 태그 일괄 변경 기능**
- [ ] TDD: 태그 변경 테스트
- [ ] TagService 메서드 추가
- [ ] API 엔드포인트

**Task 7.3: 검색 필터 고도화**
- [ ] 날짜 범위 필터 추가
- [ ] 폴더 범위 검색 (재귀)
- [ ] 태그 AND/OR 검색
- [ ] TDD: 고급 검색 테스트 (`tests/integration/api/test_search_api.py`)

**Task 7.4: 검색 결과 하이라이팅**
- [ ] 검색어 스니펫 생성
- [ ] SearchService 수정

**Week 7 Deliverables**: ✅ 태그 자동완성, 태그 일괄 변경, 고급 검색 필터, 검색 결과 하이라이팅, 테스트 커버리지 80%

---

### Phase 3: 최적화 및 확장 (2주)

#### Week 8: 성능 최적화

**Task 8.1: 데이터베이스 쿼리 최적화**
- [ ] N+1 쿼리 제거
- [ ] 인덱스 분석
- [ ] 쿼리 실행 계획 분석

**Task 8.2: API 응답 캐싱**
- [ ] Redis 캐시 레이어 추가
- [ ] CacheService 구현 (`app/services/cache_service.py`)
- [ ] 캐시 전략
- [ ] TDD: CacheService 테스트

**Task 8.3: 페이지네이션 커서 기반으로 변경**
- [ ] Offset 방식 → Cursor 방식
- [ ] Cursor 인코딩
- [ ] API 변경
- [ ] TDD: Cursor 페이지네이션 테스트

**Task 8.4: 부하 테스트**
- [ ] Locust 시나리오 작성 (`tests/load/locustfile.py`)
- [ ] 부하 테스트 실행
- [ ] 성능 목표 (API 응답 시간 < 200ms)
- [ ] 병목 지점 분석 및 개선

**Week 8 Deliverables**: ✅ N+1 쿼리 제거, Redis 캐싱, Cursor 페이지네이션, 부하 테스트, API 응답 시간 < 200ms

---

#### Week 9: Semantic Search 및 마무리

**Task 9.1: pgvector 확장 설치**
- [ ] PostgreSQL에 pgvector 확장 추가
- [ ] Notes 테이블에 embedding 컬럼 추가
- [ ] Alembic 마이그레이션

**Task 9.2: Embedding 생성 파이프라인**
- [ ] Embedding 생성 Celery 작업 (`app/tasks/embedding_tasks.py`)
- [ ] NoteService에 통합
- [ ] TDD: Embedding 생성 테스트

**Task 9.3: 벡터 검색 구현**
- [ ] TDD: 벡터 검색 테스트 (`tests/unit/services/test_search_service.py`)
- [ ] SearchService 벡터 검색 메서드
- [ ] 하이브리드 검색 구현
- [ ] API 엔드포인트

**Task 9.4: 최종 E2E 테스트 및 문서화**
- [ ] 전체 워크플로우 E2E 테스트 (`tests/e2e/test_complete_workflow.py`)
- [ ] API 문서 최종 검토
- [ ] README 작성
- [ ] 배포 가이드 작성

**Week 9 Deliverables**: ✅ pgvector 연동, Embedding 자동 생성, Semantic Search, 하이브리드 검색, E2E 테스트, 문서화, 프로덕션 배포 준비

---

## 4. 주요 Deliverables 요약

### Phase 1 MVP (4주)
- ✅ JWT 기반 인증, 노트 CRUD, 태그, 버전 관리
- ✅ 폴더 계층 구조, 휴지통, 전문 검색, 공유 링크
- ✅ 30+ API 엔드포인트, 200+ 테스트 케이스, 커버리지 80%

### Phase 2 고급 기능 (3주)
- ✅ 파일 첨부(MinIO), Presigned URL, WebSocket 동기화
- ✅ Celery 배경 작업, 휴지통 자동 정리, PDF Export
- ✅ 태그 관리, 고급 검색 필터, 검색 하이라이팅

### Phase 3 최적화 (2주)
- ✅ 쿼리 최적화, Redis 캐싱, Cursor 페이지네이션
- ✅ Semantic Search(pgvector), 하이브리드 검색
- ✅ 부하 테스트, API 응답 시간 < 200ms, 문서화

---

## 5. 프로젝트 구조 (최종)

```
/root/claude-tutorial/
├── app/
│   ├── api/v1/endpoints/         # API 라우터
│   │   ├── auth.py, notes.py, folders.py
│   │   ├── share_links.py, files.py
│   │   ├── search.py, tags.py, websocket.py
│   ├── core/                     # 핵심 유틸
│   │   ├── database.py, security.py
│   │   ├── dependencies.py, exceptions.py
│   ├── models/                   # SQLAlchemy 모델
│   │   ├── user.py, note.py, folder.py
│   │   ├── share_link.py, file.py
│   ├── schemas/                  # Pydantic 스키마
│   │   ├── user.py, note.py, folder.py
│   │   ├── share_link.py, file.py, search.py
│   ├── services/                 # 비즈니스 로직
│   │   ├── auth_service.py, note_service.py
│   │   ├── folder_service.py, search_service.py
│   ├── repositories/             # DB 접근 레이어
│   │   ├── user_repository.py, note_repository.py
│   ├── tasks/                    # Celery 작업
│   │   ├── celery_app.py, cleanup_tasks.py
│   │   ├── export_tasks.py, embedding_tasks.py
│   ├── websocket/                # WebSocket
│   │   ├── manager.py, handlers.py
│   ├── utils/                    # 유틸리티
│   │   ├── storage.py, validators.py
│   ├── config.py, main.py
├── tests/
│   ├── unit/, integration/, e2e/, load/
├── alembic/                      # DB 마이그레이션
├── docs/                         # 문서
│   ├── architecture.md (이 파일)
├── .env, pyproject.toml, CLAUDE.md
```

---

## 6. 환경 변수 설정

```bash
# .env.example

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/note_taking

# Security
SECRET_KEY=your-secret-key-here-change-in-production

# MinIO/S3
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=admin123
MINIO_BUCKET=note-files
MINIO_SECURE=false

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Redis (Cache)
REDIS_URL=redis://localhost:6379/1

# OpenAI (Phase 3 - Optional)
OPENAI_API_KEY=sk-your-api-key-here

# App
ENVIRONMENT=development
LOG_LEVEL=INFO
```

---

## 7. 개발 시작 가이드

### 7.1 초기 설정

```bash
# 1. 의존성 설치
uv sync

# 2. 환경 변수 설정
cp .env.example .env
# .env 파일 편집

# 3. PostgreSQL 시작
docker run -d --name postgres \
  -e POSTGRES_USER=user \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=note_taking \
  -p 5432:5432 postgres:16

# 4. 데이터베이스 마이그레이션
uv run alembic upgrade head

# 5. 개발 서버 실행
uv run uvicorn app.main:app --reload
```

### 7.2 테스트 실행

```bash
# 전체 테스트
uv run pytest

# 커버리지와 함께
uv run pytest --cov=app --cov-report=html --cov-report=term

# 특정 테스트만
uv run pytest tests/unit/services/test_note_service.py
```

### 7.3 Phase 2+ 추가 서비스

```bash
# MinIO
docker run -d --name minio \
  -p 9000:9000 -p 9001:9001 \
  -e "MINIO_ROOT_USER=admin" \
  -e "MINIO_ROOT_PASSWORD=admin123" \
  minio/minio server /data --console-address ":9001"

# Redis
docker run -d --name redis -p 6379:6379 redis

# Celery Worker
uv run celery -A app.tasks.celery_app worker --loglevel=info

# Celery Beat
uv run celery -A app.tasks.celery_app beat --loglevel=info
```

---

**다음 단계**: Week 1 Task 1.1부터 TDD로 구현 시작!
