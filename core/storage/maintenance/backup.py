"""Oracle 备份数据库目标核验与数据库工具调用。"""
import ipaddress
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values
from psycopg.conninfo import conninfo_to_dict


def fail(reason):
    raise SystemExit(f"Turb 备份目标校验失败：{reason}")


def validate_target(bootstrap, container_name):
    try:
        raw = dotenv_values(bootstrap, interpolate=False).get("DATABASE_URL") or ""
        if not raw.startswith(("postgresql://", "postgres://")):
            fail("DATABASE_URL 必须为显式 PostgreSQL URL")
        connection = conninfo_to_dict(raw)
    except Exception:
        fail("DATABASE_URL 格式无效")

    database = connection.get("dbname", "")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", database):
        fail("数据库名缺失或包含不支持的字符")
    override = os.getenv("TURB_BACKUP_DATABASE")
    if override is not None and override != database:
        fail("TURB_BACKUP_DATABASE 与启动配置的数据库不一致")
    if connection.get("service") or connection.get("hostaddr"):
        fail("不支持通过 service 或 hostaddr 间接指定目标")
    host = connection.get("host", "")
    try:
        addresses = [ipaddress.ip_address(value) for value in (
            ("127.0.0.1", "::1") if host == "localhost" else (host,)
        )]
        port = int(connection.get("port", "5432"))
    except ValueError:
        fail("仅支持明确的本机回环地址和单一端口")
    if not addresses or not all(address.is_loopback for address in addresses) or not 1 <= port <= 65535:
        fail("数据库连接必须指向本机回环地址和有效端口")

    try:
        inspected = subprocess.run(
            ["docker", "inspect", "--type", "container", container_name],
            capture_output=True, text=True, check=True,
        )
        containers = json.loads(inspected.stdout)
    except (OSError, subprocess.CalledProcessError, ValueError):
        fail("无法读取目标 PostgreSQL 容器状态")
    if not isinstance(containers, list) or len(containers) != 1:
        fail("目标必须对应唯一容器")
    container = containers[0]
    container_id = container.get("Id", "")
    if not re.fullmatch(r"[a-f0-9]{64}", container_id) or not container.get("State", {}).get("Running"):
        fail("目标容器未运行或身份无效")
    bindings = container.get("NetworkSettings", {}).get("Ports", {}).get("5432/tcp") or []
    matched = False
    for binding in bindings:
        if str(binding.get("HostPort")) != str(port):
            continue
        try:
            bound = ipaddress.ip_address(binding.get("HostIp", ""))
        except ValueError:
            continue
        if any(bound == address or (bound.is_unspecified and bound.version == address.version) for address in addresses):
            matched = True
    if not matched:
        fail("启动配置地址/端口未映射到所选容器的 PostgreSQL 5432 端口")
    # 后续固定容器 ID，避免容器名称在核验与导出之间被另一实例复用。
    return container_id, database


def export_database(container_id, database, destination):
    destination = Path(destination)
    with (destination / "database.dump.pending").open("wb") as stream:
        subprocess.run(["docker", "exec", "-u", "postgres", container_id, "pg_dump",
                        "-U", "postgres", "-h", "127.0.0.1", "-p", "5432", "-d", database, "-Fc"],
                       stdout=stream, check=True)
    with (destination / "database.dump.pending").open("rb") as dump, (destination / "database.toc").open("wb") as toc:
        subprocess.run(["docker", "exec", "-i", "-u", "postgres", container_id, "pg_restore", "--list"],
                       stdin=dump, stdout=toc, check=True)


def main():
    if sys.argv[1] == "target":
        print(*validate_target(sys.argv[2], sys.argv[3]))
    elif sys.argv[1] == "export":
        export_database(*sys.argv[2:])
    else:
        fail("备份操作无效")


if __name__ == "__main__":
    main()
