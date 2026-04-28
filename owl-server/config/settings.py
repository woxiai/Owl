"""应用配置管理 — 基于 pydantic-settings 读取环境变量 / .env 文件"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class DatabaseSettings(BaseSettings):
    """数据库配置"""
    db_host: str = Field("localhost", alias="DB_HOST")
    db_port: int = Field(5432, alias="DB_PORT")
    db_name: str = Field("owl_fund", alias="DB_NAME")
    db_user: str = Field("postgres", alias="DB_USER")
    db_password: str = Field("postgres", alias="DB_PASSWORD")
    db_echo: bool = Field(False, alias="DB_ECHO")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @property
    def sync_database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


class RedisSettings(BaseSettings):
    """Redis 配置"""
    redis_host: str = Field("localhost", alias="REDIS_HOST")
    redis_port: int = Field(6379, alias="REDIS_PORT")
    redis_password: str = Field("", alias="REDIS_PASSWORD")
    redis_db: int = Field(0, alias="REDIS_DB")

    @property
    def redis_url(self) -> str:
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"


class JWTSettings(BaseSettings):
    """JWT 配置"""
    jwt_secret_key: str = Field("owl-fund-secret-key-change-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field("HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(120, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(30, alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS")


class CollectorSettings(BaseSettings):
    """采集服务配置"""
    collector_cron: str = Field("30 15 * * 1-5", alias="COLLECTOR_CRON")  # 工作日 15:30
    collector_timeout: int = Field(30, alias="COLLECTOR_TIMEOUT")  # 秒
    collector_max_retries: int = Field(3, alias="COLLECTOR_MAX_RETRIES")
    collector_retry_delay: int = Field(5, alias="COLLECTOR_RETRY_DELAY")  # 秒
    collector_batch_size: int = Field(50, alias="COLLECTOR_BATCH_SIZE")
    collector_source_priority: str = Field("eastmoney,tiantian,sina,akshare", alias="COLLECTOR_SOURCE_PRIORITY")


class BacktestSettings(BaseSettings):
    """回测配置"""
    backtest_timeout: int = Field(300, alias="BACKTEST_TIMEOUT")  # 秒
    backtest_max_data_years: int = Field(20, alias="BACKTEST_MAX_DATA_YEARS")
    sandbox_max_cpu_time: int = Field(60, alias="SANDBOX_MAX_CPU_TIME")  # 秒
    sandbox_max_memory_mb: int = Field(512, alias="SANDBOX_MAX_MEMORY_MB")


class EmailSettings(BaseSettings):
    """邮件推送配置"""
    smtp_host: str = Field("", alias="SMTP_HOST")
    smtp_port: int = Field(465, alias="SMTP_PORT")
    smtp_user: str = Field("", alias="SMTP_USER")
    smtp_password: str = Field("", alias="SMTP_PASSWORD")
    smtp_use_tls: bool = Field(True, alias="SMTP_USE_TLS")


class AppSettings(BaseSettings):
    """应用总配置"""
    app_name: str = Field("Owl Fund NAV System", alias="APP_NAME")
    app_version: str = Field("1.0.0", alias="APP_VERSION")
    debug: bool = Field(False, alias="DEBUG")
    cors_origins: str = Field("http://localhost:5173,http://localhost:3000", alias="CORS_ORIGINS")

    # 子配置
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    jwt: JWTSettings = JWTSettings()
    collector: CollectorSettings = CollectorSettings()
    backtest: BacktestSettings = BacktestSettings()
    email: EmailSettings = EmailSettings()

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = AppSettings()
