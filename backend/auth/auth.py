from datetime import datetime, timedelta
from jose import JWTError, jwt, ExpiredSignatureError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from .hash import verify_password
from config import settings
from sqlalchemy.orm import Session
from models.user import Role, User
from crud.user_crud import get_user_by_username
from db import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def authenticate_user(username: str, password: str, db: Session) -> User | bool:
    user = get_user_by_username(db, username)
    if not user or not verify_password(password, user.password):
        return False
    return user


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=60)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.secret_key, algorithm=settings.algorithm
    )
    return encoded_jwt


def get_current_user_from_token(token: str, db: Session) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        username: str = payload.get("sub")

        if username is None:
            raise credentials_exception

        user = get_user_by_username(db, username)
        if user is None:
            raise credentials_exception

        return user

    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except JWTError as e:
        raise credentials_exception


# FastAPI ルート用（Depends用）としては引き続きこちらを使用
def get_current_user(token: str = Depends(oauth2_scheme), db=Depends(get_db)):
    return get_current_user_from_token(token, db)


def require_admin(user: User = Depends(get_current_user)):
    if user.role != Role.admin.value:
        raise HTTPException(status_code=403, detail="Admins only")
    return user
