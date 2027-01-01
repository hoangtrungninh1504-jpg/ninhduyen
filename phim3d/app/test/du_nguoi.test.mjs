// Kể ai thì phim có người đó: lời nhắc đòi đủ người đủ số, Claude bớt thứ kho có thì app nhờ thêm một lần, khung báo không nói "chưa có" khi kho có.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv đủ ')), GIA = path.join(GOC, 'claude.mjs');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: GIA });
const { coTrongKho, docYeuCau, loiNhac, XE_MOT_CANH } = await import('../kho.mjs'), { docThay } = await import('../claude.mjs'), { nhacDanY } = await import('../phim_dai.mjs'), { taoServer, moCong } = await import('../server.mjs');
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { /* không có */ }
const KE = 'hổ và gấu đuổi theo 3 chiếc xe để đuổi đánh, hành động kịch tính và hấp dẫn, không có thoại. Video dài 15 giây', YC = { prompt: KE, dai: 15, chat_luong: 'nhap', boi_canh: 'tu_chon', nhan_vat: [], loi_thoai: [] };

test('dò lại kho: có thì nói có, không chắc thì coi là chưa có', () => {
  for (const s of ['gấu', 'Hổ', 'con hổ', '3 chiếc xe', 'ba chiếc xe hơi', 'xe buýt', 'một chú chó', 'chó sói', 'hai con mèo đang chạy', 'đàn gà con', 'cô giáo', 'công chúa', 'robot']) assert.equal(coTrongKho(s).co, true, s);
  for (const s of ['gấu bắc cực', 'thú mỏ vịt', 'khinh khí cầu', 'xe tăng', 'voi ma mút', 'lâu đài', '']) assert.equal(coTrongKho(s).co, false, s);
  assert.deepEqual([coTrongKho('3 chiếc xe').so, coTrongKho('ba con gấu').so, coTrongKho('gấu').so], [3, 3, null]);
});

test('lời nhắc: kể bao nhiêu đủ bấy nhiêu, nhân vật chọn sẵn là thêm vào chứ không loại ai', () => {
  const n = (x) => loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, ...x }).yc }), a = n({}), b = n({ nhan_vat: [{ ten: 'ho' }, { ten: 'ben_ut' }] });
  for (const s of [a, b]) { assert.match(s, /Đủ người được kể: .*kèm số lượng.*đúng loài, đúng số/); assert.match(s, /tới 6 xe/); assert.match(s, /BOT: thứ trong lời kể => phim đang có gì \| lý do/); assert.doesNotMatch(s, /từ 1 đến 3 nhân vật|đúng những nhân vật sau/); }
  assert.match(b, /chọn sẵn những nhân vật sau, bắt buộc có mặt\n- Hổ Vằn Lửa.*\n- Bến Út.*\nCâu chuyện còn kể ai khác.*thêm vào cho đủ/); assert.equal(XE_MOT_CANH, 6);
  assert.match(nhacDanY({ id: 'abc123', ...docYeuCau({ ...YC, dai: 60 }).yc }, { tu: 0, den: 60, dy: { mach: [], chuong: [] }, khuc: 1, nhieu: 1 }), /Đủ người được kể/);
  const hd = readFileSync(new URL('../HUONG_DAN_CLAUDE.md', import.meta.url), 'utf8'); assert.match(hd, /"3 chiếc xe" là ba mã xe khác nhau/); assert.match(hd, /Kho có sẵn thì không được bỏ/);
  assert.deepEqual(docThay('Xong.\nBOT: 20 chiếc xe => 6 chiếc xe | một cảnh chỉ đủ chỗ cho 6 xe\nTHAY: thú mỏ vịt => vịt vàng').thay, [{ goc: '20 chiếc xe', dung: '6 chiếc xe', bot: true, vi: 'một cảnh chỉ đủ chỗ cho 6 xe' }, { goc: 'thú mỏ vịt', dung: 'vịt vàng' }]);
});

/* Claude giả: lượt đầu bớt gấu và hai xe rồi đổ cho kho; lượt sau tùy lời kể mà thêm đủ, vẫn bớt, hay hết lượt dùng. */
writeFileSync(GIA, `import fs from 'node:fs'; import path from 'node:path'; const ts = process.argv.slice(2), ra = (x) => console.log(JSON.stringify(x));
if (ts.includes('--help')) { console.log('  --allowedTools x\\n  --output-format x\\n  --permission-mode "dontAsk"\\n  --tools x\\n  --model x\\n'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c; const viec = /Mã việc: (\\S+)/.exec(p)[1], d = path.join(process.env.NTV_DU_AN, viec), lan = p.includes('<con_thieu>') ? 2 : 1;
fs.appendFileSync(path.join(d, 'goi.txt'), p + '\\n=====\\n'); ra({ type: 'system', subtype: 'init', session_id: '11111111-2222-4333-8444-555555555555' });
if (lan === 2 && p.includes('HET_LUOT')) { fs.writeFileSync(path.join(d, 'canh.py'), '# dở'); ra({ type: 'result', subtype: 'success', is_error: true, result: "You've hit your usage limit" }); process.exit(1); }
fs.writeFileSync(path.join(d, 'canh.py'), '# lần ' + lan);
const bot = p.includes('NHIEU_XE') ? '\\nBOT: 20 chiếc xe => 6 chiếc xe | một cảnh chỉ đủ chỗ cho 6 xe' : '\\nTHAY: gấu => bỏ\\nTHAY: 3 chiếc xe => một chiếc xe ben\\nTHAY: khinh khí cầu => bỏ';
ra({ type: 'result', subtype: 'success', is_error: false, result: 'Phim xong lần ' + lan + '.' + (lan === 1 || p.includes('VAN_BOT') ? bot : '\\nTHAY: khinh khí cầu => bỏ') });\n`);

