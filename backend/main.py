from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from middleware.auth_middleware import AuthMiddleware
from routers import (
    admin_courses,
    admin_lectures,
    admin_upload,
    admin_users,
    admin_video_processing,
    auth,
    users,
    video_streaming,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # フロントエンドのURLを許可
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(AuthMiddleware)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(admin_upload.router)
app.include_router(admin_users.router)
app.include_router(admin_courses.router)
app.include_router(admin_lectures.router)
app.include_router(admin_video_processing.router)
app.include_router(video_streaming.router)
