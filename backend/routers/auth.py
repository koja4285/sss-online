from datetime import UTC, datetime, timedelta

from auth.auth import authenticate_user, create_access_token
from db import get_db
from fastapi import APIRouter, Depends, HTTPException
from models.auth import LoginRequest
from sqlalchemy.orm import Session

router = APIRouter()


@router.post("/login")
async def login(
    body: LoginRequest,
    db: Session = Depends(get_db),
):
    """
    ログインエンドポイント
    - JSON形式 {"username": "...", "password": "...", "keepLoggedIn": true}
    """
    user = authenticate_user(body.username, body.password, db)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    expires_delta = timedelta(days=30) if body.keep_logged_in else timedelta(hours=6)

    access_token = create_access_token(
        data={"sub": user.username, "role": user.role, "user_key": user.user_key},
        expires_delta=expires_delta,
    )

    # 最終ログイン日時を更新
    user.last_login_date = datetime.now(UTC)
    db.commit()

    return {
        "access_token": access_token,  # Swagger reads this (OAuth2 spec)
        "token_type": "bearer",  # Swagger reads this (OAuth2 spec)
        "accessToken": access_token,  # Frontend reads this
        "tokenType": "bearer",  # Frontend reads this
    }
