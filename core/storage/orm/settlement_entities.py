"""结算域、回执、处置和清理的显式映射；原 DDL 仍归结算初始化。"""
from sqlalchemy import BigInteger, Boolean, DateTime, FetchedValue, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _entity(name, table, *, primary='id', text='', bigint='', integer='', dates='', json='', boolean=''):
    fields = {'__tablename__': table, '__table_args__': {'schema': 'turb'}}
    if primary == 'id':
        fields['id'] = mapped_column(BigInteger, primary_key=True)
    for names, kind in ((text, Text), (bigint, BigInteger), (integer, Integer),
                        (dates, DateTime(timezone=True)), (json, JSONB), (boolean, Boolean)):
        for key in names.split():
            fields[key] = mapped_column(kind, primary_key=key == primary,
                                        nullable=key != primary, server_default=FetchedValue())
    return type(name, (Base,), fields)


SettlementDomain = _entity(
    'SettlementDomain', 'operation_settlement_domains', primary='domain_id',
    text='domain_id operation_schema permit_schema', integer='schema_version', json='capabilities', dates='created_at',
)
SettlementDisposition = _entity(
    'SettlementDisposition', 'operation_settlement_dispositions',
    text='domain_id run_uuid execution_id permit_id ticket_id disposition_kind result_digest',
    bigint='run_id', json='result', boolean='original_intent_committed', dates='created_at',
)
SettlementResourceConfirmation = _entity(
    'SettlementResourceConfirmation', 'operation_settlement_resource_confirmations', primary='disposition_id',
    text='domain_id run_uuid execution_id permit_id ticket_id confirmation_uuid resources_digest',
    bigint='disposition_id', json='resources', dates='confirmed_at',
)
SettlementReceipt = _entity(
    'SettlementReceipt', 'operation_settlement_receipts',
    text='receipt_uuid domain_id run_uuid execution_id permit_id ticket_id transition_id transition_kind '
         'transition_subtype request_digest actual_digest transition_event_uuid lease_fingerprint lease_disposition',
    bigint='run_id task_id transition_event_id', integer='request_version actual_version receipt_version',
    json='actual_result origin', boolean='task_projection_applied', dates='committed_at',
)
SettlementHandoff = _entity(
    'SettlementHandoff', 'operation_settlement_handoffs', primary='receipt_id',
    text='domain_id run_uuid execution_id permit_id ticket_id handoff_uuid', bigint='receipt_id',
    boolean='callback_exited actors_stopped', json='owner', dates='created_at',
)
SettlementCleanup = _entity(
    'SettlementCleanup', 'operation_settlement_cleanup',
    text='domain_id run_uuid execution_id permit_id action_kind resource_identity state claim_token last_error_code',
    bigint='receipt_id run_id', integer='attempts', json='payload disposition', boolean='blocks_permit',
    dates='next_attempt_at claim_until completed_at created_at',
)
