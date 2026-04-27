from fastapi_camelcase import CamelModel
from pydantic import BaseModel


class LoginRequest(CamelModel):
    username: str
    password: str
    keep_logged_in: bool
