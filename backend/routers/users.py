from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db import get_db
from models.user import User, UserResponse, ProfileUpdate, ProfileUpdateResponse
from auth.auth import get_current_user
from auth.hash import hash_password, verify_password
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
@router.put("/me", response_model=ProfileUpdateResponse)
def update_my_user(
    user_update: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db_user = resolve_key(db, User, User.user_key, current_user.user_key)

    update_data = user_update.model_dump(exclude_unset=True)

    # パスワード更新時は現在のパスワードを検証する
    if "password" in update_data:
        current_password = update_data.pop("current_password", None)
        if not current_password:
            return ProfileUpdateResponse(
                **ProfileUpdateResponse.model_validate(db_user).model_dump(
                    exclude={"password_error"}
                ),
                password_error="現在のパスワードが必要です",
            )
        if not verify_password(current_password, db_user.password):
            return ProfileUpdateResponse(
                **ProfileUpdateResponse.model_validate(db_user).model_dump(
                    exclude={"password_error"}
                ),
                password_error="現在のパスワードが正しくありません",
            )
        update_data["password"] = hash_password(update_data["password"]).decode("utf-8")
    else:
        # パスワード更新がない場合はcurrent_passwordを削除
        update_data.pop("current_password", None)

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return ProfileUpdateResponse.model_validate(db_user)
