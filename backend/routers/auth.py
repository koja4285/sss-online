from datetime import timedelta

from auth.auth import authenticate_user, create_access_token
from db import get_db
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm

router = APIRouter()


@router.post("/login")
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db=Depends(get_db),
):
    """
    統合ログインエンドポイント
    - フロントエンド: JSON形式 {"username": "...", "password": "..."}
    - Swagger UI: OAuth2フォーム形式
    """
    # フォームデータから認証情報を取得
    user = authenticate_user(form_data.username, form_data.password, db)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.username, "role": user.role, "user_key": user.user_key},
        expires_delta=timedelta(minutes=30),
    )

    # Content-Typeに基づいてレスポンス形式を変更
    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        # フロントエンド用 (camelCase)
        return {"accessToken": access_token, "tokenType": "bearer"}
    else:
        # Swagger UI用 (snake_case)
        return {"access_token": access_token, "token_type": "bearer"}
