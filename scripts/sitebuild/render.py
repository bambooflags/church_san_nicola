"""Turns content into the text of every public file. Pure functions, no file access except templates."""
import json
import re
from datetime import date
from html import escape
from pathlib import Path

from build_llms_txt import build_llms_txt

from . import services as sv
from .text import LANGS, international, is_fallback, js_json, md_to_html, resolve, tel_href, time_label

BASE = "https://www.cerkiewtorun.pl"
TEMPLATES = Path(__file__).parent / "templates"
PHOTO_WIDTHS = (480, 768, 1200)
PRIVACY_UPDATED = "2026-12-24"
_CROSS = '<img src="images/icons/orthodox-cross.svg" alt="" class="service-icon" width="48" height="48">'
_BUILD_ONLY = ("days", "days-regular", "schedule-date", "schedule-day", "schedule-time", "schedule-service")
_POINTS = (("point1", "group"), ("point2", "camera"), ("point3", "chat"))


def _fill(name: str, values: dict) -> str:
    """Template with its {{slots}} filled in one pass, so content can never act as a slot."""
    template = (TEMPLATES / name).read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template)


def _names(site: dict) -> dict:
    return {row["id"]: row["name"] for row in site["service_names"]}


def _has_text(text: dict) -> bool:
    return bool(text["pl"].strip())


# --- translations -----------------------------------------------------------

def _keyed_texts(site: dict) -> dict:
    """data-key -> text, for everything an editor can change."""
    home, history, facebook, footer = site["home"], site["history"], site["facebook"], site["footer"]
    keyed = {
        "church-name": home["name"], "hero-title": home["title"], "hero-subtitle": home["subtitle"],
        "about-title": history["title"],
        "facebook-title": facebook["title"], "facebook-description": facebook["description"],
        "facebook-button": facebook["button"], "facebook-note": facebook["note"],
        "footer-parish": footer["parish"], "footer-jurisdiction-text": footer["diocese"],
        "footer-archbishop": footer["bishop"],
        "photo-history": history["photo"]["alt"], "photo-contact": site["contact"]["photo"]["alt"],
    }
    keyed |= {f"facebook-{point}": facebook[point] for point, _ in _POINTS}
    keyed |= {f"photo-home-{i}": photo["alt"] for i, photo in enumerate(home["photos"])}
    for i, block in enumerate(history["blocks"]):
        keyed |= {f"history-{i}-heading": block["heading"], f"history-{i}-body": block["body"]}
    return keyed


def translations(site: dict) -> dict:
    names, rows, out = _names(site), site["services"], {}
    for lang in LANGS:
        words = {k: v for k, v in sv.LABELS[lang].items() if k not in _BUILD_ONLY}
        words |= {key: resolve(text, lang) for key, text in _keyed_texts(site).items()}
        for i, row in enumerate(rows):
            words |= {f"service-{i}-day": sv.day_label(row, lang),
                      f"service-{i}-line": sv.service_line(row, names, lang),
                      f"footer-service-{i}": sv.footer_line(row, lang)}
        out[lang] = words
    return out


def announcement(site: dict) -> dict | None:
    news = site["announcement"]
    if not news["on"]:
        return None
    return {"hide_after": news["hide_after"],
            "html": {lang: md_to_html(resolve(news["body"], lang, hide_stale=True)) for lang in LANGS}}


# --- pieces of the pages ----------------------------------------------------

def _keyed(tag: str, key: str, words: dict, attrs: str = "") -> str:
    return f'<{tag}{attrs} data-key="{key}">{escape(words[key])}</{tag}>'


def _picture(photo: dict, key: str, cls: str, sizes: str, wrapper: str = "", attrs: str = 'loading="lazy"') -> str:
    def srcset(ext: str) -> str:
        small = [f'{photo["src"]}-{w}.{ext} {w}w' for w in PHOTO_WIDTHS]
        return ", ".join([*small, f'{photo["src"]}.{ext} {photo["w"]}w'])

    return "\n".join([
        f"<picture{wrapper}>",
        f'    <source type="image/webp" srcset="{srcset("webp")}" sizes="{sizes}">',
        f'    <img src="{photo["src"]}.jpeg" srcset="{srcset("jpeg")}" sizes="{sizes}" '
        f'alt="{escape(photo["alt"]["pl"])}" data-key-alt="{key}" class="{cls}" '
        f'width="{photo["w"]}" height="{photo["h"]}" {attrs}>',
        "</picture>"])


def _indent(blocks: list[str], spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line for block in blocks for line in block.split("\n"))


def _hero_photo(i: int, photo: dict) -> str:
    return _picture(photo, f"photo-home-{i}", "hero-bg-image", "100vw",
                    f' class="hero-bg-picture{"" if i else " active"}"',
                    'loading="lazy"' if i else 'fetchpriority="high"')


