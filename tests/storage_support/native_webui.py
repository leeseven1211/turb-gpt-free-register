"""合成原生内核 SQLite 文件；仅用于离线交付协议测试。"""
import sqlite3


def create_delivery(path):
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE accounts(id INTEGER, email TEXT, status TEXT, access_token TEXT, created_at INTEGER, updated_at INTEGER)")
        connection.execute("INSERT INTO accounts VALUES(1,'synthetic@example.test','success','synthetic-token',12,34)")
