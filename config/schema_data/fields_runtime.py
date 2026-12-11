"""并发、运行任务与 WebUI 授权字段。"""

RUNTIME_FIELDS = [
    # ---- 并发控制 ----
    *({"key": key, "file": "concurrency.py", "type": "int", "group": "并发控制",
       "label": label, "help": help_text}
      for key, label, help_text in (
          ("GLOBAL_TASK_WORKERS", "全局业务并发上限", "同一部署全部受管业务执行的合计上限；不限制调度、心跳、代理供给等支撑线程。填写不小于 1 的整数，无固定上限。"),
          ("REGISTRATION_ROXY_WORKERS", "Roxy 注册", "Roxy 完整注册与原身份续跑共用此类型上限；另受注册批次上限约束。"),
          ("REGISTRATION_PROTO2_WORKERS", "Proto2 注册", "protocol_oss_2 完整注册与原身份续跑共用此类型上限；另受注册批次上限约束。"),
          ("REGISTRATION_RUST_WORKERS", "Rust 注册", "sentinel_rs 完整注册与原身份续跑共用此类型上限；另受注册批次上限约束。"),
          ("ACCOUNT_LIVE_CHECK_WORKERS", "查活", "独立查活任务上限。"),
          ("ACCOUNT_TOKEN_REFRESH_WORKERS", "刷新 AT", "独立刷新 AT 任务上限；自动巡检和注册内部同步刷新归属其父任务。"),
          ("ACCOUNT_PLAN_CHECK_WORKERS", "查套餐", "独立查套餐任务上限；自动巡检和注册内部同步查询归属其父任务。"),
          ("ACCOUNT_DEACTIVATION_MAIL_WORKERS", "查封号邮件", "独立封号邮件扫描上限；HME 合并扫描按一个扫描 Run 计数，覆盖账号数单独展示。"),
          ("ACCOUNT_PASSWORD_SETUP_WORKERS", "补密码", "独立补密码任务上限。"),
          ("ACCOUNT_PASSWORD_CHANGE_WORKERS", "改密码", "独立改密码任务上限。"),
          ("ACCOUNT_TWOFA_SETUP_WORKERS", "补 2FA", "仅执行补 2FA 的独立任务归属此类型；包含补密码、套餐和 2FA 的历史注册补跑归多步骤账号配置。"),
          ("ACCOUNT_TWOFA_CHANGE_WORKERS", "改 2FA", "独立改 2FA 任务上限。"),
          ("ACCOUNT_SETUP_WORKERS", "多步骤账号配置", "尚在直接执行业务的账号配置占用此类型；独立子任务分别按实际动作计数，父流程等待时不重复计数。"),
          ("ACCOUNT_EMAIL_CHANGE_WORKERS", "换绑邮箱", "独立换绑邮箱任务上限；挂起后创建的独立 AT 子任务另行排队。"),
          ("CODEX_OAUTH_WORKERS", "Codex 授权", "独立 Codex OAuth 任务上限；注册页仅补 Codex 也归属此类型。"),
          ("CODEX_TOKEN_REFRESH_WORKERS", "刷新 Codex Token", "独立 Codex Token 刷新任务上限。"),
          ("SUB2API_SYNC_WORKERS", "Sub2API 上传与同步", "Turb 本地上传与同步执行上限；与上传到远端账号的调度属性 SUB2API_UPLOAD_CONCURRENCY 分开。"),
          ("C2A_SYNC_WORKERS", "C2A 同步", "C2A 手动导入与巡检 AT 同步的共享执行上限。"),
          ("EMAIL_IMPORT_WORKERS", "邮箱导入", "按实际远端交接调用计数；一次最多 25 地址的批量交接算一份执行，兼容并行调用分别计数。"),
          ("SUB2API_SCAN_WORKERS", "Sub2API 异常扫描", "独立远端扫描执行上限；扫描发现的修复任务另行排队。"),
          ("MAINTENANCE_CHECK_WORKERS", "维护检查", "Sentinel 检查与 C2A 巡检任务的共享执行上限。"),
          ("SALES_SYNC_WORKERS", "店铺销售联动", "商品、库存和订单同步及批量上架的共享执行上限；同一店铺的变更串行处理。"),
      )),
    {"key": "CONCURRENCY_POLICY_REVISION", "file": "concurrency.py", "type": "int", "group": "并发控制", "label": "并发策略版本", "help": "完整保存迁移策略时一并落地；用于识别已确认的新策略，不代表历史全局并发。"},
    {"key": "SALES_EXECUTOR_ID", "file": "sales.py", "type": "str", "group": "通用配置",
     "label": "销售执行端名称", "help": "店铺绑定的执行端必须与此名称相同；本地默认 local，Oracle 可设 oracle。同一店铺只由一个销售中心执行。",
     "restart": True},
    {"key": "SALES_LIANDONG_TOKEN", "file": "sales.py", "type": "str", "group": "链动小铺",
     "label": "商户 Token", "help": "保存在当前部署 .env；保存后新销售操作立即读取，无须重启 worker。店铺的 Token 环境变量名须为 SALES_LIANDONG_TOKEN。",
     "secret": True},
    # ---- 通用配置 ----
    # ---- 定时任务 ----
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_ENABLED", "file": "email.py", "type": "bool", "group": "定时任务",
        "label": "自动查封号邮件", "help": "周期扫描支持的邮箱来源，识别 OpenAI 封号通知；关闭后仍可在账号页手动触发",
    },
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS", "file": "email.py", "type": "int", "group": "定时任务",
        "label": "查封号邮件间隔（秒）", "help": "两轮扫描之间的最短间隔，范围 900-604800；默认 21600（6 小时）",
    },
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_INITIAL_DELAY_SECONDS", "file": "email.py", "type": "int", "group": "定时任务",
        "label": "封号扫描首次延迟（秒）", "help": "服务启动后首次扫描封号邮件的等待时间；修改后重启调度线程生效，范围 5-3600",
    },
    {
        "key": "EMAIL_BUTLER_RISK_SCAN_LOOKBACK_DAYS", "file": "email.py", "type": "int", "group": "定时任务",
        "label": "封号邮件回看天数", "help": "扫描封号信号时向邮箱服务查询的历史天数，范围 1-365",
    },
    {
        "key": "AT_AUTO_REFRESH_ENABLED", "file": "codex.py", "type": "bool", "group": "定时任务",
        "label": "自动刷新账号 AT", "help": "临近过期时自动刷新 ChatGPT accessToken；关闭后仍可在账号页手动刷新",
    },
    {
        "key": "AT_REFRESH_SCAN_INTERVAL_SECONDS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "刷新账号 AT 间隔（秒）", "help": "两轮扫描之间的最短间隔，范围 300-86400；默认 3600（1 小时）",
    },
    {
        "key": "AT_REFRESH_BEFORE_HOURS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "AT 提前刷新窗口（小时）", "help": "ChatGPT access token 距离过期进入此窗口后才入队刷新，范围 1-168",
    },
    {
        "key": "AT_REFRESH_INITIAL_DELAY_SECONDS", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "AT 启动后首次巡检（秒）", "help": "服务启动后首次扫描 AT 的等待时间；修改后重启调度线程生效，范围 10-3600",
    },
    {
        "key": "AT_REFRESH_MAX_PER_CYCLE", "file": "codex.py", "type": "int", "group": "定时任务",
        "label": "AT 单轮最多刷新数", "help": "每轮最多加入刷新队列的账号数，范围 1-200",
    },
    # ---- WebUI 授权 ----
    {
        "key": "WEBUI_AUTH_CODE", "file": "codex.py", "type": "str", "group": "WebUI 授权",
        "label": "WebUI 授权码", "help": "仅保存在 .env（WEBUI_AUTH_CODE），避免出现在进程命令行中；保存后重启 WebUI 生效",
        "storage": "env", "secret": True,
    },
    {
        "key": "WEBUI_SESSION_SECRET", "file": "codex.py", "type": "str", "group": "WebUI 授权",
        "label": "Session 签名密钥", "help": "可选，保存在 .env（WEBUI_SESSION_SECRET）；不填则从固定授权码派生，修改授权码会使已有登录失效",
        "storage": "env", "secret": True,
    },
]
