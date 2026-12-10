from pathlib import Path
from tempfile import mkdtemp
from types import SimpleNamespace
from unittest import TestCase, mock

from webui.assets import page_asset_version


class PageAssetTemplateIncludeTests(TestCase):
    def setUp(self):
        self.root = Path(mkdtemp(prefix="turb-asset-includes-")).resolve()
        self.addCleanup(self.remove_fixture)
        self.index = self.root / "templates/index.html"
        self.partial = self.root / "templates/partials/scripts.html"
        self.asset = self.root / "static/bridge.js"
        self.app = SimpleNamespace(
            root_path=str(self.root), static_folder=str(self.asset.parent), template_folder="templates"
        )
        self.partial.parent.mkdir(parents=True)
        self.asset.parent.mkdir()

    def remove_fixture(self):
        for path in sorted(self.root.rglob("*"), key=lambda path: len(path.parts), reverse=True):
            if path.is_symlink() or path.is_file():
                path.unlink()
            else:
                path.rmdir()
        self.root.rmdir()

    def test_nested_include_contents_and_linked_asset_contribute_to_version(self):
        self.index.write_text("{% include 'partials/layout.html' %}", encoding="utf-8")
        (self.partial.parent / "layout.html").write_text(
            '{%- include "partials/scripts.html" -%}', encoding="utf-8"
        )
        script = "{{ url_for('static', filename='bridge.js', v=asset_version) }}"
        self.partial.write_text(script, encoding="utf-8")
        self.asset.write_bytes(b"bridge-one")
        before = page_asset_version(self.app)

        self.partial.write_text(script + "\n", encoding="utf-8")
        after_template = page_asset_version(self.app)
        self.assertNotEqual(after_template, before)

        self.asset.write_bytes(b"bridge-two")
        self.assertNotEqual(page_asset_version(self.app), after_template)

    def test_repeated_requests_reuse_cached_reads_with_cyclic_include(self):
        self.index.write_text("{% include 'partials/scripts.html' %}", encoding="utf-8")
        self.partial.write_text(
            "{{ url_for('static', filename='bridge.js') }}{% include 'index.html' %}", encoding="utf-8"
        )
        self.asset.write_bytes(b"bridge")
        original = Path.read_bytes
        reads = []

        def record_read(path):
            reads.append(path)
            return original(path)

        with mock.patch.object(Path, "read_bytes", record_read):
            before = page_asset_version(self.app)
            self.assertCountEqual(reads, [self.index, self.partial, self.asset])
            reads.clear()
            self.assertEqual(page_asset_version(self.app), before)
            self.assertEqual(reads, [])

    def test_missing_include_is_tracked_when_it_appears_and_disappears(self):
        self.index.write_text("{% include 'partials/scripts.html' ignore missing %}", encoding="utf-8")
        missing = page_asset_version(self.app)
        self.partial.write_text("<script></script>", encoding="utf-8")
        self.assertNotEqual(page_asset_version(self.app), missing)
        self.partial.unlink()
        self.assertEqual(page_asset_version(self.app), missing)

    def test_include_paths_cannot_read_templates_outside_the_template_root(self):
        external = self.root / "external.html"
        external.write_text("outside", encoding="utf-8")
        self.partial.symlink_to(external)
        self.index.write_text(
            "{% include '../external.html' %}{% include 'partials/scripts.html' %}", encoding="utf-8"
        )
        original = Path.read_bytes

        def guard_read(path):
            self.assertNotEqual(path.resolve(), external)
            return original(path)

        with mock.patch.object(Path, "read_bytes", guard_read):
            self.assertRegex(page_asset_version(self.app), r"^[0-9a-f]{20}$")
