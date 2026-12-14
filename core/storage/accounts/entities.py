"""账号私有表的显式实体；建表、加密与事务仍由既有仓储负责。"""
from sqlalchemy import BigInteger, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.domain_entities import _entity, _fields


AccountDeviceProfile = _entity('account_device_profiles', _fields(
    (BigInteger, 'account_id'), (Text, 'normalized_email encrypted_payload source'),
    (lambda: DateTime(timezone=True), 'last_used_at updated_at'),
), keys=('account_id',))
AccountProtocolSession = _entity('account_protocol_sessions', _fields(
    (BigInteger, 'account_id'), (Text, 'normalized_email encrypted_payload'),
    (lambda: DateTime(timezone=True), 'expires_at updated_at'),
), keys=('account_id',))
AccountManualImportMaterial = _entity('account_manual_import_materials', _fields(
    (BigInteger, 'account_id'), (Text, 'normalized_email encrypted_payload created_at updated_at'),
), keys=('account_id',))
AccountProtocolIdentity = _entity('account_protocol_identities', _fields(
    (BigInteger, 'id account_id'), (Integer, 'profile_version'),
    (Text, 'profile_key device_id profile_ref'), (lambda: JSONB(none_as_null=True), 'browser_profile'),
    (lambda: DateTime(timezone=True), 'created_at updated_at retired_at'),
))
AccountAuthContext = _entity('account_auth_run_contexts', _fields(
    (BigInteger, 'id operation_run_id parent_context_id account_id protocol_identity_id'),
    (Integer, 'context_no context_schema_version route_attempt_no session_no'),
    (Text, 'action driver auth_method protocol_profile_ref device_id proxy_lease_id proxy_url roxy_profile_id status result_code cleanup_status cleanup_error_code'),
    (lambda: JSONB(none_as_null=True), 'session_identifiers proxy_context'),
    (lambda: DateTime(timezone=True), 'created_at completed_at expires_at'),
))
AccountAuthAudit = _entity('account_auth_context_access_audits', _fields(
    (BigInteger, 'id context_id operation_run_id'), (Text, 'actor purpose scope'),
    (lambda: DateTime(timezone=True), 'created_at expires_at'),
))
AccountPasswordRecovery = _entity('account_password_recoveries', _fields(
    (BigInteger, 'id account_id operation_run_id attempt_id registration_run_id'), (Integer, 'version'),
    (Text, 'email purpose state operation_execution_id registration_execution_id credential_ciphertext confirmation'),
    (lambda: DateTime(timezone=True), 'created_at updated_at confirmed_at'),
))
