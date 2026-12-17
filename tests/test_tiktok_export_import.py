#!/usr/bin/env python3
"""test_tiktok_export_import.py — the input layer (Hermes-free).

Every accepted input shape is proven here: the normalized saved_items array
(inline and file), TikTok's "Download your data" JSON export
(FavoriteVideoList / LikeList entries wherever they sit in the tree), the TXT
lines (date + link), a plain URL list, and the clean-error paths (missing
file, an entry with no usable identity).
"""
import importlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

PLUGIN_PKG = "hummingbird_under_test"


def _load_plugin(pkg=PLUGIN_PKG):
    if pkg in sys.modules:
        return sys.modules[pkg]
    spec = importlib.util.spec_from_file_location(
        pkg, REPO_ROOT / "__init__.py",
        submodule_search_locations=[str(REPO_ROOT)])
    module = importlib.util.module_from_spec(spec)
    module.__path__ = [str(REPO_ROOT)]
    sys.modules[pkg] = module
    spec.loader.exec_module(module)
    return module


class ExportImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin = _load_plugin()
        cls.ei = importlib.import_module(PLUGIN_PKG + ".export_import")

    def test_inline_items_normalize(self):
        items = self.ei.load(items=[{"id": "7400000000000000001",
                                     "caption": "hello #tag"}])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["kind"], "liked")
        self.assertEqual(items[0]["url"],
                         "https://www.tiktok.com/video/7400000000000000001")

    def test_inline_url_only_derives_id_and_author(self):
        items = self.ei.load(items=[{"url":
                 "https://www.tiktok.com/@someone/video/7431552901234567890"}])
        self.assertEqual(items[0]["id"], "7431552901234567890")
        self.assertEqual(items[0]["author"], "someone")

    def test_inline_missing_identity_is_invalid(self):
        with self.assertRaises(self.ei.ImportValidationError):
            self.ei.load(items=[{"caption": "no id no url"}])

    def test_inline_without_caption_is_valid(self):
        items = self.ei.load(items=[{"id": "7400000000000000001"}])
        self.assertEqual(items[0]["caption"], "")
        self.assertEqual(items[0]["id"], "7400000000000000001")

    def test_export_favorite_and_like_lists(self):
        data = {
            "Your Activity": {
                "Favorite Videos": {
                    "FavoriteVideoList": [
                        {"Date": "2026-11-03 21:14:09",
                         "Link": "https://www.tiktokv.com/share/video/7431552901234567890/"}]},
                "Like List": {
                    "LikeList": [
                        {"Date": "2026-11-02 10:00:00",
                         "Link": "https://www.tiktok.com/@someone/video/7400000000000000002"}]},
            }
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "user_data_tiktok.json"
            p.write_text(json.dumps(data), encoding="utf-8")
            items = self.ei.load(path=str(p))
        self.assertEqual(len(items), 2)
        kinds = {i["id"]: i["kind"] for i in items}
        self.assertEqual(kinds["7431552901234567890"], "favorite")
        self.assertEqual(kinds["7400000000000000002"], "liked")
        self.assertEqual(items[0]["saved_at"], "2026-11-03 21:14:09")

    def test_export_top_level_list(self):
        data = {"FavoriteVideoList": [
            {"Date": "2026-11-03 21:14:09",
             "Link": "https://www.tiktok.com/@someone/video/7431552901234567890"}]}
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "user_data_tiktok.json"
            p.write_text(json.dumps(data), encoding="utf-8")
            items = self.ei.load(path=str(p))
        self.assertEqual(items[0]["id"], "7431552901234567890")
        self.assertEqual(items[0]["kind"], "favorite")

    def test_txt_export_lines(self):
        text = ("2026-11-03 21:14:09\thttps://www.tiktok.com/@someone/video/7431552901234567890\n"
                "2026-11-04 08:00:00\thttps://www.tiktok.com/@other/video/7400000000000000002\n")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "Like List.txt"
            p.write_text(text, encoding="utf-8")
            items = self.ei.load(path=str(p))
        self.assertEqual([i["id"] for i in items],
                         ["7431552901234567890", "7400000000000000002"])
        self.assertEqual(items[0]["saved_at"], "2026-11-03 21:14:09")

    def test_text_url_list(self):
        text = ("https://www.tiktok.com/@a/video/7431552901234567890\n"
                "https://www.tiktok.com/@b/video/7400000000000000002\n")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "list.txt"
            p.write_text(text, encoding="utf-8")
            items = self.ei.load(path=str(p))
        self.assertEqual(len(items), 2)

    def test_missing_file(self):
        with self.assertRaises(self.ei.ImportValidationError) as cm:
            self.ei.load(path="/nonexistent/nope.json")
        self.assertIn("not found", str(cm.exception))

    def test_empty_input_is_invalid(self):
        with self.assertRaises(self.ei.ImportValidationError):
            self.ei.load()

    def test_export_without_lists_is_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "user_data_tiktok.json"
            p.write_text(json.dumps({"Profile": {"Username": "x"}}),
                         encoding="utf-8")
            with self.assertRaises(self.ei.ImportValidationError):
                self.ei.load(path=str(p))


class MapperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin = _load_plugin()
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        cls.mapper = importlib.import_module("map_items_to_repos")

    def test_map_item_shape(self):
        mapped = self.mapper.map_item({
            "id": "7400000000000000001",
            "url": "https://www.tiktok.com/@someone/video/7400000000000000001",
            "author": "someone", "caption": "A nice caption #tag",
            "hashtags": ["other"], "saved_at": "2026-11-01 09:00:00",
            "kind": "favorite"})
        self.assertEqual(mapped["_saved_id"], "7400000000000000001")
        self.assertEqual(mapped["id"], "tiktok:7400000000000000001")
        self.assertEqual(mapped["owner"]["login"], "someone")
        self.assertEqual(mapped["topics"], ["other", "tag"])
        self.assertIn("A nice caption", mapped["description"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
