"""认证接口 — 注册、登录、刷新Token"""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from utils.database import get_db
from utils.security import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, decode_token, get_current_user, encrypt_phone,
)
from models.user import User
from schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse, RefreshRequest,
    UserBriefResponse, UserUpdateRequest, PasswordChangeRequest,
)

router = APIRouter(prefix="/api/auth", tags=["认证"])


def _build_token_response(user: User) -> dict:
    """构建 Token 响应"""
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return {
        "code": 0,
        "msg": "ok",
        "data": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": 7200,
            "user": UserBriefResponse(
                id=user.id,
                username=user.username,
                nickname=user.nickname,
                avatar_url=user.avatar_url,
                role=user.role,
                theme_preference=user.theme_preference,
                rise_fall_mode=user.rise_fall_mode,
            ).model_dump(),
        },
    }


@router.post("/register")
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    # 检查用户名是否已存在
    result = await db.execute(select(User).where(User.username == req.username, User.is_deleted == 0))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名已存在")

    # 检查邮箱
    if req.email:
        result = await db.execute(select(User).where(User.email == req.email, User.is_deleted == 0))
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="邮箱已注册")

    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        email=req.email,
        phone=encrypt_phone(req.phone) if req.phone else None,
        nickname=req.nickname or req.username,
    )
    db.add(user)
    await db.flush()

    return _build_token_response(user)


@router.post("/login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    result = await db.execute(select(User).where(User.username == req.username, User.is_deleted == 0))
    user = result.scalar_one_or_none()

    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if user.status != "active":
        raise HTTPException(status_code=403, detail="账号已被禁用")

    # 更新登录信息
    user.last_login_at = datetime.now(timezone.utc)
    await db.flush()

    return _build_token_response(user)


@router.post("/refresh")
async def refresh_token(req: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """刷新 Token"""
    try:
        payload = decode_token(req.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="无效的 Refresh Token")

        user_id = payload.get("sub")

        # 验证用户是否仍存在且有效
        result = await db.execute(select(User).where(User.id == int(user_id), User.is_deleted == 0))
        user = result.scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=401, detail="用户不存在或已禁用")
        if user.status != "active":
            raise HTTPException(status_code=401, detail="账号已被禁用")

        access_token = create_access_token(data={"sub": user_id})
        refresh_token = create_refresh_token(data={"sub": user_id})

        return {
            "code": 0,
            "msg": "ok",
            "data": {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
                "expires_in": 7200,
            },
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Token 刷新失败")


@router.get("/me")
async def get_current_user_info(user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return {"code": 0, "msg": "ok", "data": user.to_dict()}


@router.put("/me")
async def update_current_user(
    req: UserUpdateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """更新当前用户信息"""
    if req.nickname is not None:
        user.nickname = req.nickname
    if req.email is not None:
        user.email = req.email
    if req.phone is not None:
        user.phone = encrypt_phone(req.phone)
    if req.theme_preference is not None:
        user.theme_preference = req.theme_preference
    if req.rise_fall_mode is not None:
        user.rise_fall_mode = req.rise_fall_mode

    await db.flush()
    return {"code": 0, "msg": "ok", "data": user.to_dict()}


@router.put("/me/password")
async def change_password(
    req: PasswordChangeRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """修改密码"""
    if not verify_password(req.old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="原密码错误")
    user.password_hash = hash_password(req.new_password)
    await db.flush()
    return {"code": 0, "msg": "ok", "data": None}
