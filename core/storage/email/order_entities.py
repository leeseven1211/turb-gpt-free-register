"""付费邮箱订单与领取意图显式映射；既有仓储保有 DDL 和事务。"""
from sqlalchemy import BigInteger, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.domain_entities import _entity, _fields


MailProviderOrder = _entity('mail_provider_orders', _fields(
    (BigInteger, 'id'), (Text, 'provider owner_kind owner_id acquisition_id supplier_ref idempotency_key status email order_id'),
    (lambda: JSONB(none_as_null=True), 'request_json private_json'),
    (lambda: DateTime(timezone=True), 'created_at updated_at'),
))
RemailOrderIntent = _entity('remail_order_intents', _fields(
    (BigInteger, 'id'), (Integer, 'project_id http_status'),
    (Text, 'acquisition_id owner_kind owner_id supplier_identity_ref email_suffix service_mode supply_policy parameter_fingerprint idempotency_key execution_token status order_no cause_code unknown_scope operation_phase'),
    (lambda: JSONB(none_as_null=True), 'safe_details request_json private_json'),
    (lambda: DateTime(timezone=True), 'order_created_at submitted_at response_at verified_at created_at updated_at'),
))
