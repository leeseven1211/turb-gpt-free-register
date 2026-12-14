"""邮箱领域可识别的存储故障类型，不要求业务依赖数据库驱动。"""
from psycopg import Error as DatabaseError
from psycopg_pool import PoolTimeout as PoolTimeout
