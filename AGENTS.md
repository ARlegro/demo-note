# Repository Guidelines

## Project Structure & Module Organization
`app/`에 FastAPI 애플리케이션 코드가 있습니다. 주요 하위 구조는 `app/api/v1/endpoints/`(라우터), `app/services/`(비즈니스 로직), `app/models/`(SQLAlchemy 모델), `app/schemas/`(Pydantic DTO), `app/core/`(DB/보안 유틸)입니다. 테스트는 `tests/` 아래에 `unit/`, `integration/`, `e2e/`, `load/`로 분리되어 있으며, 통합/API 테스트는 `tests/integration/api/`에 위치합니다. 문서/설계는 `docs/`를 참고하세요.

## Build, Test, and Development Commands
이 프로젝트는 `uv`로 의존성을 관리합니다.
- `uv sync`: 의존성 설치/동기화.
- `uv run uvicorn app.main:app --reload`: 로컬 개발 서버(핫리로드).
- `uv run uvicorn app.main:app`: 프로덕션 유사 실행.
- `uv run mypy app/`: 타입 체크.
- `alembic upgrade head`: 마이그레이션 적용.

## Coding Style & Naming Conventions
Python 4칸 들여쓰기를 사용합니다. 모든 함수는 타입 힌트를 포함해야 하며, 라우터는 요청/응답 처리만 하고 비즈니스 로직은 `services/`로 위임합니다. 서비스는 DTO를 인자로 받고 DTO를 반환하며, 데이터 접근은 `repositories`/ORM 레이어에 한정합니다. 네이밍은 `snake_case`(함수/변수), `PascalCase`(클래스), `UPPER_SNAKE_CASE`(상수)를 사용합니다.

## Testing Guidelines
테스트는 pytest + pytest-asyncio 기반입니다. 기본 실행은 `uv run pytest`이며, `tests/unit/models/`는 기본 옵션에서 제외됩니다(`pyproject.toml`). 필요 시 `uv run pytest tests/unit/models`로 별도 실행하세요. 커버리지 목표는 80% 이상이며, TDD(RED→GREEN→REFACTOR)를 반드시 준수합니다. 통합 리포지토리 테스트는 PostgreSQL이 없으면 자동 skip됩니다.

## Commit & Pull Request Guidelines
최근 커밋은 `feat(auth): ...`, `Feat: ...`, `Init: ...` 형식을 사용합니다. 가능하면 `type(scope): 요약` 형태로 통일하고, 요약은 명령형/간결하게 작성하세요. PR에는 변경 요약, 실행한 테스트 명령, 관련 이슈 링크를 포함합니다. API 동작 변경이 있으면 요청/응답 예시 또는 문서 업데이트를 추가합니다.

## Security & Configuration Tips
환경 변수는 `.env`와 `app/config.py`의 Settings로 관리합니다. `DATABASE_URL`과 `SECRET_KEY`는 필수이며, 코드에서 `os.getenv`를 직접 사용하지 않습니다.
