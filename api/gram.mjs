// Anantagram, the monthly ten pictures.
// GET  /api/gram → anantagram/photos.json straight from GitHub, with its version.
// POST /api/gram {month: "2027-01", photos: [{src, w, h, sha?}], baseSha} → one commit that sets that month's pictures, in order.
//   New pictures go through /api/image first, which gives their src and sha. Pictures taken out are deleted.
import { ready, send, readBody, fromAdmin, loggedIn, gh, fail } from './_lib.mjs';

const FILE = 'anantagram/photos.json', MAX = 10;
const MONTH = /^20\d\d-(0[1-9]|1[0-2])$/, SRC = /^img\/gram-[a-z0-9-]{1,80}\.(jpg|png|webp)$/;
const size = v => Number.isInteger(v) && v > 0 && v <= 10000;

export default async function handler(req, res) {
  if (!['GET', 'POST'].includes(req.method)) return send(res, 405, { error: 'Use GET or POST.' });
  const c = ready(res); if (!c) return;
  if (req.method === 'POST' && !fromAdmin(req)) return send(res, 403, { error: 'Not allowed.' });
  if (!loggedIn(req, c)) return send(res, 401, { error: 'Log in first.' });
  try {
    const f = await gh(c, 'GET', `/contents/${FILE}?ref=${encodeURIComponent(c.branch)}`);
    const data = JSON.parse(Buffer.from(f.content, 'base64').toString('utf8')); data.months ||= {};
    if (req.method === 'GET') return send(res, 200, { months: data.months, sha: f.sha, branch: c.branch });

    const body = await readBody(req, 100_000), { month, photos } = body;
    if (!MONTH.test(month || '')) return send(res, 400, { error: 'Pick a month.' });
    if (!Array.isArray(photos) || photos.length > MAX) return send(res, 400, { error: `A month holds up to ${MAX} pictures.` });
    if (f.sha !== body.baseSha) return send(res, 409, { error: 'The pictures changed somewhere else since you opened this page. Reload and try again.' });
    const old = data.months[month] || [], had = new Set(old.map(p => p.src));
    for (const p of photos) if (!p || !SRC.test(p.src || '') || !size(p.w) || !size(p.h) || !(had.has(p.src) || /^[0-9a-f]{40}$/.test(p.sha || ''))) return send(res, 400, { error: 'One of the pictures didn’t upload properly. Remove it and add it again.' });
    const keep = new Set(photos.map(p => p.src)); if (keep.size !== photos.length) return send(res, 400, { error: 'The same picture is in there twice.' });
    if (photos.length) data.months[month] = photos.map(({ src, w, h }) => ({ src, w, h })); else delete data.months[month];
    data.months = Object.fromEntries(Object.entries(data.months).sort(([a], [b]) => a < b ? -1 : 1));

    const ref = await gh(c, 'GET', `/git/ref/heads/${encodeURIComponent(c.branch)}`);
    const head = await gh(c, 'GET', `/git/commits/${ref.object.sha}`);
    const blob = await gh(c, 'POST', '/git/blobs', { content: Buffer.from(JSON.stringify(data, null, 2) + '\n').toString('base64'), encoding: 'base64' });
    const file = (path, sha) => ({ path, mode: '100644', type: 'blob', sha });
    const tree = await gh(c, 'POST', '/git/trees', { base_tree: head.tree.sha, tree: [
      file(FILE, blob.sha),
      ...photos.filter(p => !had.has(p.src)).map(p => file(p.src, p.sha)),
      ...old.filter(p => !keep.has(p.src)).map(p => file(p.src, null)), // null deletes
    ] });
    const commit = await gh(c, 'POST', '/git/commits', { message: `Anantagram: ${photos.length} picture${photos.length === 1 ? '' : 's'} in ${month}`, tree: tree.sha, parents: [head.sha] });
    try { await gh(c, 'PATCH', `/git/refs/heads/${encodeURIComponent(c.branch)}`, { sha: commit.sha, force: false }); }
    catch (e) { if (e.status === 422) return send(res, 409, { error: 'Something else was saved at the same moment. Reload and try again.' }); throw e; }
    send(res, 200, { ok: true, months: data.months, sha: blob.sha });
  } catch (e) { fail(res, e); }
}
