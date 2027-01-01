// Máy ít bộ nhớ: vẽ từng khúc rồi nối lại đủ khung, hỏng thì chỉ vẽ lại khúc dở; báo trước khi xuất nét. Trình duyệt giả, ffmpeg thật.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv bộ nhớ ')), LOG = path.join(GOC, 'log.jsonl'), WEB = path.join(GOC, 'web3d'), CANH = path.join(GOC, 'canh');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_TRINH_DUYET: path.join(T, 'trinh_duyet_gia.mjs'), NTV_WEB3D: WEB, NTV_GIA_LOG: LOG });
for (const d of [WEB, CANH]) mkdirSync(d); writeFileSync(path.join(WEB, 've.html'), '<!DOCTYPE html><html><head></head><body></body></html>');
writeFileSync(path.join(CANH, 'canh.json'), JSON.stringify({ phien_ban: 1, fps: 24, khung: 48, rong: 1, cao: 1, may: {}, dong: [] })); writeFileSync(path.join(CANH, 'canh.bin'), Buffer.alloc(64));
const V = await import('../ve_nhanh.mjs'), { hoi } = await import('../tien_trinh.mjs'), coFf = (await hoi('ffmpeg', ['-version'])).ma === 0, can = coFf ? {} : { skip: 'máy không có ffmpeg' };
const RA = path.join(GOC, 'ra.mp4'), ve = (them) => V.veNhanh({ thuMucCanh: CANH, tepRa: RA, rong: 64, cao: 36, tong: 48, tietKiem: { khuc: 16 }, ...them }), moc = () => readFileSync(LOG, 'utf8').trim().split('\n').map((l) => new URL(JSON.parse(l).ts.at(-1)).searchParams).map((q) => [q.get('tu'), q.get('den'), q.get('it')].join());
const doc = async () => { const tho = path.join(GOC, 'tho.rgb'); await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-i', RA, '-pix_fmt', 'rgb24', '-f', 'rawvideo', tho]); const b = readFileSync(tho), co = 64 * 36 * 3; return Array.from({ length: b.length / co }, (_, k) => b[k * co + (4 * 64 + 32) * 3] * 48 / 255); };
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); } catch { /* Windows còn giữ tệp tạm */ } });

test('vẽ từng khúc: đủ khung, đúng thứ tự, tiếng đúng giờ cả phim, không để lại tệp khúc', can, async () => {
  const wav = path.join(GOC, 'a.wav'); await hoi('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=d=0.3', wav]); writeFileSync(LOG, ''); const n = [];
  const r = await ve({ tieng: [[1.2, wav]], baoKhung: (k, t) => n.push([k, t]) }); assert.deepEqual(moc(), ['0,16,1', '16,32,1', '32,48,1']); assert.equal(r.soDo.khuc, 3); assert.deepEqual(n, Array.from({ length: 48 }, (_, i) => [i + 1, 48]));
  const k = await doc(); assert.equal(k.length, 48); k.forEach((x, i) => assert.ok(Math.abs(x - i) < 2.5, `khung ${i}: ${x}`)); assert.ok(!existsSync(path.join(GOC, 'ra_khuc')));
  const am = (await hoi('ffmpeg', ['-i', RA, '-af', 'silencedetect=-40dB:0.2', '-vn', '-f', 'null', '-'])).duoi.join('\n'), t = +/silence_end: ([\d.]+)/.exec(am)?.[1]; assert.ok(Math.abs(t - 1.2) < .05, `tiếng ở giây ${t}`);
});

