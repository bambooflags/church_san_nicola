import unittest

from sitebuild.text import is_fallback, js_json, md_to_html, resolve, tel_href, time_label

T = {"pl": "Msza", "en": "Mass", "uk": " ", "stale": ["en"]}


class ResolveTest(unittest.TestCase):
    def test_translation_or_polish(self):
        self.assertEqual(resolve(T, "en"), "Mass")
        self.assertEqual(resolve(T, "uk"), "Msza")
        self.assertEqual(resolve(T, "it"), "Msza")

    def test_stale_translation_can_be_hidden(self):
        self.assertEqual(resolve(T, "en", hide_stale=True), "Msza")

    def test_is_fallback(self):
        self.assertTrue(is_fallback(T, "uk"))
        self.assertTrue(is_fallback(T, "en", hide_stale=True))
        self.assertFalse(is_fallback(T, "en"))
        self.assertFalse(is_fallback(T, "pl"))


class MarkdownTest(unittest.TestCase):
    def test_paragraphs_breaks_bold_italic(self):
        self.assertEqual(md_to_html("a\nb\n\n**c** *d*"),
                         "<p>a<br>b</p>\n<p><strong>c</strong> <em>d</em></p>")

    def test_windows_line_ends(self):
        self.assertEqual(md_to_html("a\r\n\r\nb"), "<p>a</p>\n<p>b</p>")

    def test_heading_and_list_without_blank_lines(self):
        self.assertEqual(md_to_html("### H\ntext\n- a\n- b\nend"),
                         "<h3>H</h3>\n<p>text</p>\n<ul><li>a</li><li>b</li></ul>\n<p>end</p>")

    def test_links(self):
        self.assertEqual(md_to_html("**see [a & b](https://x.pl/?a=1&b=*2*)**"),
                         '<p><strong>see <a href="https://x.pl/?a=1&amp;b=*2*">a &amp; b</a></strong></p>')

    def test_unsafe_link_keeps_only_the_label(self):
        self.assertEqual(md_to_html("[x](javascript:alert)"), "<p>x</p>")
        self.assertNotIn("javascript:", md_to_html("[x](javascript:alert(1))"))

    def test_web_address_without_https_becomes_a_link(self):
        self.assertEqual(md_to_html("[F](www.facebook.com/cerkiewtorun)"),
                         '<p><a href="https://www.facebook.com/cerkiewtorun">F</a></p>')
        self.assertEqual(md_to_html("[F](parafia.pl)"), '<p><a href="https://parafia.pl">F</a></p>')
        self.assertEqual(md_to_html("[F](data:text.html/x)"), "<p>F</p>")

    def test_html_is_escaped(self):
        self.assertEqual(md_to_html("<script>x</script>"), "<p>&lt;script&gt;x&lt;/script&gt;</p>")
        self.assertNotIn('"onclick', md_to_html('[x](https://a.pl/"onclick=1)'))

    def test_empty(self):
        self.assertEqual(md_to_html("  \n "), "")


class SmallHelpersTest(unittest.TestCase):
    def test_js_json(self):
        out = js_json({"b": "</script>\u2028", "a": "ż"})
        self.assertNotIn("</script>", out)
        self.assertNotIn("\u2028", out)
        self.assertTrue(out.startswith('{"a":"ż"'))

    def test_time_label(self):
        self.assertEqual(time_label("17:00", "en"), "5:00 PM")
        self.assertEqual(time_label("00:30", "en"), "12:30 AM")
        self.assertEqual(time_label("12:00", "en"), "12:00 PM")
        self.assertEqual(time_label("17:00", "pl"), "17:00")
        self.assertEqual(time_label("09:00", "pl"), "9:00")

    def test_tel_href(self):
        self.assertEqual(tel_href("606 910 655"), "tel:+48606910655")
        self.assertEqual(tel_href("+49 30 123"), "tel:+4930123")
        for typed in ("0048 606-910-655", "48 606 910 655", "+48 (0)606 910 655", "0 606 910 655"):
            self.assertEqual(tel_href(typed), "tel:+48606910655", typed)


if __name__ == "__main__":
    unittest.main()
