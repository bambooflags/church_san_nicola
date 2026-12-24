"""Text helpers: language fallback, light Markdown, times and phone numbers."""
import json
import re
from html import escape

LANGS = ("pl", "en", "uk", "ru", "it")

_LINK = re.compile(r"\[([^\]\n]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")
_SAFE_URL = re.compile(r"(?:https?://|mailto:|tel:)", re.I)
_SLOT = re.compile("\x00(\\d+)\x00")


def is_fallback(text: dict, lang: str, hide_stale: bool = False) -> bool:
    """True when `lang` has no usable translation, so Polish is shown instead."""
    if lang == "pl":
        return False
    if hide_stale and lang in text.get("stale", []):
        return True
    return not text.get(lang, "").strip()


def resolve(text: dict, lang: str, hide_stale: bool = False) -> str:
    return text["pl" if is_fallback(text, lang, hide_stale) else lang]


def _inline(line: str) -> str:
    """Bold, italic and links in one piece of already escaped text."""
    links: list[str] = []

    def keep(match: re.Match) -> str:
        label, url = match.groups()
        if not _SAFE_URL.match(url):
            return label
        links.append(f'<a href="{url}">{label}</a>')
        return f"\x00{len(links) - 1}\x00"

    line = _LINK.sub(keep, line)
    line = re.sub(r"\*\*(\S(?:.*?\S)?)\*\*", r"<strong>\1</strong>", line, flags=re.S)
    line = re.sub(r"\*(\S(?:.*?\S)?)\*", r"<em>\1</em>", line, flags=re.S)
    return _SLOT.sub(lambda m: links[int(m.group(1))], line)


def md_to_html(md: str) -> str:
    """Paragraphs, line breaks, **bold**, *italic*, ### heading, - list, [label](url)."""
    text = escape(md.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n"))
    out: list[str] = []
    kind, lines = "", []

    def flush() -> None:
        if kind == "p":
            out.append(f"<p>{_inline(chr(10).join(lines)).replace(chr(10), '<br>')}</p>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{_inline(item)}</li>" for item in lines) + "</ul>")

    for raw in text.split("\n"):
        line = raw.strip()
        heading = line.startswith("### ")
        new = "" if not line or heading else "ul" if line.startswith("- ") else "p"
        if new != kind:
            flush()
            kind, lines = new, []
        if heading:
            out.append(f"<h3>{_inline(line[4:].strip())}</h3>")
        elif new:
            lines.append(line[2:].strip() if new == "ul" else line)
    flush()
    return "\n".join(out)


def js_json(value) -> str:
    """JSON that is safe inside a <script> element or a .js file."""
    out = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    for char in "<>&\u2028\u2029":
        out = out.replace(char, f"\\u{ord(char):04x}")
    return out


def time_label(hhmm: str, lang: str) -> str:
    hour, minute = hhmm.split(":")
    h = int(hour)
    if lang != "en":
        return f"{h}:{minute}"
    return f"{h % 12 or 12}:{minute} {'AM' if h < 12 else 'PM'}"


def tel_href(phone: str) -> str:
    """tel: link; a number without a country code is Polish."""
    digits = re.sub(r"\D", "", phone)
    if phone.strip().startswith("+"):
        return f"tel:+{digits}"
    if digits.startswith("00"):
        return f"tel:+{digits[2:]}"
    return f"tel:+48{digits}"
