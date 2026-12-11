"""直接使用 Roxy 刷新 AT 的驱动选择、回调与失败采集回归。"""
import unittest

from tests.accounts.roxy_refresh_receipt_cases import (
    RoxyRefreshDriverReceiptCases,
    RoxyRefreshHookReceiptCases,
)
from tests.accounts.roxy_refresh_browser_hook_cases import RoxyRefreshBrowserHookCases
from tests.accounts.roxy_refresh_route_cases import RoxyRefreshRouteCases
from tests.accounts.roxy_refresh_support import RoxyRefreshContextFixture


class RoxyRefreshDriverTests(RoxyRefreshDriverReceiptCases, RoxyRefreshRouteCases, unittest.TestCase):
    pass


class RoxyRefreshHookTests(
    RoxyRefreshHookReceiptCases,
    RoxyRefreshBrowserHookCases,
    RoxyRefreshContextFixture,
    unittest.TestCase,
):
    pass


if __name__ == "__main__":
    unittest.main()
