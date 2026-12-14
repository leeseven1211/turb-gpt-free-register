"""显式映射基类；不执行反射、DDL 或迁移。"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
