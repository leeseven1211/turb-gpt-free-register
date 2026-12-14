"""运行配置的数据源身份；上层仅获得可比较摘要，不获得 DSN 或密钥。"""
import hashlib
import json
import os


def configured() -> bool:
    return bool(os.getenv('DATABASE_URL'))


def cache_identity() -> str:
    values = [os.getenv(key) for key in
              ('DATABASE_URL', 'TURB_DB_SCHEMA', 'TURB_CONFIG_ENCRYPTION_KEY')]
    return hashlib.sha256(json.dumps(values).encode('utf-8')).hexdigest()
