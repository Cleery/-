from typing import Annotated, Dict, List, Any

import mimetypes

from fastapi import BackgroundTasks, Depends, File, Form, Query, Request, Response, UploadFile, Body
from fastapi.responses import StreamingResponse

from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel
from module_admin.entity.vo.common_vo import (
    BackupRequestModel,
    RestoreRequestModel,
)
from module_admin.entity.vo.file_upload_vo import FileUploadQueryModel, FileUploadModel
from module_admin.service.common_service import CommonService
from utils.log_util import logger
from utils.page_util import PageResponseUtil
from utils.response_util import ResponseUtil
from sqlalchemy.ext.asyncio import AsyncSession
from config.snapshot_database import get_snapshot_db
from module_admin.dao.snapshot_dao import get_snapshots_by_model
from module_admin.entity.vo.snapshot_vo import SnapshotQueryModel, SnapshotModel

# 公开的通用路由（不做鉴权校验）
common_public_controller = APIRouterPro(prefix='/common', order_num=15, tags=['通用模块-公开'])

# 需要鉴权的通用路由
common_controller = APIRouterPro(prefix='/common', order_num=16, tags=['通用模块'], dependencies=[PreAuthDependency()])

# 文件上传接口：无需任何验证，直接上传即可使用
@common_public_controller.post(
    '/upload',
    summary='模型或模型快照文件上传接口（公开）',
    description='用于上传文件',
    response_model=DataResponseModel[Dict[str, Any]],
)
async def common_upload(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    remark: Annotated[str | None, Form()] = None,
) -> Response:
    """文件上传接口"""
    upload_result = await CommonService.upload_service(request, file, remark)
    logger.info('文件上传成功')

    return ResponseUtil.success(data=upload_result.result)

#前端调用这个接口
@common_controller.get(
    '/download',
    summary='模型或模型快照文件下载接口',
    description='用于下载下载目录中的文件',
    response_class=StreamingResponse,
    responses={
        200: {
            'description': '流式返回文件',
            'content': {
                'application/octet-stream': {},
            },
        }
    },
)
async def common_download(
    request: Request,
    background_tasks: BackgroundTasks,
    file_name: Annotated[str, Query(alias='fileName')],
    delete: Annotated[bool, Query()],
) -> Response:
    """文件下载接口"""
    download_result = await CommonService.download_services(background_tasks, file_name, delete)
   
    logger.info(f'文件下载: {download_result.message}')

    return ResponseUtil.streaming(data=download_result.result)


# @common_controller.get(
#     '/download/resource',
#     summary='通用资源文件下载接口',
#     description='用于下载上传目录中的资源文件',
#     response_class=StreamingResponse,
#     responses={
#         200: {
#             'description': '流式返回文件',
#             'content': {
#                 'application/octet-stream': {},
#             },
#         }
#     },
# )
# async def common_download_resource(request: Request, resource: Annotated[str, Query()]) -> Response:
#     """通用资源文件下载接口"""
#     download_resource_result = await CommonService.download_resource_services(resource)
#     logger.info(f'资源下载: {download_resource_result.message}')

#     return ResponseUtil.streaming(data=download_resource_result.result)


# @common_controller.get(
#     '/listFilePaths',
#     summary='获取文件路径列表接口',
#     description='用于获取指定目录下的文件和子目录列表',
#     response_model=DataResponseModel[List[Dict[str, Any]]],
# )
# async def list_file_paths(
#     request: Request,
#     directory: Annotated[str, Query(alias='directory', description='目录路径，可选，默认为上传根目录')] = None
# ) -> Response:
#     """获取文件路径列表接口"""
#     file_list_result = await CommonService.list_file_paths_service(directory)
#     logger.info(f'文件列表查询: {file_list_result.message}')

#     return ResponseUtil.success(data=file_list_result.result)


@common_controller.post(
    '/backup/create',
    summary='创建文件备份接口',
    description='用于创建文件备份，支持选择性备份指定文件或目录',
    response_model=DataResponseModel[Dict[str, Any]],
)
async def create_backup(
    request: Request,
    backup_request: Annotated[BackupRequestModel, Body()],
) -> Response:
    """创建文件备份接口"""
    backup_result = await CommonService.create_backup_service(backup_request)
    logger.info(f'备份创建: {backup_result.message}')

    return ResponseUtil.success(data=backup_result.result)


@common_controller.get(
    '/backup/list',
    summary='获取备份列表接口',
    description='用于获取所有备份版本的列表',
    response_model=DataResponseModel[List[Dict[str, Any]]],
)
async def get_backup_list(
    request: Request,
) -> Response:
    """获取备份列表接口"""
    backup_list_result = await CommonService.get_backup_list_service()
    logger.info(f'备份列表查询: {backup_list_result.message}')

    return ResponseUtil.success(data=backup_list_result.result)


@common_controller.get(
    '/backup/detail',
    summary='获取备份详情接口',
    description='用于获取指定备份的详细信息',
    response_model=DataResponseModel[Dict[str, Any]],
)
async def get_backup_detail(
    request: Request,
    backup_id: Annotated[str, Query(alias='backupId', description='备份ID')],
) -> Response:
    """获取备份详情接口"""
    backup_detail_result = await CommonService.get_backup_detail_service(backup_id)
    logger.info(f'备份详情查询: {backup_detail_result.message}')

    return ResponseUtil.success(data=backup_detail_result.result)


