"""隔离基准读取优惠投影时使用的显式映射。"""
from sqlalchemy import BigInteger, Boolean, Numeric, Text
from sqlalchemy.dialects.postgresql import ARRAY

from core.storage.orm.domain_entities import _entity, _fields

PromotionOffer = _entity('account_promotion_offers', _fields(
    (BigInteger, 'account_id'), (Text, 'country offer_key plan kind duration_period'),
    (Boolean, 'eligible stale'), (Numeric, 'discount_percentage duration_num_periods'),
    (lambda: ARRAY(Text), 'legacy_filter_values'),
), keys=('account_id', 'country', 'offer_key'))
