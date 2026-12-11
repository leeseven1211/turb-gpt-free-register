#!/usr/bin/env python3
"""离线核对 Git 跟踪 Markdown；只读取仓库内的已跟踪正文。"""

from __future__ import annotations

import argparse
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import unquote, urlsplit


def blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match.group())


def prose(text: str) -> str:
    """保留行号，移除围栏、缩进代码和注释；行内代码另行处理。"""
    lines, fence = [], ""
    for line in text.splitlines(keepends=True):
        while re.match(r"^ {0,3}> ?", line):
            line = re.sub(r"^ {0,3}> ?", "", line, count=1)
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = ""
            lines.append("\n" if line.endswith("\n") else "")
        elif marker:
            fence = marker[1]
            lines.append("\n" if line.endswith("\n") else "")
        elif line.startswith(("    ", "\t")):
            lines.append("\n" if line.endswith("\n") else "")
        else:
            lines.append(line)
    return re.sub(r"<!--[\s\S]*?-->", blank, "".join(lines))


def without_inline_code(text: str) -> str:
    return re.sub(r"(?<![`\\])(`+)(?!`)[\s\S]*?(?<!`)\1(?!`)", blank, text)


def destination(text: str, start: int, inline: bool = False) -> tuple[str, int] | None:
    index = start
    while index < len(text) and text[index].isspace():
        index += 1
    begin = index
    if index < len(text) and text[index] == "<":
        end = text.find(">", index + 1)
        if end < 0 or "\n" in text[index:end]:
            return None
        value, index = text[index + 1:end], end + 1
    else:
        depth = 0
        while index < len(text):
            char = text[index]
            if char == "\\" and index + 1 < len(text):
                index += 2
                continue
            if char.isspace() or (char == ")" and depth == 0):
                break
            depth += (char == "(") - (char == ")")
            index += 1
        if depth:
            return None
        value = text[begin:index]
    if inline:
        tail = re.match(r"\s*(?:\"[^\"]*\"|'[^']*'|\([^)]*\))?\s*\)", text[index:])
        if not tail:
            return None
        index += tail.end()
    return unescape(re.sub(r"\\([^\w\s])", r"\1", value)), index


def reference_key(value: str) -> str:
    return " ".join(value.split()).casefold()


def closing_bracket(text: str, start: int) -> int | None:
    depth, index = 1, start + 1
    while index < len(text):
        char = text[index]
        if char == "\\":
            index += 2
            continue
        depth += (char == "[") - (char == "]")
        if not depth:
            return index + 1
        index += 1
    return None


def markdown_links(text: str) -> list[tuple[int, str]]:
    definitions = {}
    pattern = r"^ {0,3}\[([^\]\n]+)\]:[ \t]*(.*)$"
    for match in re.finditer(pattern, text, re.MULTILINE):
        parsed = destination(match[2], 0)
        if parsed and not match[1].startswith("^"):
            definitions.setdefault(reference_key(match[1]), parsed[0])
    text = re.sub(pattern, blank, text, flags=re.MULTILINE)
    links, tails = [], []
    for match in re.finditer(r"(?<!\\)\[", text):
        if any(start <= match.start() < end for start, end in tails):
            continue
        end = closing_bracket(text, match.start())
        if end is None:
            continue
        label, value = text[match.end():end - 1], None
        if text[end:end + 1] == "(":
            parsed = destination(text, end + 1, inline=True)
            if parsed:
                value, consumed = parsed
                tails.append((end, consumed))
        else:
            explicit = re.match(r"\[([^\]\n]*)\]", text[end:])
            key = explicit[1] or label if explicit else label
            value = definitions.get(reference_key(key))
            if explicit:
                tails.append((end, end + explicit.end()))
        if value is not None:
            links.append((text.count("\n", 0, match.start()) + 1, value))
    return links


class HtmlLinks(HTMLParser):
    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.anchors: set[str] = set()
        self.links: list[tuple[int, str]] = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        for name in ("id", "name") if tag == "a" else ("id",):
            if attributes.get(name):
                self.anchors.add(attributes[name])
        key = {"a": "href", "img": "src"}.get(tag)
        if key and attributes.get(key):
            self.links.append((self.getpos()[0], attributes[key]))


def headings(text: str) -> tuple[set[str], list[int]]:
    anchors, empty, used = set(), [], set()
    lines = text.splitlines()
    for index, line in enumerate(lines):
        atx = re.match(r"^ {0,3}#{1,6}(?:[ \t]+(.*)|[ \t]*)$", line)
        if atx:
            title = (atx[1] or "").strip()
            title = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", title).strip()
        elif index + 1 < len(lines) and line.strip() and re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", lines[index + 1]):
            title = line.strip()
        else:
            continue
        title = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", title)
        title = re.sub(r"(`+)(.*?)\1", lambda match: escape(match[2]), title)
        title = unescape(re.sub(r"<[^>]*>", "", title))
        if not title.strip("`*_~ "):
            empty.append(index + 1)
        slug = "".join(char for char in title.lower() if char in "-_" or not unicodedata.category(char).startswith(("P", "S")))
        slug = re.sub(r"\s", "-", slug)
        candidate, number = slug, 0
        while candidate in used:
            number += 1
            candidate = f"{slug}-{number}"
        used.add(candidate)
        anchors.add(candidate)
    return anchors, empty


def tracked_markdown(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--full-name"],
        capture_output=True, check=True,
    )
    return sorted(Path(name.decode("utf-8")) for name in result.stdout.split(b"\0") if name and Path(name.decode("utf-8")).suffix.lower() in {".md", ".markdown"})


def check_documents(root: Path) -> list[str]:
    documents, issues = {}, []
    for relative in tracked_markdown(root):
        path = root / relative
        if not path.resolve().is_relative_to(root):
            issues.append(f"{relative}:1: Markdown 目标越出仓库")
            continue
        if path.is_symlink():
            issues.append(f"{relative}:1: 不读取 Markdown 符号链接")
            continue
        try:
            text = prose(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            issues.append(f"{relative}:1: 无法读取已跟踪 Markdown")
            continue
        anchors, empty = headings(text)
        text = without_inline_code(text)
        html = HtmlLinks(text)
        documents[path.resolve()] = (anchors | html.anchors, markdown_links(text) + html.links)
        issues.extend(f"{relative}:{line}: 标题为空" for line in empty)
    for source, (_, links) in documents.items():
        for line, value in links:
            if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", value) or value.startswith("//"):
                continue
            try:
                parsed = urlsplit(value)
                part, fragment = unquote(parsed.path), unquote(parsed.fragment)
                target = (root / part.lstrip("/") if part.startswith("/") else source.parent / part) if part else source
                target = target.resolve()
                if not target.is_relative_to(root):
                    problem = "链接目标越出仓库"
                elif not target.exists():
                    problem = f"本地目标不存在: {value}"
                elif fragment and target in documents and fragment not in documents[target][0]:
                    problem = f"锚点不存在: {value}"
                elif fragment and target.suffix.lower() in {".md", ".markdown"} and target not in documents:
                    problem = "锚点目标不是可读取的 Git 跟踪 Markdown"
                else:
                    continue
            except (OSError, ValueError, RuntimeError):
                problem = "无法解析本地链接"
            issues.append(f"{source.relative_to(root)}:{line}: {problem}")
    return sorted(set(issues))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    try:
        issues = check_documents(args.root.resolve())
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        print(".:1: 无法读取 Git 跟踪 Markdown 清单")
        return 2
    for issue in issues:
        print(issue)
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
