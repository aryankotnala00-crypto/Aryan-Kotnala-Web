from typing import Annotated
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

ObjId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{24}$")]


class Strict(BaseModel):
    # Unknown fields are rejected, so clients cannot smuggle in extra keys (e.g. {"plan": "pro"}).
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RegisterIn(Strict):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(Strict):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ChatIn(Strict):
    conversation_id: ObjId | None = None
    message: str = Field(min_length=1, max_length=4000)
    url: str | None = Field(default=None, max_length=2048)  # optional page to use as context (SSRF-guarded)
    premium: bool = False
