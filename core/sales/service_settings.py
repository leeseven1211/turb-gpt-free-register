"""店铺与来源配置校验。"""
from __future__ import annotations

from . import service


def executor_id():
    return str(service.sales_config.SALES_EXECUTOR_ID or "").strip()


def require_executor():
    current = service.executor_id()
    if not current:
        raise service.SalesError("sales_executor_disabled", "当前部署未配置销售执行端", 403)
    return current


def require_shop(shop_id, *, conn=None, allow_archived=False):
    shop = (conn or service.store).get_shop(service.jobs.positive_id(shop_id))
    if shop is None:
        raise service.SalesError("sales_shop_not_found", "店铺不存在", 404)
    if shop["owner_id"] != service.require_executor():
        raise service.SalesError("shop_executor_mismatch", "当前执行端无权操作此店铺", 403)
    if shop.get("archived_at") and not allow_archived:
        raise service.SalesError("sales_shop_archived", "店铺已归档，不能继续执行此操作", 409)
    return shop


def _shop_settings(shop):
    return tuple(shop[key] for key in ("platform", "base_url", "token_env", "owner_id", "external_shop_id"))


def _same_shop(shop, *, conn, allow_archived=False):
    service.jobs.lock(conn, f"shop:{shop['id']}")
    current = service.require_shop(shop["id"], conn=conn, allow_archived=allow_archived)
    if service._shop_settings(current) != service._shop_settings(shop):
        raise service.SalesError("shop_configuration_changed", "店铺配置已变更，请重新执行操作", 409)
    return current


def _product(shop_id, product_id, *, conn=None):
    product = (conn or service.store).get_product(service.jobs.positive_id(product_id))
    if product is None:
        raise service.SalesError("sales_product_not_found", "销售商品不存在", 404)
    if product["shop_id"] != shop_id:
        raise service.SalesError("product_shop_mismatch", "商品不属于目标店铺", 409)
    return product


def binding(shop, product):
    return {
        "external_shop_id": shop["external_shop_id"], "external_product_id": product["external_product_id"],
        "goods_key": product["goods_key"],
    }


def _same_product(shop, product, *, conn):
    current = service._product(shop["id"], product["id"], conn=conn)
    if service.binding(shop, current) != service.binding(shop, product):
        raise service.SalesError("listing_target_changed", "店铺商品标识已变更", 409)
    return current


def _source_record(source_id, *, conn=None):
    if not isinstance(source_id, str) or not service.re.fullmatch(r"[a-z0-9_-]{1,40}", source_id):
        raise service.SalesError("sales_invalid_source_id", "来源 ID 格式不正确")
    source = (conn or service.store).get_source(source_id)
    if source is None:
        raise service.SalesError("sales_source_not_found", "账号来源不存在", 404)
    if not source["enabled"]:
        raise service.SalesError("sales_source_disabled", "账号来源已停用", 409)
    return source


def _source(source_id):
    return service.account_source(service._source_record(source_id))


def save_source(data):
    service.require_executor()
    source_id = data.get("id")
    if not isinstance(source_id, str) or not service.re.fullmatch(r"[a-z0-9_-]{1,40}", source_id):
        raise service.SalesError("sales_invalid_source_id", "来源 ID 格式不正确")
    fields = ("id", "name", "kind", "base_url", "auth_env", "enabled")
    service.store.init()
    with service.sales_scope() as conn:
        service.jobs.lock(conn, "source-settings")
        existing = conn.get_source(source_id)
        saved = {key: existing[key] for key in fields} if existing else {}
        saved.update(data)
        if (saved.get("kind") == "local" and source_id != "local") or (
            source_id == "local" and (saved.get("kind", "local") != "local" or saved.get("base_url"))
        ):
            raise service.SalesError("source_local_identity_invalid", "本地来源只能使用内置 local 标识和本机存储")
        if existing and any(saved[key] != existing[key] for key in ("kind", "base_url")):
            if conn.has_source_items(source_id):
                raise service.SalesError("source_identity_immutable", "此来源已有账号条目，不能改绑到另一部署", 409)
        return conn.save_source(saved)


def save_shop(data):
    service.require_executor()
    shop_id = data.get("id")
    if shop_id is None:
        return service.store.save_shop(data)
    shop = service.require_shop(shop_id)
    proposed = {**shop, **data}
    sensitive_change = any(proposed[key] != shop[key] for key in ("platform", "base_url", "token_env"))
    if sensitive_change and shop["external_shop_id"]:
        service._checked_adapter(proposed)
    service.operations.init()
    with service.sales_scope() as conn:
        current = service._same_shop(shop, conn=conn)
        if (sensitive_change or proposed["owner_id"] != shop["owner_id"]) and any(
            job.get("shop_id") == shop_id for job in service.jobs.active_payloads(conn=conn)
        ):
            raise service.SalesError("shop_config_busy", "店铺仍有排队或执行中的任务，请在任务结束后修改接入或执行端", 409)
        return conn.save_shop({
            key: data.get(key, current[key]) for key in (
                "id", "name", "platform", "base_url", "token_env", "external_shop_id", "enabled", "owner_id", "sync_interval",
            )
        })


def delete_shop(shop_id):
    """删除无历史店铺，或归档仍保留销售历史的店铺。"""
    current_owner = service.require_executor()
    service.operations.init()
    with service.sales_scope() as conn:
        service.jobs.lock(conn, f"shop:{service.jobs.positive_id(shop_id)}")
        shop = service.require_shop(shop_id, conn=conn, allow_archived=True)
        if shop["owner_id"] != current_owner:
            raise service.SalesError("shop_executor_mismatch", "当前执行端无权操作此店铺", 403)
        if not shop.get("archived_at") and any(
            job.get("shop_id") == shop["id"] for job in service.jobs.active_payloads(conn=conn)
        ):
            raise service.SalesError("shop_delete_busy", "店铺仍有排队或执行中的任务，请在任务结束后删除", 409)
        return conn.delete_shop(shop["id"])
