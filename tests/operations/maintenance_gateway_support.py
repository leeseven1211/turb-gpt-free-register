"""维护任务测试共用的代理路由和配置快照。"""
from __future__ import annotations


class _Route:
    proxy_url = None

    def public_dict(self):
        return {
            "network_route": "direct",
            "proxy_mode": "direct",
            "proxy_provider": "test",
            "proxy_region": "US",
            "proxy_used": None,
        }

    def release(self, **_kwargs):
        return None

class _ConfigSnapshot:
    def __init__(self, values: dict, revision: int):
        self.values = dict(values)
        self.revision = int(revision)

    def as_dict(self):
        return dict(self.values)
