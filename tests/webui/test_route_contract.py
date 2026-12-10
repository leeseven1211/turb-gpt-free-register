# -*- coding: utf-8 -*-
"""公开路由完整契约，固定记录 URL、HTTP 方法和 endpoint。"""
from __future__ import annotations

from pathlib import Path
import unittest

from webui.app import create_app


class FlaskRouteContractTests(unittest.TestCase):
    # 2026-12-10 与 main 的无数据库应用装配逐行核对：255 条路由仅删除
    # 26 条提炼/独立支付和 4 条一键巡检接口；清理已废账号接口保持原契约。
    # 固定文件显式保存全部 225 条路由，不在测试运行时推导期望值。
    EXPECTED_ROUTE_COUNT = 225
    ROUTE_FIXTURE = Path(__file__).with_name("fixtures") / "public-route-map.tsv"

    def test_public_route_map_matches_refactor_baseline(self):
        expected_rows = self.ROUTE_FIXTURE.read_text(encoding="utf-8").splitlines()
        self.assertEqual(self.EXPECTED_ROUTE_COUNT, len(expected_rows))
        self.assertEqual(sorted(expected_rows), expected_rows, "固定路由契约必须保持排序")
        self.assertEqual(len(expected_rows), len(set(expected_rows)), "固定路由契约不能包含重复行")

        app = create_app(auth_code="route-contract")
        rows = sorted(
            f"{rule.rule}\t{','.join(sorted(rule.methods - {'HEAD', 'OPTIONS'}))}\t{rule.endpoint}"
            for rule in app.url_map.iter_rules()
        )
        self.assertEqual(expected_rows, rows)


if __name__ == "__main__":
    unittest.main()
