"""JWT 认证与密码加密工具"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config.settings import settings
from utils.database import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    """对密码进行 bcrypt 哈希"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校验明文密码与哈希是否匹配"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建 JWT Access Token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        or timedelta(minutes=settings.jwt.jwt_access_token_expire_minutes)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.jwt.jwt_secret_key, algorithm=settings.jwt.jwt_algorithm)


def create_refresh_token(data: dict) -> str:
    """创建 JWT Refresh Token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.jwt.jwt_refresh_token_expire_days)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.jwt.jwt_secret_key, algorithm=settings.jwt.jwt_algorithm)


def decode_token(token: str) -> dict:
    """解码并验证 JWT Token，失败抛出异常"""
    try:
        payload = jwt.decode(token, settings.jwt.jwt_secret_key, algorithms=[settings.jwt.jwt_algorithm])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效或过期的认证凭证",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    """FastAPI 依赖注入：获取当前认证用户"""
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的 Token 类型")
    user_id: Optional[int] = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的认证凭证")

    from models.user import User
    result = await db.execute(select(User).where(User.id == int(user_id), User.is_deleted == 0))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")
    return user


async def get_current_user_id(user=Depends(get_current_user)) -> int:
    """获取当前用户 ID"""
    return user.id


def encrypt_phone(phone: str) -> str:
    """手机号简单加密（可替换为更安全的对称加密）"""
    key = settings.jwt.jwt_secret_key
    result = []
    for i, ch in enumerate(phone):
        result.append(chr(ord(ch) ^ ord(key[i % len(key)])))
    return "".join(result).encode("utf-8").hex()


def decrypt_phone(encrypted: str) -> str:
    """手机号解密"""
    key = settings.jwt.jwt_secret_key
    decoded = bytes.fromhex(encrypted).decode("utf-8")
    result = []
    for i, ch in enumerate(decoded):
        result.append(chr(ord(ch) ^ ord(key[i % len(key)])))
    return "".join(result)
