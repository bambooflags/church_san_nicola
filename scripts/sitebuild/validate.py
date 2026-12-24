"""Checks the content files before anything is built from them."""
import re
from datetime import date
from urllib.parse import urlsplit

from .text import LANGS, international

SLUG = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*")
PHOTO_SRC = re.compile(r"images/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*")


class _Checker:
    def __init__(self, data):
        self.data, self.problems = data, []

    def get(self, path: str, kind):
        """The value at 'a.b[0].c'; notes a problem and returns None when missing or of the wrong type."""
        value = self.data
        try:
            for part in re.findall(r"[^.\[\]]+", path):
                value = value[int(part)] if isinstance(value, list) else value[part]
        except (KeyError, IndexError, TypeError, ValueError):
            return self.fail(path, "is missing")
        if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
            return self.fail(path, "has the wrong type")
        return value

    def fail(self, path: str, message: str) -> None:
        self.problems.append(f"{path} {message}")

    def rows(self, path: str) -> list[str]:
        return [f"{path}[{i}]" for i in range(len(self.get(path, list) or []))]

    def text(self, path: str, required: bool = True) -> None:
        value = self.get(path, dict)
        if value is None:
            return
        if any(not isinstance(value.get(lang, ""), str) for lang in LANGS) or "pl" not in value:
            self.fail(path, "must have a text for each language")
        elif required and not value["pl"].strip():
            self.fail(path, "needs a Polish text")
        stale = value.get("stale", [])
        if not isinstance(stale, list) or any(lang not in LANGS[1:] for lang in stale):
            self.fail(path, "has a wrong list of languages in stale")

    def filled(self, path: str) -> None:
        value = self.get(path, str)
        if value is not None and not value.strip():
            self.fail(path, "is empty")

    def url(self, path: str) -> None:
        value = self.get(path, str)
        if value is not None:
            try:
                parts = urlsplit(value)
                valid = parts.scheme in ("http", "https") and bool(parts.netloc)
            except ValueError:
                valid = False
            if not valid:
                self.fail(path, "must be a web address starting with https://")

    def day(self, path: str, optional: bool = False) -> None:
        value = self.get(path, str)
        if value is None or (optional and not value):
            return
        try:
            valid = date.fromisoformat(value).isoformat() == value
        except ValueError:
            valid = False
        if not valid:
            self.fail(path, "must be a date like 2026-12-24")

    def time(self, path: str) -> None:
        value = self.get(path, str)
        if value is not None and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
            self.fail(path, "must be a time like 17:00")

    def photo(self, path: str) -> None:
        src = self.get(f"{path}.src", str)
        if src is not None and not PHOTO_SRC.fullmatch(src):
            self.fail(f"{path}.src", "must be a path under images/ without extension")
        for side in ("w", "h"):
            size = self.get(f"{path}.{side}", int)
            if size is not None and size <= 0:
                self.fail(f"{path}.{side}", "must be above zero")
        self.text(f"{path}.alt")

    def service(self, path: str, known: set) -> None:
        self.time(f"{path}.time")
        value = self.get(f"{path}.service", str)
        if value is not None and value not in known:
            self.fail(f"{path}.service", f"is not in service_names: {value}")


def service_ids(site) -> set:
    rows = site.get("service_names") if isinstance(site, dict) else None
    return {r["id"] for r in (rows if isinstance(rows, list) else []) if isinstance(r, dict) and isinstance(r.get("id"), str)}


def check_site(site) -> list[str]:
    c = _Checker(site)
    for path in ("home.name", "home.title", "history.title", "facebook.title", "facebook.button",
                 "footer.parish", "footer.diocese", "footer.bishop"):
        c.text(path)
    for path in ("home.subtitle", "facebook.description", "facebook.point1", "facebook.point2",
                 "facebook.point3", "facebook.note"):
        c.text(path, required=False)
    if c.get("home.photos", list) == []:
        c.fail("home.photos", "needs at least one photo")
    for path in c.rows("home.photos") + ["history.photo", "contact.photo"]:
        c.photo(path)
    c.text("announcement.body", required=c.get("announcement.on", bool) is True)
    c.day("announcement.hide_after", optional=True)
    for path in c.rows("service_names"):
        c.filled(f"{path}.id")
        c.text(f"{path}.name")
    for path in c.rows("services"):
        weekday = c.get(f"{path}.weekday", int)
        if weekday is not None and weekday not in range(7):
            c.fail(f"{path}.weekday", "must be 0 (Monday) to 6 (Sunday)")
        c.service(path, service_ids(site))
    for path in c.rows("history.blocks"):
        c.text(f"{path}.heading")
        c.text(f"{path}.body")
    for name in ("street", "postal", "city", "priest"):
        c.filled(f"contact.{name}")
    phone = c.get("contact.phone", str)
    if phone is not None and not (re.fullmatch(r"\+?[\d\s().-]+", phone.strip())
                                  and re.fullmatch(r"\+(48\d{9}|(?!48)\d{8,15})", international(phone))):
        c.fail("contact.phone", "must be a phone number")
    email = c.get("contact.email", str)
    if email is not None and not re.fullmatch(r"[^@\s?&<>\"']+@[^@\s?&<>\"']+\.[a-zA-Z]{2,}", email):
        c.fail("contact.email", "must be an e-mail address")
    c.url("contact.map_url")
    c.url("facebook.url")
    return c.problems


def check_post(post, stem: str, known_services: set) -> list[str]:
    c = _Checker(post)
    slug = c.get("slug", str)
    if slug is not None and (slug != stem or not SLUG.fullmatch(slug)):
        c.fail("slug", "must equal the file name, like 2026-12-24-christmas")
    c.day("date")
    c.day("hide_after", optional=True)
    c.text("title")
    c.text("summary", required=False)
    c.text("body", required=False)
    for path in c.rows("schedule"):
        c.day(f"{path}.date")
        c.service(path, known_services)
        c.text(f"{path}.note", required=False)
    for path in c.rows("photos"):
        c.photo(path)
    return c.problems
