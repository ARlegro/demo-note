"""도메인 예외 -> HTTP 응답 전역 매핑"""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.services.auth_service import EmailAlreadyRegistered, InvalidCredentials
from app.services.folder_service import (
    FolderCycleDetected,
    FolderNotFound,
    InvalidFolderDepth,
    PermissionDenied as FolderPermissionDenied,
)
from app.services.note_service import NoteNotFound, PermissionDenied as NotePermissionDenied
from app.services.share_link_service import (
    PermissionDenied as ShareLinkPermissionDenied,
    ShareLinkInvalidExpiresAt,
    ShareLinkNotFound,
    ShareLinkResourceNotFound,
)
from app.services.note_service import NoteFolderNotFound


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(EmailAlreadyRegistered)
    async def _email_exists(_: Request, __: EmailAlreadyRegistered) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "이미 가입된 이메일입니다."},
        )

    @app.exception_handler(InvalidCredentials)
    async def _invalid_credentials(_: Request, __: InvalidCredentials) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "이메일 또는 비밀번호가 올바르지 않습니다."},
        )

    @app.exception_handler(InvalidFolderDepth)
    async def _invalid_folder_depth(_: Request, __: InvalidFolderDepth) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "폴더 깊이는 최대 10까지 가능합니다."},
        )

    @app.exception_handler(FolderCycleDetected)
    async def _folder_cycle(_: Request, __: FolderCycleDetected) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "순환 참조는 허용되지 않습니다."},
        )

    @app.exception_handler(FolderNotFound)
    async def _folder_not_found(_: Request, __: FolderNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "폴더를 찾을 수 없습니다."},
        )

    @app.exception_handler(FolderPermissionDenied)
    async def _folder_permission_denied(_: Request, __: FolderPermissionDenied) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "폴더를 찾을 수 없습니다."},
        )

    @app.exception_handler(NoteNotFound)
    async def _note_not_found(_: Request, __: NoteNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "노트를 찾을 수 없습니다."},
        )

    @app.exception_handler(NoteFolderNotFound)
    async def _note_folder_not_found(_: Request, __: NoteFolderNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "폴더를 찾을 수 없습니다."},
        )

    @app.exception_handler(NotePermissionDenied)
    async def _note_permission_denied(_: Request, __: NotePermissionDenied) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "노트를 찾을 수 없습니다."},
        )

    @app.exception_handler(ShareLinkNotFound)
    async def _share_link_not_found(_: Request, __: ShareLinkNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "공유 링크를 찾을 수 없습니다."},
        )

    @app.exception_handler(ShareLinkResourceNotFound)
    async def _share_link_resource_not_found(_: Request, __: ShareLinkResourceNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": "리소스를 찾을 수 없습니다."},
        )

    @app.exception_handler(ShareLinkPermissionDenied)
    async def _share_link_permission_denied(_: Request, __: ShareLinkPermissionDenied) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": "수정 권한이 없습니다."},
        )

    @app.exception_handler(ShareLinkInvalidExpiresAt)
    async def _share_link_invalid_expires(_: Request, __: ShareLinkInvalidExpiresAt) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "expires_at은 미래여야 합니다."},
        )
