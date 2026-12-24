"""Build the public pages from content/.

    python3 scripts/build_site.py [--root DIR] [--check]

--check writes nothing and exits 1 when a page differs from a fresh build.
Invalid content exits 2 and names the file and the field. Standard library only.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

from sitebuild.render import all_files, photo_files  # noqa: E402
from sitebuild.validate import check_post, check_site, service_ids  # noqa: E402


class ContentError(ValueError):
    """The content files cannot be built; the message names the file and the field."""


def _read(path: Path, name: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise ContentError(f"{name}: cannot be read ({exc})") from exc


def load(root: Path) -> tuple[dict, list[dict]]:
    site = _read(root / "content/site.json", "content/site.json")
    problems = [f"content/site.json: {p}" for p in check_site(site)]
    posts = []
    for path in sorted((root / "content/posts").glob("*.json")):
        name = f"content/posts/{path.name}"
        posts.append(_read(path, name))
        problems += [f"{name}: {p}" for p in check_post(posts[-1], path.stem, service_ids(site))]
    if not problems:
        problems = [f"photo file is missing: {name}" for name in photo_files(site, posts)
                    if not (root / name).is_file()]
    if problems:
        raise ContentError("\n".join(problems))
    return site, posts


def _build_id(site: dict, posts: list[dict]) -> str:
    """Changes with the content and with anything that shapes the pages."""
    code = [REPO / name for name in ("script.js", "post-viewer.js", "styles.css")]
    code += sorted(p for p in (REPO / "scripts/sitebuild").rglob("*") if p.suffix in (".py", ".html", ".json"))
    digest = hashlib.sha256(json.dumps([site, posts], sort_keys=True).encode())
    for path in code:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def render(root: Path) -> tuple[str, dict[str, bytes]]:
    site, posts = load(root)
    build_id = _build_id(site, posts)
    try:
        return build_id, {name: text.encode("utf-8") for name, text in all_files(site, posts, build_id).items()}
    except UnicodeEncodeError as exc:
        raise ContentError(f"a text contains a broken character: {exc.object[max(exc.start - 20, 0):exc.start]}") from exc


def _leftovers(out: Path, files: dict) -> list[str]:
    """Built posts whose content file is gone."""
    return sorted(name for p in (out / "posts").glob("*.json") if (name := f"posts/{p.name}") not in files)


def build(root: Path, out: Path) -> str:
    build_id, files = render(root)
    for name, data in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for name in _leftovers(out, files):
        (out / name).unlink()
    return build_id


def differences(root: Path) -> list[str]:
    _, files = render(root)
    changed = [name for name, data in files.items()
               if not (root / name).exists() or (root / name).read_bytes() != data]
    return sorted(changed + _leftovers(root, files))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the public pages from content/.")
    parser.add_argument("--root", type=Path, default=REPO)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        if args.check:
            changed = differences(args.root)
            print("\n".join(changed) if changed else "up to date")
            return 1 if changed else 0
        print(f"built {build(args.root, args.root)}")
        return 0
    except ContentError as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
