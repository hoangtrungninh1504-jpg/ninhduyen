// Phim rất dài: mức câu thoại, lời kể theo độ dài; dàn ý chỉ gửi từng phần; màn Làm phim vẫn mượt. Màn Đang vẽ: ô chưa vẽ hiện đúng nơi của chương, của cú.
import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv rất dài ')); Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt') });
const P = await import('../phim_dai.mjs'), { docYeuCau, gioiHan } = await import('../kho.mjs'), { taoServer, moCong } = await import('../server.mjs'), { HangDoi } = await import('../viec.mjs');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const coPw = { skip: pw ? false : 'cần Playwright' }, YC = { prompt: 'Hổ đi chơi', boi_canh: 'tu_chon', chat_luong: 'nhap', nhan_vat: [], loi_thoai: [], phu_de: false };
const dongKe = (n) => { const r = []; let d = 0; for (let i = 1; d < n; i++) { const s = `Đoạn ${i}. Hổ Vằn Lửa và Bác Buýt đi tiếp qua một khúc đường mới, gặp bạn cũ rồi cùng cười vang.`; r.push(s); d += s.length + 1; } return r.join('\n').slice(0, n); }, cau = (n) => Array.from({ length: n }, (_, i) => ({ ai: '', loi: `Câu số ${i + 1} đây nhé!` }));
let srv, u, b; before(async () => { srv = taoServer({ hang: new HangDoi(), xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }); u = `http://127.0.0.1:${(await moCong(srv, 23000 + (process.pid % 18000))).cong}`; if (pw) b = await pw.chromium.launch(); });
after(async () => { await b?.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections?.(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); });

test('mức nhập theo độ dài: phim ngắn như cũ, càng dài càng nhận nhiều; quá mức thì báo rõ', () => {
  const muc = [30, 31, 300, 301, 1800, 3600, 3601, 86400].map((d) => [gioiHan(d).thoai, gioiHan(d).ke]); assert.deepEqual(muc, [[12, 6000], [100, 40000], [100, 40000], [250, 60000], [600, 100000], [1200, 200000], [3000, 400000], [3000, 400000]]);
  const y = (dai, t, k) => docYeuCau({ ...YC, dai, prompt: dongKe(k), loi_thoai: cau(t) }).yc; const r = y(7200, 3000, 400000); assert.deepEqual([r.loi_thoai.length, r.prompt.length], [3000, 400000]);
  assert.throws(() => y(7200, 3001, 50), /Mỗi phim chỉ nhận 3000 câu thoại, đang có 3001\. Bỏ bớt câu/); assert.throws(() => y(60, 101, 50), /Phim dài chừng này chỉ nhận 100 câu thoại, đang có 101\. Rút bớt, hoặc đặt phim dài hơn/); assert.throws(() => y(60, 1, 40001), /40000 chữ cái, đang có 40001/);
});

