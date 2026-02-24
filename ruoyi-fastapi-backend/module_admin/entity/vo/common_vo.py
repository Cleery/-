from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass
class UploadResponseModel:
    """
    上传响应模型（dataclass，用于文件相关操作）
    """

    file_name: Optional[str] = None
    new_file_name: Optional[str] = None
    original_filename: Optional[str] = None
    url: Optional[str] = None


@dataclass
class BackupRequestModel:
    """
    备份请求模型（dataclass）
    """

    file_paths: List[str]
    backup_name: Optional[str] = None
    description: Optional[str] = None


@dataclass
class BackupInfoModel:
    """
    备份信息模型（dataclass）
    """

    backup_id: str
    backup_name: Optional[str]
    description: Optional[str]
    create_time: datetime
    file_count: int
    total_size: int
    backup_path: str


@dataclass
class BackupFileInfoModel:
    """
    备份文件信息模型（dataclass）
    """

    original_path: str
    backup_path: str
    file_size: int
    file_name: str


@dataclass
class RestoreRequestModel:
    """
    恢复请求模型（dataclass）
    """

    backup_id: str
    target_directory: Optional[str] = None
    selected_files: Optional[List[str]] = None


@dataclass
class BackupResponseModel:
    """
    备份响应模型（dataclass）
    """

    backup_id: str
    backup_path: str
    file_count: int
    total_size: int


@dataclass
class RestoreResponseModel:
    """
    恢复响应模型（dataclass）
    """

    restored_files: List[str]
    target_directory: str
    file_count: int
