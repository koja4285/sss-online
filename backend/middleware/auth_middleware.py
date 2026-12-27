from auth.auth import get_current_user_from_token
from db import SessionLocal
from fastapi import Request
from fastapi.security.utils import get_authorization_scheme_param
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

import logging

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 例: AuthMiddleware の中で OPTIONS を許可しないとダメ
        if request.method == "OPTIONS":
            return await call_next(request)

        public_path_patterns = [
            "/login",
            "/auth/*",
            "/health*",
            "/docs*",
            "/openapi.json",
            # <video> タグは Authorization ヘッダーを送れない。
            # エンドポイント側でセッショントークン(署名・期限・レクチャー・ユーザー)を検証する
            "/local-stream/*",
        ]

        path = request.url.path

        if self.is_public_path(path, public_path_patterns):
            return await call_next(request)

        credentials_exception = JSONResponse(
            status_code=401, content={"detail": "Authentication required"}
        )

        # 手動で Authorization ヘッダーからトークンを取得
        auth_header = request.headers.get("Authorization")
        scheme, token = get_authorization_scheme_param(auth_header)
        if scheme.lower() != "bearer" or not token:
            return credentials_exception

        db = SessionLocal()
        try:
            get_current_user_from_token(token, db)
        except Exception:
            logger.warning("認証失敗: path=%s", path)
            return credentials_exception
        finally:
            db.close()

        return await call_next(request)

    def is_public_path(self, path: str, patterns: list[str]) -> bool:
        for pattern in patterns:
            if pattern.endswith("*") and path.startswith(pattern[:-1]):
                return True
            elif path == pattern:
                return True
        return False
