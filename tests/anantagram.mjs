// End-to-end test of /anantagram/ and /anantagram/upload/ against the local stand-in (tests/admin-server.mjs).
//   node tests/anantagram.mjs
import { chromium, devices } from 'playwright';
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
import { start } from './admin-server.mjs';
const here = path.dirname(fileURLToPath(import.meta.url)), OUT = path.join(here, 'out', 'anantagram'); fs.mkdirSync(OUT, { recursive: true });
const SITE = 'http://localhost:3300', img = n => path.join(here, '..', 'img', n), sleep = ms => new Promise(r => setTimeout(r, ms));
let fail = 0; const check = (ok, name, d) => { console.log(ok ? 'PASS' : 'FAIL', name, d !== undefined ? JSON.stringify(d) : ''); if (!ok) fail++; };
const { blobs, close } = await start(); const b = await chromium.launch();
const at = src => blobs.get(new URL(src).pathname.slice(8)), lists = () => [...blobs.keys()].filter(k => k.startsWith('anantagram/list/'));
const photos = () => lists().length ? JSON.parse(blobs.get(lists()[0]).body).months : {};
const post = (body, h = {}) => fetch(`${SITE}/api/gram`, { method: 'POST', body: JSON.stringify(body), headers: { 'content-type': 'application/json', ...h } });
{
  const r = await fetch(`${SITE}/api/gram`); check(r.status === 200 && JSON.stringify(await r.json()) === '{"months":{}}', 'anyone can read the list');
  check((await fetch(`${SITE}/api/gram?edit`)).status === 401, 'editing without logging in → 401');
  const e = process.env, keep = { ...e };
  e.BLOB_READ_WRITE_TOKEN = ''; const j = await (await fetch(`${SITE}/api/gram?edit`)).json(), pub = await fetch(`${SITE}/api/gram`); check(/Storage tab/.test(j.error) && pub.status === 200, 'no storage yet: says what to connect, the page still works', j.error);
  e.BLOB_READ_WRITE_TOKEN = keep.BLOB_READ_WRITE_TOKEN; e.ADMIN_PASSWORD = ''; const k = await fetch(`${SITE}/api/gram?edit`); check(k.status === 503, 'no password yet → 503', (await k.json()).error); e.ADMIN_PASSWORD = keep.ADMIN_PASSWORD;
  e.GITHUB_TOKEN = ''; const l = await fetch(`${SITE}/api/login`, { method: 'POST', body: '{"password":"test"}', headers: { 'content-type': 'application/json', 'x-admin': '1' } }); check(l.status === 200, 'logging in works without a GitHub token'); e.GITHUB_TOKEN = keep.GITHUB_TOKEN;
}
check((await post({})).status === 403, 'publishing without the header → 403');
check((await post({}, { 'x-admin': '1' })).status === 401, 'publishing without logging in → 401');

for (const [name, opts] of [['desktop', { viewport: { width: 1280, height: 800 } }], ['iphone-14', devices['iPhone 14']]]) {
  const ctx = await b.newContext(opts), errs = [];
  const p = await ctx.newPage(); p.on('pageerror', e => errs.push(String(e))); p.on('dialog', d => d.accept());
  const now = () => p.evaluate(() => document.querySelector('#nums .on')?.getAttribute('aria-label'));
  if (name === 'desktop') { await p.goto(`${SITE}/anantagram/`); await sleep(600); check(await now() === 'January 2027, empty frame 1', 'nothing published: ten empty frames in January', await p.locator('.shot.empty').count()); check(await p.locator('#nums .third').count() === 18, 'two third stops between the numbers'); await p.screenshot({ path: `${OUT}/empty-desktop.png` }); }
  check(!(await (await fetch(`${SITE}/anantagram/`)).text()).includes('upload/"'), `${name}: no link to the upload page`);

  await p.goto(`${SITE}/anantagram/upload/`); await p.waitForSelector('#login:not([hidden])');
  await p.fill('#pw', 'wrong'); await p.click('#login button'); await p.waitForSelector('#err:not([hidden])'); check(true, `${name}: wrong password shows an error`);
  await p.fill('#pw', 'test'); await p.click('#login button'); await p.waitForSelector('#edit:not([hidden])');
  const month = name === 'desktop' ? '2027-01' : '2027-02'; await p.selectOption('#month', month);
  const set = ['kinfill.jpg', 'nvd.jpg', 'gdh.jpg', 'riserve.jpg', 'ukur-0.jpg', 'ukur-1.jpg', 'ukur-5.jpg', 'eneco.jpg', 'cpc-00.jpg', 'cpc-01.jpg', 'cpc-02.jpg'].map(img);
  await p.setInputFiles('#pick', set); await p.waitForFunction(() => !document.querySelector('#save').disabled, null, { timeout: 60000 });
  check(await p.locator('#grid img').count() === 10, `${name}: eleven picked, ten kept`, await p.textContent('#status'));
  const first = await p.locator('#grid img').first().getAttribute('src');
  await p.locator('#grid button').first().click(); await p.screenshot({ path: `${OUT}/upload-${name}.png`, fullPage: true }); await p.click('#right');
  check(await p.locator('#grid img').nth(1).getAttribute('src') === first, `${name}: Later moves a picture one place`);
  await p.click('#save'); await p.waitForSelector('#status a', { timeout: 60000 });
  const saved = photos()[month]; check(saved?.length === 10 && saved.every(x => at(x.src) && x.w) && lists().length === 1, `${name}: ten pictures stored, one list`, lists());
  check(!saved.some(x => at(x.src).body.includes('Exif')), `${name}: no camera or location data left`);
  await p.locator('#grid button').first().click(); await p.click('#del'); await p.click('#save'); await p.waitForFunction(() => document.querySelector('#status a'));
  check(photos()[month].length === 9 && !at(saved[0].src) && lists().length === 1, `${name}: a removed picture is deleted from the storage`);

  await p.goto(`${SITE}/anantagram/`); await sleep(1200);
  const M = name === 'desktop' ? 'January' : 'February';
  check(await now() === `${M} 2027, picture 1`, `${name}: opens on the newest month`, await now());
  check(await p.evaluate(() => document.querySelector('.shot img').naturalWidth > 0 || document.querySelectorAll('.shot img')[9]?.naturalWidth > 0), `${name}: pictures load`);
  check(await p.evaluate(() => document.querySelector('h1 img').naturalWidth > 0), `${name}: the logo loads`);
  await p.screenshot({ path: `${OUT}/page-${name}.png` });
  await p.keyboard.press('ArrowRight'); await sleep(900); check(await now() === `${M} 2027, picture 2`, `${name}: arrow key goes to the next`);
  await p.goto(`${SITE}/anantagram/#2027-01`); await p.reload(); await sleep(900); check(await now() === 'January 2027, picture 1', `${name}: #2027-01 opens January`);
  if (name !== 'desktop') { const r = await p.locator('#rule').boundingBox(); await p.mouse.move(300, r.y + 80); await p.mouse.down(); await p.mouse.move(100, r.y + 80, { steps: 10 }); await sleep(120); await p.mouse.up(); await sleep(1200); check(await now() === 'January 2027, picture 4', `${name}: dragging the rule scrubs`, await now()); }
  check(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${name}: nothing sticks out sideways`);
  check(!errs.length, `${name}: no script errors`, errs); await ctx.close();
}
await b.close(); close(); console.log(fail ? `${fail} failed` : 'all passed'); process.exit(fail ? 1 : 0);
