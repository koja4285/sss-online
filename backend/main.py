from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from middleware.auth_middleware import AuthMiddleware
from config import settings
from logging_config import setup_logging
from routers import (
    admin_courses,
    admin_lectures,
    admin_upload,
    admin_users,
    admin_video_processing,
    auth,
    health,
    student_courses,
    student_lectures,
    users,
    video_streaming,
)

setup_logging(settings.log_level)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(AuthMiddleware)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(admin_upload.router)
app.include_router(admin_users.router)
app.include_router(admin_courses.router)
app.include_router(admin_lectures.router)
app.include_router(admin_video_processing.router)
app.include_router(video_streaming.router)
app.include_router(video_streaming.local_stream_router)
app.include_router(student_lectures.router)
app.include_router(student_courses.router)
