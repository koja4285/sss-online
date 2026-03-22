from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from auth.auth import get_current_user_from_token, require_admin
from auth.hash import hash_password
from config import settings
from crud.key_utils import resolve_key
from models.user import Role, UserCreate, UserUpdate, User, UserResponse
from db import get_db
from fastapi.security import OAuth2PasswordBearer

router = APIRouter(prefix="/admin/users", tags=["Admin Users"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


@router.get("", response_model=list[UserResponse], response_model_by_alias=True)
def get_all_users(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    current_user = get_current_user_from_token(token, db)

    if current_user.role != Role.admin.value:
        raise HTTPException(status_code=403, detail="Admins only")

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
        password=hash_password(settings.default_password),
        real_name=user.real_name,
        role=user.role,
        school=user.school,
        grade=user.grade,
        email=user.email,
    )
    db.add(db_user)
    db.commit()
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

    update_data = user_update.dict(exclude_unset=True)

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
