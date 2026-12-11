"""注册国家配置、作业冻结国家和历史线路回退。"""

import re


def _normalize_registration_country(value: object) -> str:
    """归一化一个历史任务中可能保存的出口国家。"""
    country = str(value or "").strip().upper()
    if not country:
        return ""
    try:
        from config.countries import ISO_3166_ALPHA2

        return country if country in ISO_3166_ALPHA2 else ""
    except Exception:
        # 配置/测试兼容入口不应因为国家目录不可用而阻断重跑；两位字母
        # 仍是旧任务实际出口字段可安全恢复的最小格式。
        return country if len(country) == 2 and country.isalpha() else ""


def _registration_countries_from_config() -> list[str]:
    """解析「注册国家」多选配置，保持顺序并去重。

    配置保存为逗号分隔的 ISO 两位国家码；单个值仍兼容。无效项直接拒绝，
    避免任务悄悄落到错误的出口国家。
    """
    from config import register as register_cfg

    raw = str(getattr(register_cfg, "REGISTRATION_COUNTRY", "") or "")
    countries: list[str] = []
    for part in re.split(r"[,，\s]+", raw):
        if not part.strip():
            continue
        country = _normalize_registration_country(part)
        if not country:
            raise ValueError("请在注册主链路选择有效的注册国家")
        if country not in countries:
            countries.append(country)
    if not countries:
        raise ValueError("请在注册主链路选择有效的注册国家")
    return countries


def _snapshot_registration_country(snapshot: object) -> str:
    if not isinstance(snapshot, dict):
        return ""
    # proxy_country 是当前快照字段；其余名称只为兼容早期实验快照，不能
    # 覆盖已经存在的当前字段。
    for key in ("proxy_country", "registration_proxy_country", "country"):
        country = _normalize_registration_country(snapshot.get(key))
        if country:
            return country
    # 多选配置冻结的候选列表只作兜底；正常任务都会带上入队时随机选中的
    # proxy_country。
    countries = snapshot.get("proxy_countries")
    if isinstance(countries, (list, tuple)):
        for item in countries:
            country = _normalize_registration_country(item)
            if country:
                return country
    return ""


def _historical_registration_country(job: dict | None) -> str:
    """从旧任务记录恢复实际出口国家，不读取当前配置。"""
    if not isinstance(job, dict):
        return ""
    containers: list[dict] = [job]
    raw_data = job.get("data")
    if isinstance(raw_data, dict):
        containers.append(raw_data)
        for key in ("result", "route", "proxy", "proxy_info", "network"):
            nested = raw_data.get(key)
            if isinstance(nested, dict):
                containers.append(nested)
    # proxy_region 是当前任务字段；exitcountry 等名称覆盖历史导出/供应商
    # 结果字段。按实际出口优先于旧配置字段，避免把旧 provider/source 当成
    # 国家选择。
    for container in containers:
        for key in (
            "proxy_region",
            "exitcountry",
            "exit_country",
            "proxy_exit_country",
            "proxy_country",
            "proxy_country_code",
        ):
            country = _normalize_registration_country(container.get(key))
            if country:
                return country
    return ""


def _registration_proxy_country_for_job(job: dict | None) -> str:
    """返回注册任务领取代理时应使用的冻结国家。

    新任务由 config_snapshot.proxy_country 固定国家。历史任务没有该字段时
    先恢复已经记录的实际线路国家，最后才使用当前注册国家。
    """
    snapshot = None
    if isinstance(job, dict):
        snapshot = job.get("config_snapshot")
        if not isinstance(snapshot, dict):
            raw_data = job.get("data")
            if isinstance(raw_data, dict):
                snapshot = raw_data.get("config_snapshot")
    country = _snapshot_registration_country(snapshot)
    if country:
        return country
    country = _historical_registration_country(job)
    if country:
        return country
    return _registration_countries_from_config()[0]
