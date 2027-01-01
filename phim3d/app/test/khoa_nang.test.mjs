// Máy ít bộ nhớ: vẽ phim, xưởng, mô hình 3D và ảnh xem thử của Claude làm từng việc một, nói rõ đang chờ gì, hủy được lúc chờ. Kèm hạn giờ của Claude và báo mất mạng khi lập dàn ý.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv khóa ')), ngu = (ms) => new Promise((r) => setTimeout(r, ms)), PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tt'), NTV_KHO_AM: path.join(GOC, 'am'), NTV_KHO_TN: path.join(GOC, 'tn'), NTV_COVER: path.join(GOC, 'cover'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: process.execPath, NTV_RAM_GB: '8', NTV_KIEU_VE: 'ky', PHIM_MAY_VE: 'CYCLES' });
const { KHOA, KhoaNang } = await import('../khoa_nang.mjs'), { chay, dangXemThu, TEP_XEM } = await import('../tien_trinh.mjs'), { HangDoi } = await import('../viec.mjs'), { docSuKien } = await import('../claude.mjs'), { taoServer, moCong } = await import('../server.mjs'), { PhimDai } = await import('../phim_dai.mjs');
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp */ } });
const cho = async (f, noi) => { for (let i = 0; i < 200; i++) { if (await f()) return; await ngu(25); } assert.fail(`chờ quá lâu: ${noi}`); }, moi = (gb, them = {}) => new KhoaNang({ gb, tep: path.join(GOC, `k${Math.random()}.json`), nhip: 10, ...them });
const mo = () => { let tha; const p = new Promise((r) => { tha = r; }); return [p, tha]; };

test('máy 16 GB chạy cùng lúc; máy 8 GB từng việc một, đúng thứ tự, một việc hỏng không kẹt việc sau', async () => {
  const do_ = async (k) => { let dang = 0, dinh = 0; const thu = []; await Promise.allSettled([1, 2, 3].map((i) => k.giu(`việc ${i}`, async () => { dinh = Math.max(dinh, ++dang); await ngu(30); thu.push(i); dang--; if (i === 1) throw new Error('hỏng'); }))); return [dinh, thu.join()]; };
  assert.equal((await do_(moi(15.8)))[0], 3); assert.deepEqual(await do_(moi(8)), [1, '1,2,3']); assert.ok(moi(13.9).chung, 'máy 16 GB có card tích hợp giữ 2 GB');
});

test('nói rõ đang chờ gì; dừng lúc đang chờ thì rời hàng ngay; chờ quá hạn thì làm luôn', async () => {
  const k = moi(8), [xong, tha] = mo(), a = k.giu('vẽ phim “A”', () => xong), ds = [], ac = new AbortController(), b = k.giu('tạo nhân vật', () => assert.fail('không được chạy'), { loai: 'xuong', tinHieu: ac.signal, khiCho: (t) => ds.push(t) });
  await ngu(40); assert.deepEqual([ds[0], k.dsCho()], ['vẽ phim “A”', [{ loai: 'xuong', cho: 'vẽ phim “A”' }]]); ac.abort(); await assert.rejects(b, { name: 'AbortError' }); assert.deepEqual(k.dsCho(), []);
  let chay_ = false; await k.giu('x', async () => { chay_ = true; }, { toiDa: 30 }); assert.ok(chay_); assert.ok(existsSync(k.tep), 'việc chờ quá hạn không thả khóa của việc kia'); tha(); await a; assert.ok(!existsSync(k.tep));
});

test('khóa giữa hai tiến trình: bên kia còn giữ thì chờ, bên kia chết ngang hoặc treo thì lấy được', async () => {
  const tep = path.join(GOC, 'hai.json'), ma = `const { KhoaNang } = await import(${JSON.stringify(pathToFileURL(path.join(T, '..', 'khoa_nang.mjs')).href)}); await new KhoaNang({ gb: 8, tep: process.argv[1] }).giu('dựng ảnh xem thử', () => new Promise(() => setInterval(() => {}, 1000)));`;
  const con = spawn(process.execPath, ['--input-type=module', '-e', ma, tep], { stdio: 'inherit' }); await cho(() => existsSync(tep), 'bên kia giữ khóa');
  const k = moi(8, { tep }); let chay_ = false; const p = k.giu('vẽ phim', async () => { chay_ = true; }); await ngu(100); assert.equal(chay_, false); con.kill('SIGKILL'); await p; assert.ok(chay_);
  writeFileSync(tep, JSON.stringify({ pid: process.ppid, viec: 'cũ' })); utimesSync(tep, 1, 1); await k.giu('y', async () => {}); assert.ok(!existsSync(tep), 'khóa không ai chăm quá lâu thì hết hiệu lực');
});

