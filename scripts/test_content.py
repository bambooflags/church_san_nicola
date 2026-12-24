"""The content files say exactly what the site said before it was built from them."""
import json
import unittest
from pathlib import Path

from sitebuild import services as sv
from sitebuild.text import LANGS

ROOT = Path(__file__).resolve().parent.parent
BASELINE = json.loads((ROOT / "scripts/fixtures/baseline.json").read_text(encoding="utf-8"))
LABELS = json.loads((ROOT / "scripts/sitebuild/labels.json").read_text(encoding="utf-8"))
# A frozen copy of the first content: the live file changes with every edit.
SITE = json.loads((ROOT / "scripts/fixtures/site.json").read_text(encoding="utf-8"))
NAMES = {s["id"]: s["name"] for s in SITE["service_names"]}
SAT, SUN = SITE["services"]


def strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def texts(value, lang):
    """Every string stored under `lang` anywhere in the value."""
    if isinstance(value, dict):
        if isinstance(value.get(lang), str):
            yield value[lang]
        for item in value.values():
            yield from texts(item, lang)
    elif isinstance(value, list):
        for item in value:
            yield from texts(item, lang)


class ServiceLinesTest(unittest.TestCase):
    def test_service_lines(self):
        self.assertEqual(sv.service_line(SAT, NAMES, "pl"), "Wieczernia o 17:00")
        self.assertEqual(sv.service_line(SAT, NAMES, "en"), "Vespers at 5:00 PM")
        self.assertEqual(sv.service_line(SUN, NAMES, "uk"), "Божественна Літургія о 11:00")
        self.assertEqual(sv.service_line(SAT, NAMES, "ru"), "Вечерня в 17:00")
        self.assertEqual(sv.service_line(SUN, NAMES, "it"), "Divina Liturgia alle 11:00")

    def test_generated_lines_equal_the_old_texts(self):
        for lang in LANGS:
            old = BASELINE[lang]
            for row, day in ((SAT, "saturday"), (SUN, "sunday")):
                self.assertEqual(sv.day_label(row, lang), old[f"{day}-service"])
                self.assertEqual(sv.service_line(row, NAMES, lang), old[f"{day}-time"])
                self.assertEqual(sv.footer_line(row, lang), old[f"footer-{day}"])

    def test_every_other_old_text_is_in_the_content(self):
        for lang in LANGS:
            known = set(texts(SITE, lang)) | set(strings(LABELS[lang]))
            for key, value in BASELINE[lang].items():
                if "saturday" in key or "sunday" in key:
                    continue
                self.assertIn(value, known, f"{lang}/{key}")

    def test_labels_have_the_same_keys(self):
        for lang in LANGS:
            self.assertEqual(LABELS[lang].keys(), LABELS["pl"].keys())
            self.assertEqual(len(LABELS[lang]["days"]), 7)
            self.assertEqual(len(LABELS[lang]["days-regular"]), 7)


class DescriptionTest(unittest.TestCase):
    def test_description(self):
        self.assertEqual(sv.description_pl([SAT, SUN]), "nabożeństwa w soboty 17:00 i niedziele 11:00")
        self.assertEqual(sv.description_pl([]), "")

    def test_two_services_on_one_day_are_grouped(self):
        early = {**SUN, "time": "09:00"}
        self.assertEqual(sv.description_pl([early, SUN]), "nabożeństwa w niedziele 9:00 i 11:00")

    def test_tuesday_preposition(self):
        self.assertEqual(sv.description_pl([{**SUN, "weekday": 1}]), "nabożeństwa we wtorki 11:00")

    def test_short_list(self):
        self.assertEqual(sv.short_list_pl([SAT, SUN]), "soboty 17:00, niedziele 11:00")

    def test_opening_hours(self):
        self.assertEqual(sv.opening_hours([SAT])[0],
                         {"@type": "OpeningHoursSpecification", "dayOfWeek": "Saturday", "opens": "17:00"})

    def test_group_by_day(self):
        early = {**SUN, "time": "09:00"}
        self.assertEqual(sv.by_day([early, SAT, SUN]), [[early, SUN], [SAT]])


class LiveContentTest(unittest.TestCase):
    def test_service_ids_exist(self):
        site = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8"))
        known = {s["id"] for s in site["service_names"]}
        used = {row["service"] for row in site["services"]}
        for path in (ROOT / "content/posts").glob("*.json"):
            used |= {row["service"] for row in json.loads(path.read_text(encoding="utf-8"))["schedule"]}
        self.assertLessEqual(used, known)


if __name__ == "__main__":
    unittest.main()