def _indicator(i: int) -> str:
    return (f'<span class="indicator{"" if i else " active"}" onclick="currentImage({i + 1})" '
            f'data-track="select" data-track-type="gallery_image" data-track-id="image_{i + 1}"></span>')


def _service_cards(rows: list[dict], words: dict) -> list[str]:
    cards = []
    for group in sv.by_day(rows):
        index = [rows.index(row) for row in group]
        lines = [_CROSS, _keyed("h3", f"service-{index[0]}-day", words),
                 *(_keyed("p", f"service-{i}-line", words) for i in index)]
        cards.append('<div class="service-card">\n' + _indent(lines, 4) + "\n</div>")
    return cards


def _history_blocks(count: int, words: dict) -> list[str]:
    return ['<div class="history-section">\n' + _indent(
        [_keyed("h3", f"history-{i}-heading", words), _keyed("p", f"history-{i}-body", words)], 4) + "\n</div>"
        for i in range(count)]


def _facebook_points(facebook: dict, words: dict) -> list[str]:
    return ['<div class="benefit-item">\n'
            f'    <img src="images/icons/{icon}.svg" alt="" class="benefit-icon" width="24" height="24">\n'
            f'    {_keyed("span", f"facebook-{point}", words)}\n</div>'
            for point, icon in _POINTS if _has_text(facebook[point])]


def church(site: dict) -> dict:
    """The schema.org description of the parish."""
    contact = site["contact"]
    data = {
        "@context": "https://schema.org",
        "@type": "Church",
        "name": site["home"]["name"]["pl"],
        "alternateName": "Orthodox Parish of St. Nicholas in Toruń",
        "url": BASE,
        "telephone": international(contact["phone"]),
        "email": contact["email"],
        "address": {"@type": "PostalAddress", "streetAddress": contact["street"],
                    "addressLocality": contact["city"], "postalCode": contact["postal"], "addressCountry": "PL"},
        "geo": {"@type": "GeoCoordinates", "latitude": 53.0138, "longitude": 18.6056},
    }
    if site["services"]:
        data["openingHoursSpecification"] = sv.opening_hours(site["services"])
    return data


def _json_ld(site: dict) -> str:
    out = json.dumps(church(site), ensure_ascii=False, indent=2)
    return out.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def photo_files(site: dict, posts: list[dict]) -> list[str]:
    """Every image file the pages will ask for."""
    pages = [*site["home"]["photos"], site["history"]["photo"], site["contact"]["photo"]]
    files = {f'{p["src"]}{size}.{ext}' for p in pages
             for size in ("", *(f"-{w}" for w in PHOTO_WIDTHS)) for ext in ("webp", "jpeg")}
    return sorted(files | {f'{p["src"]}.webp' for post in posts for p in post["photos"]})


# --- whole files ------------------------------------------------------------

def _page_values(site: dict, build_id: str) -> dict:
    words = translations(site)["pl"]
    contact, rows, home = site["contact"], site["services"], site["home"]
    has_prefix = re.match(r"(ul|al|pl|os)\.", contact["street"], re.I)
    postal_city = f'{contact["postal"]} {contact["city"]}'
    plain = {
        "build_id": build_id,
        "name": home["name"]["pl"],
        "description_services": f" - {sv.description_pl(rows)}" if rows else "",
        "og_services": f" Nabożeństwa: {sv.short_list_pl(rows)}." if rows else "",
        "first_photo": home["photos"][0]["src"],
        "hero_title": words["hero-title"], "hero_subtitle": words["hero-subtitle"],
        "history_title": words["about-title"],
        "address": f'{contact["street"]}, {postal_city}, Poland',
        "street_ul": contact["street"] if has_prefix else f'ul. {contact["street"]}',
        "postal_city": postal_city,
        "map_url": contact["map_url"], "priest": contact["priest"],
        "phone": contact["phone"], "phone_href": tel_href(contact["phone"]), "email": contact["email"],
        "facebook_url": site["facebook"]["url"],
        "footer_parish": words["footer-parish"], "diocese": words["footer-jurisdiction-text"],
        "bishop": words["footer-archbishop"],
        **{f"facebook_{k}": words[f"facebook-{k}"] for k in ("title", "description", "button", "note")},
    }
    values = {key: escape(value) for key, value in plain.items()}
    values |= {
        "services_hidden": "" if rows else " hidden",
        "json_ld": _indent([_json_ld(site)], 4),
        "hero_photos": _indent([_hero_photo(i, p) for i, p in enumerate(home["photos"])], 16),
        "hero_indicators": _indent([_indicator(i) for i in range(len(home["photos"]))], 20),
        "history_blocks": _indent(_history_blocks(len(site["history"]["blocks"]), words), 24),
        "history_photo": _indent([_picture(site["history"]["photo"], "photo-history", "about-image",
                                           "(max-width: 768px) 100vw, 400px")], 20),
        "service_cards": _indent(_service_cards(rows, words), 20),
        "contact_photo": _indent([_picture(contact["photo"], "photo-contact", "contact-image",
                                           "(max-width: 768px) 100vw, 50vw")], 20),
        "facebook_points": _indent(_facebook_points(site["facebook"], words), 28),
        "footer_services": _indent([_keyed("p", f"footer-service-{i}", words) for i in range(len(rows))], 20),
    }
    values["footer"] = _fill("footer.html", values).rstrip("\n")
    return values


