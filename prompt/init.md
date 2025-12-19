Python에서 옵시디언, 노션 같은 마크다운 에디터 앱 백엔드 프로젝트를 시작하려고해(이는 데스크탑 앱과 모바일을 지원해)
프로젝트 폴더는 현재 CLAUDE-TUTORIAL 폴더를 사용해
지금은 프로젝트 뼈대만 만들어줘.
pip말고 uv를 사용해서 앞으로 초기 세팅을 도와줘

기본적으로 설치할 것:

- uvicorn[standard]
- asyncpg
- fastapi
- mypy
- passlib
- python-dotenv
- sqlalchemy[asyncio]
- markdown
- pydantic-settings
- httpx
- celery
- bcrypt

중요 : 아직 기능 구현은 하지 마.
프로젝트 구조와 패키지 설치까지만 해
