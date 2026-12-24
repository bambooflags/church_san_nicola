import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

import build_site

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = json.loads((ROOT / "scripts/fixtures/site.json").read_text(encoding="utf-8"))
PAGES = ("index.html", "post.html", "polityka-prywatnosci.html")


def text(pl="", **others):
    return {"pl": pl, "en": "", "uk": "", "ru": "", "it": "", **others}


def post(slug="2026-12-22-christmas", **fields):
    return {"slug": slug, "date": slug[:10], "hide_after": "", "title": text("Tytuł", en="Title"),
            "summary": text("Skrót", en="Summary"), "body": text("Treść", en="Body"),
            "schedule": [], "photos": [], **fields}


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def tags(html, name, cls=None):
    parser = Parser()
    parser.feed(html)
    return [a for t, a in parser.tags if t == name and (cls is None or cls in (a.get("class") or "").split())]


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.site = copy.deepcopy(FIXTURE)
        self.posts = [post()]

    def write(self):
        folder = self.tmp / "content/posts"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        (self.tmp / "content/site.json").write_text(json.dumps(self.site), encoding="utf-8")
        for p in self.posts:
            (folder / f"{p['slug']}.json").write_text(json.dumps(p), encoding="utf-8")
        images = self.tmp / "images/posts/x"
        images.mkdir(parents=True, exist_ok=True)
        (images / "1.webp").touch()
        for name in ("church", "inside", "image1", "image2"):
            for size in ("", "-480", "-768", "-1200"):
                for ext in ("webp", "jpeg"):
                    (self.tmp / f"images/{name}{size}.{ext}").touch()

    def build(self, out="out"):
        self.write()
        build_site.build(self.tmp, self.tmp / out)
        return self.tmp / out

    def read(self, out, name):
        return (out / name).read_text(encoding="utf-8")

    def translations(self, out):
        first = self.read(out, "content.js").splitlines()[0]
        return json.loads(first.removeprefix("window.translations = ").rstrip(";"))

    def announcement(self, out):
        second = self.read(out, "content.js").splitlines()[1]
        return json.loads(second.removeprefix("window.announcement = ").rstrip(";"))

    def post_json(self, out, slug="2026-12-22-christmas"):
        return json.loads(self.read(out, f"posts/{slug}.json"))

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/build_site.py"), "--root", str(self.tmp), *args],
                              capture_output=True, text=True)

    def test_same_input_same_bytes(self):
        a, b = self.build("a"), self.build("b")
        files = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
        self.assertEqual(files, sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file()))
        self.assertEqual([str(f) for f in files], sorted([
            *PAGES, "content.js", "posts/index.json", "posts/2026-12-22-christmas.json",
            "llms.txt", "sitemap.xml", "build.json"]))
        for f in files:
            self.assertEqual((a / f).read_bytes(), (b / f).read_bytes(), f)

    def test_build_id_follows_the_content(self):
        first = json.loads(self.read(self.build(), "build.json"))["id"]
        self.assertRegex(first, r"^[0-9a-f]{12}$")
        self.site["contact"]["phone"] = "111 222 333"
        out = self.build()
        second = json.loads(self.read(out, "build.json"))["id"]
        self.assertNotEqual(first, second)
        for page in PAGES:
            self.assertIn(f"content.js?v={second}", self.read(out, page))

    def test_polish_is_in_the_html(self):
        html = self.read(self.build(), "index.html")
        self.assertIn("Wieczernia o 17:00", html)
        self.assertNotIn("Święta Liturgia o 17:00", html)
        self.assertNotIn("{{", html)

    def test_time_change_reaches_every_place(self):
        self.site["services"][0]["time"] = "18:00"
        out = self.build()
        index = self.read(out, "index.html")
        self.assertIn("Wieczernia o 18:00", index)
        self.assertIn('nabożeństwa w soboty 18:00 i niedziele 11:00', index)
        self.assertIn('Nabożeństwa: soboty 18:00, niedziele 11:00.', index)
        self.assertIn('"opens": "18:00"', index)
        self.assertIn("Vespers at 6:00 PM", self.translations(out)["en"].values())
        for page in PAGES:
            self.assertIn("Soboty: 18:00", self.read(out, page))
        self.assertIn("Saturday at 18:00", self.read(out, "llms.txt"))
        for name in (*PAGES, "content.js", "llms.txt"):
            self.assertNotIn("17:00", self.read(out, name))
            self.assertNotIn("5:00 PM", self.read(out, name))

    def test_contact_change_reaches_every_page(self):
        self.site["contact"] |= {"phone": "111 222 333", "email": "new@example.pl", "street": "Nowa 1"}
        out = self.build()
        for name in (*PAGES, "llms.txt"):
            page = self.read(out, name)
            self.assertIn("+48111222333", page)
            self.assertIn("Nowa 1", page)
            for old in ("606910655", "606 910 655", "kshajduczenia@tlen.pl", "Podgórna 69"):
                self.assertNotIn(old, page, name)
        self.assertIn("mailto:new@example.pl", self.read(out, "polityka-prywatnosci.html"))

    def test_facebook_address_is_used(self):
        self.site["facebook"]["url"] = "https://www.facebook.com/new/"
        html = self.read(self.build(), "index.html")
        self.assertEqual(tags(html, "button", "facebook-button")[0]["data-outbound-url"], "https://www.facebook.com/new/")

    def test_several_or_no_services(self):
        self.site["services"].append({"weekday": 6, "time": "09:00", "service": "molebien"})
        html = self.read(self.build(), "index.html")
        self.assertEqual(len(tags(html, "div", "service-card")), 2)
        self.assertIn("Molebien o 9:00", html)
        self.assertIn("Niedziele: 9:00", html)
        self.site["services"] = []
        out = self.build()
        html = self.read(out, "index.html")
        self.assertIn("hidden", [a for a in tags(html, "section") if a.get("id") == "services"][0])
        self.assertNotIn("Nabożeństwa: ", html)
        self.assertNotIn("Services:", self.read(out, "llms.txt"))

    def test_stale_hidden_only_in_news(self):
        stale = {"en": "Old English", "stale": ["en"]}
        self.site["announcement"] = {"on": True, "body": text("Nowe", **stale), "hide_after": ""}
        self.site["history"]["title"] = text("Nowe", **stale)
        self.posts = [post(title=text("Nowe", **stale), body=text("Nowe", **stale))]
        out = self.build()
        self.assertEqual(self.announcement(out)["html"]["en"], "<p>Nowe</p>")
        self.assertEqual(self.post_json(out)["t"]["en"]["title"], "Nowe")
        self.assertEqual(self.post_json(out)["t"]["en"]["html"], "<p>Nowe</p>")
        self.assertTrue(self.post_json(out)["t"]["en"]["pl_only"])
        self.assertEqual(self.translations(out)["en"]["about-title"], "Old English")

    def test_announcement_off_is_not_published(self):
        self.site["announcement"] = {"on": False, "body": text("Szkic"), "hide_after": ""}
        out = self.build()
        self.assertIsNone(self.announcement(out))
        self.assertNotIn("Szkic", self.read(out, "content.js"))

    def test_pl_only_flag(self):
        out = self.build()
        t = self.post_json(out)["t"]
        self.assertTrue(t["uk"]["pl_only"])
        self.assertEqual(t["uk"]["html"], t["pl"]["html"])
        self.assertFalse(t["en"]["pl_only"])
        self.assertFalse(t["pl"]["pl_only"])

    def test_post_without_text_is_not_polish_only_when_translated(self):
        self.posts = [post(body=text(""), schedule=[
            {"date": "2026-12-24", "time": "16:00", "service": "vespers", "note": text()}])]
        t = self.post_json(self.build())["t"]
        self.assertFalse(t["en"]["pl_only"])
        self.assertIn("Vespers", t["en"]["html"])
        self.assertTrue(t["uk"]["pl_only"])

    def test_hostile_text(self):
        bad = "</script><b>&\"' {{name}}"
        self.site["home"]["name"] = text(bad)
        self.site["home"]["title"] = text(bad)
        self.site["contact"]["priest"] = bad
        self.site["home"]["photos"][0]["alt"] = text(bad)
        self.site["announcement"] = {"on": True, "body": text(bad), "hide_after": ""}
        self.posts = [post(title=text(bad), body=text(bad))]
        out = self.build()
        clean_scripts = len(tags(self.read(self.tmp / "out", "index.html"), "script"))
        for page in PAGES:
            self.assertEqual(tags(self.read(out, page), "b"), [], page)
        self.assertEqual(clean_scripts, 4)
        self.assertEqual(self.read(out, "index.html").count("</script>"), 4)
        self.assertNotIn("</script>", self.read(out, "content.js"))
        self.assertEqual(self.translations(out)["pl"]["hero-title"], bad)
        self.assertNotIn("<b>", self.post_json(out)["t"]["pl"]["html"])
        self.assertEqual(tags(self.read(out, "index.html"), "img", "hero-bg-image")[0]["alt"], bad)

    def test_history_and_photo_lists(self):
        block = self.site["history"]["blocks"][0]
        self.site["history"]["blocks"] = [block] * 5
        self.site["home"]["photos"] = [self.site["home"]["photos"][0]] * 6
        html = self.read(self.build(), "index.html")
        self.assertEqual(len(tags(html, "div", "history-section")), 5)
        self.assertEqual(len(tags(html, "picture", "hero-bg-picture")), 6)
        self.assertEqual(len(tags(html, "picture", "active")), 1)
        self.assertEqual([a["data-track-id"] for a in tags(html, "span", "indicator")],
                         [f"image_{i}" for i in range(1, 7)])

    def test_every_data_key_has_a_text_in_every_language(self):
        out = self.build()
        words = self.translations(out)
        for page in PAGES:
            parser = Parser()
            parser.feed(self.read(out, page))
            for _, attrs in parser.tags:
                for name in ("data-key", "data-key-alt"):
                    if name in attrs:
                        for lang in words:
                            self.assertIn(attrs[name], words[lang], page)

    def test_schedule_table(self):
        self.posts = [post(body=text("Treść", en="Body", uk="Текст"), schedule=[
            {"date": "2026-12-24", "time": "16:00", "service": "vespers", "note": text("Boże Narodzenie", en="Christmas")}])]
        t = self.post_json(self.build())["t"]
        for lang, words in {"pl": ("Czwartek", "16:00", "Wieczernia", "Boże Narodzenie"),
                            "en": ("Thursday", "4:00 PM", "Vespers", "Christmas"),
                            "uk": ("Четвер", "16:00", "Вечірня", "Boże Narodzenie")}.items():
            self.assertIn("24.12.", t[lang]["html"])
            for word in words:
                self.assertIn(word, t[lang]["html"])

    def test_post_gallery(self):
        photo = {"src": "images/posts/x/1", "w": 900, "h": 1200, "alt": text("Opis")}
        self.posts = [post(photos=[photo])]
        html = self.post_json(self.build())["t"]["pl"]["html"]
        self.assertEqual(tags(html, "a")[0]["href"], "images/posts/x/1.webp")
        self.assertEqual(tags(html, "img")[0]["alt"], "Opis")

    def test_index_is_newest_first_and_removed_posts_go(self):
        self.posts = [post("2026-01-01-a"), post("2026-12-22-b"), post("2026-05-05-c", hide_after="2026-06-01")]
        out = self.build()
        index = json.loads(self.read(out, "posts/index.json"))
        self.assertEqual([p["slug"][-1] for p in index], ["b", "c", "a"])
        self.assertEqual(index[1]["hide_after"], "2026-06-01")
        self.assertEqual(index[0]["t"]["en"], {"title": "Title", "summary": "Summary"})
        # A cached copy of the previous script.js reads these two
        self.assertEqual((index[0]["title"], index[0]["summary"]), ("Tytuł", "Skrót"))
        self.assertIn("<lastmod>2026-12-22</lastmod>", self.read(out, "sitemap.xml"))
        self.posts = self.posts[:1]
        self.build()
        self.assertFalse((out / "posts/2026-12-22-b.json").exists())

    def test_no_posts_at_all(self):
        self.posts = []
        out = self.build()
        self.assertEqual(json.loads(self.read(out, "posts/index.json")), [])
        self.assertNotIn("## Posts", self.read(out, "llms.txt"))

    def test_invalid_content_exits_2(self):
        def broken(change):
            self.site, self.posts = copy.deepcopy(FIXTURE), [post()]
            change()
            self.write()
            result = self.run_cli()
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr

        self.assertIn("content/site.json: home.title", broken(lambda: self.site["home"]["title"].update(pl=" ")))
        self.assertIn("services[0].service", broken(lambda: self.site["services"][0].update(service="nope")))
        self.assertIn("services[0].time", broken(lambda: self.site["services"][0].update(time="25:00")))
        self.assertIn("contact.map_url", broken(lambda: self.site["contact"].update(map_url="javascript:x")))
        self.assertIn("home.photos", broken(lambda: self.site["home"].update(photos=[])))
        self.assertIn("facebook", broken(lambda: self.site.pop("facebook")))
        self.assertIn("content/posts/2026-12-22-christmas.json: date",
                      broken(lambda: self.posts[0].update(date="2026-13-01")))
        self.assertIn("schedule[0].date", broken(lambda: self.posts[0].update(
            schedule=[{"date": "24.12", "time": "10:00", "service": "vespers", "note": text()}])))
        self.assertIn("photos[0].src", broken(lambda: self.posts[0].update(
            photos=[{"src": "../x", "w": 1, "h": 1, "alt": text("a")}])))

        self.assertIn("contact.map_url", broken(lambda: self.site["contact"].update(map_url="https://[abc")))
        self.assertIn("home.title", broken(lambda: self.site["home"]["title"].update(stale=None)))
        self.assertIn("home.title", broken(lambda: self.site["home"]["title"].update(stale=[{}])))
        self.assertIn("service_names", broken(lambda: self.site.update(service_names=5)))
        self.assertIn("images/nope", broken(lambda: self.site["home"]["photos"][0].update(src="images/nope")))
        self.assertIn("images/posts/x/2.webp", broken(lambda: self.posts[0].update(
            photos=[{"src": "images/posts/x/2", "w": 1, "h": 1, "alt": text("a")}])))
        for phone in ("606 910 655 606 910 656", "-------", "123"):
            self.assertIn("contact.phone", broken(lambda: self.site["contact"].update(phone=phone)))

    def test_half_an_emoji_writes_nothing(self):
        self.build(".")
        before = (self.tmp / "index.html").read_bytes()
        self.site["home"]["title"]["pl"] = "Boże \ud83c"
        self.write()
        result = self.run_cli()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual((self.tmp / "index.html").read_bytes(), before)

    def test_broken_json_exits_2(self):
        self.write()
        (self.tmp / "content/site.json").write_text("{", encoding="utf-8")
        self.assertEqual(self.run_cli().returncode, 2)

    def test_check_names_changed_and_leftover_files(self):
        self.write()
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.run_cli("--check").returncode, 0)
        (self.tmp / "index.html").write_text("x", encoding="utf-8")
        (self.tmp / "posts/2020-01-01-old.json").write_text("{}", encoding="utf-8")
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("index.html", result.stdout)
        self.assertIn("posts/2020-01-01-old.json", result.stdout)

    def test_committed_files_are_fresh(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/build_site.py"), "--check"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
