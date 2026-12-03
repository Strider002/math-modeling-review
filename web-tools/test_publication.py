"""Regression tests for public links, routing data and reproducible downloads."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

from card_taxonomy import card_key, is_card, read_card
from home_routes import homepage_routes
from publication import (
    ROOT, adapt_markdown, figure_rows, media_link, page_link, read_release, safe_path,
)


class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release, cls.files = read_release()

    def test_paths_reject_untrusted_inputs(self):
        for path in ("../private.txt", "/private.txt", "C:/private.txt", "a/../a.md", "a\\b", "a//b"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                safe_path(path)

    def test_paths_reject_symlinked_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            try:
                (root / "linked").symlink_to(ROOT, target_is_directory=True)
            except OSError:
                self.skipTest("This account cannot create symlinks")
            with self.assertRaises(ValueError):
                safe_path("linked/SKILL.md", root)

    def test_formulas_respect_inline_and_fenced_code(self):
        tick = chr(96)
        source = rf"\(\frac{{a}}{{b}}\)" + "\n" + f"{tick}\\(example\\){tick}\n{tick*3}text\n\\[example\\]\n{tick*3}"
        rendered = adapt_markdown(source, "p.md", {})
        self.assertEqual(rendered, source.replace(r"\(\frac{a}{b}\)", r"$\frac{a}{b}$"))

    def test_relative_links_resolve_to_stable_ids(self):
        rendered = adapt_markdown("[方法](../方法.md#旧锚点)", "a/b.md", {"方法.md"})
        self.assertEqual(rendered, f"[方法]({page_link('方法.md')})")
        self.assertEqual(page_link("references/知识库/进阶方法/35_回归模型选择与方法总览.md"), "/content/p-e6608cc1fc311040.html")

    def test_unapproved_links_and_non_image_embeds_fail(self):
        for text in ("[file](../private.md)", "![图](plot.pdf)", "![图](absent.png)"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                adapt_markdown(text, "b/index.md", {"b/plot.pdf"})

    def test_image_and_template_keep_their_meaning(self):
        rendered = adapt_markdown("![描述](plot.png) {{field}}", "a.md", {"plot.png"})
        self.assertEqual(rendered, f"![描述]({media_link('plot.png')}) &#123;&#123;field&#125;&#125;")

    def test_all_cards_have_metadata_and_resolvable_homepage_routes(self):
        review = self.release["name"].endswith("-review")
        cards = [
            dict(read_card(resource.text, path), link=page_link(path), key=card_key(path))
            for path, resource in self.files.items() if is_card(path)
        ]
        self.assertEqual(len(cards), 34 if review else 43)
        self.assertEqual(len({card["title"] for card in cards}), len(cards))
        self.assertEqual(len({card["key"] for card in cards}), len(cards))
        for route in homepage_routes(cards, review):
            self.assertTrue({item["link"] for item in route["links"]} <= {c["link"] for c in cards})
        offline = self.files["references/方法卡目录.md"].text
        for card in cards:
            self.assertIn(f"[{card['title']}]", offline)

    def test_every_markdown_source_has_approved_local_links(self):
        for path, resource in self.files.items():
            if path.endswith(".md"):
                adapt_markdown(resource.text, path, self.files)

    def test_review_figure_mapping(self):
        if not self.release["name"].endswith("-review"):
            self.skipTest("This site has no model-to-figure table")
        source = self.files["references/论文图表/00_模型与图表总表.md"].text
        rows = figure_rows(source, self.files, "references/论文图表")
        self.assertEqual(len(rows), 13)
        self.assertEqual(len({row["group"] for row in rows}), 7)

    def test_model_router_covers_stages_and_public_manifest(self):
        if self.release["name"].endswith("-review"):
            self.assertNotIn("routing-manifest.yaml", self.files)
            return
        sys.path.insert(0, str(ROOT / "scripts"))
        from route_knowledge import CATEGORIES, MANIFEST, open_manifest, resolve
        _, stages, routes, _ = open_manifest(MANIFEST)
        for key in routes:
            for stage in (None, *[[s] for s in stages]):
                with self.subTest(route=key, stage=stage):
                    result = resolve(MANIFEST, [key], stage)
                    paths = [item["path"] for category in CATEGORIES for item in result[category]]
                    self.assertEqual(len(set(paths)), len(paths))
                    for path in paths:
                        if path.endswith("/"):
                            self.assertTrue(any(p.startswith(path) for p in self.files), path)
                        else:
                            self.assertIn(path, self.files)
        regression = resolve(MANIFEST, ["regression_general"], ["model_selection"])
        self.assertIn("references/规范/00E_选模与验证设计门禁.md", [item["path"] for item in regression["required"]])
        self.assertIn("references/知识库/进阶方法/35_回归模型选择与方法总览.md", [item["path"] for item in regression["required"]])

    def test_approved_static_media_are_decodable(self):
        for path, resource in self.files.items():
            suffix = Path(path).suffix.lower()
            if suffix == ".png":
                self.assertTrue(resource.data.startswith(b"\x89PNG\r\n\x1a\n"), path)
            elif suffix == ".pdf":
                self.assertTrue(resource.data.startswith(b"%PDF-"), path)
            elif suffix == ".svg":
                self.assertIn("<svg", resource.text, path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
