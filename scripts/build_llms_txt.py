"""llms.txt (https://llmstxt.org): a plain-text map of the site for AI tools."""


def build_llms_txt(church: dict, posts: list[dict]) -> str:
    """`church` is the schema.org object, `posts` have slug, title, date and summary."""
    base = church["url"].rstrip("/")
    a = church["address"]
    address = f'{a["streetAddress"]}, {a["postalCode"]} {a["addressLocality"]}, Poland'
    services = "; ".join(f'{h["dayOfWeek"]} at {h["opens"]}'
                         for h in church.get("openingHoursSpecification", []))
    lines = [
        f'# {church["name"]}',
        "",
        f'> {church["alternateName"]}: the Orthodox parish church of St. Nicholas '
        f"(Parafia Prawosławna Św. Mikołaja) at {address}. "
        + (f"Services: {services}. " if services else "")
        + "The site is in Polish, with English, Ukrainian, Russian and Italian versions "
        "chosen in the language menu.",
        "",
        "## Parish",
        f"- Address: {address}",
        f'- Telephone: {church["telephone"]}',
        f'- Email: {church["email"]}',
        *([f"- Services: {services}"] if services else []),
        f'- Map: https://www.openstreetmap.org/?mlat={church["geo"]["latitude"]}'
        f'&mlon={church["geo"]["longitude"]}',
        "",
        "## Main pages",
        f"- [Home]({base}/): services, announcements, history and contact.",
    ]
    if posts:
        lines += ["", "## Posts"]
        lines += [f'- [{p["title"]}]({base}/post.html?slug={p["slug"]}): {p["date"]}. {p["summary"]}'.rstrip()
                  for p in posts]
    lines += ["", "## Optional", f"- [Sitemap]({base}/sitemap.xml)", ""]
    return "\n".join(lines)
