# -*- coding: utf-8 -*-
"""保留 Browser Use 历史配置的模块属性、默认值和环境变量读取。"""
from config.env_loader import env_str, apply_env_overrides

BROWSER_USE_API_KEY: str = env_str("BROWSER_USE_API_KEY", "")
BROWSER_USE_CONNECT_MODE: str = "cdp_url"
BROWSER_USE_CDP_BASE: str = "wss://connect.browser-use.com"
BROWSER_USE_API_BASE: str = "https://api.browser-use.com/api/v2"
BROWSER_USE_PROXY_COUNTRY_CODE: str = "jp"
BROWSER_USE_USE_PROXY: bool = True
BROWSER_USE_PROFILE_ID: str = ""
BROWSER_USE_TIMEOUT: int = 90
BROWSER_USE_NAVIGATION_TIMEOUT: int = 90
BROWSER_USE_SESSION_TIMEOUT: int = 240  # 分钟
BROWSER_USE_FAST_MODE: bool = True
BROWSER_USE_LOG_TIMING: bool = True
BROWSER_USE_KEEP_BROWSER_OPEN: bool = False
BROWSER_USE_EXTRA_QUERY: dict = {}
BROWSER_USE_START_URL: str = "https://chatgpt.com/auth/login"

apply_env_overrides(globals())
