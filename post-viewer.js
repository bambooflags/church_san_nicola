// Post viewer: reads ?slug=<slug>, fetches posts/<slug>.json (written by
// scripts/build_site.py) and shows the post in the site's language.
// Uses formatDate() and siteText() from script.js.

const SLUG_RE = /^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*$/;

function showPostError() {
    document.getElementById('post-article').hidden = true;
    document.getElementById('post-error').hidden = false;
}

function showPost(post, language) {
    const text = post.t[language];

    document.getElementById('post-title').textContent = text.title;
    document.getElementById('post-date').textContent = formatDate(post.date, language);
    document.getElementById('post-pl-only').hidden = !text.pl_only;

    // html is built from escaped text, see scripts/sitebuild/text.py
    const body = document.getElementById('post-body');
    body.innerHTML = text.html;
    body.lang = text.pl_only ? 'pl' : language;

    document.title = `${text.title} | ${siteText(language, 'church-name')}`;
    if (text.summary) {
        document.querySelector('meta[name="description"]').setAttribute('content', text.summary);
    }
    document.getElementById('post-article').hidden = false;
}

async function loadPost() {
    const slug = new URLSearchParams(window.location.search).get('slug');
    try {
        if (!slug || !SLUG_RE.test(slug)) throw new Error('bad address');
        const response = await fetch(`posts/${slug}.json`, { cache: 'no-cache' });
        if (!response.ok) throw new Error('not found');
        const post = await response.json();

        showPost(post, document.documentElement.lang);
        document.addEventListener('sitelanguage', event => showPost(post, event.detail));
    } catch (error) {
        console.error('loadPost:', error);
        showPostError();
    }
}

document.addEventListener('DOMContentLoaded', loadPost);
