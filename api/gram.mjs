// Anantagram, the monthly ten pictures. Pictures and the list of them live in a public Vercel Blob store (Storage tab).
// GET  /api/gram          → {months: {"2027-01": [{src, w, h, day}]}}, for the page. Anyone may read it.
//                           day is the day of the month it was taken, or null when that isn’t known.
// GET  /api/gram?edit     → the same, uncached and with its version, for the upload page.
// POST /api/gram {month, data (base64)}             → stores one picture, returns its src. It isn't on the page yet.
// POST /api/gram {month, photos: [{src, w, h, day}], version} → sets that month's pictures, in order. Pictures taken out are deleted.
// Every publish writes a new list file and removes the older ones: overwriting one file could serve an old copy for a while.
import { send, readBody, fromAdmin, loggedIn, config, fail } from './_lib.mjs';
import { put, del, list } from './_blob.mjs';

const LIST = 'anantagram/list/', PICS = 'anantagram/photos/', MAX = 10;
const MONTH = /^20\d\d-(0[1-9]|1[0-2])$/, size = v => Number.isInteger(v) && v > 0 && v <= 10000;
const dayOf = (v, month) => v == null || (Number.isInteger(v) && v >= 1 && v <= new Date(Date.UTC(+month.slice(0, 4), +month.slice(5), 0)).getUTCDate());
const TYPES = [['jpg', 'image/jpeg', [0xff, 0xd8, 0xff]], ['png', 'image/png', [0x89, 0x50, 0x4e, 0x47]], ['webp', 'image/webp', [0x52, 0x49, 0x46, 0x46]]];
const stored = () => Boolean(process.env.BLOB_READ_WRITE_TOKEN || process.env.BLOB_STORE_ID);

async function files(prefix) {
  const all = []; let cursor;
  do { const r = await list({ prefix, cursor }); all.push(...r.blobs); cursor = r.hasMore ? r.cursor : undefined; } while (cursor);
  return all;
}
async function read() {
  const lists = (await files(LIST)).sort((a, b) => a.pathname < b.pathname ? 1 : -1); // named by time, newest first
  if (!lists.length) return { months: {}, version: '', lists };
  const r = await fetch(lists[0].url); if (!r.ok) throw new Error(`Reading the picture list: ${r.status}`);
  return { months: (await r.json()).months || {}, version: lists[0].pathname, lists };
}

export default async function handler(req, res) {
  const edit = req.method === 'POST' || /[?&]edit\b/.test(req.url);
  if (!['GET', 'POST'].includes(req.method)) return send(res, 405, { error: 'Use GET or POST.' });
  try {
    if (!edit) {
      const months = stored() ? (await read()).months : {};
      return send(res, 200, { months }, { 'cache-control': 'public, max-age=0, s-maxage=10, stale-while-revalidate=60' });
    }
    const c = config();
    if (!c.password) return send(res, 503, { error: 'There’s no password yet. In Vercel, open Settings → Environment Variables, add ADMIN_PASSWORD, then redeploy.' });
    if (!stored()) return send(res, 503, { error: 'There’s no storage yet. In Vercel, open the Storage tab, connect a public Blob store to this project, then redeploy.' });
    if (req.method === 'POST' && !fromAdmin(req)) return send(res, 403, { error: 'Not allowed.' });
    if (!loggedIn(req, c)) return send(res, 401, { error: 'Log in first.' });
    if (req.method === 'GET') { const { months, version } = await read(); return send(res, 200, { months, version }); }

    const body = await readBody(req, 4_200_000), { month } = body;
    if (!MONTH.test(month || '')) return send(res, 400, { error: 'Pick a month.' });

    if (body.data) {
      const bytes = Buffer.from(String(body.data), 'base64'), type = TYPES.find(([, , sig]) => sig.every((b, i) => bytes[i] === b));
      if (!type || bytes.length < 100) return send(res, 400, { error: 'Only JPG, PNG or WebP pictures.' });
      const b = await put(`${PICS}${month}.${type[0]}`, bytes, { access: 'public', contentType: type[1], addRandomSuffix: true, cacheControlMaxAge: 31536000 });
      return send(res, 200, { src: b.url });
    }

    const { photos } = body;
    if (!Array.isArray(photos) || photos.length > MAX) return send(res, 400, { error: `A month holds up to ${MAX} pictures.` });
    const now = await read();
    if (now.version !== (body.version || '')) return send(res, 409, { error: 'The pictures changed somewhere else since you opened this page. Reload and try again.' });
    const have = new Set((await files(PICS)).map(b => b.url)), keep = new Set(photos.map(p => p?.src));
    if (photos.some(p => !p || !have.has(p.src) || !size(p.w) || !size(p.h))) return send(res, 400, { error: 'One of the pictures didn’t upload properly. Remove it and add it again.' });
    if (photos.some(p => !dayOf(p.day, month))) return send(res, 400, { error: 'One of the days isn’t in this month.' });
    if (keep.size !== photos.length) return send(res, 400, { error: 'The same picture is in there twice.' });

    const gone = (now.months[month] || []).map(p => p.src).filter(s => !keep.has(s));
    if (photos.length) now.months[month] = photos.map(({ src, w, h, day }) => ({ src, w, h, day: day ?? null })); else delete now.months[month];
    const months = Object.fromEntries(Object.entries(now.months).sort(([a], [b]) => a < b ? -1 : 1));
    const saved = await put(`${LIST}${String(Date.now()).padStart(15, '0')}.json`, JSON.stringify({ months }), { access: 'public', contentType: 'application/json' });
    // it's published from here on, so a failed clean-up isn't an error
    try { const old = [...now.lists.map(l => l.url), ...gone]; if (old.length) await del(old); } catch (e) { console.error('Clean-up', e); }
    send(res, 200, { ok: true, months, version: saved.pathname });
  } catch (e) { fail(res, e); }
}
