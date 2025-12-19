CLAUDE.md 파일에 우리 프로젝트 규칙을 추가해줘.

## 코드 스타일 퀄리티

1. 타입 힌트 필수
2. 포맷터는 하나로 통일

## 폴더/레이어 규칙

1. 라우터에서 비즈니스 로직 직접 구현 금지
2. 서비스는 비즈니스 개념 기준으로 분리

- 예: NoteService, FolderService, UserService 등.
- 한 서비스가 너무 커지면 서브 서비스로 분할.

3. repository는 오로지 DB 접근만

- SQL/ORM 관련 코드만 존재.
- 비즈니스 규칙/검증은 서비스에서 처리.

## FastAPI 엔드포인트 작성 규칙

1. response_model 필수

- @router.get("/notes", response_model=List[NoteCreateResponse])
- DB 모델이나 내부 도메인 객체를 그대로 return하지 말고, 응답용 스키마를 별도 정의.

2. 요청/응답 스키마 분리

- NoteCreate, NoteUpdate, NoteResponse 처럼 쓰임새에 따라 나눔.
- 클라이언트에 노출되면 안 되는 필드는 절대 Response 스키마에 넣지 않기.

3. 의존성 주입(Depends) 활용
   DB 세션, 현재 유저, 공통 검증 로직은 Depends로 주입.
   예: def get_current_user(...), def get_db_session(...).

4. 예외 처리
   라우터 안에서 HTTPException을 직접 던지되, 공통 패턴은 헬퍼 함수/모듈로 추출.

## Pydantic / 데이터 모델링 규칙

1. Pydantic BaseModel 상속

- 모든 요청/응답 DTO는 BaseModel 기반.
- model_config에서 from_attributes = True 등 공통 설정 사용.

2. 도메인 객체 vs 스키마 분리

- ORM 모델(models/)과 API 스키마(schemas/)를 절대 섞지 않기.

3. 검증 로직 위치

- 단순 형식/값(valid range) 검사는 Pydantic validator로 처리.
- 비즈니스 규칙(“노트는 반드시 폴더 하나에 속해야 한다” 등)은 서비스 레이어에서 처리.

## 설정/환경 변수 규칙

1. 설정은 전부 .env + Settings 객체로 관리

- 예: app/core/settings.py에서 BaseSettings 기반 Settings 정의.
- 코드 내부에서는 settings.DATABASE_URL처럼만 접근, os.getenv 직접 사용 금지.

## 네이밍 문서화 규칙

1. 함수 이름은 “무엇을 하는지”가 드러나게
   do_task 같은 애매한 이름 금지.
   예: create_note, rename_folder, get_recent_notes.
2. docstring 규칙
   서비스/복잡한 함수에는 최소 한 줄 docstring.
   “왜 이런 방식으로 구현했는지”가 중요한 부분은 주석으로 남기기 (무엇보단 왜에 집중).
