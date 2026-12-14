"""退役归档的有界增量 JSON 解码。"""
from __future__ import annotations


class _Reader:
    """标准库增量 JSON 读取器；缓存最多一个有上限的值和一个读取块。"""
    def __init__(self, stream):
        self.stream, self.buffer, self.position = stream, "", 0
        self.eof, self.total = False, 0
        self.decoder = owner.json.JSONDecoder()

    def fill(self):
        if self.eof:
            return False
        self.buffer = self.buffer[self.position:]
        self.position = 0
        block = self.stream.read(owner._CHUNK)
        self.total += len(block)
        if self.total > owner._MAX_EXPANDED:
            raise ValueError("retired_features_archive_expanded_limit")
        self.eof = not block
        self.buffer += block
        return bool(block)

    def peek(self):
        while True:
            while self.position < len(self.buffer) and self.buffer[self.position] in " \t\r\n":
                self.position += 1
            if self.position < len(self.buffer):
                return self.buffer[self.position]
            if not self.fill():
                return ""

    def expect(self, character):
        if self.peek() != character:
            raise ValueError("retired_features_archive_invalid_json")
        self.position += 1

    def value(self):
        self.peek()
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.position)
                # 一个数字可能刚好跨读取块边界；读到分隔符之后才接受它。
                if end == len(self.buffer) and not self.eof:
                    if self.fill():
                        continue
                    value, end = self.decoder.raw_decode(self.buffer, self.position)
                if end < len(self.buffer) and self.buffer[end] not in ":,]} \t\r\n":
                    # raw_decode 会把块尾的 1. 或 1e 暂时识别为 1；分隔符完整前不能接受。
                    if len(self.buffer) - self.position > owner._MAX_VALUE:
                        raise ValueError("retired_features_archive_value_limit")
                    if not self.fill():
                        raise ValueError("retired_features_archive_invalid_json")
                    continue
                if end - self.position > owner._MAX_VALUE:
                    raise ValueError("retired_features_archive_value_limit")
                self.position = end
                return value
            except owner.json.JSONDecodeError as exc:
                if len(self.buffer) - self.position > owner._MAX_VALUE:
                    raise ValueError("retired_features_archive_value_limit") from exc
                if not self.fill():
                    raise ValueError("retired_features_archive_invalid_json") from exc


def _walk(raw):
    raw.seek(0)
    with owner.gzip.GzipFile(fileobj=raw, mode="rb") as zipped:
        with owner.io.TextIOWrapper(zipped, encoding="utf-8") as stream:
            reader = owner._Reader(stream)
            reader.expect("{")
            seen, version = set(), None
            first = True
            while reader.peek() != "}":
                if not first:
                    reader.expect(",")
                first = False
                name = reader.value()
                if not isinstance(name, str) or name in seen:
                    raise ValueError("retired_features_archive_duplicate_field")
                seen.add(name)
                reader.expect(":")
                if reader.peek() == "[":
                    reader.expect("[")
                    yield "start", name, None
                    first_row = True
                    while reader.peek() != "]":
                        if not first_row:
                            reader.expect(",")
                        first_row = False
                        row = reader.value()
                        if name in owner._SECTIONS and not isinstance(row, dict):
                            raise ValueError("retired_features_archive_invalid_row")
                        yield "row", name, row
                    reader.expect("]")
                    yield "end", name, None
                else:
                    if name in owner._SECTIONS:
                        raise ValueError("retired_features_archive_invalid_section")
                    value = reader.value()
                    if name == "version":
                        version = value
                    yield "value", name, value
            reader.expect("}")
            if reader.peek() or version != 1 or "tasks" not in seen:
                raise ValueError("retired_features_archive_invalid_envelope")


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.retired_archives as owner
