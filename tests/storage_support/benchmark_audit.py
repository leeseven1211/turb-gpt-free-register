"""只读 SQL 审计的无连接探针；调用方先用 Mock 替换真实 Cursor.execute。"""
import psycopg


def reads():
    # None 不可能成为真实游标；没有测试替身时会立即失败，不会访问数据库。
    psycopg.Cursor.execute(None, 'SET TRANSACTION READ ONLY')
    psycopg.Cursor.execute(None, 'SELECT 1')


def write():
    psycopg.Cursor.execute(None, 'UPDATE synthetic_fixture SET value=1')


def timed_read():
    psycopg.Cursor.execute(None, 'SELECT %s AS private_expression', ('synthetic-private',))
