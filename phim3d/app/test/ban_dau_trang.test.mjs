// Màn Đang vẽ: bản xem trước phát được lúc Claude còn chỉnh, không nhảy về đầu khi trang dựng lại, không bị thay khi đang xem, và nút Giữ bản này.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv dau ')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const { taoServer, moCong } = await import('../server.mjs'), { hoi } = await import('../tien_trinh.mjs'); let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const coFf = (await hoi('ffmpeg', ['-version'])).ma === 0; let srv, u;
before(async () => { srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }); u = `http://127.0.0.1:${(await moCong(srv, 24000 + (process.pid % 16000))).cong}`; });
after(async () => { await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); });
const phim = (id, them) => { const v = { id, prompt: 'Hổ chạy trong rừng', tieu_de: 'Hổ đi chơi', boi_canh: 'rung', nhan_vat: [], loi_thoai: [], chat_luong: 'nhap', ti_le: 'ngang', dai: 8, tao_luc: Date.now(), xep_luc: 1, bat_dau: Date.now() - 5000, trang_thai: 'claude', buoc: 'Claude đang chỉnh cảnh', ...them }; mkdirSync(srv.hang.d(id), { recursive: true }); srv.hang.ds.set(id, v); return v; };
const lay = async (id) => { const r = await fetch(`${u}/api/viec/${id}/ban-dau`); return [r.status, r.headers.get('content-type')]; };

test('đường lấy bản xem trước: chỉ của đúng phim đang làm và khi đã vẽ xong', async () => {
  const id = '20260101000000dau001', khac = '20260101000000dau002', v = phim(id); phim(khac); writeFileSync(srv.hang.d(id, 'ban_dau.mp4'), 'phim'); assert.equal((await lay(id))[0], 404, 'đang vẽ dở');
  v.ban_dau = { khung: 192, tong: 192, luc: Date.now() }; assert.deepEqual(await lay(id), [200, 'video/mp4']); assert.equal((await lay(khac))[0], 404); v.trang_thai = 'xong'; assert.equal((await lay(id))[0], 404);
  for (const d of [`${id}/ban-dau/..%2fcanh.py`, `${id}/ban_dau.mp4`, `${id}/ban_dau.py`]) assert.equal((await fetch(`${u}/api/viec/${d}`)).status, 404, d);
  const g = await fetch(`${u}/api/viec/${id}/giu-ban-dau`, { method: 'POST', headers: { 'content-type': 'application/json', origin: u }, body: '{}' }); assert.equal(g.status, 400); assert.match((await g.json()).loi, /không còn/);
});

test('màn Đang vẽ: phát bản xem trước, sang chặng khác vẫn phát tiếp, phim xong không cắt ngang, bấm Giữ bản này', { skip: pw && coFf ? false : 'cần Playwright và ffmpeg' }, async () => {
  const id = '20260101000000dau003', v = phim(id), b = await pw.chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 860 } }), hong = []; p.on('pageerror', (e) => hong.push(e.message));
  // Chromium không kèm bộ giải mã H.264 nên bài kiểm dùng VP9, cùng đường tải và cùng thẻ video.
  const f = await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=24:d=8', '-c:v', 'libvpx-vp9', '-deadline', 'realtime', '-f', 'mp4', srv.hang.d(id, 'ban_dau.mp4')]); assert.equal(f.ma, 0, f.ra);
  const tt = () => p.evaluate(() => { const x = document.querySelector('.ban-dau video'); return x && { t: x.currentTime, dung: x.paused, an: document.querySelector('#ve-hinh').hidden }; }), cho = (f, a) => p.waitForFunction(f, a, { timeout: 9000 });
  try {
    await p.goto(`${u}/#dang-ve/${id}`); await p.waitForSelector('#ve-hinh .lop-hinh'); assert.equal(await tt(), null); v.ban_dau = { khung: 192, tong: 192, luc: Date.now() };
    await p.waitForSelector('.ban-dau video', { timeout: 9000 }); assert.match(await p.textContent('.ban-dau p'), /Bản xem trước, Claude còn đang chỉnh/); assert.equal((await tt()).an, true); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'ban_dau.png') });
    await p.evaluate(() => { const x = document.querySelector('.ban-dau video'); x.muted = true; x.dataset.dau = '1'; return x.play(); }); await cho(() => document.querySelector('.ban-dau video').currentTime > .8);
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang vẽ từng khung hình', khung: 50, tong: 192 }); await cho(() => /Đang vẽ phim/.test(document.querySelector('.ve h1').textContent)); await p.waitForTimeout(600);
    const x = await tt(); assert.ok(x.t > .8 && !x.dung, `phát tiếp, không về đầu: ${JSON.stringify(x)}`); assert.equal(await p.evaluate(() => document.querySelector('.ban-dau video').dataset.dau), '1', 'vẫn là trình phát cũ');
    await p.click('.ban-dau button'); await p.waitForSelector('#hop[open]'); assert.match(await p.textContent('#hop'), /Giữ bản xem trước làm phim/); let goi = 0; await p.route('**/giu-ban-dau', (r) => { goi++; return r.fulfill({ contentType: 'application/json', body: 'null' }); }); await p.click('#hop .chinh'); await cho(() => !document.querySelector('#hop').open); assert.equal(goi, 1);
    await p.evaluate(() => { const x = document.querySelector('.ban-dau video'); x.loop = true; return x.play(); }); rmSync(srv.hang.d(id, 'ban_dau.mp4')); Object.assign(v, { trang_thai: 'xong', buoc: 'Xong', xong_luc: Date.now(), ban_dau: undefined, giay_lam: 56, chang: { viet: 65, xem: 40, dung: 16, ve: 40, ghep: 2, dau: 130 } }); srv.hang.banTv++; await cho(() => /Bản chỉnh đã xong/.test(document.querySelector('.ban-dau p')?.textContent)); assert.equal((await tt()).dung, false);
    await p.evaluate(() => document.querySelector('.ban-dau video').pause()); await p.waitForSelector('.ban-dau', { state: 'detached', timeout: 5000 }); assert.equal(await p.evaluate(() => document.querySelector('#ve-hinh').hidden), false); assert.match(await p.textContent('#ve-so'), /Từng chặng: Claude viết 1 phút 5 giây, chờ xem thử 40 giây, dựng cảnh 16 giây, vẽ 40 giây, ghép tiếng, phụ đề 2 giây\. Bản xem trước có sau 2 phút 10 giây/); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'xong.png') }); assert.deepEqual(hong, []);
  } finally { await b.close(); }
});
