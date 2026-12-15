# -*- coding: utf-8 -*-
"""公开路由完整契约，固定记录 URL、HTTP 方法和 endpoint。"""
from __future__ import annotations

from pathlib import Path
import unittest

from webui.app import create_app


class FlaskRouteContractTests(unittest.TestCase):
    # 退役旧账号任务的列表、详情与重跑三个路由。清单保留所有其他方法与端点。
    EXPECTED_ROUTE_COUNT = 223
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
