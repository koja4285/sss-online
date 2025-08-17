from sqlalchemy.orm import Session
from models.video import Video
from schemas.video import VideoCreate


def create_video(db: Session, video: VideoCreate):
    db_video = Video(**video.dict())
    db.add(db_video)
    db.commit()
    db.refresh(db_video)
    return db_video


def get_video(db: Session, video_id: int):
    return db.query(Video).filter(Video.id == video_id).first()


def get_videos(db: Session, skip: int = 0, limit: int = 10):
    return db.query(Video).offset(skip).limit(limit).all()


def update_video(db: Session, video_id: int, updated: VideoCreate):
    video = db.query(Video).filter(Video.id == video_id).first()
    if video:
        for key, value in updated.dict().items():
            setattr(video, key, value)
        db.commit()
    return video


def delete_video(db: Session, video_id: int):
    video = db.query(Video).filter(Video.id == video_id).first()
    if video:
        db.delete(video)
        db.commit()
    return video
