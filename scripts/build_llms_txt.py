"""Write llms.txt (https://llmstxt.org): a plain-text map of the site for AI tools.

Parish facts come from the JSON-LD in index.html, posts from posts/*.md,
so the file stays current when either changes. Stdlib only.
Run from the repository root: python3 scripts/build_llms_txt.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_posts_index import ParseError, collect_posts  # noqa: E402

LD_JSON = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
DAYS_PL = {"Saturday": "soboty", "Sunday": "niedziele"}


def church_data(index_html: str) -> dict:
    """The schema.org Church object embedded in index.html."""
    for block in LD_JSON.findall(index_html):
        data = json.loads(block)
        if data.get("@type") == "Church":
            return data
    raise ValueError("no Church JSON-LD found in index.html")


def build_llms_txt(church: dict, posts: list[dict]) -> str:
    base = church["url"].rstrip("/")
    a = church["address"]
    address = f'{a["streetAddress"]}, {a["postalCode"]} {a["addressLocality"]}, Poland'
    services = "; ".join(f'{h["dayOfWeek"]} at {h["opens"]}'
                         for h in church.get("openingHoursSpecification", []))
    lines = [
        f'# {church["name"]}',
        "",
        f'> {church["alternateName"]}: the Orthodox parish church of St. Nicholas '
        f"(Parafia Prawosławna Św. Mikołaja) at {address}. Services: {services}. "
        "The site is in Polish, with English, Ukrainian, Russian and Italian versions "
        "chosen in the language menu.",
        "",
        "## Parish",
        f"- Address: {address}",
        f'- Telephone: {church["telephone"]}',
        f'- Email: {church["email"]}',
        f"- Services: {services}",
        f'- Map: https://www.openstreetmap.org/?mlat={church["geo"]["latitude"]}'
        f'&mlon={church["geo"]["longitude"]}',
        "",
        "## Main pages",
        f"- [Home]({base}/): services, announcements, history and contact.",
    ]
    if posts:
        lines += ["", "## Posts"]
        lines += [f'- [{p["title"]}]({base}/posts/{p["slug"]}.md): {p["date"]}. {p["summary"]}'
                  for p in posts]
    lines += ["", "## Optional", f"- [Sitemap]({base}/sitemap.xml)", ""]
    return "\n".join(lines)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    try:
        church = church_data((root / "index.html").read_text(encoding="utf-8"))
        posts = collect_posts(root / "posts")
    except (ParseError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out = root / "llms.txt"
    text = build_llms_txt(church, posts)
    changed = not out.exists() or out.read_text(encoding="utf-8") != text
    if changed:
        out.write_text(text, encoding="utf-8")
    print(f"llms.txt: {len(posts)} post(s); changed={changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
