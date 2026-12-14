"""设备指纹加密落库的独立断言读取。"""
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def encrypted_device_payload(account_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT encrypted_payload FROM {postgres.qualified('account_device_profiles')} WHERE account_id=%s",
            (account_id,),
        )
        return cursor.fetchone()[0]