test('xưởng chờ phim đang vẽ và ngược lại; trạng thái nói cho trang web; hủy phim lúc đang chờ', async () => {
  const srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 31000 + (process.pid % 9000))).cong}`, goi = async (d, x) => (await fetch(u + d, x && { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(x) })).json();
  const nhat = []; srv.xuong.ve = async (_, anh) => { nhat.push('xưởng'); writeFileSync(anh, PNG); };
  try {
    let [giu, tha] = mo(); const phim = KHOA.giu('vẽ phim “Hổ”', async () => { await giu; nhat.push('phim'); }); await ngu(20); const x = goi('/api/tu-tao/xem', { nhom: 'nhan_vat', loai: 'thu' });
    await cho(async () => (await goi('/api/trang-thai')).cho_nang[0]?.cho === 'vẽ phim “Hổ”', 'trang web biết đang chờ gì'); tha(); await phim; assert.ok((await x).khoa); assert.deepEqual(nhat, ['phim', 'xưởng']);
    [giu, tha] = mo(); const mon = KHOA.giu('đọc mô hình 3D', () => giu); await ngu(20); srv.hang.renderThat = () => assert.fail('không được vẽ khi đang chờ');
    const { id } = await goi('/api/viec', { prompt: 'Hổ chạy trong rừng', boi_canh: 'rung', chat_luong: 'nhap', dai: 2, nhan_vat: [{ ten: 'ho' }], loi_thoai: [], phu_de: false }); await cho(() => /Đang chờ đọc mô hình 3D xong.*ít bộ nhớ/.test(srv.hang.ds.get(id).buoc), 'phim nói đang chờ gì');
    await goi(`/api/viec/${id}/huy`, {}); await cho(() => srv.hang.ds.get(id).trang_thai === 'huy', 'hủy được lúc chờ'); tha(); await mon;
  } finally { await srv.hang.tat(); srv.close(); srv.closeAllConnections(); }
});

test('hạn giờ: lúc app vẽ ảnh xem thử không tính, nhưng vẫn có trần; dấu của tiến trình đã chết thì bỏ', async () => {
  const ts = ['-e', 'setTimeout(() => {}, 1500)'], t = (tamDung) => chay(process.execPath, ts, { hanGiay: .6, tamDung }).xong; const [thuong, dung] = await Promise.all([t(() => false), t(() => true)]); assert.equal(thuong.hetGio, true); assert.ok(!dung.hetGio);
  assert.equal((await chay(process.execPath, ['-e', 'setTimeout(() => {}, 9000)'], { hanGiay: .3, tamDung: () => true }).xong).hetGio, true, 'trần gấp ba');
  const d = path.join(GOC, 'phim'); mkdirSync(d); assert.equal(dangXemThu(d), false); writeFileSync(path.join(d, TEP_XEM), String(process.pid)); assert.equal(dangXemThu(d), true); writeFileSync(path.join(d, TEP_XEM), '999999999'); assert.equal(dangXemThu(d), false);
  assert.match(readFileSync(path.join(T, '..', 'viec.mjs'), 'utf8'), /hanGiay: 3600, tamDung: \(\) => dangXemThu/);
});

test('lập dàn ý: mất mạng thì nói ra, nối lại thì về câu cũ', async () => {
  const su = (x) => JSON.stringify(x), v = { id: 'x', model: 'mac_dinh' }, thay = []; const h = { timClaude: () => ({ lenh: 'claude', truoc: [] }), luu() {}, hoiHelp: async () => {}, help: '--output-format --allowedTools --permission-mode dontAsk --restricted --strict-mcp-config --tools --model', chayCho: async (_, __, ___, o) => { for (const d of [su({ type: 'system', subtype: 'api_retry', attempt: 2 }), su({ type: 'system', subtype: 'init', session_id: 's' }), su({ type: 'result', subtype: 'success', is_error: false, result: 'ok' })]) { o.dong(d, 'ra'); thay.push(v.buoc); } return { ma: 0, duoi: [] }; } };
  assert.ok(docSuKien(su({ type: 'system', subtype: 'api_retry' })).goiLai); assert.equal(await PhimDai.prototype.hoi.call({ h, v }, {}, () => '', (s) => s, 'Claude đang lập dàn ý'), 'ok'); assert.match(thay[0], /Chưa nối được tới Claude.*mạng.*lần 2/); assert.equal(thay[1], 'Claude đang lập dàn ý');
});
