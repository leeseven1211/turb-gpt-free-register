# -*- coding: utf-8 -*-
"""保留 Skyvern 历史配置的模块属性、默认值和环境变量读取。"""
from config.env_loader import env_str, apply_env_overrides

SKYVERN_API_KEY: str = env_str("SKYVERN_API_KEY", "")
SKYVERN_API_BASE: str = "https://api.skyvern.com"
SKYVERN_BROWSER_SESSION_TIMEOUT: int = 60  # 分钟
SKYVERN_BROWSER_PROFILE_ID: str = ""
SKYVERN_PROXY_LOCATION: str = ""
SKYVERN_GENERATE_BROWSER_PROFILE: bool = False
SKYVERN_AD_BLOCKER: bool = True
SKYVERN_BROWSER_TYPE: str = "stealth-chromium"
SKYVERN_KEEP_BROWSER_OPEN: bool = False
SKYVERN_START_URL: str = "https://chatgpt.com/auth/login"

apply_env_overrides(globals())
