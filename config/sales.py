"""销售执行端身份与链动小铺默认商户 Token。"""

from config.env_loader import apply_env_overrides
from config.schema import schema_default

SALES_EXECUTOR_ID = schema_default("SALES_EXECUTOR_ID")
SALES_LIANDONG_TOKEN: str = schema_default("SALES_LIANDONG_TOKEN")

apply_env_overrides(globals())