const moi = async (srv, ke, them = {}) => { const h = srv.hang, v = h.tao({ ...YC, prompt: ke, ...them }); await h.vietCanh(v, {}); return v; };
const goi = (srv, v) => readFileSync(srv.hang.d(v.id, 'goi.txt'), 'utf8').split('\n=====\n').slice(0, -1);
const mo = () => { const s = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }); s.hang.keTiep = () => {}; return s; };

test('Claude bớt thứ kho có: app nhờ thêm đúng một lần; không thêm được thì giữ cảnh cũ và nói đúng sự thật', async () => {
  const srv = mo(); try {
    let v = await moi(srv, KE), g = goi(srv, v); assert.equal(g.length, 2); assert.match(g[1], /<con_thieu>\n- gấu \(bản vừa viết đã bỏ\)\n- 3 chiếc xe \(bản vừa viết chỉ có: một chiếc xe ben\)\n<\/con_thieu>/); assert.doesNotMatch(g[1].split('<con_thieu>')[1].split('</con_thieu>')[0], /khinh khí cầu/);
    assert.deepEqual([v.da_thay, v.ghi_chu, readFileSync(srv.hang.d(v.id, 'canh.py'), 'utf8')], [[{ goc: 'khinh khí cầu', dung: '' }], 'Phim xong lần 2.', '# lần 2']);
    v = await moi(srv, `${KE} VAN_BOT`); assert.equal(goi(srv, v).length, 2, 'không nhờ mãi'); assert.deepEqual(v.da_thay, [{ goc: 'gấu', dung: '', bot: true }, { goc: '3 chiếc xe', dung: 'một chiếc xe ben', bot: true }, { goc: 'khinh khí cầu', dung: '' }]);
    v = await moi(srv, `${KE} HET_LUOT`); assert.deepEqual([readFileSync(srv.hang.d(v.id, 'canh.py'), 'utf8'), v.ghi_chu, v.da_thay.filter((t) => t.bot).length, v.canh_xong], ['# lần 1', 'Phim xong lần 1.', 2, true], 'hết lượt thì vẫn còn phim');
    v = await moi(srv, 'NHIEU_XE 20 chiếc xe chạy'); assert.equal(goi(srv, v).length, 1, 'bớt vì quá giới hạn thì không nhờ lại'); assert.equal(v.da_thay[0].vi, 'một cảnh chỉ đủ chỗ cho 6 xe');
  } finally { await srv.hang.tat(); srv.close(); }
});

test('khung báo: tách thứ app chưa có và thứ phim chưa đủ, có nút làm lại cho đủ', { skip: pw ? false : 'cần Playwright' }, async () => {
  const id = '20260101000000abcdef', d = path.join(process.env.NTV_DU_AN, id); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), '# cảnh\n'); writeFileSync(path.join(d, 'phim.mp4'), 'x');
  writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ id, tieu_de: 'Rượt đuổi', prompt: KE, boi_canh: 'rung', trang_thai: 'xong', dai: 15, chat_luong: 'nhap', nhan_vat: [], loi_thoai: [], tao_luc: 1, xong_luc: 2, nhom: id, ban: 1, da_thay: [{ goc: 'khinh khí cầu', dung: '' }, { goc: 'gấu', dung: '', bot: true }, { goc: '3 chiếc xe', dung: 'một chiếc xe ben', bot: true, vi: 'đường hẹp' }] }));
  const srv = mo(), u = `http://127.0.0.1:${(await moCong(srv, 30000 + (process.pid % 9000))).cong}`, b = await pw.chromium.launch();
  try {
    const p = await b.newPage({ viewport: { width: 1366, height: 768 } }); p.setDefaultTimeout(15000); await p.goto(`${u}/#thu-vien`); await p.click('.phim .bia'); const o = p.locator('#chieu .da-thay'); await o.waitFor();
    const chu = await o.innerText(), [chua, thieu] = chu.split('Phim này chưa đủ như bạn kể'); assert.match(chua, /App chưa có vài thứ bạn kể\s+khinh khí cầu: đã bỏ/); assert.doesNotMatch(chua, /gấu|xe/); assert.match(thieu, /gấu: chưa có trong phim, dù app có sẵn\s+3 chiếc xe: phim chỉ có một chiếc xe ben, vì đường hẹp/);
    if (process.env.NTV_CHUP) await p.screenshot({ path: path.join(process.env.NTV_CHUP, 'khung_du.png') });
    await o.locator('text=Làm lại cho đủ').click(); await p.waitForURL(/#dang-ve/); const m = [...srv.hang.ds.values()].find((x) => x.goc === id); assert.match(m.yeu_cau, /Thêm cho đủ như lời kể: gấu; 3 chiếc xe \(phim đang chỉ có một chiếc xe ben\)/); assert.ok(existsSync(srv.hang.d(m.id, 'canh.py')));
    assert.deepEqual(await p.evaluate(async () => { const { khungThay } = await import('/js/phong_chieu.js'), co = (trang_thai) => !!khungThay({ id: 'x', trang_thai, da_thay: [{ goc: 'gấu', dung: '', bot: true }] }); return ['cho', 'claude', 'render', 'xong'].map(co); }), [false, false, true, true], 'đang viết lại thì không nói bản mới chưa đủ');
  } finally { await b.close(); await srv.hang.tat(); srv.close(); srv.closeAllConnections(); rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }); }
});
