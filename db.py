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


def get_user_credits(user_id: int) -> int:
    """查询用户剩余额度"""
    conn = get_pool().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT credits FROM user_account WHERE id = %s", (user_id,))
        row = cursor.fetchone()
        return row[0] if row else 0
    finally:
        conn.close()


def deduct_credits(user_id: int, amount: int) -> int:
    """扣减额度，返回剩余额度。不足时抛出 ValueError。"""
    conn = get_pool().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE user_account SET credits = credits - %s WHERE id = %s AND credits >= %s",
            (amount, user_id, amount),
        )
        conn.commit()
        if cursor.rowcount == 0:
            # 可能额度不足或用户不存在
            cursor.execute("SELECT credits FROM user_account WHERE id = %s", (user_id,))
            row = cursor.fetchone()
            if row is None:
                raise ValueError("用户不存在")
            raise ValueError(f"额度不足（当前: {row[0]}, 需要: {amount})")
        cursor.execute("SELECT credits FROM user_account WHERE id = %s", (user_id,))
        return cursor.fetchone()[0]
    finally:
        conn.close()