test('trình duyệt sập ở khúc đầu: mở lại, khúc nào xong rồi không vẽ nữa; hủy thì dọn sạch', can, async () => {
  writeFileSync(LOG, ''); Object.assign(process.env, { NTV_GIA: 'sap', NTV_GIA_CO: path.join(GOC, 'co1') }); try { await ve(); } finally { delete process.env.NTV_GIA; } assert.deepEqual(moc(), ['0,16,1', '0,16,1', '16,32,1', '32,48,1']); assert.equal((await doc()).length, 48);
  writeFileSync(LOG, ''); let gia = false; // sập ở khúc hai: khúc một giữ nguyên
  Object.assign(process.env, { NTV_GIA_CO: path.join(GOC, 'co2') }); try { await ve({ baoKhung: (k) => { if (k === 16 && !gia) { gia = true; process.env.NTV_GIA = 'sap'; } } }); } finally { delete process.env.NTV_GIA; } assert.deepEqual(moc(), ['0,16,1', '16,32,1', '16,32,1', '32,48,1']); assert.equal((await doc()).length, 48);
  const a = new AbortController(); await assert.rejects(ve({ tinHieu: a.signal, baoKhung: (k) => { if (k === 20) a.abort(); } }), (e) => e.huy === true); assert.ok(!existsSync(path.join(GOC, 'ra_khuc')));
});

test('chỉ máy dưới 13 GB vẽ từ 2K trở lên mới chia khúc; lời báo nói đúng mức', () => {
  assert.deepEqual([[1920, 1080, 4], [3840, 2160, 15.6], [2560, 1440, 7.7], [2160, 3840, 11.9]].map((x) => !!V.mucNhoMay(...x)), [false, false, true, true]);
  assert.equal(V.nhacNho(3840, 2160, '4K', 15.6), null); assert.equal(V.nhacNho(1920, 1080, '1080p', 3.8), null); const nhe = V.nhacNho(3840, 2160, '4K', 7.7), nang = V.nhacNho(3840, 2160, '4K', 5.8);
  assert.equal(nhe.nang, false); assert.match(nhe.chu, /7,7 GB.*từng khúc/); assert.equal(nang.nang, true); assert.match(nang.chu, /5,8 GB.*từ 7 GB.*hỏng giữa chừng/); assert.equal(V.nhacNho(2560, 1440, '2K', 5.8).nang, false);
});

test('hộp Xuất nét hơn và ô Độ nét báo trước khi máy ít bộ nhớ', { skip: pw ? false : 'cần Playwright' }, async () => {
  process.env.NTV_RAM_GB = '5.8'; const id = '20260101000000bonho1', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'phim.mp4'), 'x'); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id, tieu_de: 'Hổ', prompt: 'x', trang_thai: 'xong', dai: 5, chat_luong: 'nhap', boi_canh: 'rung', nhan_vat: [], loi_thoai: [], tao_luc: 1, xong_luc: 2, xep_luc: 1 }));
  const { taoServer, moCong } = await import('../server.mjs'), srv = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), u = `http://127.0.0.1:${(await moCong(srv, 21000 + (process.pid % 18000))).cong}`, b = await pw.chromium.launch();
  try {
    const p = await b.newPage({ viewport: { width: 1280, height: 860 } }); await p.goto(u); await p.waitForSelector('#loi-ke'); await p.evaluate(async (i) => { const { hoiXuat } = await import('/js/phong_chieu.js'), { layViec } = await import('/js/trang_thai.js'); for (let k = 0; k < 50 && !layViec(i); k++) await new Promise((r) => setTimeout(r, 100)); hoiXuat(layViec(i)); }, id);
    assert.equal(await p.isHidden('#xuat-nho'), true); await p.check('input[name=xk][value="4k"]', { force: true }); assert.match(await p.textContent('#xuat-nho'), /hỏng giữa chừng/); assert.equal(await p.getAttribute('#xuat-nho', 'class'), 'loi'); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'xuat_nho.png') });
    await p.check('input[name=xk][value="2k"]', { force: true }); assert.match(await p.textContent('#xuat-nho'), /từng khúc/); await p.keyboard.press('Escape');
    await p.click('[data-chon=kh]'); assert.equal(await p.locator('#nhac-nho').count(), 0); await p.check('input[name=net][value="4k"]', { force: true }); assert.match(await p.textContent('#nhac-nho'), /hỏng giữa chừng/);
  } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections(); delete process.env.NTV_RAM_GB; }
});
