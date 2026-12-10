# Turb GPT 注册与账号管理工具

Turb 是管理 ChatGPT / OpenAI 注册任务、账号和 Codex 凭证的中文控制台。日常操作使用 WebUI，命令行入口是 `main.py`。PostgreSQL 保存账号、任务记录和资源归属。[项目仓库](https://github.com/leeseven1211/turb-gpt-free-register)

## 控制台可以做什么

- **总览与任务中心**显示注册统计、批次进度、逐次执行结果、日志和错误原因。
- **账号、Team 与贩卖区**可筛选账号、查看成员和邀请，管理待售条目、库存及成交记录。
- **邮箱、代理与配置**用于维护资源库存、查看使用情况，设置各类任务的并发和运行参数。

## 首次运行

在新的 Git 工作副本中准备 Python 3.11+ 和独立 PostgreSQL 数据库。CI 使用 Python 3.12、PostgreSQL 16。Python 依赖锁以 macOS x86_64 上的 CPython 3.12.13 为基线。重新构建 Vue 前端需要 Node.js 22.12+，部署可使用仓库已提交的静态产物。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
```

在 `.env` 填写 `DATABASE_URL`，为新实例设置稳定的 `TURB_MAIL_CONSUMER_ID` 和登录授权码 `WEBUI_AUTH_CODE`。会话签名密钥 `WEBUI_SESSION_SECRET` 可选。以下命令先预览配置，再为该实例初始化加密运行配置。保存生成的主密钥，后续运行参数在 WebUI「配置」中管理。

```sh
.venv/bin/python tools/migrations/migrate_runtime_config.py --source-root . --dry-run
.venv/bin/python tools/migrations/migrate_runtime_config.py --source-root . --apply
```

首次在**独立、未托管的本地开发实例**试用，可用以下命令启动 Waitress web 和 worker。web 受理请求，worker 执行后台任务。启动后在登录页输入配置的授权码。[本地开发登录页](http://127.0.0.1:8010/login)

```sh
export TURB_INSTANCE_ID=turb-dev TURB_RUNTIME_DIR="$HOME/.local/state/turb-dev" PORT=8010
./webui.sh start all
```

## 已有部署

本机 launchd 和 Oracle systemd 分别管理各自的 web、worker 和数据库配置。在仓库根目录运行 `python3 tools/deploy.py local --check` 或 `python3 tools/deploy.py oracle --check` 可只读核对健康、就绪和登录端点。本机托管实例通常从 [8000 端口登录](http://127.0.0.1:8000/login)。

## 本地 L 接码服务

L 是可选的外部接码服务。客户端从 `L_API_BASE` 读取服务地址，使用 `L_ADMIN_AUTH_CODE` 做 Bearer 鉴权。成功完成与取消采用不同的收口逻辑。[客户端实现](core/sms/provider.py)

## 文档与许可

[文档导航](docs/README.md) · [前端开发](frontend/README.md) · [仓库协作规则](AGENTS.md)

本项目采用 [MIT 许可证](LICENSE)。`protocol_oss_2` 引用的 wangshen233 上游组件采用 AGPL-3.0，来源、固定版本及组件许可证见[上游声明](core/kernels/protocol/protocol_oss_2/upstream/UPSTREAM.md)。
