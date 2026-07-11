"""
MySQL 数据库连接 — 仅用于用户额度扣减查询
与 Node.js 后端共用 cdesign_db
"""
import mysql.connector
from mysql.connector import pooling
from config import settings

_pool: pooling.MySQLConnectionPool | None = None


def get_pool() -> pooling.MySQLConnectionPool:
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="fastapi_pool",
            pool_size=3,
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            database=settings.mysql_database,
            charset="utf8mb4",
            autocommit=True,
        )
    return _pool


def add_credits(user_id: int, amount: int):
    """累计 tokens 用量（将消耗的 tokens 累加到 credits 上）"""
    if amount <= 0:
        return
    conn = get_pool().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE user_account SET credits = credits + %s WHERE id = %s",
            (amount, user_id),
        )
        conn.commit()
    finally:
        conn.close()