test('lời kể rất dài: mỗi lần hỏi Claude chỉ gửi phần của khúc đó, nối lại đủ từng chữ, cắt ở đầu đoạn', () => {
  const v = { ...docYeuCau({ ...YC, dai: 7200, prompt: dongKe(400000), loi_thoai: cau(3000) }).yc }, n = 12, phan = Array.from({ length: n }, (_, i) => P.phanKe(v, i * 600, (i + 1) * 600));
  assert.equal(phan.map((p) => p.ke).join(''), v.prompt); for (const p of phan.slice(1)) assert.match(p.ke, /^Đoạn \d+\./); assert.equal(phan[0].truoc, ''); assert.equal(phan.at(-1).sau, '');
  assert.equal(P.phanKe({ prompt: 'a'.repeat(60000), dai: 600 }, 0, 600), null); const lien = P.phanKe({ prompt: 'a'.repeat(90000), dai: 1200 }, 0, 600); assert.equal(lien.ke.length, 45000);
  const nhac = P.nhacDanY(v, { tu: 600, den: 1200, dy: { chuong: [{ ten: 'Mở', dai: 600, noi: 'rung', nhan_vat: [{ ten: 'ho' }], viec: 'x', ket: '', thoai: Array.from({ length: 250 }, (_, i) => i + 1) }], mach: ['Mở phim.'] }, khuc: 2, nhieu: 12 });
  assert.ok(nhac.length < 90000, `dài ${nhac.length}`); assert.ok(nhac.includes('251. ') && !nhac.includes('\n250. ') && !nhac.includes('\n900. ')); assert.match(nhac, /dùng khoảng 250 câu/); assert.match(nhac, /<doan_truoc>/); assert.match(nhac, /Phần 1: Mở phim\./); assert.match(nhac, /"mach": \[một đoạn/);
  const ngan = P.nhacDanY({ ...v, prompt: 'Kể ngắn', loi_thoai: cau(100) }, { tu: 0, den: 600, dy: { chuong: [], mach: [] }, khuc: 1, nhieu: 12 }); assert.match(ngan, /<cau_chuyen>\nKể ngắn\n<\/cau_chuyen>/); assert.ok(ngan.includes('\n100. ') && !ngan.includes('doan_truoc')); assert.match(ngan, /"mach": \[12 đoạn/);
  const sua = P.nhacSuaDanY({ ...v, yeu_cau: 'vui hơn' }, { chuong: [{ ten: 'Mở', dai: 20, noi: 'rung', nhan_vat: [], viec: 'x', ket: '' }], mach: [] }); assert.ok(!sua.includes('Câu số 2 ')); assert.match(sua, /3000 câu, đã chia hết/);
});

test('lập dàn ý 2 giờ với 3000 câu: mỗi câu đúng một chương, đúng thứ tự, mạch gom dần', async () => {
  const h = srv.hang, v = { ...docYeuCau({ ...YC, dai: 7200, prompt: dongKe(400000), loi_thoai: cau(3000) }).yc, id: '20260101000000dai001', trang_thai: 'claude', chuong: { tong: 0, xong: 0 } }; mkdirSync(h.d(v.id), { recursive: true });
  const p = new P.PhimDai(h, v), dai = []; p.hoi = async (lan, nhac, doc) => { const s = nhac({}); dai.push(s.length); const so = [...s.matchAll(/^(\d+)\. Nhân vật phù hợp/gm)].map((m) => +m[1]), L = +/lần này: (\d+) giây/.exec(s)[1], c = Math.round(L / 20), dung = so.slice(0, +/dùng khoảng (\d+) câu/.exec(s)[1]).filter((k) => k % 7); // giả như Claude bỏ sót vài câu
    return doc(JSON.stringify({ mach: [`Mạch ${dai.length}`], chuong: Array.from({ length: c }, (_, i) => ({ ten: `C${i}`, dai: 20, noi: 'rung', nhan_vat: ['ho'], viec: 'Hổ chạy', thoai: dung.filter((_, j) => Math.floor(j * c / dung.length) === i) })) })); };
  await p.lapDanY({}); const tat = p.dy.chuong.flatMap((c) => c.thoai); assert.equal(p.dy.chuong.reduce((a, c) => a + c.dai, 0), 7200); assert.equal(new Set(tat).size, 3000); assert.equal(tat.length, 3000); assert.deepEqual(p.dy.mach, Array.from({ length: 12 }, (_, i) => `Mạch ${i + 1}`)); assert.ok(Math.max(...dai) < 110000, `dài ${Math.max(...dai)}`);
  const nhieu = Math.max(...p.dy.chuong.map((c) => c.thoai.length)); assert.ok(nhieu <= 30, `chương nhiều câu nhất: ${nhieu}`);
});

test('câu thoại bị sót được chèn đúng chỗ giữa hai câu đã xếp', () => { const ds = [{ thoai: [1, 2, 4] }, { thoai: [6] }, { thoai: [] }, { thoai: [] }].map((c) => ({ ...c, mon: [], nhac: '' })); P.lapThieu(ds, { loi_thoai: cau(8) }); assert.deepEqual(ds.map((c) => c.thoai), [[1, 2, 3, 4], [5, 6], [], [7, 8]]); });

test('màn Làm phim với 3000 câu và 400000 chữ: gõ mượt, phân trang, dán nhiều câu, báo đúng mức', coPw, async (t) => {
  const p = await b.newPage({ viewport: { width: 1280, height: 860 } }), hong = []; p.on('pageerror', (e) => hong.push(e.message));
  await p.addInitScript(([ke, thoai]) => { if (!localStorage.getItem('ntv-nhap')) localStorage.setItem('ntv-nhap', JSON.stringify({ ke, thoai, dai: 7200, nv: [{ ten: 'ho', cuoi: null }, { ten: 'bac_buyt', cuoi: null }] })); }, [dongKe(399000), cau(2990)]);
  await p.goto(u); await p.waitForSelector('#loi-ke'); assert.equal(await p.getAttribute('#loi-ke', 'maxlength'), '600000'); // ô cho dán quá mức 400000 để còn báo, không lẳng lặng cắt
  const go = async (o) => { await p.focus(o); return p.evaluate(async (o) => { const e = document.querySelector(o), r = []; for (let i = 0; i < 12; i++) { const t0 = performance.now(); document.execCommand('insertText', false, 'a'); void document.body.offsetHeight; r.push(performance.now() - t0); await new Promise((x) => setTimeout(x, 60)); } return r.sort((a, b_) => a - b_)[9]; }, o); };
  const ke = await go('#loi-ke'); await p.evaluate(() => { const o = document.querySelector('#loi-ke'); o.value = o.value.replace(/\n/g, ' '); o.dispatchEvent(new Event('input')); }); const lien = await go('#loi-ke'); t.diagnostic(`lời kể một đoạn liền: ${lien.toFixed(0)} ms`); assert.equal(await p.evaluate(() => document.querySelector('#loi-ke').style.whiteSpace), 'break-spaces'); await p.click('[data-to=am]'); await p.waitForSelector('#cau-ds .cau'); assert.equal(await p.locator('#cau-ds .cau').count(), 30); const noi = await go('#cau-ds .cau input.o'); t.diagnostic(`một phím ở ô lời kể ${ke.toFixed(0)} ms, ở ô câu thoại ${noi.toFixed(0)} ms`); assert.ok(ke < 250 && noi < 150, `${ke} ${noi}`);
  await p.click('#cau-trang button:last-of-type'); assert.equal(await p.getAttribute('#cau-ds .cau input.o', 'aria-label'), 'Câu thoại 31'); await p.fill('#cau-trang input', '100'); await p.press('#cau-trang input', 'Tab'); assert.equal(await p.getAttribute('#cau-ds .cau input.o', 'aria-label'), 'Câu thoại 2971');
  await p.click('#dan-nhieu summary'); await p.fill('#dan-cau', ['Hổ Vằn Lửa: Chào bác!', 'bác buýt: "Chào cháu"', 'Ai đó: im lặng', '', ...Array(20).fill('thêm')].join('\n')); await p.click('#dan-nhieu button'); await p.waitForSelector('text=còn 13 câu chưa vào');
  const s = await p.evaluate(async () => { const { S } = await import('/js/lam_phim.js'); return S.thoai.slice(2990); }); assert.equal(s.length, 10); assert.deepEqual(s.slice(0, 3).map((c) => [c.ai, c.loi]), [['ho', 'Chào bác!'], ['bac_buyt', 'Chào cháu'], ['', 'Ai đó: im lặng']]);
  if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, 'thoai.png') });
  const qua = await p.evaluate(async () => { const { S } = await import('/js/lam_phim.js'); S.dai = 900; document.querySelector('#to button.chinh').click(); document.querySelector('#ke').requestSubmit(); await new Promise((r) => setTimeout(r, 300)); return document.querySelector('#loi-loi').textContent; }); assert.match(qua, /15 phút/); assert.match(qua, /600 câu thoại, đang có 3000/); assert.deepEqual(hong, []); await p.close();
});

