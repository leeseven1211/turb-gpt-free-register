"""账号 ORM 合成场景的固定初始化和删除会话操作。"""
from core.storage.accounts import auth_identity, device_profiles, protocol_sessions
from tests.storage_support.isolation import require_isolated


def initialize_protocol_sessions():
    require_isolated()
    return protocol_sessions.init()


def invalidate_protocol_session(account_id, email):
    require_isolated()
    return protocol_sessions.invalidate_session(account_id, email)


def initialize_protocol_identity():
    require_isolated()
    return auth_identity.init()



def initialize_device_profiles():
    require_isolated()
    return device_profiles.init()


def forget_device_profile(account_id, email):
    require_isolated()
    return device_profiles.forget(account_id, email)


def save_private_session(account_id):
    require_isolated()
    from core.storage.accounts import credentials
    return credentials.save_session(account_id, 'synthetic', session_info={
        'accessToken': 'synthetic', 'private': 'synthetic',
    })
