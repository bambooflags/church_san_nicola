import unittest
from pathlib import Path

from build_llms_txt import build_llms_txt, church_data

ROOT = Path(__file__).resolve().parent.parent


class BuildLlmsTxtTest(unittest.TestCase):
    def setUp(self):
        self.church = church_data((ROOT / "index.html").read_text(encoding="utf-8"))

    def test_reads_parish_facts_from_json_ld(self):
        text = build_llms_txt(self.church, [])
        self.assertTrue(text.startswith("# Parafia"))
        self.assertIn("Podgórna 69", text)
        self.assertIn("Sunday at 11:00", text)
        self.assertNotIn("## Posts", text)

    def test_lists_posts(self):
        post = {"slug": "2026-12-24-wigilia", "title": "Wigilia", "date": "2026-12-24", "summary": "Hours."}
        text = build_llms_txt(self.church, [post])
        self.assertIn("(https://www.cerkiewtorun.pl/posts/2026-12-24-wigilia.md): 2026-12-24. Hours.", text)


if __name__ == "__main__":
    unittest.main()
