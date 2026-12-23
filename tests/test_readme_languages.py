"""Keep the README language switcher and runnable examples consistent."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READMES = (
    "README.md", "README.pt-BR.md", "README.es.md", "README.fr.md",
    "README.zh-CN.md", "README.ja.md", "README.ko.md", "README.tr.md",
    "README.ru.md", "README.uk.md",
)

class ReadmeLanguageTests(unittest.TestCase):
    def test_language_navigation(self):
        for name in READMES:
            text = (ROOT / name).read_text(encoding="utf-8")
            for target in READMES:
                with self.subTest(source=name, target=target):
                    self.assertTrue((ROOT / target).is_file())
                    if name != target:
                        self.assertIn(f'href="{target}"', text)

    def test_examples_match_canonical_english(self):
        pattern = r"```[\s\S]*?```"
        original = re.findall(pattern, (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertGreater(len(original), 0)
        for name in READMES[1:]:
            with self.subTest(source=name):
                self.assertEqual(re.findall(pattern, (ROOT / name).read_text(encoding="utf-8")), original)

    def test_local_links_and_images(self):
        pattern = r'\b(?:href|src)="([^"]+)"|\]\(([^)]+)\)'
        for name in READMES:
            text = (ROOT / name).read_text(encoding="utf-8")
            for a, b in re.findall(pattern, text):
                target = (a or b).split("#", 1)[0]
                if not target or "://" in target or target.startswith("mailto:"):
                    continue
                with self.subTest(source=name, target=target):
                    self.assertTrue((ROOT / target).is_file(), target)
