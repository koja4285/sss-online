from fastapi import APIRouter, Depends, HTTPException
from datetime import timedelta

from fastapi.security import OAuth2PasswordBearer
from auth.auth import authenticate_user, create_access_token
from models.auth import LoginRequest
from db import get_db

router = APIRouter()


@router.post("/login")
def login(request: LoginRequest, db=Depends(get_db)):
    user = authenticate_user(request.username, request.password, db)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    access_token = create_access_token(
        data={"sub": user.username, "role": user.role},
        expires_delta=timedelta(minutes=30),
    )
    return {"accessToken": access_token, "tokenType": "bearer"}
