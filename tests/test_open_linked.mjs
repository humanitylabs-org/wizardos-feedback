// node --test tests/test_open_linked.mjs (wizard-os#2017): what a link to one report does in the page.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const src = readFileSync(new URL('../web/app.js', import.meta.url), 'utf8');
const code = src.slice(src.indexOf('let linkSeq = 0;'), src.indexOf('// ---------- the report sheet'));

function page({ items = [], api, open = [] } = {}) {
  const log = [], els = { detail: { open: open.includes('detail') }, report: { open: open.includes('report') } };
  const c = vm.createContext({
    items, api, $: id => els[id], say: m => log.push('say ' + m), openDetail: it => log.push('open ' + it.id),
    WzSheet: { close: e => { e.open = false; log.push('close ' + (e === els.detail ? 'detail' : 'report')); } },
    location: { hash: '', pathname: '/feedback/', search: '' }, decodeURIComponent, encodeURIComponent,
    history: { state: null, replaceState() { c.location.hash = ''; } },
  });
  vm.runInContext(code, c);
  return { log, tap: hash => { c.location.hash = hash; return c.openLinked(); }, c };
}

test('a listed report opens once, over the one already open, without closing it first', async () => {
  const p = page({ items: [{ id: 'local-a' }, { id: 'I_x=' }], open: ['detail'] });
  await p.tap('#item=I_x%3D');
  assert.deepEqual(p.log, ['open I_x=']);
  assert.equal(p.c.location.hash, '');
});

test('the newest of two quick links wins', async () => {
  const wait = {};
  const p = page({ api: u => new Promise(r => { wait[u.split('=')[1]] = r; }) });
  const a = p.tap('#item=a'), b = p.tap('#item=b');
  wait.b({ id: 'b' }); await b; wait.a({ id: 'a' }); await a;
  assert.deepEqual(p.log, ['open b']);
});

test('a report that is gone says so and never leaves another one showing', async () => {
  const p = page({ open: ['detail'], api: async () => { throw new Error('Not here.'); } });
  await p.tap('#item=gone');
  assert.deepEqual(p.log, ['close detail', 'say Not here.']);
  await p.tap('#other=1'); await p.tap('#item=%E0%A4%A');
  assert.equal(p.log.length, 2);
});

test('a read Wizard drops when a link is tapped is asked again; a send never is', async () => {
  const fn = src.slice(src.indexOf('async function api('), src.indexOf('function device()'));
  const run = async (answers, ...args) => {
    const sent = [], c = vm.createContext({ setTimeout: f => f(), fetch: async (path, init) => { sent.push(init.method || 'GET'); const a = answers.shift(); if (a instanceof Error) throw a; return a; } });
    vm.runInContext(fn, c);
    return { sent, got: await c.api(...args).catch(e => e.message) };
  };
  const ok = { ok: true, json: async () => ({ id: 'a' }) }, cut = { ok: true, json: async () => { throw new TypeError('cut off'); } }, drop = () => new TypeError('Failed to fetch');
  let r = await run([drop(), cut, ok], 'x');
  assert.equal(r.got.id, 'a'); assert.equal(r.sent.length, 3);
  r = await run([drop(), drop(), drop(), ok], 'x');
  assert.equal(r.got, 'Failed to fetch'); assert.equal(r.sent.length, 3);
  r = await run([drop(), ok], 'x', { text: 'a report' });
  assert.equal(r.got, 'Failed to fetch'); assert.deepEqual(r.sent, ['POST'], 'never sent twice');
  r = await run([{ ok: false, json: async () => ({ error: 'That report is gone.' }) }], 'x');
  assert.equal(r.got, 'That report is gone.'); assert.equal(r.sent.length, 1);
});
