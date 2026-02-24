from collections.abc import Sequence
from datetime import datetime
from typing import Optional

from sqlalchemy import and_, delete, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.file_upload_do import SysFileUpload
from utils.page_util import PageUtil


class FileUploadDao:
    """
    文件上传记录数据库操作层
    """

    @classmethod
    async def add_file_upload_dao(cls, db: AsyncSession, file_upload: SysFileUpload) -> None:
        """
        新增文件上传记录

        :param db: orm对象
        :param file_upload: 文件上传记录对象
        :return: None
        """
        db.add(file_upload)
        await db.flush()

    @classmethod
    async def get_file_upload_by_id(cls, db: AsyncSession, file_id: int) -> SysFileUpload | None:
        """
        根据文件ID获取文件上传记录

        :param db: orm对象
        :param file_id: 文件ID
        :return: 文件上传记录对象
        """
        query_file_upload = (
            (await db.execute(select(SysFileUpload).where(SysFileUpload.file_id == file_id))).scalars().first()
        )

        return query_file_upload

    @classmethod
    async def get_file_upload_list(cls, db: AsyncSession, limit: int = 100) -> Sequence[SysFileUpload]:
        """
        获取文件上传记录列表

        :param db: orm对象
        :param limit: 限制返回数量
        :return: 文件上传记录列表
        """
        query_file_upload_list = (
            (
                await db.execute(
                    select(SysFileUpload).order_by(desc(SysFileUpload.create_time)).limit(limit).distinct()
                )
            )
            .scalars()
            .all()
        )

        return query_file_upload_list

    @classmethod
    async def get_file_upload_list_with_page(
        cls,
        db: AsyncSession,
        query_object: dict,
        page_object: PageModel,
    ) -> tuple[Sequence[SysFileUpload], int]:
        """
        根据查询条件分页获取文件上传记录列表

        :param db: orm对象
        :param query_object: 查询条件对象
        :param page_object: 分页对象
        :return: 文件上传记录列表和总数
        """
        query = select(SysFileUpload)
        
        # 构建查询条件
        conditions = []
        
        # 按目录搜索（支持模糊匹配）
        if query_object.get('directory'):
            conditions.append(SysFileUpload.file_path.like(f"%{query_object.get('directory')}%"))
        
        # 按原始文件名搜索
        if query_object.get('original_filename'):
            conditions.append(SysFileUpload.original_filename.like(f"%{query_object.get('original_filename')}%"))
        
        # 按文件扩展名搜索
        if query_object.get('file_extension'):
            conditions.append(SysFileUpload.file_extension == query_object.get('file_extension'))
        
        # 按上传用户搜索
        if query_object.get('upload_user'):
            conditions.append(SysFileUpload.upload_user == query_object.get('upload_user'))
        
        # 按时间范围搜索
        if query_object.get('begin_time') and query_object.get('end_time'):
            conditions.append(
                and_(
                    func.date(SysFileUpload.create_time) >= query_object.get('begin_time'),
                    func.date(SysFileUpload.create_time) <= query_object.get('end_time'),
                )
            )

        # 按文件类型（模型文件 / 模型快照）搜索
        # 这里依赖物理路径中包含 "model_files" 或 "model_snapshots" 目录名
        file_type = query_object.get('file_type')
        if file_type == 'model':
            conditions.append(SysFileUpload.file_path.like('%/model_files/%'))
        elif file_type == 'snapshot':
            conditions.append(SysFileUpload.file_path.like('%/model_snapshots/%'))
        
        if conditions:
            query = query.where(and_(*conditions))
        
        # 查询总数
        total_result = await db.execute(select(func.count()).select_from(query.alias()))
        total = total_result.scalar()
        
        # 分页查询（使用 offset/limit 而非错误的 PageUtil 调用）
        query = query.order_by(desc(SysFileUpload.create_time)).distinct()
        page_query = query.offset((page_object.page_num - 1) * page_object.page_size).limit(
            page_object.page_size
        )
        result = await db.execute(page_query)
        file_upload_list = result.scalars().all()
        
        return file_upload_list, total

    @classmethod
    async def delete_file_upload_dao(cls, db: AsyncSession, file_id: int) -> None:
        """
        删除文件上传记录

        :param db: orm对象
        :param file_id: 文件ID
        :return: None
        """
        await db.execute(delete(SysFileUpload).where(SysFileUpload.file_id == file_id))
        await db.flush()
    
    @classmethod
    async def batch_delete_file_upload_dao(cls, db: AsyncSession, file_ids: list[int]) -> None:
        """
        批量删除文件上传记录

        :param db: orm对象
        :param file_ids: 文件ID列表
        :return: None
        """
        await db.execute(delete(SysFileUpload).where(SysFileUpload.file_id.in_(file_ids)))
        await db.flush()
