"""用户模型"""

from datetime import datetime
from sqlalchemy import Column, BigInteger, String, DateTime, SmallInteger, Enum as SAEnum
from utils.database import Base


class User(Base):
    __tablename__ = "user"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=True, index=True)
    phone = Column(String(100), unique=True, nullable=True, comment="加密存储的手机号")
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(50), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    role = Column(SAEnum("user", "admin", name="user_role_enum"), nullable=False, default="user")
    status = Column(SAEnum("active", "disabled", name="user_status_enum"), nullable=False, default="active")
    last_login_at = Column(DateTime, nullable=True)
    last_login_ip = Column(String(45), nullable=True)
    theme_preference = Column(SAEnum("light", "dark", "system", name="theme_enum"), default="system")
    rise_fall_mode = Column(SAEnum("cn", "intl", name="rise_fall_enum"), default="cn")
    timezone = Column(String(50), default="Asia/Shanghai")
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "nickname": self.nickname,
            "avatar_url": self.avatar_url,
            "role": self.role,
            "status": self.status,
            "theme_preference": self.theme_preference,
            "rise_fall_mode": self.rise_fall_mode,
            "timezone": self.timezone,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