def _schedule(rows: list[dict], names: dict, lang: str) -> str:
    if not rows:
        return ""
    label = sv.LABELS[lang]
    head = "".join(f'<th>{escape(label[f"schedule-{c}"])}</th>' for c in ("date", "day", "time", "service"))
    body = []
    for row in rows:
        day = date.fromisoformat(row["date"])
        note = escape(resolve(row["note"], lang, hide_stale=True).strip())
        cells = [f"{day:%d.%m.}", label["days"][day.weekday()], time_label(row["time"], lang),
                 escape(resolve(names[row["service"]], lang)) + (f"<br><em>{note}</em>" if note else "")]
        body.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def _gallery(photos: list[dict], lang: str) -> str:
    if not photos:
        return ""
    items = "".join(
        f'<a href="{p["src"]}.webp"><img src="{p["src"]}.webp" width="{p["w"]}" height="{p["h"]}" '
        f'alt="{escape(resolve(p["alt"], lang, hide_stale=True))}" loading="lazy"></a>' for p in photos)
    return f'<div class="post-gallery">{items}</div>'


def _heading(post: dict, lang: str) -> dict:
    return {key: resolve(post[key], lang, hide_stale=True) for key in ("title", "summary")}


def post_json(post: dict, names: dict) -> dict:
    """One post in every language. Without its own text, a language gets the whole Polish body."""
    main = post["body"] if _has_text(post["body"]) else post["title"]
    out = {}
    for lang in LANGS:
        pl_only = is_fallback(main, lang, hide_stale=True)
        shown = "pl" if pl_only else lang
        parts = [md_to_html(resolve(post["body"], shown, hide_stale=True)),
                 _schedule(post["schedule"], names, shown), _gallery(post["photos"], shown)]
        out[lang] = {**_heading(post, lang), "html": "\n".join(p for p in parts if p), "pl_only": pl_only}
    return {"slug": post["slug"], "date": post["date"], "t": out}


def _sitemap(posts: list[dict]) -> str:
    newest = max([p["date"] for p in posts], default=PRIVACY_UPDATED)
    rows = [("/", newest, "1.0"), ("/polityka-prywatnosci.html", PRIVACY_UPDATED, "0.2")]
    urls = "".join(f"  <url>\n    <loc>{BASE}{path}</loc>\n    <lastmod>{day}</lastmod>\n"
                   f"    <priority>{priority}</priority>\n  </url>\n" for path, day, priority in rows)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n')


def all_files(site: dict, posts: list[dict], build_id: str) -> dict[str, str]:
    """Public path -> text, for every file the build writes."""
    posts = sorted(posts, key=lambda p: (p["date"], p["slug"]), reverse=True)
    names, values = _names(site), _page_values(site, build_id)
    index = [{"slug": p["slug"], "date": p["date"], "hide_after": p["hide_after"],
              **_heading(p, "pl"),  # read by script.js copies cached before December 2026
              "t": {lang: _heading(p, lang) for lang in LANGS}} for p in posts]
    polish = [{"slug": p["slug"], "date": p["date"], **_heading(p, "pl")} for p in posts]
    files = {
        "index.html": _fill("index.html", values),
        "post.html": _fill("post.html", values),
        "polityka-prywatnosci.html": _fill("privacy.html", values),
        "content.js": f"window.translations = {js_json(translations(site))};\n"
                      f"window.announcement = {js_json(announcement(site))};\n",
        "posts/index.json": json.dumps(index, ensure_ascii=False, indent=1) + "\n",
        "llms.txt": build_llms_txt(church(site), polish),
        "sitemap.xml": _sitemap(posts),
        "build.json": json.dumps({"id": build_id}) + "\n",
    }
    for post in posts:
        files[f"posts/{post['slug']}.json"] = json.dumps(post_json(post, names), ensure_ascii=False, indent=1) + "\n"
    return files
