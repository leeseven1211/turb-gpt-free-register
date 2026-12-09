# -*- coding: utf-8 -*-
"""保留 CloakBrowser 历史配置的模块属性、默认值和环境变量读取。"""
from config.env_loader import apply_env_overrides

CLOAK_HEADLESS: bool = True
CLOAK_HUMANIZE: bool = True
CLOAK_HUMAN_PRESET: str = "careful"
CLOAK_GEOIP: bool = True
CLOAK_LOCALE: str = ""
CLOAK_TIMEZONE: str = ""
CLOAK_USE_PROXY: bool = True
CLOAK_LICENSE_KEY: str = ""
CLOAK_FINGERPRINT_SEED: str = ""
CLOAK_USER_DATA_DIR: str = ""
CLOAK_EXTRA_ARGS: list = []
CLOAK_SELENIUM_TIMEOUT: int = 90
CLOAK_KEEP_BROWSER_OPEN: bool = False

apply_env_overrides(globals())
