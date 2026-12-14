"""延迟读取旧调试入口，保留动态替换并避免子模块导入环。"""


class _DebugBindings:
    """实现模块的运行期绑定；不复制共享锁、缓存或回调。"""

    def __getattr__(self, name):
        from core.registration import debug

        return getattr(debug, name)

    def __setattr__(self, name, value):
        from core.registration import debug

        setattr(debug, name, value)


api = _DebugBindings()
