# Content and posts

All texts live in `content/`. The public pages are built from them:

```
python3 scripts/build_site.py          # writes the pages
python3 scripts/build_site.py --check  # exits 1 when a page is out of date
```

Commit the content and the built pages together. Never edit a built file by hand: `index.html`,
`post.html`, `polityka-prywatnosci.html`, `content.js`, `posts/*.json`, `llms.txt`, `sitemap.xml`, `build.json`.

## Texts and languages

A text is `{"pl": "…", "en": "", "uk": "", "ru": "", "it": "", "stale": ["en"]}`.

- Only Polish is required. An empty translation shows the Polish text.
- `stale` lists translations written before the Polish text last changed. They are hidden in the
  announcement and in posts, and stay visible in the other sections.

## Sections: `content/site.json`

`home`, `announcement`, `service_names`, `services`, `history`, `contact`, `facebook`, `footer`.
Times, dates, phone, e-mail and address are entered once and used in every language.
`weekday` counts from 0 (Monday) to 6 (Sunday).

## Posts: `content/posts/YYYY-MM-DD-short-slug.json`

- `slug` must equal the file name. The address is `post.html?slug=<slug>`.
- `hide_after` is the last day the post shows on the homepage, by Warsaw time. Its address keeps working.
- `body` allows paragraphs, `**bold**`, `*italic*`, `### heading`, `- list` and `[label](https://…)`. No HTML.
- `schedule` rows have `date`, `time`, `service` (an id from `service_names`) and `note`.
- `photos` have `src` without extension (`.webp` is added), `w`, `h` and `alt`.

The homepage shows the three newest visible posts. To remove a post, delete its content file and build.

## Tests

```
cd scripts && python3 -m unittest && node --test test_browser.mjs
```
