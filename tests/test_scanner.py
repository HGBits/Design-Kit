"""Tests for the recursive project scanner."""
import tempfile
import unittest
from pathlib import Path

from design_kit.scanner import scan_project


class ScannerTests(unittest.TestCase):
    def test_discovers_nested_files_and_keeps_build_outputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "content" / "posts").mkdir(parents=True)
            (root / "_site" / "posts").mkdir(parents=True)
            (root / "node_modules" / "package").mkdir(parents=True)
            (root / "content" / "posts" / "article.md").write_text("# Article", encoding="utf-8")
            (root / "_site" / "posts" / "article.html").write_text("<main></main>", encoding="utf-8")
            (root / "node_modules" / "package" / "index.js").write_text("", encoding="utf-8")

            report = scan_project(root)

            paths = {item["path"] for item in report["files"]}
            self.assertIn("content/posts/article.md", paths)
            self.assertIn("_site/posts/article.html", paths)
            self.assertNotIn("node_modules/package/index.js", paths)
            self.assertEqual(report["summary"]["file_count"], 2)
            self.assertEqual(report["summary"]["ignored_count"], 1)

    def test_classifies_common_web_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("index.html", "site.css", "app.js", "logo.svg", "font.woff2", "data.json"):
                (root / name).write_text("", encoding="utf-8")

            report = scan_project(root)
            categories = {item["name"]: item["category"] for item in report["files"]}

            self.assertEqual(categories["index.html"], "web_document")
            self.assertEqual(categories["site.css"], "stylesheet")
            self.assertEqual(categories["app.js"], "script")
            self.assertEqual(categories["logo.svg"], "image")
            self.assertEqual(categories["font.woff2"], "font")
            self.assertEqual(categories["data.json"], "data")

    def test_records_but_does_not_follow_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            try:
                (root / "external").symlink_to(root.parent, target_is_directory=True)
            except OSError:
                self.skipTest("Symlinks are unavailable in this environment")

            report = scan_project(root)
            link = next(item for item in report["files"] if item["path"] == "external")
            self.assertEqual(link["kind"], "symlink")
            self.assertFalse(link["target_inside_root"])
            self.assertEqual(report["summary"]["file_count"], 0)


if __name__ == "__main__":
    unittest.main()
