from sqlalchemy import Row, and_, select , func
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.log_do import SysLogininfor
from module_admin.entity.do.dept_do import SysDept
from module_admin.entity.do.user_do import SysUser


async def login_by_account(db: AsyncSession, user_name: str) -> Row[tuple[SysUser, SysDept]] | None:
    """
    根据用户名查询用户信息

    :param db: orm对象
    :param user_name: 用户名
    :return: 用户对象
    """
    user = (
        await db.execute(
            select(SysUser, SysDept)
            .where(SysUser.user_name == user_name, SysUser.del_flag == '0')
            .join(
                SysDept,
                and_(SysUser.dept_id == SysDept.dept_id, SysDept.status == '0', SysDept.del_flag == '0'),
                isouter=True,
            )
            .distinct()
        )
    ).first()

    return user

async def get_user_login_count(db: AsyncSession, user_name: str) -> int:
    """
    获取用户登录日志数量

    :param db: orm对象
    :param user_name: 用户名
    :return: 登录日志数量
    """
    stmt = (
        select(func.count())
        .select_from(SysLogininfor)
        #.where(SysLogininfor.user_name == user_name)
        # 如只统计成功登录，取消注释（若依常见：0成功 1失败）
        .where(SysLogininfor.user_name == user_name, SysLogininfor.status == '0')
    )
    count = await db.scalar(stmt)
    return int(count or 0)