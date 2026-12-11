"""本地邮箱库存的可分类错误。"""
from __future__ import annotations


class LocalEmailInventoryError(RuntimeError):
    """可分类的本地库存或业务身份错误。"""
    def __init__(self, code: str, message: str):
        super().__init__(f'{code}: {message}')
        self.error_code = code
        self.identity_locked = code in {'email_derivation_identity_conflict', 'local_email_identity_unavailable'}
        self.request_unknown = code == 'request_unknown'
