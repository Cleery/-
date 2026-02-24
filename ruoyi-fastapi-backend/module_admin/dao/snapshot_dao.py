from typing import List, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text


async def get_snapshots_by_model(db: AsyncSession, model_id: int, offset: int = 0, limit: int = 20) -> Dict[str, Any]:
    """返回字典：{rows: [...], total: int}，rows 为 dict 列表

    注意：此处使用原生 SQL，表名和字段需与快照数据库中一致（示例使用 snapshots 表）
    """
    count_sql = text('SELECT COUNT(1) AS c FROM snapshots WHERE model_id = :model_id')
    data_sql = text(
        'SELECT id, image_url AS url, name, created_at FROM snapshots WHERE model_id = :model_id '
        'ORDER BY created_at DESC LIMIT :limit OFFSET :offset'
    )

    count_res = await db.execute(count_sql, {'model_id': model_id})
    count_row = count_res.first()
    total = int(count_row._mapping['c']) if count_row is not None else 0

    data_res = await db.execute(data_sql, {'model_id': model_id, 'limit': limit, 'offset': offset})
    rows = [dict(r._mapping) for r in data_res.fetchall()]

    return {'rows': rows, 'total': total}
