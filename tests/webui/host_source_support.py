"""按页面真实加载入口收集源码，供现有页面契约断言使用。"""
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit


def rendered_script_assets(html):
    class Scripts(HTMLParser):
        def __init__(self):
            super().__init__()
            self.paths = []

        def handle_starttag(self, tag, attributes):
            if tag != "script":
                return
            path = urlsplit(dict(attributes).get("src", "")).path
            if path.startswith("/static/"):
                self.paths.append(path.removeprefix("/static/"))

    parser = Scripts()
    parser.feed(html)
    return tuple(dict.fromkeys(parser.paths))


def rendered_style_assets(html):
    class Styles(HTMLParser):
        def __init__(self):
            super().__init__()
            self.paths = []

        def handle_starttag(self, tag, attributes):
            if tag != "link":
                return
            attrs = dict(attributes)
            if attrs.get("rel") != "stylesheet":
                return
            path = urlsplit(attrs.get("href", "")).path
            if path.startswith("/static/"):
                self.paths.append(path.removeprefix("/static/"))

    parser = Styles()
    parser.feed(html)
    return tuple(dict.fromkeys(parser.paths))


def config_style_source():
    entry = Path(__file__).resolve().parents[2] / "frontend/src/features/config/config.css"

    def read(path):
        source = path.read_text(encoding="utf-8")
        return re.sub(
            r'@import\s+["\']([^"\']+)["\'];',
            lambda match: read(path.parent / match.group(1)), source,
        )

    return " ".join(read(entry).split())
