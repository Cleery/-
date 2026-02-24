from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FileUploadQueryModel(BaseModel):
    """
    文件上传记录查询模型
    """
    model_config = ConfigDict(from_attributes=True)

    directory: Optional[str] = Field(default=None, description='目录路径，支持模糊查询')
    original_filename: Optional[str] = Field(default=None, description='原始文件名，支持模糊查询')
    file_extension: Optional[str] = Field(default=None, description='文件扩展名')
    upload_user: Optional[str] = Field(default=None, description='上传用户')
    begin_time: Optional[str] = Field(default=None, description='开始时间')
    end_time: Optional[str] = Field(default=None, description='结束时间')
    file_type: Optional[str] = Field(default=None, description='文件类型：model（模型文件）或 snapshot（模型快照）')


class FileUploadModel(BaseModel):
    """
    文件上传记录返回模型
    """
    model_config = ConfigDict(from_attributes=True)

    file_id: int = Field(description='文件ID')
    original_filename: str = Field(description='原始文件名')
    stored_filename: str = Field(description='存储文件名')
    file_path: str = Field(description='文件存储路径')
    file_url: str = Field(description='文件访问URL')
    file_size: Optional[int] = Field(default=None, description='文件大小(字节)')
    file_extension: Optional[str] = Field(default=None, description='文件扩展名')
    upload_ip: Optional[str] = Field(default=None, description='上传IP')
    upload_user: Optional[str] = Field(default=None, description='上传用户')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    remark: Optional[str] = Field(default=None, description='备注')
