// Cookie consent (Google Consent Mode v2, basic mode) + GA4 event helper.
// Loaded synchronously in <head> of every page. Nothing is requested from
// Google until the visitor says yes to Analytics.
(function () {
    'use strict';

    var GA_ID = 'G-RXHW71QXB6';
    var KEY = 'cerkiew-consent';
    var VERSION = 1;
    var MAX_AGE_MS = 365 * 24 * 60 * 60 * 1000;
    var PRIVACY_URL = 'polityka-prywatnosci.html';

    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', {
        ad_storage: 'denied',
        ad_user_data: 'denied',
        ad_personalization: 'denied',
        analytics_storage: 'denied',
        wait_for_update: 500
    });

    var TEXT = {
        pl: {
            title: 'Statystyki odwiedzin',
            body: 'Za Twoją zgodą korzystamy z Google Analytics, aby zbierać anonimowe statystyki odwiedzin. Bez Twojej zgody nic nie jest mierzone.',
            privacy: 'Polityka prywatności',
            accept: 'Akceptuj wszystkie',
            reject: 'Odrzuć nieniezbędne',
            manage: 'Zarządzaj preferencjami',
            save: 'Zapisz wybór',
            necessary: 'Niezbędne',
            necessaryText: 'Przechowuje tylko ten wybór dotyczący cookies.',
            analytics: 'Analityka',
            analyticsText: 'Google Analytics, anonimowe statystyki odwiedzin.',
            footer: 'Ustawienia cookies'
        },
        en: {
            title: 'Visit statistics',
            body: 'With your consent we use Google Analytics to collect anonymous visit statistics. Nothing is measured without your yes.',
            privacy: 'Privacy policy',
            accept: 'Accept all',
            reject: 'Reject non-essential',
            manage: 'Manage preferences',
            save: 'Save choices',
            necessary: 'Necessary',
            necessaryText: 'Stores only this cookie choice.',
            analytics: 'Analytics',
            analyticsText: 'Google Analytics, anonymous visit statistics.',
            footer: 'Cookie preferences'
        },
        uk: {
            title: 'Статистика відвідувань',
            body: 'За вашою згодою ми використовуємо Google Analytics для збору анонімної статистики відвідувань. Без вашої згоди нічого не вимірюється.',
            privacy: 'Політика конфіденційності',
            accept: 'Прийняти всі',
            reject: 'Відхилити необов’язкові',
            manage: 'Керувати налаштуваннями',
            save: 'Зберегти вибір',
            necessary: 'Необхідні',
            necessaryText: 'Зберігає лише цей вибір щодо cookies.',
            analytics: 'Аналітика',
            analyticsText: 'Google Analytics, анонімна статистика відвідувань.',
            footer: 'Налаштування cookies'
        },
        ru: {
            title: 'Статистика посещений',
            body: 'С вашего согласия мы используем Google Analytics для сбора анонимной статистики посещений. Без вашего согласия ничего не измеряется.',
            privacy: 'Политика конфиденциальности',
            accept: 'Принять все',
            reject: 'Отклонить необязательные',
            manage: 'Управлять настройками',
            save: 'Сохранить выбор',
            necessary: 'Необходимые',
            necessaryText: 'Хранит только этот выбор о cookies.',
            analytics: 'Аналитика',
            analyticsText: 'Google Analytics, анонимная статистика посещений.',
            footer: 'Настройки cookies'
        },
        it: {
            title: 'Statistiche di visita',
            body: 'Con il tuo consenso usiamo Google Analytics per raccogliere statistiche anonime sulle visite. Senza il tuo sì non viene misurato nulla.',
            privacy: 'Informativa privacy',
            accept: 'Accetta tutti',
            reject: 'Rifiuta non essenziali',
            manage: 'Gestisci preferenze',
            save: 'Salva scelte',
            necessary: 'Necessari',
            necessaryText: 'Salva solo questa scelta sui cookie.',
            analytics: 'Statistiche',
            analyticsText: 'Google Analytics, statistiche anonime sulle visite.',
            footer: 'Preferenze cookie'
        }
    };

    function lang() {
        var l;
        try { l = localStorage.getItem('selectedLanguage'); } catch (e) { l = null; }
        return TEXT[l] ? l : 'pl';
    }

    // ---- storage -----------------------------------------------------------

    function readChoice() {
        var raw;
        try { raw = localStorage.getItem(KEY); } catch (e) { return null; }
        if (!raw) return null;
        var c;
        try { c = JSON.parse(raw); } catch (e) { return null; }
        if (!c || typeof c !== 'object' || typeof c.analytics !== 'boolean') return null;
        if (!(c.v >= VERSION)) return null;
        if (!c.ts || Date.now() - c.ts > MAX_AGE_MS) return null;
        return c;
    }

    function storeChoice(analytics) {
        try {
            localStorage.setItem(KEY, JSON.stringify({ v: VERSION, analytics: !!analytics, ts: Date.now() }));
        } catch (e) { /* private mode: choice lasts for this page only */ }
    }

    // ---- Google Analytics --------------------------------------------------

    var gaLoaded = false;

    function loadGA() {
        if (gaLoaded) return;
        gaLoaded = true;
        window.gtag('consent', 'update', { analytics_storage: 'granted' });
        var s = document.createElement('script');
        s.async = true;
        s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
        document.head.appendChild(s);
        window.gtag('js', new Date());
        window.gtag('config', GA_ID);
    }

    function deleteGaCookies() {
        var names = document.cookie.split(';').map(function (c) { return c.split('=')[0].trim(); })
            .filter(function (n) { return n === '_ga' || n.indexOf('_ga_') === 0; });
        var host = location.hostname;
        var parts = host.split('.');
        var domains = ['', host, '.' + host];
        for (var i = 1; i < parts.length - 1; i++) domains.push('.' + parts.slice(i).join('.'));
        names.forEach(function (n) {
            domains.forEach(function (d) {
                document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (d ? '; domain=' + d : '');
            });
        });
    }

    function applyChoice(analytics) {
        var wasLoaded = gaLoaded;
        storeChoice(analytics);
        if (analytics) {
            loadGA();
        } else {
            window.gtag('consent', 'update', { analytics_storage: 'denied' });
            deleteGaCookies();
            if (wasLoaded) { location.reload(); return; }
        }
        closeBanner();
    }

    var initial = readChoice();
    if (initial && initial.analytics) loadGA();

    // ---- tracking helper ---------------------------------------------------

    function clean(v) {
        return typeof v === 'string' ? v.replace(/\s+/g, ' ').trim().slice(0, 100) : v;
    }

    function track(name, params) {
        if (!gaLoaded) return;
        var c = readChoice();
        if (!c || !c.analytics) return;
        var p = {};
        Object.keys(params || {}).forEach(function (k) { p[k] = clean(params[k]); });
        window.gtag('event', name, p);
    }
    window.track = track;

    // ---- banner ------------------------------------------------------------

    var banner = null;
    var prefsOpen = false;
    var lastFocus = null;

    function el(tag, attrs, text) {
        var e = document.createElement(tag);
        Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
        if (text) e.textContent = text;
        return e;
    }

    function buildBanner() {
        banner = el('div', {
            id: 'consent-banner', 'class': 'consent', role: 'dialog',
            'aria-modal': 'false', 'aria-labelledby': 'consent-title', 'aria-describedby': 'consent-body', tabindex: '-1'
        });
        banner.innerHTML =
            '<h2 id="consent-title" class="consent-title"></h2>' +
            '<p id="consent-body" class="consent-body"><span data-c="body"></span> ' +
            '<a href="' + PRIVACY_URL + '" data-c="privacy"></a></p>' +
            '<div class="consent-prefs" id="consent-prefs" hidden>' +
            '  <div class="consent-row">' +
            '    <label class="consent-switch"><input type="checkbox" role="switch" checked disabled aria-checked="true">' +
            '      <span class="consent-slider" aria-hidden="true"></span><span class="consent-label" data-c="necessary"></span></label>' +
            '    <p class="consent-note" data-c="necessaryText"></p>' +
            '  </div>' +
            '  <div class="consent-row">' +
            '    <label class="consent-switch"><input type="checkbox" role="switch" id="consent-analytics" aria-checked="false">' +
            '      <span class="consent-slider" aria-hidden="true"></span><span class="consent-label" data-c="analytics"></span></label>' +
            '    <p class="consent-note" data-c="analyticsText"></p>' +
            '  </div>' +
            '</div>' +
            '<div class="consent-actions">' +
            '  <button type="button" class="consent-btn" data-consent="accept" data-c="accept"></button>' +
            '  <button type="button" class="consent-btn" data-consent="reject" data-c="reject"></button>' +
            '  <button type="button" class="consent-btn" data-consent="manage" data-c="manage"></button>' +
            '  <button type="button" class="consent-btn" data-consent="save" data-c="save" hidden></button>' +
            '</div>';
        document.body.appendChild(banner);

        var box = banner.querySelector('#consent-analytics');
        box.addEventListener('change', function () { box.setAttribute('aria-checked', String(box.checked)); });

        banner.addEventListener('click', function (e) {
            var b = e.target.closest('[data-consent]');
            if (!b) return;
            var action = b.getAttribute('data-consent');
            if (action === 'accept') applyChoice(true);
            else if (action === 'reject') applyChoice(false);
            else if (action === 'manage') showPrefs(true);
            else if (action === 'save') applyChoice(box.checked);
        });

        banner.addEventListener('keydown', function (e) {
            if (e.key !== 'Escape' || !prefsOpen) return;
            e.preventDefault();
            // Escape only closes the preferences panel; it never counts as a choice.
            if (readChoice()) closeBanner();
            else showPrefs(false);
        });
        localize();
    }

    function localize() {
        var t = TEXT[lang()];
        if (banner) {
            banner.querySelector('#consent-title').textContent = t.title;
            banner.querySelectorAll('[data-c]').forEach(function (n) { n.textContent = t[n.getAttribute('data-c')]; });
        }
        document.querySelectorAll('[data-consent-reset]').forEach(function (n) { n.textContent = t.footer; });
        document.querySelectorAll('[data-privacy-link]').forEach(function (n) { n.textContent = t.privacy; });
    }

    function showPrefs(open) {
        prefsOpen = open;
        banner.querySelector('#consent-prefs').hidden = !open;
        banner.querySelector('[data-consent="manage"]').hidden = open;
        banner.querySelector('[data-consent="save"]').hidden = !open;
        banner.classList.toggle('consent-open', open);
        var c = readChoice();
        var box = banner.querySelector('#consent-analytics');
        box.checked = !!(c && c.analytics);
        box.setAttribute('aria-checked', String(box.checked));
        (open ? box : banner.querySelector('[data-consent="accept"]')).focus();
    }

    function openBanner(withPrefs) {
        if (!banner) buildBanner();
        lastFocus = document.activeElement;
        banner.hidden = false;
        showPrefs(!!withPrefs);
    }

    function closeBanner() {
        if (!banner) return;
        banner.hidden = true;
        prefsOpen = false;
        if (lastFocus && lastFocus !== document.body && document.contains(lastFocus)) lastFocus.focus();
    }

    // ---- event wiring ------------------------------------------------------

    function onClick(e) {
        var t = e.target;
        if (!t || !t.closest) return;

        var reset = t.closest('[data-consent-reset]');
        if (reset) {
            e.preventDefault();
            openBanner(true);
            return;
        }

        var tracked = t.closest('[data-track]');
        if (tracked) {
            var kind = tracked.getAttribute('data-track');
            if (kind === 'cta') {
                track('cta_click', {
                    cta_label: tracked.getAttribute('data-track-label') || '',
                    cta_location: tracked.getAttribute('data-track-location') || ''
                });
            } else if (kind === 'select') {
                track('select_content', {
                    content_type: tracked.getAttribute('data-track-type') || '',
                    content_id: tracked.getAttribute('data-track-id') || ''
                });
            }
        }

        var out = t.closest('a[href], [data-outbound-url]');
        if (out) trackOutbound(out);

        var a = t.closest('a[href]');
        if (a) {
            var href = a.getAttribute('href') || '';
            var method = null;
            if (/^mailto:/i.test(href)) method = 'email';
            else if (/^tel:/i.test(href)) method = 'phone';
            else if (/^https?:\/\/(wa\.me|api\.whatsapp\.com)\//i.test(href)) method = 'whatsapp';
            if (method) track('contact_click', { contact_method: method });
        }
    }

    // Any click on a link (or a button with data-outbound-url) that leaves the site.
    function trackOutbound(node) {
        var raw = node.getAttribute('data-outbound-url') || node.href;
        var url;
        try { url = new URL(raw, location.href); } catch (err) { return; }
        if (!/^https?:$/.test(url.protocol)) return; // mailto/tel are contact_click
        var host = url.hostname.replace(/^www\./, '');
        if (host === location.hostname.replace(/^www\./, '')) return;
        track('outbound_click', {
            link_url: url.href,
            link_domain: host,
            link_text: node.textContent || '',
            page_path: location.pathname,
            transport_type: 'beacon'
        });
    }

    function onAuxClick(e) {
        if (e.button !== 1 || !e.target || !e.target.closest) return;
        var out = e.target.closest('a[href], [data-outbound-url]');
        if (out) trackOutbound(out);
    }

    function onChange(e) {
        if (e.target && e.target.id === 'language-select') {
            track('language_switch', { to_language: e.target.value });
            // script.js stores the new language in the same tick; read it afterwards.
            setTimeout(localize, 0);
        }
    }

    // Reading depth on post pages (post.html?slug=...).
    function setupArticleTracking() {
        var article = document.getElementById('post-article');
        if (!article) return;
        var slug = new URLSearchParams(location.search).get('slug') || '';
        if (!/^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*$/.test(slug)) return;

        var sent = {};
        var maxPct = 0;
        var visibleMs = 0;
        var lastTick = Date.now();
        var engagedSent = false;

        function progress() {
            if (article.hidden) return 0;
            var r = article.getBoundingClientRect();
            if (r.height <= 0) return 0;
            var seen = (window.innerHeight - r.top) / r.height;
            return Math.max(0, Math.min(100, Math.round(seen * 100)));
        }

        function check() {
            var pct = progress();
            if (pct > maxPct) maxPct = pct;
            [25, 50, 75, 100].forEach(function (th) {
                if (maxPct >= th && !sent[th]) {
                    if (!gaLoaded) return; // dropped, not queued: wait until consent exists
                    sent[th] = true;
                    track('article_read', { content_id: slug, percent: th });
                }
            });
            if (!engagedSent && gaLoaded && maxPct >= 50 && visibleMs >= 30000) {
                engagedSent = true;
                track('engaged_read', { content_id: slug, seconds: Math.round(visibleMs / 1000) });
            }
        }

        setInterval(function () {
            var now = Date.now();
            if (document.visibilityState === 'visible') visibleMs += now - lastTick;
            lastTick = now;
            check();
        }, 1000);
        window.addEventListener('scroll', check, { passive: true });
    }

    document.addEventListener('click', onClick, true);
    document.addEventListener('auxclick', onAuxClick, true);
    document.addEventListener('change', onChange, true);

    document.addEventListener('DOMContentLoaded', function () {
        localize();
        if (!readChoice()) openBanner(false);
        setupArticleTracking();
    });
})();
