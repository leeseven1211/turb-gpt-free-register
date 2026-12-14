"""销售、Team 和集成的显式实体映射；结构仍由既有 schema 入口拥有。"""
from sqlalchemy import BigInteger, Boolean, DateTime, FetchedValue, Integer, Numeric, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import mapped_column

from core.storage.orm.base import Base


def _entity(name, fields, *, keys=('id',)):
    columns = {
        '__tablename__': name,
        '__table_args__': {'schema': 'turb'},
        '__mapper_args__': {'eager_defaults': False},
    }
    for field, kind in fields.items():
        columns[field] = mapped_column(
            kind.evaluates_none(), primary_key=field in keys,
            server_default=FetchedValue(),
        )
    return type(''.join(part.title() for part in name.split('_')), (Base,), columns)


def _fields(*groups):
    return {name: kind() for kind, names in groups for name in names.split()}


_TIMES = (lambda: DateTime(timezone=True), 'created_at updated_at')
SalesSource = _entity('sales_sources', _fields(
    (Text, 'id name kind base_url auth_env'), (Boolean, 'enabled'), _TIMES,
))
SalesShop = _entity('sales_shops', _fields(
    (BigInteger, 'id'), (Text, 'name platform base_url token_env external_shop_id owner_id error_code error_message'),
    (Boolean, 'enabled'), (Integer, 'sync_interval'),
    (lambda: DateTime(timezone=True), 'last_synced_at archived_at'), _TIMES,
))
SalesProduct = _entity('sales_products', _fields(
    (BigInteger, 'id shop_id'), (Text, 'external_product_id goods_key name status'),
    (Numeric, 'price'), _TIMES,
))
SalesItem = _entity('sales_items', _fields(
    (BigInteger, 'id account_id shop_id product_id'),
    (Text, 'source_id email plan status external_inventory_id order_ref currency channel note sync_status error_code error_message order_status archive_owner_id fingerprint delivery_ciphertext'),
    (Numeric, 'order_amount price'), (Boolean, 'archived archive_pending'),
    (lambda: JSONB(none_as_null=True), 'listing_binding'),
    (lambda: DateTime(timezone=True), 'sold_at paid_at listed_at'), _TIMES,
))
SalesEvent = _entity('sales_item_events', _fields(
    (BigInteger, 'id item_id'), (Text, 'event'),
    (lambda: JSONB(none_as_null=True), 'changes'),
    (lambda: DateTime(timezone=True), 'created_at'),
))
TeamAuthContext = _entity('team_auth_contexts', _fields(
    (BigInteger, 'team_id account_id revision'),
    (Text, 'workspace_id identity_ref encrypted_context'),
    (lambda: DateTime(timezone=True), 'verified_at'), _TIMES,
), keys=('account_id', 'team_id'))
TeamBindingProbe = _entity('team_binding_probes', _fields(
    (BigInteger, 'id manager_account_id revision task_id run_id'),
    (Text, 'target_workspace_id status stage suggested_workspace_id'),
    (lambda: JSONB(none_as_null=True), 'workspaces error_info'),
    (lambda: DateTime(timezone=True), 'completed_at expires_at'), _TIMES,
))
_REPAIR_FIELDS = _fields(
    (Text, 'backend'), (BigInteger, 'account_id'),
    (lambda: JSONB(none_as_null=True), 'data'),
    (lambda: DateTime(timezone=True), 'updated_at'),
)
Sub2apiRepair = _entity('sub2api_monitor_repairs', _REPAIR_FIELDS, keys=('backend', 'account_id'))
C2aRepair = _entity('c2a_monitor_repairs', _REPAIR_FIELDS, keys=('backend', 'account_id'))


def entity_dict(entity):
    """实体离开会话前复制所有显式字段，绝不返回 ORM 状态。"""
    return {column.key: getattr(entity, column.key) for column in entity.__table__.columns}
