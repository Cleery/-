from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SnapshotQueryModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model_id: int = Field(description='模型ID')
    page: int = Field(default=1, description='页码')
    size: int = Field(default=20, description='每页数量')


class SnapshotModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description='快照ID')
    url: str = Field(description='图片访问URL')
    name: Optional[str] = Field(default=None, description='名称')
    created_at: Optional[datetime] = Field(default=None, description='创建时间')
