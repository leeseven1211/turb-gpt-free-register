"""Team 操作接缝回归使用的最小 HTTP 客户端。"""
from __future__ import annotations
import logging
from flask import Flask
from webui.routes.operations import create_operations_blueprint
from webui.runtime import WebUIContext


def _client():
    app = Flask(__name__)
    app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
    return app.test_client()
