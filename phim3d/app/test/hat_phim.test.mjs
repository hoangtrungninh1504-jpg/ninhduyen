// Lời kể có "hát" thì phim phải có bài hát thật: lời nhắc nói rõ lệnh, Claude chỉ cho nói thì app nhờ đổi đúng một lần.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const GOC = mkdtempSync(path.join(tmpdir(), 'ntv hát ')), GIA = path.join(GOC, 'claude.mjs');
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: GIA });
const { canhCoHat, coHat, docYeuCau, loiNhac } = await import('../kho.mjs'), { taoServer } = await import('../server.mjs');
const YC = { prompt: 'x', boi_canh: 'rung', chat_luong: 'nhap', dai: 15, nhan_vat: [], loi_thoai: [] };

test('nhận ra lời kể có hát, không nhầm nhà hát, hạt, phát', () => {
  for (const s of ['Bé Na hát một bài', 'cô ca sĩ bước ra', 'Hai xe HÁT vang', 'be na hat bai tet', 'cả nhóm song ca', 'Mẹ ru con ngủ dưới trăng', 'cả nhà hát vang', 'mẹ ở nhà hát cho bé nghe', 'Bé nghêu ngao một bài ca', 'Cả nhà hát mừng sinh nhật', 'Bé không hát nữa, mẹ hát', 'be na hat', 'be na dang hat', 'bé hát không ngừng', 'cô ấy không ngừng hát', 'Ngồi trong nhà hát, cô gái cất tiếng hát']) assert.ok(coHat(s), s);
  for (const s of ['Xe chạy qua nhà hát lớn', 'hạt mưa rơi', 'Hổ không hát', 'phát hiện kho báu', 'mot hat dau', 'bé không biết hát', 'không có bài hát', 'đừng cho ai hát', 'bài hát trên radio', 'gieo hat bai bien', 'xe đỗ ở nhà hát thành phố', 'mọi người ngừng hát', 'nghe tiếng hát từ xa', 'đĩa hát cũ', 'em hat ca phe', 'tho an hat ca rot', 'con ca si tinh', 'the man in a red hat', 'hắt xì', '', undefined]) assert.ok(!coHat(s), s);
  assert.ok(canhCoHat('def tao():\n    x = p.hat(na, 1, bai="a")')); assert.ok(!canhCoHat('# p.hat(na, 1)\nnv.noi(1, "la la")'));
});
test('lời nhắc: có hát thì chỉ lệnh và số câu vừa độ dài, không hát thì không nhắc', () => {
  const n = (d) => loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, ...d }).yc }), co = n({ prompt: 'Bé Na hát trong rừng' });
  assert.match(co, /\nHÁT: .*p\.hat\(ai, giây, bai=/); assert.match(co, /vừa nhất 3 câu/); assert.match(n({ prompt: 'Bé Na hát', dai: 6 }), /vừa nhất một câu[;,]/); assert.doesNotMatch(n({ prompt: 'Hổ chạy trong rừng' }), /\nHÁT:/);
  assert.match(loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, prompt: 'Hổ chạy' }).yc, yeu_cau: 'cho hổ hát một bài' }), /\nHÁT:/);
  assert.match(loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, prompt: 'Bé Na hát' }).yc, am_thanh: { giong: true, tu_dong: true, mon: { am_aaaaaa: { ten: 'Bài Tết', loai: 'nhac', dai: 30, tep: 'a.wav' } } } }), /p\.hat\(ai, giây, tep='am_aaaaaa'\)/);
});

writeFileSync(GIA, `import fs from 'node:fs'; import path from 'node:path'; const ts = process.argv.slice(2), ra = (x) => console.log(JSON.stringify(x));
if (ts.includes('--help')) { console.log('  --allowedTools x\\n  --output-format x\\n  --permission-mode "dontAsk"\\n  --tools x\\n  --model x\\n'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c; const d = path.join(process.env.NTV_DU_AN, /Mã việc: (\\S+)/.exec(p)[1]), sua = p.includes('chưa có ai hát thật');
fs.appendFileSync(path.join(d, 'goi.txt'), p + '\\n=====\\n'); ra({ type: 'system', subtype: 'init', session_id: '11111111-2222-4333-8444-555555555555' });
if (sua && p.includes('HET_LUOT')) { fs.writeFileSync(path.join(d, 'canh.py'), '# dở'); ra({ type: 'result', subtype: 'success', is_error: true, result: "You've hit your usage limit" }); process.exit(1); }
fs.writeFileSync(path.join(d, 'canh.py'), (sua && !p.includes('VAN_NOI')) || p.includes('BIET_HAT') ? 'p.hat(na, 1)' : 'na.noi(1, "la la la")'); ra({ type: 'result', subtype: 'success', is_error: false, result: sua ? 'Đã hát.' : 'Xong.' });\n`);
test('Claude chỉ cho nói: app nhờ đổi thành hát đúng một lần; không đổi được thì giữ cảnh cũ', async () => {
  const s = taoServer({ xemMoiTruong: async () => ({ muc: [], san: true }), xemGiong: async () => ({ co: true }) }), h = s.hang; h.keTiep = () => {};
  const lam = async (ke) => { const v = await h.tao({ ...YC, prompt: ke }); await h.vietCanh(v, {}); return [readFileSync(h.d(v.id, 'goi.txt'), 'utf8').split('\n=====\n').length - 1, readFileSync(h.d(v.id, 'canh.py'), 'utf8'), v.ghi_chu]; };
  try {
    assert.deepEqual(await lam('Bé Na hát'), [2, 'p.hat(na, 1)', 'Đã hát.']); assert.deepEqual(await lam('Bé Na hát BIET_HAT'), [1, 'p.hat(na, 1)', 'Xong.']); assert.deepEqual(await lam('Bé Na chạy'), [1, 'na.noi(1, "la la la")', 'Xong.']);
    assert.equal((await lam('Bé Na hát VAN_NOI'))[0], 2, 'không nhờ mãi'); assert.deepEqual(await lam('Bé Na hát HET_LUOT'), [2, 'na.noi(1, "la la la")', 'Xong.']);
  } finally { await h.tat(); s.close(); }
});
