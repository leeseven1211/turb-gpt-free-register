"""按回调契约传递本轮 ChatGPT 会话，兼容历史 driver 单参入口。"""
from __future__ import annotations

from inspect import signature


def invoke_setup_callback(callback, driver, session_info: dict | None):
    """调用前确定参数形状；回调自身的 TypeError 必须原样传播且不能重放。"""
    try:
        parameters = signature(callback)
    except (TypeError, ValueError):
        # 无法检查的历史扩展回调沿用原来的单参契约。
        return callback(driver)
    for args, kwargs in (
        ((driver, session_info), {}),
        ((driver,), {"session_info": session_info}),
    ):
        try:
            parameters.bind(*args, **kwargs)
        except TypeError:
            continue
        return callback(*args, **kwargs)
    parameters.bind(driver)
    return callback(driver)
