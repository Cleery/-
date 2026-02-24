import json
import os
import shutil
from datetime import datetime

import aiofiles
from fastapi import BackgroundTasks, Request, UploadFile

from common.context import RequestContext
from common.vo import CrudResponseModel, FileInfoModel
from dataclasses import asdict
from config.env import UploadConfig
from config.get_db import get_db
from exceptions.exception import ServiceException
from module_admin.dao.file_upload_dao import FileUploadDao
from module_admin.entity.do.file_upload_do import SysFileUpload
from module_admin.entity.vo.common_vo import (
    BackupFileInfoModel,
    BackupInfoModel,
    BackupRequestModel,
    BackupResponseModel,
    RestoreRequestModel,
    RestoreResponseModel,
    UploadResponseModel,
)
from utils.log_util import logger
from utils.upload_util import UploadUtil


class CommonService:
    """
    通用模块服务层
    """

    @classmethod
    async def upload_service(cls, request: Request, file: UploadFile, remark: str | None = None) -> CrudResponseModel:
        """
        通用上传service

        :param request: Request对象
        :param file: 上传文件对象
        :return: 上传结果
        """
        if not UploadUtil.check_file_extension(file):
            raise ServiceException(message='文件类型不合法')

        # 获取文件扩展名（统一为小写，便于判断）
        file_extension = file.filename.rsplit(".")[-1].lower() if "." in file.filename else ""

        # 根据后缀判断是"模型文件"还是"模型快照"，从而决定存储目录
        # 这里约定：图片类后缀作为模型快照，其它作为模型文件
        snapshot_extensions = {"jpg", "jpeg", "png", "bmp", "gif", "webp"}
        is_snapshot_file = file_extension in snapshot_extensions

        # 日期子目录
        date_path = f'{datetime.now().strftime("%Y")}/{datetime.now().strftime("%m")}/{datetime.now().strftime("%d")}'
        # 顶层目录：模型文件目录 或 模型快照目录
        base_dir = "model_snapshots" if is_snapshot_file else "model_files"
        # 最终相对路径：model_files/2026/02/11 或 model_snapshots/2026/02/11
        relative_path = f'{base_dir}/{date_path}'

        dir_path = os.path.join(UploadConfig.UPLOAD_PATH, relative_path)
        try:
            os.makedirs(dir_path)
        except FileExistsError:
            pass

        filename = f'{file.filename.rsplit(".", 1)[0]}_{datetime.now().strftime("%Y%m%d%H%M%S")}{UploadConfig.UPLOAD_MACHINE}{UploadUtil.generate_random_number()}.{file.filename.rsplit(".")[-1]}'
        filepath = os.path.join(dir_path, filename)
        
        # 计算文件大小
        file_size = 0
        async with aiofiles.open(filepath, 'wb') as f:
            # 流式写出大型文件，这里的10代表10MB
            while True:
                chunk = await file.read(1024 * 1024 * 10)
                if not chunk:
                    break
                await f.write(chunk)
                file_size += len(chunk)
        
        # 获取客户端IP
        client_ip = request.client.host if request.client else ""
        
        # 获取当前用户
        upload_user = ""
        try:
            current_user = RequestContext.get_current_user()
            upload_user = current_user.user.user_name if current_user and current_user.user else ""
        except Exception:
            # 如果获取用户失败（如未登录），继续执行
            pass

        # 构造对外可访问的文件 URL
        # 优先使用配置中的 FILE_BASE_URL（例如设置为局域网地址 http://192.168.1.100:9099/dev-api）
        # 未配置时回退到请求本身的 base_url（可能是 localhost）
        base_url = (UploadConfig.FILE_BASE_URL or str(request.base_url)).rstrip('/')

        upload_res = UploadResponseModel(
            file_name=f'{UploadConfig.UPLOAD_PREFIX}/{relative_path}/{filename}',
            new_file_name=filename,
            original_filename=file.filename,
            url=f'{base_url}{UploadConfig.UPLOAD_PREFIX}/{relative_path}/{filename}',
        )

        # 保存文件上传记录到同一张表（主库），只是在物理目录上区分模型文件/快照
        async for db in get_db():
            try:
                file_upload_record = SysFileUpload(
                    original_filename=file.filename,
                    stored_filename=filename,
                    file_path=f'{UploadConfig.UPLOAD_PREFIX}/{relative_path}/{filename}',
                    file_url=upload_res.url,
                    file_size=file_size,
                    file_extension=file_extension,
                    upload_ip=client_ip,
                    upload_user=upload_user,
                    create_time=datetime.now(),
                    remark=remark,
                )
                await FileUploadDao.add_file_upload_dao(db, file_upload_record)
                await db.commit()
                logger.info('文件上传记录已保存: %s', filename)
            except Exception as e:
                await db.rollback()
                # 即使数据库保存失败，文件上传也算成功，只记录日志
                logger.error(f'保存文件上传记录失败: {str(e)}')
            finally:
                await db.close()

        return CrudResponseModel(
            is_success=True,
            result=asdict(upload_res),
            message='上传成功',
        )

    @classmethod
    async def download_services(
        cls, background_tasks: BackgroundTasks, file_name: str, delete: bool
    ) -> CrudResponseModel:
        """
        下载下载目录文件service

        :param background_tasks: 后台任务对象
        :param file_name: 下载的文件名称
        :param delete: 是否在下载完成后删除文件
        :return: 上传结果
        """
        filepath = os.path.join(UploadConfig.UPLOAD_PATH, file_name)
        if '..' in file_name:
            raise ServiceException(message='文件名称不合法')
        if not UploadUtil.check_file_exists(filepath):
            raise ServiceException(message='文件不存在')
        if delete:
            background_tasks.add_task(UploadUtil.delete_file, filepath)
        return CrudResponseModel(is_success=True, result=UploadUtil.generate_file(filepath), message='下载成功')

    @classmethod
    async def download_resource_services(cls, resource: str) -> CrudResponseModel:
        """
        下载上传目录文件service

        :param resource: 下载的文件名称
        :return: 上传结果
        """
        filepath = os.path.join(resource.replace(UploadConfig.UPLOAD_PREFIX, UploadConfig.UPLOAD_PATH))
        filename = resource.rsplit('/', 1)[-1]
        if (
            '..' in filename
            or not UploadUtil.check_file_timestamp(filename)
            or not UploadUtil.check_file_machine(filename)
            or not UploadUtil.check_file_random_code(filename)
        ):
            raise ServiceException(message='文件名称不合法')
        if not UploadUtil.check_file_exists(filepath):
            raise ServiceException(message='文件不存在')
        return CrudResponseModel(is_success=True, result=UploadUtil.generate_file(filepath), message='下载成功')

    @classmethod
    async def list_file_paths_service(cls, directory: str = None) -> CrudResponseModel:
        """
        获取文件路径列表service

        :param directory: 目录路径，如果为None则列出根目录
        :return: 文件路径列表
        """
        # 默认使用上传路径
        base_path = UploadConfig.UPLOAD_PATH
        if directory:
            # 确保路径安全，防止路径遍历攻击
            directory = os.path.normpath(directory).lstrip('/')
            full_path = os.path.join(base_path, directory)
            # 验证路径是否在基础路径内
            if not os.path.realpath(full_path).startswith(os.path.realpath(base_path)):
                raise ServiceException(message='非法路径访问')
        else:
            full_path = base_path

        if not os.path.exists(full_path):
            raise ServiceException(message='目录不存在')

        if not os.path.isdir(full_path):
            raise ServiceException(message='路径不是目录')

        file_list = []
        for item in os.listdir(full_path):
            item_path = os.path.join(full_path, item)
            stat_info = os.stat(item_path)

            file_info = FileInfoModel(
                name=item,
                path=os.path.relpath(item_path, UploadConfig.UPLOAD_PATH),
                size=stat_info.st_size,
                is_dir=os.path.isdir(item_path),
                modified_time=datetime.fromtimestamp(stat_info.st_mtime)
            )
            file_list.append(file_info)
        # 转换为可序列化的 dict 列表
        result_list = [asdict(fi) for fi in file_list]

        return CrudResponseModel(
            is_success=True,
            result=result_list,
            message='获取文件列表成功'
        )

    @classmethod
    async def create_backup_service(cls, backup_request: BackupRequestModel) -> CrudResponseModel:
        """
        创建文件备份service

        :param backup_request: 备份请求对象
        :return: 备份结果
        """
        # 生成备份ID（使用时间戳）
        backup_id = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_dir = os.path.join(UploadConfig.BACKUP_PATH, backup_id)
        backup_files_dir = os.path.join(backup_dir, 'files')
        
        try:
            os.makedirs(backup_files_dir, exist_ok=True)
        except OSError as e:
            raise ServiceException(message=f'创建备份目录失败: {str(e)}')

        backup_files = []
        total_size = 0
        
        for file_path in backup_request.file_paths:
            # 确保路径安全，防止路径遍历攻击
            normalized_path = os.path.normpath(file_path).lstrip('/')
            source_file = os.path.join(UploadConfig.UPLOAD_PATH, normalized_path)
            
            # 验证文件是否存在且在允许的路径内
            if not os.path.exists(source_file):
                raise ServiceException(message=f'文件不存在: {file_path}')
            
            if not os.path.realpath(source_file).startswith(os.path.realpath(UploadConfig.UPLOAD_PATH)):
                raise ServiceException(message=f'非法文件路径: {file_path}')
            
            if os.path.isfile(source_file):
                # 备份单个文件
                relative_path = os.path.relpath(source_file, UploadConfig.UPLOAD_PATH)
                backup_file_path = os.path.join(backup_files_dir, relative_path)
                backup_file_dir = os.path.dirname(backup_file_path)
                
                os.makedirs(backup_file_dir, exist_ok=True)
                shutil.copy2(source_file, backup_file_path)
                
                file_size = os.path.getsize(source_file)
                total_size += file_size
                
                backup_files.append(BackupFileInfoModel(
                    original_path=relative_path,
                    backup_path=relative_path,
                    file_size=file_size,
                    file_name=os.path.basename(source_file)
                ))
            elif os.path.isdir(source_file):
                # 备份整个目录
                relative_base = os.path.relpath(source_file, UploadConfig.UPLOAD_PATH)
                backup_base = os.path.join(backup_files_dir, relative_base)
                
                # 递归复制目录
                shutil.copytree(source_file, backup_base, dirs_exist_ok=True)
                
                # 统计目录中的文件
                for root, dirs, files in os.walk(source_file):
                    for file in files:
                        file_full_path = os.path.join(root, file)
                        file_size = os.path.getsize(file_full_path)
                        total_size += file_size
                        
                        relative_path = os.path.relpath(file_full_path, UploadConfig.UPLOAD_PATH)
                        backup_files.append(BackupFileInfoModel(
                            original_path=relative_path,
                            backup_path=relative_path,
                            file_size=file_size,
                            file_name=file
                        ))

        # 创建备份清单
        manifest = {
            'backup_id': backup_id,
            'backup_name': backup_request.backup_name,
            'description': backup_request.description,
            'create_time': datetime.now().isoformat(),
            'files': [asdict(file_info) for file_info in backup_files],
            'file_count': len(backup_files),
            'total_size': total_size
        }
        
        # 保存备份清单
        manifest_path = os.path.join(backup_dir, 'manifest.json')
        try:
            with open(manifest_path, 'w', encoding='utf-8') as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
        except OSError as e:
            raise ServiceException(message=f'保存备份清单失败: {str(e)}')

        backup_resp = BackupResponseModel(
            backup_id=backup_id,
            backup_path=backup_dir,
            file_count=len(backup_files),
            total_size=total_size,
        )

        return CrudResponseModel(
            is_success=True,
            result=asdict(backup_resp),
            message='备份创建成功'
        )

    @classmethod
    async def get_backup_list_service(cls) -> CrudResponseModel:
        """
        获取备份列表service

        :return: 备份列表结果
        """
        if not os.path.exists(UploadConfig.BACKUP_PATH):
            return CrudResponseModel(
                is_success=True,
                result=[],
                message='获取备份列表成功'
            )

        backup_list = []
        
        for backup_dir in os.listdir(UploadConfig.BACKUP_PATH):
            backup_path = os.path.join(UploadConfig.BACKUP_PATH, backup_dir)
            manifest_path = os.path.join(backup_path, 'manifest.json')
            
            if os.path.isdir(backup_path) and os.path.exists(manifest_path):
                try:
                    with open(manifest_path, 'r', encoding='utf-8') as f:
                        manifest = json.load(f)
                    
                    backup_info = BackupInfoModel(
                        backup_id=manifest['backup_id'],
                        backup_name=manifest.get('backup_name'),
                        description=manifest.get('description'),
                        create_time=datetime.fromisoformat(manifest['create_time']),
                        file_count=manifest['file_count'],
                        total_size=manifest['total_size'],
                        backup_path=backup_path
                    )
                    backup_list.append(backup_info)
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    # 跳过损坏的备份清单
                    continue
        
        # 按创建时间倒序排列
        backup_list.sort(key=lambda x: x.create_time, reverse=True)

        # 转换为可序列化的 dict 列表，确保 datetime 转为 isoformat
        result_list = []
        for b in backup_list:
            d = asdict(b)
            if isinstance(d.get('create_time'), datetime):
                d['create_time'] = d['create_time'].isoformat()
            result_list.append(d)

        return CrudResponseModel(
            is_success=True,
            result=result_list,
            message='获取备份列表成功'
        )

    @classmethod
    async def get_backup_detail_service(cls, backup_id: str) -> CrudResponseModel:
        """
        获取备份详情service

        :param backup_id: 备份ID
        :return: 备份详情结果
        """
        backup_path = os.path.join(UploadConfig.BACKUP_PATH, backup_id)
        manifest_path = os.path.join(backup_path, 'manifest.json')
        
        if not os.path.exists(manifest_path):
            raise ServiceException(message='备份不存在')

        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise ServiceException(message=f'读取备份清单失败: {str(e)}')

        return CrudResponseModel(
            is_success=True,
            result=manifest,
            message='获取备份详情成功'
        )

    @classmethod
    async def restore_files_service(cls, restore_request: RestoreRequestModel) -> CrudResponseModel:
        """
        恢复文件service

        :param restore_request: 恢复请求对象
        :return: 恢复结果
        """
        backup_path = os.path.join(UploadConfig.BACKUP_PATH, restore_request.backup_id)
        manifest_path = os.path.join(backup_path, 'manifest.json')
        backup_files_dir = os.path.join(backup_path, 'files')
        
        if not os.path.exists(manifest_path):
            raise ServiceException(message='备份不存在')

        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            raise ServiceException(message=f'读取备份清单失败: {str(e)}')

        # 确定目标目录
        if restore_request.target_directory:
            # 恢复到指定目录
            target_base = os.path.join(UploadConfig.UPLOAD_PATH, restore_request.target_directory.lstrip('/'))
        else:
            # 恢复到原位置
            target_base = UploadConfig.UPLOAD_PATH

        # 确保目标目录存在
        os.makedirs(target_base, exist_ok=True)

        restored_files = []
        
        # 获取要恢复的文件列表
        files_to_restore = restore_request.selected_files if restore_request.selected_files else [
            file_info['original_path'] for file_info in manifest['files']
        ]

        for file_path in files_to_restore:
            # 查找文件在备份清单中的信息
            file_info = next((f for f in manifest['files'] if f['original_path'] == file_path), None)
            if not file_info:
                continue

            source_file = os.path.join(backup_files_dir, file_info['backup_path'])
            
            if restore_request.target_directory:
                # 恢复到新位置，保持相对路径结构
                target_file = os.path.join(target_base, file_info['original_path'])
            else:
                # 恢复到原位置
                target_file = os.path.join(UploadConfig.UPLOAD_PATH, file_info['original_path'])

            if os.path.exists(source_file):
                target_dir = os.path.dirname(target_file)
                os.makedirs(target_dir, exist_ok=True)
                
                try:
                    shutil.copy2(source_file, target_file)
                    restored_files.append(file_info['original_path'])
                except OSError as e:
                    # 记录错误但继续处理其他文件
                    continue

        restore_resp = RestoreResponseModel(
            restored_files=restored_files,
            target_directory=restore_request.target_directory or '原位置',
            file_count=len(restored_files),
        )

        return CrudResponseModel(
            is_success=True,
            result=asdict(restore_resp),
            message='文件恢复成功'
        )

    @classmethod
    async def delete_backup_service(cls, backup_id: str) -> CrudResponseModel:
        """
        删除备份service

        :param backup_id: 备份ID
        :return: 删除结果
        """
        backup_path = os.path.join(UploadConfig.BACKUP_PATH, backup_id)
        
        if not os.path.exists(backup_path):
            raise ServiceException(message='备份不存在')

        try:
            shutil.rmtree(backup_path)
        except OSError as e:
            raise ServiceException(message=f'删除备份失败: {str(e)}')

        return CrudResponseModel(
            is_success=True,
            result=None,
            message='备份删除成功'
        )

    @classmethod
    async def get_file_upload_list_service(cls, query_object: dict, page_object) -> CrudResponseModel:
        """
        获取文件上传记录列表service

        :param query_object: 查询条件
        :param page_object: 分页对象
        :return: 文件上传记录列表
        """
        async for db in get_db():
            try:
                file_upload_list, total = await FileUploadDao.get_file_upload_list_with_page(
                    db, query_object, page_object
                )
                
                # 转换为字典列表
                result_list = []
                for file_upload in file_upload_list:
                    result_list.append({
                        'file_id': file_upload.file_id,
                        'original_filename': file_upload.original_filename,
                        'stored_filename': file_upload.stored_filename,
                        'file_path': file_upload.file_path,
                        'file_url': file_upload.file_url,
                        'file_size': file_upload.file_size,
                        'file_extension': file_upload.file_extension,
                        'upload_ip': file_upload.upload_ip,
                        'upload_user': file_upload.upload_user,
                        'create_time': file_upload.create_time.strftime('%Y-%m-%d %H:%M:%S') if file_upload.create_time else None,
                        'remark': file_upload.remark,
                    })
                
                return CrudResponseModel(
                    is_success=True,
                    result={'rows': result_list, 'total': total},
                    message='查询成功'
                )
            finally:
                await db.close()
                

    @classmethod
    async def get_file_upload_detail_service(cls, file_id: int) -> CrudResponseModel:
        """
        获取文件上传记录详情service

        :param file_id: 文件ID
        :return: 文件上传记录详情
        """
        async for db in get_db():
            try:
                file_upload = await FileUploadDao.get_file_upload_by_id(db, file_id)
                
                if not file_upload:
                    raise ServiceException(message='文件记录不存在')
                
                result = {
                    'file_id': file_upload.file_id,
                    'original_filename': file_upload.original_filename,
                    'stored_filename': file_upload.stored_filename,
                    'file_path': file_upload.file_path,
                    'file_url': file_upload.file_url,
                    'file_size': file_upload.file_size,
                    'file_extension': file_upload.file_extension,
                    'upload_ip': file_upload.upload_ip,
                    'upload_user': file_upload.upload_user,
                    'create_time': file_upload.create_time.strftime('%Y-%m-%d %H:%M:%S') if file_upload.create_time else None,
                    'remark': file_upload.remark,
                }
                
                return CrudResponseModel(
                    is_success=True,
                    result=result,
                    message='查询成功'
                )
            finally:
                await db.close()

    @classmethod
    async def delete_file_upload_service(cls, file_id: int, delete_physical_file: bool = False) -> CrudResponseModel:
        """
        删除文件上传记录service

        :param file_id: 文件ID
        :param delete_physical_file: 是否同时删除物理文件
        :return: 删除结果
        """
        async for db in get_db():
            try:
                # 获取文件记录
                file_upload = await FileUploadDao.get_file_upload_by_id(db, file_id)
                
                if not file_upload:
                    raise ServiceException(message='文件记录不存在')
                
                # 如果需要删除物理文件
                if delete_physical_file:
                    # 构建物理文件路径
                    # file_path 格式: /profile/upload/2026/02/03/xxx.jpg
                    # 需要转换为实际路径
                    file_path_parts = file_upload.file_path.replace(UploadConfig.UPLOAD_PREFIX, '').lstrip('/')
                    physical_path = os.path.join(UploadConfig.UPLOAD_PATH, file_path_parts)
                    
                    if os.path.exists(physical_path):
                        try:
                            os.remove(physical_path)
                        except OSError as e:
                            from utils.log_util import logger
                            logger.warning(f'删除物理文件失败: {str(e)}')
                
                # 删除数据库记录
                await FileUploadDao.delete_file_upload_dao(db, file_id)
                await db.commit()
                
                return CrudResponseModel(
                    is_success=True,
                    result=None,
                    message='删除成功'
                )
            except Exception as e:
                await db.rollback()
                raise e
            finally:
                await db.close()

    @classmethod
    async def batch_delete_file_upload_service(cls, file_ids: list[int], delete_physical_file: bool = False) -> CrudResponseModel:
        """
        批量删除文件上传记录service

        :param file_ids: 文件ID列表
        :param delete_physical_file: 是否同时删除物理文件
        :return: 删除结果
        """
        async for db in get_db():
            try:
                # 如果需要删除物理文件
                if delete_physical_file:
                    for file_id in file_ids:
                        file_upload = await FileUploadDao.get_file_upload_by_id(db, file_id)
                        if file_upload:
                            file_path_parts = file_upload.file_path.replace(UploadConfig.UPLOAD_PREFIX, '').lstrip('/')
                            physical_path = os.path.join(UploadConfig.UPLOAD_PATH, file_path_parts)
                            
                            if os.path.exists(physical_path):
                                try:
                                    os.remove(physical_path)
                                except OSError as e:
                                    from utils.log_util import logger
                                    logger.warning(f'删除物理文件失败: {str(e)}')
                
                # 批量删除数据库记录
                await FileUploadDao.batch_delete_file_upload_dao(db, file_ids)
                await db.commit()
                
                return CrudResponseModel(
                    is_success=True,
                    result=None,
                    message=f'成功删除 {len(file_ids)} 条记录'
                )
            except Exception as e:
                await db.rollback()
                raise e
            finally:
                await db.close()