const phim = (id, them) => { const v = { id, prompt: 'Hai bạn đi chơi xa', tieu_de: id, boi_canh: 'tu_chon', nhan_vat: [], loi_thoai: [], chat_luong: 'nhap', ti_le: 'ngang', dai: 10, tao_luc: Date.now(), xep_luc: 1, bat_dau: Date.now(), trang_thai: 'render', buoc: 'Đang vẽ từng khung hình', khung: 30, tong: 240, ...them }; mkdirSync(srv.hang.d(id), { recursive: true }); srv.hang.ds.set(id, v); return v; };
const xem = async (id, ten) => { const p = await b.newPage({ viewport: { width: 1280, height: 860 } }); await p.goto(`${u}/#dang-ve/${id}`); await p.waitForSelector('#ve-dai .ocu'); await p.waitForTimeout(700); if (process.env.NTV_ANH) await p.screenshot({ path: path.join(process.env.NTV_ANH, `${ten}.png`) }); const r = await p.evaluate(() => { const g = (o) => [o.querySelector('.day')?.getAttribute('src')?.replace(/^.*bc-|\.jpg$/g, '') ?? 'trống', o.querySelectorAll('.nv').length]; return { lon: g(document.querySelector('#ve-hinh')), o: [...document.querySelectorAll('#ve-dai .ocu')].map(g) }; }); await p.close(); return r; };
test('Đang vẽ: ô chưa vẽ hiện đúng nơi của chương, của từng cú; chưa biết nơi thì để trống, không vẽ đường rừng', coPw, async () => {
  const d = (id, f, x) => { mkdirSync(path.dirname(srv.hang.d(id, f)), { recursive: true }); writeFileSync(srv.hang.d(id, f), typeof x === 'string' ? x : JSON.stringify(x)); };
  const ch = (ma, noi, vai) => ({ ma, ten: `C${ma}`, dai: 15, noi, nhan_vat: [], dien_vien: vai, viec: 'x', ket: '', vao: 'cat', nhac: '', thoai: [], mon: [] });
  d('20260101000000dang01', 'dan_y.json', { mach: [], den: 45, chuong: [ch(1, 'pho', ['be_na']), ch(2, 'mau_sa_mac', ['be_na', 'Mèo Vàng']), ch(3, 'mau_rung_thu', [])] }); phim('20260101000000dang01', { dai: 45, tong: 1080, buoc: 'Chương 2 trên 3: Đang vẽ từng khung hình', chuong: { tong: 3, xong: 1, nay: 2, ten: 'C2', luc: 5 } });
  const a = await xem('20260101000000dang01', 'chuong'); assert.deepEqual(a.o.map((x) => x[0]), ['pho', 'mau_sa_mac', 'mau_rung_thu']); assert.equal(a.lon[0], 'mau_sa_mac'); assert.equal(a.o[1][1], 2);
  const cu = (tu, boi_canh, ai) => ({ tu, den: tu + 5, anh: tu + 1, may: '', co: 'Toàn thân', ai, boi_canh, loi: [] }); d('20260101000000dang02', 'phan_canh.json', { cu: [cu(0, 'mau_dao_dua', ['Bé Na']), cu(5, 'mau_pho_dem', [])], loi: [], bia: 1 }); phim('20260101000000dang02', { co_cu: true, cu_luc: 1 });
  const c = await xem('20260101000000dang02', 'cu'); assert.deepEqual(c.o, [['mau_dao_dua', 1], ['mau_pho_dem', 0]]); assert.equal(c.lon[0], 'mau_dao_dua');
  d('20260101000000dang03', 'canh.py', "from phim import Phim, Doan\n# Phim('rung')\ndef tao(): return [Doan('mau_rung_tuyet', 5, a), Doan('pho', 5, b, vao='hoa')]\n"); phim('20260101000000dang03', { khung: 0, buoc: 'Đang dựng cảnh' });
  const e = await xem('20260101000000dang03', 'canh'); assert.deepEqual([e.lon[0], e.o[1][0]], ['mau_rung_tuyet', 'mau_rung_tuyet']); assert.deepEqual(srv.hang.danhSach().find((v) => v.id === '20260101000000dang03').noi_canh, ['mau_rung_tuyet', 'pho']);
  for (const [i, ke, noi] of [[4, 'Hai bạn đi chơi xa', 'trống'], [5, 'Hổ chạy trên đường rừng', 'rung'], [6, 'Hổ lạc giữa sa mạc xương rồng', 'mau_sa_mac'], [7, 'Đêm trong rừng, hổ đi tìm bạn', 'trống'], [8, 'Hổ tới ngã tư', 'pho'], [9, 'Từ rừng ra phố', 'trống']]) { phim(`20260101000000dang0${i}`, { prompt: ke, khung: 0, trang_thai: 'claude', buoc: 'Claude đang viết' }); const r = await xem(`20260101000000dang0${i}`, `ke${i}`); assert.equal(r.lon[0], noi, ke); }
});

test('phim lời kể rất dài: danh sách hỏi mỗi giây vẫn nhẹ, Sửa lời kể lấy lại đủ từng chữ và từng câu', coPw, async () => {
  const ke = dongKe(300000), ds = cau(2000).map((c) => ({ ai: null, loi: c.loi })); phim('20260101000000lau001', { dai: 7200, prompt: ke, loi_thoai: ds, trang_thai: 'huy', chuong: { tong: 0, xong: 0 } });
  const j = await (await fetch(`${u}/api/trang-thai?nhe=1`)).text(); assert.ok(j.length < 120000, `dài ${j.length}`); const p = await b.newPage(); await p.goto(`${u}/#dang-ve/20260101000000lau001`); await p.click('text=Sửa lời kể'); await p.waitForSelector('#loi-ke'); await p.waitForFunction(() => document.querySelector('#loi-ke').value.length > 5000);
  const r = await p.evaluate(async () => { const { S } = await import('/js/lam_phim.js'); return [S.ke, S.thoai.length, S.thoai[1999].loi, S.dai, 'cat_dai' in S]; }); assert.equal(r[0], ke); assert.deepEqual(r.slice(1), [2000, 'Câu số 2000 đây nhé!', 7200, false]); await p.close();
});
