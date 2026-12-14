"""部署工具的显式文件清单；不扩大其他工具的免重启范围。"""

DEPLOY_TOOL_PATHS = frozenset({
    "tools/deploy.py",
    "tools/deploy_local.py",
    "tools/deploy_oracle.py",
    "tools/deploy_plan.py",
    "tools/deploy_transport.py",
    "tools/deploy_execute.py",
    "tools/deploy_oracle_manager.py",
    "tools/deploy_oracle_drain.py",
    "tools/deploy_oracle_runtime.py",
    "tools/deploy_oracle_environment.py",
    "tools/deploy_oracle_receipts.py",
    "tools/deploy_oracle_execute.py",
    "tools/deploy_local_artifacts.py",
    "tools/deploy_local_runtime.py",
    "tools/deploy_local_execute.py",
    "tools/deploy_files.py",
})
