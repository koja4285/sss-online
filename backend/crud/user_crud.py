from sqlalchemy.orm import Session
from models.user import User  # モデルのパスに応じて調整


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()
