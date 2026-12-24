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

// a JPG with Exif data: when it was last edited (which the page must ignore), when it was taken, and where
function dated(file, taken) {
  const j = fs.readFileSync(img(file)), t = Buffer.alloc(160); t.write('MM\0*', 0, 'latin1'); t.writeUInt32BE(8, 4);
  const entry = (o, id, type, n, val) => { t.writeUInt16BE(id, o); t.writeUInt16BE(type, o + 2); t.writeUInt32BE(n, o + 4); t.writeUInt32BE(val, o + 8); };
  t.writeUInt16BE(2, 8); entry(10, 0x0132, 2, 20, 80); entry(22, 0x8769, 4, 1, 50); t.writeUInt16BE(1, 50); entry(52, 0x9003, 2, 20, 110);
  t.write('2030:09:30 10:00:00\0', 80, 'latin1'); t.write(taken + '\0', 110, 'latin1');
  const app = Buffer.concat([Buffer.from('Exif\0\0', 'latin1'), t]), head = Buffer.from([0xff, 0xe1, 0, 0]); head.writeUInt16BE(app.length + 2, 2);
  return { name: file, mimeType: 'image/jpeg', buffer: Buffer.concat([j.subarray(0, 2), head, app, j.subarray(2)]) };
}
for (const [name, opts] of [['desktop', { viewport: { width: 1280, height: 800 } }], ['iphone-14', devices['iPhone 14']]]) {
  const ctx = await b.newContext(opts), errs = [];
  const p = await ctx.newPage(); p.on('pageerror', e => errs.push(String(e))); p.on('dialog', d => d.accept());
  const now = () => p.evaluate(() => document.querySelector('#nums .on')?.getAttribute('aria-label'));
  if (name === 'desktop') { await p.goto(`${SITE}/anantagram/`); await sleep(600); check(await now() === 'December 2026, empty frame 1', 'nothing published: ten empty frames in December', await p.locator('.shot.empty').count()); check(await p.locator('#nums .third').count() === 18, 'two third stops between the numbers'); await p.screenshot({ path: `${OUT}/empty-desktop.png` }); }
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
{ // the day each picture was taken
  const ctx = await b.newContext(devices['iPhone 14']), p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push(String(e)));
  const days = () => p.locator('#grid span').allTextContents();
  await p.goto(`${SITE}/anantagram/upload/`); await p.waitForSelector('#login:not([hidden])'); await p.fill('#pw', 'test'); await p.click('#login button'); await p.waitForSelector('#edit:not([hidden])'); await p.selectOption('#month', '2027-03');
  await p.setInputFiles('#pick', [dated('kinfill.jpg', '2027:03:19 08:00:00'), dated('nvd.jpg', '2027:03:03 12:00:00'), dated('gdh.jpg', '2027:03:12 18:30:00'), dated('eneco.jpg', '2027:03:12 09:15:00'), dated('riserve.jpg', '2027:02:27 10:00:00')]);
  await p.waitForFunction(() => /another month/.test(document.querySelector('#status').textContent), null, { timeout: 30000 });
  check((await days()).join() === '3,12,12,19,–', 'days come from the pictures, in order; another month stays empty', [await days(), await p.textContent('#status')]);
  await p.locator('#grid button').nth(4).click(); await p.selectOption('#day', '7'); check((await days()).join() === '3,7,12,12,19', 'setting a day puts the picture in its place', await days());
  check(await p.locator('#left').isDisabled() && await p.locator('#right').isDisabled(), 'pictures with different days can’t swap'); await p.locator('#grid button').nth(2).click(); check(await p.locator('#left').isDisabled() && !await p.locator('#right').isDisabled(), 'pictures from the same day can');
  await p.screenshot({ path: `${OUT}/upload-days.png` });
  await p.click('#save'); await p.waitForSelector('#status a', { timeout: 60000 }); check(photos()['2027-03'].map(x => x.day).join() === '3,7,12,12,19', 'the days are stored');
  await p.goto(`${SITE}/anantagram/`); await sleep(1000); check((await p.locator('#nums button').allTextContents()).slice(-5).join() === '3,7,12,12,19', 'the scale shows them'); await p.screenshot({ path: `${OUT}/page-days.png` });
  const at = () => p.evaluate(() => location.hash); check(await at() === '', 'the address stays clean until you move');
  await p.keyboard.press('ArrowRight'); await sleep(900); check(await at() === '#2027-03', 'then it names the month', await at());
  await p.locator('#months button').nth(1).click(); await sleep(2500); check(await at() === '#2027-01', 'and follows you to another one', await at());
  await p.reload(); await sleep(900); check(/^January/.test(await p.evaluate(() => document.querySelector('#nums .on').getAttribute('aria-label'))), 'a shared link opens that month');
  check(!errs.length, 'days: no script errors', errs); await ctx.close();
}
await b.close(); close(); console.log(fail ? `${fail} failed` : 'all passed'); process.exit(fail ? 1 : 0);
