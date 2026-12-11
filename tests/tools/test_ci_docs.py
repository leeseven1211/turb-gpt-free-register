"""使用临时 Git 仓库验证文档检查器的真实命令行行为。"""

from pathlib import Path
import subprocess
import sys

import pytest


CHECKER = Path(__file__).resolve().parents[2] / "tools/ci/check_docs.py"


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def write_files(repo, files):
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "--all"], check=True)


def check(repo):
    return subprocess.run(
        [sys.executable, str(CHECKER), "--root", str(repo)],
        cwd=repo,
        text=True,
        capture_output=True,
        check=False,
    )


def test_missing_document_and_image_report_the_referring_lines(repo):
    write_files(repo, {"README.md": "# 指南\n[旧文档](old.md)\n![图](lost.png)\n"})
    result = check(repo)
    assert result.returncode == 1
    assert "README.md:2:" in result.stdout and "old.md" in result.stdout
    assert "README.md:3:" in result.stdout and "lost.png" in result.stdout


def test_nested_readme_paths_and_encoded_image_names_resolve_from_the_reader(repo):
    write_files(repo, {
        "README.md": "# 首页\n[子模块](module/README.md#部署与验证)\n",
        "module/README.md": (
            "# 模块\n## 部署与验证\n[首页](../README.md#首页)\n"
            "![图片](<../assets/a (b).png> \"图\")\n"
            "![图片](../assets/a%20%28b%29.png)\n"
            "[目录](../assets/)\n[根路径](/README.md#首页)\n"
        ),
        "assets/a (b).png": "fixture",
    })
    result = check(repo)
    assert result.returncode == 0, result.stdout + result.stderr


def test_anchor_lookup_supports_duplicate_headings_inline_code_and_explicit_ids(repo):
    write_files(repo, {
        "README.md": (
            "[首次](guide.md#api-调用)\n[重复](guide.md#api-调用-1)\n"
            "[手写](guide.md#stable)\n[旧标题](guide.md#old)\n"
        ),
        "guide.md": "# `API` 调用\n## API 调用\n<a id=\"stable\"></a>\n",
    })
    result = check(repo)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ["README.md:4: 锚点不存在: guide.md#old"]


def test_fenced_inline_and_indented_code_and_external_links_are_not_checked(repo):
    write_files(repo, {"README.md": (
        "# 示例\n```md\n[例子](missing.md)\n##\n```\n"
        "~~~markdown\n![例子](missing.png)\n~~~\n"
        "`[行内](missing.md)` 和 `` `[示例](missing.md)` ``\n"
        "    [缩进代码](missing.md)\n"
        "[外链](https://example.invalid/a#x) [邮件](mailto:nobody@example.invalid)\n"
        "[其他协议](ssh://example.invalid/a) [站外](//example.invalid/a)\n"
        "`docs/<name>.md`、`logs/run/{id}`、`[示例](sample.md)`\n"
    )})
    result = check(repo)
    assert result.returncode == 0, result.stdout + result.stderr


def test_reference_links_images_and_titles_are_checked_without_checking_unused_defs(repo):
    write_files(repo, {
        "README.md": (
            "[说明][doc]\n![截图][image]\n[short]\n"
            "[doc]: <guide.md#章节> \"说明\"\n"
            "[image]: gone.png\n[short]: gone.md\n[unused]: sample.md\n"
        ),
        "guide.md": "章节\n====\n",
    })
    result = check(repo)
    assert result.returncode == 1
    assert len(result.stdout.splitlines()) == 2
    assert "README.md:2:" in result.stdout and "gone.png" in result.stdout
    assert "README.md:3:" in result.stdout and "gone.md" in result.stdout


def test_empty_headings_are_reported_but_code_only_headings_are_valid(repo):
    write_files(repo, {"README.md": "# 正文\n##\n### ###\n## `API`\n"})
    result = check(repo)
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "README.md:2: 标题为空", "README.md:3: 标题为空",
    ]


def test_deleted_document_is_found_via_remaining_tracked_reference(repo):
    write_files(repo, {"README.md": "[旧入口](old.md)\n", "old.md": "# 原入口\n"})
    (repo / "old.md").unlink()
    subprocess.run(["git", "-C", str(repo), "add", "-u"], check=True)
    (repo / "private.md").write_text("[不应读取](secret.md)\n", encoding="utf-8")
    result = check(repo)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ["README.md:1: 本地目标不存在: old.md"]


def test_symlinked_markdown_outside_the_repository_is_not_read(repo, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "private.md"
    outside.write_text("[不得显示](private-secret.md)\n", encoding="utf-8")
    write_files(repo, {"README.md": "[目标](linked.md#private)\n"})
    (repo / "linked.md").symlink_to(outside)
    subprocess.run(["git", "-C", str(repo), "add", "linked.md"], check=True)
    result = check(repo)
    assert result.returncode == 1
    assert "private-secret" not in result.stdout + result.stderr
    assert "README.md:1:" in result.stdout
    assert "越出仓库" in result.stdout


def test_non_repository_root_fails_without_a_traceback(tmp_path):
    result = check(tmp_path)
    assert result.returncode == 2
    assert "Traceback" not in result.stdout + result.stderr
    assert "Git" in result.stdout


def test_empty_alt_and_nested_linked_images_are_all_checked(repo):
    write_files(repo, {"README.md": (
        "![](empty-alt.png)\n[![截图](nested.png)](target.md)\n"
    )})
    result = check(repo)
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "README.md:1: 本地目标不存在: empty-alt.png",
        "README.md:2: 本地目标不存在: nested.png",
        "README.md:2: 本地目标不存在: target.md",
    ]


def test_code_markup_inside_heading_keeps_its_visible_anchor_text(repo):
    write_files(repo, {"README.md": "# `<API>`\n[标题](#api)\n"})
    result = check(repo)
    assert result.returncode == 0, result.stdout + result.stderr


def test_html_images_local_anchors_and_raw_parentheses_in_paths(repo):
    write_files(repo, {
        "README.md": (
            '<img src="assets/a(b).png" />\n![图](assets/a(b).png)\n'
            '<a href="guide.md#stable">正文</a>\n<img src="lost.png">\n'
        ),
        "assets/a(b).png": "fixture",
        "guide.md": '<div id="stable"></div>\n',
    })
    result = check(repo)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ["README.md:4: 本地目标不存在: lost.png"]
