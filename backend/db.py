from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from config import settings


# データベース接続（接続プール設定付き）
engine = create_engine(
    settings.database_url,
    pool_size=10,  # 常時保持する接続数
    max_overflow=20,  # pool_size超過時の追加接続数上限
    pool_recycle=3600,  # 接続を1時間でリサイクル（MySQL wait_timeout対策）
    pool_pre_ping=True,  # 接続が有効か事前確認（切断済み接続の自動回復）
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
