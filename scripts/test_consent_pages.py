import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "post.html", "polityka-prywatnosci.html"]


class ConsentPagesTest(unittest.TestCase):
    def test_no_static_gtag_script(self):
        for page in PAGES:
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertIsNone(
                re.search(r"<script[^>]+src=[\"'][^\"']*googletagmanager", html),
                f"{page} loads gtag.js before consent",
            )

    def test_consent_script_in_head_and_footer_links(self):
        for page in PAGES:
            html = (ROOT / page).read_text(encoding="utf-8")
            head = html.split("</head>")[0]
            self.assertIn('<script src="consent.js"></script>', head, page)
            self.assertIn('href="consent.css"', head, page)
            self.assertIn("data-consent-reset", html, page)
            self.assertIn('href="polityka-prywatnosci.html"', html, page)

    def test_consent_defaults_denied_before_loading(self):
        js = (ROOT / "consent.js").read_text(encoding="utf-8")
        self.assertLess(js.index("'consent', 'default'"), js.index("googletagmanager.com"))
        self.assertIn("analytics_storage: 'denied'", js)
        self.assertNotIn("ad_storage: 'granted'", js)

    def test_privacy_page_lists_three_choices(self):
        html = (ROOT / "polityka-prywatnosci.html").read_text(encoding="utf-8")
        for label in ("Akceptuj wszystkie", "Odrzuć nieniezbędne", "Zarządzaj preferencjami"):
            self.assertIn(label, html)

    def test_no_em_dashes_in_consent_copy(self):
        for name in ("consent.js", "polityka-prywatnosci.html"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("—", text, name)


if __name__ == "__main__":
    unittest.main()
