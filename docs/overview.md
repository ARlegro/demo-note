# 프로젝트 소개 및 함수 설명

이 프로젝트는 마크다운 기반 노트 앱의 백엔드 API로, FastAPI + async SQLAlchemy + PostgreSQL 조합을 사용합니다. 핵심 기능은 노트/폴더 CRUD, 휴지통 처리, 공유 링크 발급 및 공개 접근입니다. 사용자 인증/계정 로직은 존재하지만 본 문서는 user 관련 모듈은 제외하고 설명합니다.

## 전체 구조 요약
- `app/main.py`: FastAPI 앱 생성, `/` 및 `/health` 엔드포인트, `api_router` 등록.
- `app/core/database.py`: DB 엔진/세션 생성(`create_async_engine`, `async_session_maker`), `get_session()` 제공.
- `app/core/dependencies.py`: 리포지토리/서비스 DI 구성(`get_note_service`, `get_folder_service`, `get_share_link_service` 등).
- `app/api/v1/endpoints/`: API 라우터 모음(Notes, Folders, ShareLinks).
- `app/services/`: 비즈니스 로직(Notes/Folders/ShareLinks).
- `app/repositories/`: DB 접근 계층(SQLAlchemy 구현).
- `app/models/`, `app/schemas/`: ORM 모델과 Pydantic DTO.

## 주요 도메인 모델 & 스키마
- Note: 제목/내용/태그/커서 위치를 가진 노트. 상태는 `ACTIVE`/`TRASHED`.
- Folder: 트리 구조 폴더. 깊이 제한(최대 10레벨) 및 휴지통 지원.
- ShareLink: 노트/폴더 공유용 토큰. 권한(`VIEW`/`EDIT`)과 만료/해제 상태 포함.

대표 스키마:  
`NoteCreate`, `NoteUpdate`, `NoteResponse`, `FolderCreate`, `FolderUpdate`, `FolderMove`, `FolderTreeNodeResponse`, `ShareLinkCreate`, `ShareLinkResponse`, `SharedAccessResponse`.

## 서비스 계층 함수 설명
### NoteService (`app/services/note_service.py`)
- `create_note`: 폴더 유효성 확인 후 노트 생성.
- `get_note`, `list_notes`, `list_trashed_notes`: 조회 및 휴지통 목록.
- `update_note`: 필드 변경 및 `version` 증가.
- `trash_note`, `restore_note`, `permanent_delete_note`: 휴지통/복구/영구 삭제.

### FolderService (`app/services/folder_service.py`)
- `create_folder`: 부모 폴더 검증 및 depth 계산.
- `get_folder`, `list_folders`, `list_trashed_folders`, `get_folder_tree`: 조회/트리 구성.
- `update_folder`, `move_folder`: 이름 변경/이동(사이클 및 depth 제한 검증).
- `trash_folder`: 하위 폴더/노트까지 일괄 휴지통 처리.
- `restore_folder`, `permanent_delete_folder`: 복구 또는 서브트리 삭제.

### ShareLinkService (`app/services/share_link_service.py`)
- `create_link`: 리소스 유효성 확인 후 토큰 생성.
- `access_by_token`: 토큰 기반 공유 접근(노트/폴더 트리).
- `update_note_by_token`, `update_folder_by_token`: EDIT 권한일 때만 수정.
- `list_links`, `list_links_filtered`, `revoke_link`: 목록/필터/해제.

## API 엔드포인트 개요
라우터는 `app/api/v1/endpoints/`에 있으며 예시는 다음과 같습니다.
- Notes: `GET /api/v1/notes`, `POST /api/v1/notes`, `PATCH /api/v1/notes/{note_id}`
- Folders: `GET /api/v1/folders/tree`, `POST /api/v1/folders/{folder_id}/move`
- ShareLinks: `GET /api/v1/share-links`, `GET /api/v1/share-links/access/{token}`

## 데이터 접근 계층 함수
SQLAlchemy 기반 리포지토리(`SqlAlchemyNoteRepository` 등)는 다음과 같은 패턴을 따릅니다.
- 조회: `get_by_id`, `list_by_owner`, `list_trashed_by_owner`, `list_all_by_owner`
- 생성/갱신/삭제: `create`, `update`, `delete`
- 특화 조회: 노트의 `list_by_folder_ids`

## 예외 처리
도메인 예외는 서비스에서 발생시키고, `app/core/exception_handlers.py`에서 HTTP 응답으로 변환합니다. 예: `FolderNotFound`, `InvalidFolderDepth`, `ShareLinkInvalidExpiresAt` 등.
