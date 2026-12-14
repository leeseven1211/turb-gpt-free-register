"""历史邮箱夹具兼容入口；数据库准备归隔离辅助层。"""
from tests.storage_support.legacy_email_derivation import (
    seed_legacy_generation_receipt,
    seed_legacy_inventory,
)

__all__ = ['seed_legacy_generation_receipt', 'seed_legacy_inventory']
