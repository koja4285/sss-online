from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from auth.auth import require_admin
from auth.hash import hash_password
from config import settings
from crud.key_utils import resolve_key
from models.user import UserCreate, UserUpdate, User, UserResponse
from db import get_db

router = APIRouter(prefix="/admin/users", tags=["Admin Users"])


@router.get("", response_model=list[UserResponse], response_model_by_alias=True)
def get_all_users(db: Session = Depends(get_db), admin: dict = Depends(require_admin)):
    users = db.query(User).all()
    return users


@router.get("/{user_key}", response_model=UserResponse, response_model_by_alias=True)
def read_user_by_id(
    user_key: str, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_user = resolve_key(db, User, User.user_key, user_key)
    return db_user


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_user = User(
        username=user.username,
        password=hash_password(
            user.password if user.password else settings.default_password
        ),
        real_name=user.real_name,
        role=user.role,
        school=user.school,
        grade=user.grade,
        email=user.email,
    )
    db.add(db_user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ユーザー名は既に使用されています",
        )
    db.refresh(db_user)
    return db_user


@router.put("/{user_key}", response_model=UserResponse)
def update_user(
    user_key: str,
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    admin: dict = Depends(require_admin),
):
    db_user = resolve_key(db, User, User.user_key, user_key)

    update_data = user_update.model_dump(exclude_unset=True)

    if "password" in update_data:
        update_data["password"] = hash_password(update_data["password"])

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user


@router.delete("/{user_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_key: str, db: Session = Depends(get_db), admin: dict = Depends(require_admin)
):
    db_user = resolve_key(db, User, User.user_key, user_key)

    db.delete(db_user)
    db.commit()
