// Bộ nghe giọng hát: không tự tải, hỏi trước, đồng ý mới tải, có UVR của Cover thì không hỏi.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv-tach-'));
process.env.NTV_KHO_PHIM = path.join(GOC, 'phim'); process.env.NTV_COVER_CONG_CU = path.join(GOC, 'cong_cu'); process.env.NTV_COVER = path.join(GOC, 'cover');
const { BoCongCu } = await import('../cover_tai.mjs'), { TachGiong } = await import('../tach_giong.mjs'), { taoServer } = await import('../server.mjs'), { kiemTra, caiDat } = await import('../moi_truong.mjs');
const D = Buffer.alloc(300000, 7), MA = createHash('sha256').update(D).digest('hex');
let lan = 0, cham = false, hong = false;
const kho = createServer((q, r) => { lan++; if (hong) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-length': D.length }); if (cham) r.write(D.subarray(0, 1000)); else r.end(D); });
await new Promise((x) => kho.listen(0, '127.0.0.1', x)); test.after(() => { kho.closeAllConnections(); kho.close(); });
const u = `http://127.0.0.1:${kho.address().port}/a`, t = (dat) => ({ url: u, ma: MA, nang: D.length, dat });
const bo = (ten) => new BoCongCu({ goc: path.join(GOC, ten), he: 'linux', ngu: () => Promise.resolve(), ds: { thu: t('goi/a'), sherpa: t('goi/a'), sherpa_loi: t('goi/b'), spleeter: t('mo_hinh/s'), uvr: t('mo_hinh/u') }, phan: { spleeter: { ten: 's', ta: '', tep: ['sherpa', 'sherpa_loi', 'spleeter'] }, uvr: { ten: 'u', ta: '', tep: ['sherpa', 'sherpa_loi', 'uvr'], chon_them: 'x' } },
  bung: async (x, tep) => { const f = path.join(GOC, ten, x.dat); mkdirSync(path.dirname(f), { recursive: true }); writeFileSync(f, readFileSync(tep)); return [x.dat]; } });

test('chỉ tải khi gọi, đủ phần, kèm giấy phép, tải lại không tốn mạng', async () => {
  const b = bo('a'), g = new TachGiong({ bo: b }); lan = 0; let x = g.xem();
  assert.deepEqual([x.co, x.dung_duoc, x.trang_thai, x.byte, lan], [false, true, 'chua', 3 * D.length, 0]);
  assert.equal(g.tai().trang_thai, 'dang'); await b.dang.xong; x = g.xem(); assert.deepEqual([x.co, x.trang_thai, x.byte, lan], [true, 'co', 0, 3]);
  const gp = readFileSync(path.join(GOC, 'a', 'GIAY_PHEP_TACH_GIONG.txt'), 'utf8'); for (const c of ['Deezer', 'MIT', 'Apache-2.0', 'Chỗ còn chưa chắc']) assert.ok(gp.includes(c), c);
  g.tai(); assert.equal(lan, 3); assert.equal(existsSync(path.join(GOC, 'a', 'mo_hinh/u')), false, 'không được tải kèm UVR');
});
test('đã có UVR của Cover thì coi như có; Cover đang tải thì chờ', async () => {
  const b = bo('b'); await b.tai(['uvr']); lan = 0; const g = new TachGiong({ bo: b }); assert.equal(g.xem().co, true); g.tai(); assert.equal(lan, 0);
  assert.throws(() => new TachGiong({ bo: bo('c'), ban: () => true }).tai(), /đang tải bộ công cụ Cover/);
});
test('tải hỏng thì báo, dừng thì thôi, máy không hỗ trợ thì không hỏi', async () => {
  const b = bo('d'), g = new TachGiong({ bo: b }); hong = true; g.tai(); await b.dang.xong; hong = false; let x = g.xem(); assert.equal(x.trang_thai, 'loi'); assert.ok(x.loi && !x.co);
  cham = true; g.tai(); const p = b.dang.xong; await new Promise((r) => setTimeout(r, 50)); g.dung(); await p; cham = false; x = g.xem(); assert.deepEqual([x.co, x.trang_thai, x.loi], [false, 'chua', null]);
  b.he = null; assert.equal(g.xem().dung_duoc, false);
});
test('qua máy chủ: xem, tải, và không cho Cover tải chồng', async () => {
  const b = bo('e'), sv = taoServer({ tachGiong: new TachGiong({ bo: b }) }); await new Promise((x) => sv.listen(0, '127.0.0.1', x)); const g = `http://127.0.0.1:${sv.address().port}`, gui = (d) => fetch(g + d, { method: 'POST', headers: { 'content-type': 'application/json', 'x-ntv': '1', origin: g }, body: '{}' });
  try {
    assert.equal((await (await fetch(`${g}/api/tach-giong`)).json()).trang_thai, 'chua'); cham = true; const r = await gui('/api/tach-giong/tai'); assert.equal(r.status, 200, await r.clone().text()); assert.equal((await r.json()).trang_thai, 'dang');
    const c = await gui('/api/cover/cong-cu/tai'); assert.equal(c.status, 400); assert.match((await c.json()).loi, /bộ nghe giọng hát/); const p = b.dang.xong; await gui('/api/tach-giong/dung'); await p; cham = false; assert.equal(b.dang, null);
  } finally { cham = false; sv.closeAllConnections(); sv.close(); }
});
test('máy chủ tự nối hai bên: mục Cover đang tải thì bộ tách giọng không tải chồng vào cùng thư mục', async () => {
  const sv = taoServer(); await new Promise((x) => sv.listen(0, '127.0.0.1', x)); const g = `http://127.0.0.1:${sv.address().port}`; sv.cover.cc.dang = { huy() {}, cac: [] };
  try { const r = await fetch(`${g}/api/tach-giong/tai`, { method: 'POST', headers: { 'content-type': 'application/json', 'x-ntv': '1', origin: g }, body: '{}' }); assert.equal(r.status, 400); assert.match((await r.json()).loi, /đang tải bộ công cụ Cover/); } finally { await fetch(`${g}/api/tach-giong/dung`, { method: 'POST', headers: { 'content-type': 'application/json', 'x-ntv': '1', origin: g }, body: '{}' }); sv.cover.cc.dang = null; await sv.cover.tat(); await new Promise((x) => { sv.close(x); sv.closeAllConnections(); }); }
});

test('"Cài phần còn thiếu" không dính tới bộ tách giọng', () => {
  const s = readFileSync(new URL('../moi_truong.mjs', import.meta.url), 'utf8'); assert.doesNotMatch(s, /uvr|spleeter|sherpa/i); assert.ok(kiemTra && caiDat);
});
