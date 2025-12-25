from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_host: str
    db_port: int
    database_url: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: str
    default_password: str

    # AWS Configuration
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    aws_s3_bucket_name: str = ""
    s3_video_prefix: str = "videos"

    class Config:
        env_file = ".env"
        extra = "allow"  # 追加のフィールドを許可


settings = Settings()
