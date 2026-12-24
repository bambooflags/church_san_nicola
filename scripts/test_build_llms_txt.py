import unittest

from build_llms_txt import build_llms_txt

CHURCH = {
    "name": "Parafia", "alternateName": "Orthodox Parish", "url": "https://www.cerkiewtorun.pl",
    "telephone": "+48606910655", "email": "a@b.pl",
    "address": {"streetAddress": "Podgórna 69", "postalCode": "87-100", "addressLocality": "Toruń"},
    "geo": {"latitude": 53.0, "longitude": 18.6},
    "openingHoursSpecification": [{"dayOfWeek": "Sunday", "opens": "11:00"}],
}


class BuildLlmsTxtTest(unittest.TestCase):
    def test_parish_facts(self):
        text = build_llms_txt(CHURCH, [])
        self.assertTrue(text.startswith("# Parafia"))
        self.assertIn("Podgórna 69", text)
        self.assertIn("Sunday at 11:00", text)
        self.assertNotIn("## Posts", text)

    def test_lists_posts_at_their_public_address(self):
        post = {"slug": "2026-12-24-wigilia", "title": "Wigilia", "date": "2026-12-24", "summary": "Hours."}
        self.assertIn("(https://www.cerkiewtorun.pl/post.html?slug=2026-12-24-wigilia): 2026-12-24. Hours.",
                      build_llms_txt(CHURCH, [post]))


if __name__ == "__main__":
    unittest.main()
