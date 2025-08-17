from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_host: str
    db_port: int
    database_url: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: str
    default_password: str

    class Config:
        env_file = ".env"


settings = Settings()