@common_controller.post(
    '/backup/restore',
    summary='恢复文件接口',
    description='用于从指定备份版本恢复文件到目标位置',
    response_model=DataResponseModel[Dict[str, Any]],
)
async def restore_files(
    request: Request,
    restore_request: Annotated[RestoreRequestModel, Body()],
) -> Response:
    """恢复文件接口"""
    restore_result = await CommonService.restore_files_service(restore_request)
    logger.info(f'文件恢复: {restore_result.message}')

    return ResponseUtil.success(data=restore_result.result)


@common_controller.delete(
    '/backup/delete',
    summary='删除备份接口',
    description='用于删除指定的备份版本',
    response_model=DataResponseModel[None],
)
async def delete_backup(
    request: Request,
    backup_id: Annotated[str, Query(alias='backupId', description='备份ID')],
) -> Response:
    """删除备份接口"""
    delete_result = await CommonService.delete_backup_service(backup_id)
    logger.info(f'备份删除: {delete_result.message}')

    return ResponseUtil.success()


@common_controller.get(
    '/listFilePaths',
    summary='获取文件上传记录列表接口',
    description='用于获取文件上传记录列表，支持分页和条件查询',
    response_model=PageResponseModel[FileUploadModel],
)
async def get_file_upload_list(
    request: Request,
    file_upload_query: FileUploadQueryModel = Depends(),
    page_query=Depends(PageResponseUtil.depend_page_query),
) -> Response:
    """获取文件上传记录列表接口"""
    # 构建查询条件
    query_object = {
        'directory': file_upload_query.directory,
        'original_filename': file_upload_query.original_filename,
        'file_extension': file_upload_query.file_extension,
        'upload_user': file_upload_query.upload_user,
        'begin_time': file_upload_query.begin_time,
        'end_time': file_upload_query.end_time,
        'file_type': file_upload_query.file_type,
        
    }
    
    file_upload_list_result = await CommonService.get_file_upload_list_service(query_object, page_query)
    logger.info(f'文件上传记录列表查询: {file_upload_list_result.message}')

    return ResponseUtil.success(data=file_upload_list_result.result)


@common_controller.get(
    '/fileUpload/detail',
    summary='获取文件上传记录详情接口',
    description='用于获取指定文件上传记录的详细信息',
    response_model=DataResponseModel[FileUploadModel],
)
async def get_file_upload_detail(
    request: Request,
    file_id: Annotated[int, Query(alias='fileId', description='文件ID')],
) -> Response:
    """获取文件上传记录详情接口"""
    file_upload_detail_result = await CommonService.get_file_upload_detail_service(file_id)
    logger.info(f'文件上传记录详情查询: {file_upload_detail_result.message}')

    return ResponseUtil.success(data=file_upload_detail_result.result)


@common_controller.get(
    '/model/snapshots',
    summary='获取模型快照列表接口',
    description='用于获取指定模型的快照图片列表（来自快照数据库）',
    response_model=PageResponseModel[SnapshotModel],
)
async def get_model_snapshots(
    request: Request,
    model_id: Annotated[int, Query(alias='modelId', description='模型ID')],
    page: Annotated[int, Query()] = 1,
    size: Annotated[int, Query()] = 20,
    db: AsyncSession = Depends(get_snapshot_db),
) -> Response:
    """获取模型快照列表接口（图片）

    注意：快照数据来源于单独的快照数据库，表名/字段请与 `snapshot_dao` 中的 SQL 保持一致。
    """
    # 分页计算
    try:
        page_num = max(1, int(page))
    except Exception:
        page_num = 1
    try:
        page_size = max(1, int(size))
    except Exception:
        page_size = 20

    offset = (page_num - 1) * page_size

    snapshot_result = await get_snapshots_by_model(db, model_id, offset, page_size)
    rows = snapshot_result.get('rows', [])
    total = int(snapshot_result.get('total', 0))
    has_next = (page_num * page_size) < total

    return ResponseUtil.success(rows=rows, dict_content={'pageNum': page_num, 'pageSize': page_size, 'total': total, 'hasNext': has_next})


# @common_controller.delete(
#     '/fileUpload/delete',
#     summary='删除文件上传记录接口',
#     description='用于删除指定的文件上传记录，可选择是否同时删除物理文件',
#     response_model=DataResponseModel[None],
# )
# async def delete_file_upload(
#     request: Request,
#     file_id: Annotated[int, Query(alias='fileId', description='文件ID')],
#     delete_physical: Annotated[bool, Query(alias='deletePhysical', description='是否删除物理文件')] = False,
# ) -> Response:
#     """删除文件上传记录接口"""
#     delete_result = await CommonService.delete_file_upload_service(file_id, delete_physical)
#     logger.info(f'文件上传记录删除: {delete_result.message}')

#     return ResponseUtil.success()


# @common_controller.delete(
#     '/fileUpload/batchDelete',
#     summary='批量删除文件上传记录接口',
#     description='用于批量删除文件上传记录，可选择是否同时删除物理文件',
#     response_model=DataResponseModel[None],
# )
# async def batch_delete_file_upload(
#     request: Request,
#     file_ids: Annotated[str, Query(alias='fileIds', description='文件ID列表，逗号分隔')],
#     delete_physical: Annotated[bool, Query(alias='deletePhysical', description='是否删除物理文件')] = False,
# ) -> Response:
#     """批量删除文件上传记录接口"""
#     # 将逗号分隔的字符串转换为整数列表
#     file_id_list = [int(fid.strip()) for fid in file_ids.split(',') if fid.strip()]
    
#     delete_result = await CommonService.batch_delete_file_upload_service(file_id_list, delete_physical)
#     logger.info(f'批量删除文件上传记录: {delete_result.message}')

#     return ResponseUtil.success()
