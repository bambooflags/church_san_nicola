import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import test from 'node:test';

// script.js only registers listeners when it loads, so empty stubs are enough.
globalThis.window = { addEventListener() {} };
globalThis.document = { addEventListener() {} };
const { currentLanguage, isVisible, warsawToday, visiblePosts } = createRequire(import.meta.url)('../script.js');

test('hide after is the last visible day', () => {
    assert.equal(isVisible('', '2026-12-28'), true);
    assert.equal(isVisible('2026-12-27', '2026-12-27'), true);
    assert.equal(isVisible('2026-12-27', '2026-12-28'), false);
});

test('today is the date in Warsaw, wherever the visitor is', () => {
    assert.equal(warsawToday(new Date('2026-12-27T23:30:00Z')), '2026-12-28');
    assert.equal(warsawToday(new Date('2026-12-27T22:30:00Z')), '2026-12-27');
    assert.equal(warsawToday(new Date('2026-07-01T22:30:00Z')), '2026-07-02');
});

test('unknown or blocked language gives Polish', () => {
    assert.equal(currentLanguage({ getItem: () => 'uk' }), 'uk');
    assert.equal(currentLanguage({ getItem: () => null }), 'pl');
    assert.equal(currentLanguage({ getItem: () => 'de' }), 'pl');
    assert.equal(currentLanguage({ getItem: () => 'constructor' }), 'pl');
    assert.equal(currentLanguage({ getItem() { throw new Error('blocked'); } }), 'pl');
    assert.equal(currentLanguage(null), 'pl');
});

test('expired posts make room for older ones', () => {
    const posts = [{ slug: 'a', hide_after: '2026-01-01' }, { slug: 'b', hide_after: '' },
        { slug: 'c', hide_after: '' }, { slug: 'd', hide_after: '' }, { slug: 'e', hide_after: '' }];
    assert.deepEqual(visiblePosts(posts, '2026-12-24').map(p => p.slug), ['b', 'c', 'd']);
});
