from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, String

from config.database import Base


class SysFileUpload(Base):
    """
    文件上传记录表
    """

    __tablename__ = 'sys_file_upload'
    __table_args__ = {'comment': '文件上传记录表'}

    file_id = Column(BigInteger, primary_key=True, nullable=False, autoincrement=True, comment='文件ID')
    original_filename = Column(String(255), nullable=False, comment='原始文件名')
    stored_filename = Column(String(255), nullable=False, comment='存储文件名')
    file_path = Column(String(500), nullable=False, comment='文件存储路径')
    file_url = Column(String(500), nullable=False, comment='文件访问URL')
    file_size = Column(BigInteger, nullable=True, comment='文件大小(字节)')
    file_extension = Column(String(50), nullable=True, comment='文件扩展名')
    upload_ip = Column(String(128), nullable=True, server_default="''", comment='上传IP')
    upload_user = Column(String(64), nullable=True, server_default="''", comment='上传用户')
    create_time = Column(DateTime, nullable=True, comment='创建时间', default=datetime.now())
    remark = Column(String(500), nullable=True, comment='备注')
