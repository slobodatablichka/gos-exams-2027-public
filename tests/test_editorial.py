import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("editorial", Path(__file__).resolve().parents[1] / "scripts/editorial/render.py")
editorial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(editorial)


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = "editorial/lesson.md"
        self.template = "scripts/editorial/templates/lesson.html"
        self.target = "_includes/lesson.html"
        self.entry = dict(id="lesson", source=self.source, template=self.template, target=self.target,
                          sections={"title": "inline", "body": "block"})
        self.put(self.source, "<!-- editorial:title -->\nЗаголовок\n<!-- editorial:body -->\nТекст **важный**.\n")
        self.put(self.template, '<article><h2 id="fixed">@@EDITORIAL:title@@</h2>\n@@EDITORIAL:body@@\n<figure><img src="fixed.svg"></figure>{% include fixed.html %}</article>\n')
        self.put(self.target, "old")
        self.manifest([self.entry])

    def put(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def manifest(self, entries):
        self.put("scripts/editorial/manifest.json", json.dumps(dict(version=1, materials=entries)))

    def test_edit_preserves_protected_elements(self):
        p = self.root / self.target
        before = editorial.candidates(self.root)[p]
        self.put(self.source, (self.root / self.source).read_text().replace("важный", "новый"))
        after = editorial.candidates(self.root)[p]
        self.assertEqual(before.replace("важный", "новый"), after)
        self.assertIn('<h2 id="fixed">', after)
        self.assertIn('{% include fixed.html %}', after)
        self.assertIn('<img src="fixed.svg">', after)
        self.assertEqual(p.read_text(), "old")

    def test_empty_registry(self):
        self.manifest([])
        self.assertEqual(editorial.candidates(self.root), {})

    def test_missing_slot(self):
        self.put(self.source, "<!-- editorial:title -->\nЗаголовок\n")
        with self.assertRaises(ValueError):
            editorial.candidates(self.root)

    def test_duplicate_slot(self):
        with self.assertRaises(ValueError):
            editorial.sections("<!-- editorial:x -->\na\n<!-- editorial:x -->\nb")

    def test_injection(self):
        for body in ["{% include x %}", "{{ site }}", "<!-- hidden -->"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                editorial.sections("<!-- editorial:x -->\n"+body)
        with self.assertRaises(ValueError):
            editorial.render_section("![x](x.svg)", "block")

    def test_html_is_escaped(self):
        self.assertIn("&lt;script&gt;", editorial.render_section("<script>alert(1)</script>", "block"))

    def test_table(self):
        self.assertIn("<table>", editorial.render_section("| A | B |\n| --- | --- |\n| 1 | 2 |", "block"))

    def test_inline_rejects_multiple_paragraphs(self):
        with self.assertRaises(ValueError):
            editorial.render_section("one\n\ntwo", "inline")

    def test_table_preserves_slots(self):
        spec = {"kind": "table", "slots": [["a", "b"], ["c", "d"]]}
        body = "| A | B |\n| --- | --- |\n| **C** | D |"
        self.assertEqual(editorial.render_table(body, spec), {"a": "A", "b": "B", "c": "<strong>C</strong>", "d": "D"})
        with self.assertRaises(ValueError):
            editorial.render_table(body.replace("| **C** | D |", "| C | D | extra |"), spec)

    def test_heading_preserves_anchor_wrapper(self):
        self.assertEqual(editorial.render_section("## Новый заголовок", "h2"), "Новый заголовок")
        with self.assertRaises(ValueError):
            editorial.render_section("### Wrong level", "h2")

    def test_initial_migration_guard(self):
        import hashlib
        old = '<p id="a">Текст <strong>слово</strong>.</p>\n'
        raw = old.encode()
        sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        entry = {"id": "test", "baseline_blob_sha": sha}
        editorial.check_initial(entry, old, old + "<!-- revision -->")
        with self.assertRaises(ValueError):
            editorial.check_initial(entry, old, old.replace("слово", "другое"))

    def test_markdown_and_json(self):
        self.assertEqual(editorial.render_section("## Заголовок", {"kind": "markdown-heading", "level": 2}), "## Заголовок")
        self.assertEqual(editorial.render_section("Текст **слово**.", "markdown-prose"), "Текст **слово**.")
        self.assertEqual(json.loads('"' + editorial.render_section('Текст "слово"', "json-text") + '"'), 'Текст "слово"')
        with self.assertRaises(ValueError):
            editorial.render_section("## Wrong", "markdown-prose")
        with self.assertRaises(ValueError):
            editorial.render_section("one\ntwo", "json-text")

    def test_path_traversal(self):
        self.entry["target"] = "_includes/../index.md"
        self.manifest([self.entry])
        with self.assertRaises(ValueError):
            editorial.candidates(self.root)

    def test_duplicate_target(self):
        self.manifest([self.entry, dict(self.entry, id="other")])
        with self.assertRaises(ValueError):
            editorial.candidates(self.root)


if __name__ == "__main__":
    unittest.main()
