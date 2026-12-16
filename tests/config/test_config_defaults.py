# -*- coding: utf-8 -*-
"""配置默认值回归；按配置领域组织用例，保留统一 TestCase 入口。"""
import unittest

from tests.config._config_defaults_cases_1 import ConfigGeneralDefaultsCases
from tests.config._config_defaults_cases_2 import ConfigAccountDefaultsCases
from tests.config._config_defaults_cases_3 import ConfigIntegrationDefaultsCases


class ConfigDefaultFallbackTests(
    ConfigGeneralDefaultsCases, ConfigAccountDefaultsCases,
    ConfigIntegrationDefaultsCases, unittest.TestCase,
):
    pass


if __name__ == "__main__":
    unittest.main()
