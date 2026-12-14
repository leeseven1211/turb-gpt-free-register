"""邮箱测试的有限历史业务动作；保持 core.db 原对象与动态替换。"""
from core import db
from tests.storage_support.isolation import require_isolated


def claim_next_icloud_hide_email(*args, **options):
    require_isolated()
    if options.keys() - {'email_source', 'batch_id', 'account_id', 'job_id', 'account_ids'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.claim_next_icloud_hide_email(*args, **options)


def claim_registration_batch_email(*args, **options):
    require_isolated()
    if options.keys() - {'batch_id', 'email_source', 'job_id', 'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.claim_registration_batch_email(*args, **options)


def create_job(*args, **options):
    require_isolated()
    if options.keys() - {'batch_size', 'email_source', 'batch_workers', 'batch_id', 'data', 'batch_index'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.create_job(*args, **options)


def delete_account(*args, **options):
    require_isolated()
    if options.keys() - {'acc_id', 'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.delete_account(*args, **options)


def delete_generic_api_email(*args, **options):
    require_isolated()
    if options.keys() - {'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.delete_generic_api_email(*args, **options)


def delete_icloud_hide_email(*args, **options):
    require_isolated()
    if options.keys() - {'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.delete_icloud_hide_email(*args, **options)


def delete_pool_emails(*args, **options):
    require_isolated()
    if options.keys() - {'emails', 'source'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.delete_pool_emails(*args, **options)


def email_pool_secret(*args, **options):
    require_isolated()
    if options.keys() - {'source', 'email', 'field'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.email_pool_secret(*args, **options)


def generic_api_email_pool_summary(*args, **options):
    require_isolated()
    if options.keys() - set():
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.generic_api_email_pool_summary(*args, **options)


def get_account_by_email(*args, **options):
    require_isolated()
    if options.keys() - {'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.get_account_by_email(*args, **options)


def get_generic_api_email_by_email(*args, **options):
    require_isolated()
    if options.keys() - {'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.get_generic_api_email_by_email(*args, **options)


def get_icloud_hide_email_by_email(*args, **options):
    require_isolated()
    if options.keys() - {'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.get_icloud_hide_email_by_email(*args, **options)


def get_outlook_by_email(*args, **options):
    require_isolated()
    if options.keys() - {'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.get_outlook_by_email(*args, **options)


def icloud_hide_email_pool_summary(*args, **options):
    require_isolated()
    if options.keys() - set():
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.icloud_hide_email_pool_summary(*args, **options)


def icloud_hide_email_pool_summary_by_account(*args, **options):
    require_isolated()
    if options.keys() - {'account_ids'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.icloud_hide_email_pool_summary_by_account(*args, **options)


def import_generic_api_emails(*args, **options):
    require_isolated()
    if options.keys() - {'records'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.import_generic_api_emails(*args, **options)


def import_outlook_accounts(*args, **options):
    require_isolated()
    if options.keys() - {'records'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.import_outlook_accounts(*args, **options)


def import_registered_email_accounts(*args, **options):
    require_isolated()
    if options.keys() - {'_service_fact_confirmed', 'source', 'records'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.import_registered_email_accounts(*args, **options)


def insert_account(*args, **options):
    require_isolated()
    if options.keys() - {'email_source', 'plan_type', 'chatgpt_session', 'codex_error', 'user_name', 'access_token', 'user_id', 'codex_status', 'email', 'proxy_used', 'extra', 'expires_at', 'totp_secret', 'device_id'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.insert_account(*args, **options)


def release_unconsumed_icloud_hide_email(*args, **options):
    require_isolated()
    if options.keys() - {'note', 'email'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.release_unconsumed_icloud_hide_email(*args, **options)


def sync_icloud_hide_aliases(*args, **options):
    require_isolated()
    if options.keys() - {'aliases', 'account_id', 'full_snapshot'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.sync_icloud_hide_aliases(*args, **options)


def update_job(*args, **options):
    require_isolated()
    if options.keys() - {'proxy_provider', 'proxy_status', 'proxy_expires_at', 'proxy_endpoint', 'account_id', 'proxy_exit_ip', 'email', 'status', 'proxy_region', 'completed_at', 'error', 'started_at', 'job_id', 'proxy_acquired_at'}:
        raise TypeError("邮箱测试动作不接受额外参数")
    return db.update_job(*args, **options)
