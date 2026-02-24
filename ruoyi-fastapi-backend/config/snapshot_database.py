from collections.abc import AsyncGenerator
import os
from urllib.parse import quote_plus

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from config.env import DataBaseConfig
from utils.log_util import logger


# 优先使用环境变量 SNAPSHOT_DATABASE_URL
SNAPSHOT_DATABASE_URL = os.getenv('SNAPSHOT_DATABASE_URL')
if not SNAPSHOT_DATABASE_URL:
    # 回退到主数据库配置（如果没有单独配置）
    SNAPSHOT_DATABASE_URL = (
        f'mysql+asyncmy://{DataBaseConfig.db_username}:{quote_plus(DataBaseConfig.db_password)}@'
        f'{DataBaseConfig.db_host}:{DataBaseConfig.db_port}/{DataBaseConfig.db_database}'
    )

snapshot_engine = create_async_engine(
    SNAPSHOT_DATABASE_URL,
    echo=False,
)
SnapshotSessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=snapshot_engine)


async def get_snapshot_db() -> AsyncGenerator[AsyncSession, None]:
    """依赖注入：为访问快照数据库提供 AsyncSession"""
    async with SnapshotSessionLocal() as session:
        yield session
