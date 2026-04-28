"""认证相关 Pydantic 模型"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=6, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, pattern=r"^\d{11}$")
    nickname: Optional[str] = Field(None, max_length=50)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserBriefResponse"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserBriefResponse(BaseModel):
    id: int
    username: str
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str
    theme_preference: str = "system"
    rise_fall_mode: str = "cn"


class UserUpdateRequest(BaseModel):
    nickname: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    theme_preference: Optional[str] = Field(None, pattern=r"^(light|dark|system)$")
    rise_fall_mode: Optional[str] = Field(None, pattern=r"^(cn|intl)$")


class PasswordChangeRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6, max_length=100)
