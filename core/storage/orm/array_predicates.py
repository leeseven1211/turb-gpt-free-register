"""无限量集合成员查询使用一个有类型的 PostgreSQL 数组绑定。"""
from sqlalchemy import any_, bindparam
from sqlalchemy.dialects.postgresql import ARRAY


def array_member(expression, values, item_type=None):
    """保持集合查询次数和 NULL 语义，避免展开成逐元素绑定参数。"""
    return expression == any_(bindparam(None, list(values), type_=ARRAY(
        expression.type if item_type is None else item_type,
    )))
