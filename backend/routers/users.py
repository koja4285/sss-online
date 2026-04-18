from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from db import get_db
from models.user import User, UserResponse, ProfileUpdate
from auth.auth import get_current_user
from auth.hash import hash_password
from crud.key_utils import resolve_key

router = APIRouter(prefix="/users", tags=["users"])


# GET - 自分自身のユーザー情報を取得
@router.get("/me", response_model=UserResponse)
def read_my_user(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return resolve_key(db, User, User.user_key, current_user.user_key)


# PUT /users/me - 自分の情報を更新
@router.put("/me", response_model=UserResponse)
def update_my_user(
    user_update: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_user = resolve_key(db, User, User.user_key, current_user.user_key)

    update_data = user_update.model_dump(exclude_unset=True)

    # パスワード更新時はハッシュ化する
    if "password" in update_data:
        update_data["password"] = hash_password(update_data["password"])

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user
