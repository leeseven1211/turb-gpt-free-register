"""子地址与认证租约的稳定默认值和异常。"""

DEFAULT_MAX_CHILDREN = 3
DEFAULT_TAG_LENGTH = 6


class OtpLeaseBusy(RuntimeError):
    """同一完整地址已有其他认证执行持有租约。"""


class StaleOtpFence(RuntimeError):
    """认证执行已过期或被新的执行替代。"""


class EmailDerivationError(RuntimeError):
    """子地址业务错误保留稳定分类，包装成普通异常后仍可识别。"""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(f"{code}: {message}")
