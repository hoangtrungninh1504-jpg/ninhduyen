// Lệnh duy nhất Claude được chạy: node app/xem_thu.mjs <mã việc> [dai] [giây ...]
//   dai: dựng xem_dai.png, mỗi hàng một cú máy gồm lúc vào, lúc giữa, lúc ra.
//   một hay nhiều giây: dựng xem_thu.png để soi kỹ. Dùng chung với dai được, và cảnh chỉ dựng một lần.
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { TEP_XEM, chay } from './tien_trinh.mjs';
import { KHOA } from './khoa_nang.mjs';
import { DU_AN, APP, coNhanh, pythonMoiTruong, envDung, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh, giuCanh } from './canh_nhanh.mjs';
import { coHinh } from './kho.mjs';
import { duongViec } from './ma_viec.mjs';
import { mauTrongCanh } from './mau_san.mjs';
import { veNhanh } from './ve_nhanh.mjs';
import { TEP_CANH, TEP_MA } from './ban_dau.mjs';

const [viec, ...ts] = process.argv.slice(2), NHIEU = 6;
const thoat = (s) => { console.error(s); process.exit(2); };
if (!/^[a-z0-9]{6,40}$/.test(viec ?? '')) thoat('Mã việc không hợp lệ');
const ca = ts.includes('dai'), giay = [...new Set(ts.filter((t) => t !== 'dai'))]; if (!ca && !giay.length) giay.push('0');
if (giay.some((g) => !/^\d+(\.\d+)?$/.test(g))) thoat('Giây xem thử phải là số, ví dụ: 1.5, hoặc chữ dai để xem mọi cú máy, hoặc cả hai: dai 1.5 4');
if (giay.length > NHIEU) thoat(`Mỗi lần soi kỹ tối đa ${NHIEU} giây`);
const cho = duongViec(viec), d = path.join(DU_AN, cho), canh = path.join(d, 'canh.py'), anhCa = path.join(d, 'xem_dai.png'), anhSoi = path.join(d, 'xem_thu.png');
if (!existsSync(canh)) thoat(`Chưa có du_an/${cho}/canh.py`);
const { dai, ti_le, rieng } = JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8')), [rong, cao] = coHinh({ ti_le, chat_luong: 'nhap' }), doc = ti_le === 'doc';
if (giay.some((g) => +g > dai)) thoat(`LỖI: Giây xem thử phải từ 0 đến ${dai}`);
const dau = path.join(d, TEP_XEM); writeFileSync(dau, String(process.pid)); process.on('exit', () => rmSync(dau, { force: true })); // để app không tính lúc này vào hạn của Claude
let t = null; const dung = new AbortController();
const chayPy = (...x) => { t = chay(...x); return t.xong; };
for (const s of ['SIGTERM', 'SIGINT', 'SIGHUP']) process.on(s, async () => { t?.huy(); dung.abort(); setTimeout(() => process.exit(1), 1500); });

/** Hai lệnh gọi cùng lúc cho một phim thì xếp hàng: cùng cảnh thì lệnh sau dùng luôn cảnh lệnh trước vừa dựng, khỏi dựng đôi. */
const khoa = path.join(d, '.xem_thu.khoa');
async function xepHang() {
  for (const h = Date.now() + 20 * 60000; ;) {
    try { writeFileSync(khoa, String(process.pid), { flag: 'wx' }); process.on('exit', () => { try { if (readFileSync(khoa, 'utf8') === String(process.pid)) rmSync(khoa, { force: true }); } catch { /* đã gỡ */ } }); return; } catch (e) { if (e.code !== 'EEXIST') return; } // thư mục không ghi được thì cứ chạy như trước
    let song = true; try { const p = +readFileSync(khoa, 'utf8'); if (p) process.kill(p, 0); else song = Date.now() - statSync(khoa).mtimeMs < 5000; } catch (e) { song = e.code === 'EPERM' || e.code === 'ENOENT'; }
    if (!song || Date.now() > h) { try { rmSync(khoa, { force: true }); } catch { return; } continue; }
    await new Promise((r) => { setTimeout(r, 250); }); if (dung.signal.aborted) process.exit(1);
  }
}

/** Đã xem bao nhiêu bản cảnh khác nhau trong lần viết này. Nghỉ quá nửa giờ thì coi như lần viết mới. */
function demLan() {
  const f = path.join(d, '.xem_thu.lan'), ma = createHash('sha256').update(readFileSync(canh)).digest('hex').slice(0, 16); let c = null;
  try { c = JSON.parse(readFileSync(f, 'utf8')); } catch { /* lần đầu */ }
  if (!(c?.lan > 0) || Date.now() - c.luc > 1800e3) c = { lan: 0 }; const lan = c.ma === ma ? c.lan : c.lan + 1;
  try { writeFileSync(f, JSON.stringify({ lan, ma, luc: Date.now(), dai: c.dai, giay: c.giay })); } catch { /* không đếm được cũng không sao */ } return lan;
}
/** Ảnh xem_dai.png vừa đổi là của bản cảnh thứ mấy, để màn Đang vẽ ghi cho người dùng. */
const ghiDai = () => { const f = path.join(d, '.xem_thu.lan'); try { writeFileSync(f, JSON.stringify({ ...JSON.parse(readFileSync(f, 'utf8')), dai: lan })); } catch { /* không đếm được cũng không sao */ } };
/** Cộng giờ của lệnh này vào tổng giờ Claude phải chờ xem thử, để màn kết quả tách được giờ viết với giờ chờ. */
process.on('exit', () => { const f = path.join(d, '.xem_thu.lan'); try { const c = JSON.parse(readFileSync(f, 'utf8')); writeFileSync(f, JSON.stringify({ ...c, giay: +((c.giay ?? 0) + process.uptime()).toFixed(1) })); } catch { /* không đếm được cũng không sao */ } });
const NHAC_LAN = 6; let maCanh = '';
const xong = (cau, c) => {
  for (const s of c?.gioThat ?? []) console.log(`GIỜ THẬT: ${s}`);
  for (const s of c?.nhac ?? []) console.log(`CẢNH BÁO: ${s}`);
  console.log(`${cau.join('\n')}\nDùng công cụ Read mở ảnh để kiểm tra.`);
  if (lan >= NHAC_LAN) console.log(`Đây là bản cảnh thứ ${lan} được dựng để xem, người dùng đang chờ. Chỉ sửa tiếp khi còn LỖI, CẢNH BÁO chữa được, hoặc chỗ người xem nhìn ra ngay là sai; gom hết vào một lần sửa. Không còn thì dừng ở đây và trả lời.`);
  // Ảnh của Claude xong rồi mới báo cho app vẽ bản đầu, để Claude không phải chờ hai việc vẽ giành máy.
  if (c) try { writeFileSync(path.join(d, TEP_MA), maCanh); writeFileSync(path.join(d, TEP_CANH), JSON.stringify({ canh: path.basename(c.thuMuc), luc: Date.now() })); } catch { /* không có bản đầu thì vẫn làm phim được */ }
  process.exit(0);
};

/** Ghép nhiều ảnh cùng cỡ thành một tấm, đọc từ trái sang phải, từ trên xuống. */
async function ghep(tam, tep, cot, anh) {
  const f = await chayPy(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', ...tep.flatMap((x) => ['-i', x]), '-filter_complex', `${tep.map((_, i) => `[${i}:v]`).join('')}concat=n=${tep.length}:v=1,tile=${cot}x${Math.ceil(tep.length / cot)}:padding=6:color=white`, '-frames:v', '1', 'ghep.png'], { cwd: tam, hanGiay: 120 });
  if (f.ma !== 0) throw new Error(f.duoi.slice(-2).join(' ')); renameSync(path.join(tam, 'ghep.png'), anh);
}
/** Vẽ các khung ds rồi trả về tên tệp của từng khung, để dùng lại khung trùng nhau. */
async function veKhung(c, tam, ten, ks, r, h) {
  const ds = [...new Set(ks)].sort((a, b) => a - b);
  await veNhanh({ thuMucCanh: c.thuMuc, tepRa: path.join(tam, `${ten}_%02d.png`), rong: r, cao: h, anhTai: ds, ffmpeg: timFfmpeg(), tinHieu: dung.signal });
  return ks.map((k) => `${ten}_${String(ds.indexOf(k) + 1).padStart(2, '0')}.png`);
}
const trongTam = async (viecLam) => { const tam = mkdtempSync(path.join(d, 'xem_')); try { return await viecLam(tam); } finally { rmSync(tam, { recursive: true, force: true }); } };

/** Mỗi cú một hàng ba ảnh; nhiều cú quá thì mỗi cú hai hoặc một ảnh, để cả tấm không quá 18 ô. */
const anhDai = (c) => trongTam(async (tam) => {
  const cu = c.phanCanh?.cu ?? []; if (!cu.length) throw new Error('không đọc được danh sách cú máy');
  const moi = cu.length <= 6 ? 3 : cu.length <= 9 ? 2 : 1, cot = (moi === 1 ? 3 : moi) * (doc ? 2 : 1);
  const o = cu.slice(0, 18).flatMap((x, i) => (moi === 3 ? [[x.tu + .1, 'vào'], [(x.tu + x.den) / 2, 'giữa'], [x.den - .1, 'ra']] : moi === 2 ? [[x.tu + .1, 'vào'], [x.den - .1, 'ra']] : [[(x.tu + x.den) / 2, 'giữa']]).map(([g, ten]) => ({ i, ten, k: Math.max(0, Math.min(dai * 24 - 1, Math.round(g * 24))) })));
  const tep = await veKhung(c, tam, 'k', o.map((x) => x.k), doc ? 270 : 480, doc ? 480 : 2 * Math.round((480 * cao) / rong / 2)); ghiDai(); await ghep(tam, tep, cot, anhCa);
  return `Đã dựng xong ảnh ghép. Tệp: du_an/${cho}/xem_dai.png. ${cot} cột, đọc từ trái sang phải, từ trên xuống: ${o.map((x) => `cú ${x.i + 1} ${x.ten} (giây ${(x.k / 24).toFixed(1)})`).join(', ')}.`;
});
/** Soi kỹ: một giây thì một ảnh lớn, nhiều giây thì ghép chung một tấm. */
const anhGiay = (c) => trongTam(async (tam) => {
  const k = giay.map((g) => Math.min(Math.round(g * 24), dai * 24 - 1)), to = giay.length === 1 ? 2 : giay.length <= 4 ? 1.5 : 1, chan = (x) => 2 * Math.round(x / 2), cot = giay.length === 1 ? 1 : doc ? Math.min(4, giay.length) : giay.length <= 4 ? 2 : 3;
  const tep = await veKhung(c, tam, 's', k, chan(rong * to), chan(cao * to));
  if (giay.length === 1) { renameSync(path.join(tam, tep[0]), anhSoi); return `Đã dựng xong ảnh ở giây ${giay[0]}: du_an/${cho}/xem_thu.png.`; }
  await ghep(tam, tep, cot, anhSoi); return `Đã dựng xong ${giay.length} ảnh soi kỹ ghép chung: du_an/${cho}/xem_thu.png. ${cot} cột, đọc từ trái sang phải, từ trên xuống: giây ${giay.join(', ')}.`;
});

await xepHang();
// Công thức các mẫu cảnh dùng phải nằm sẵn cạnh cảnh, y như app sẽ ghi lúc vẽ phim: thiếu nó thì app coi là cảnh khác và dựng lại từ đầu.
try { const mau = mauTrongCanh(readFileSync(canh, 'utf8')); if (Object.keys(mau).length) writeFileSync(path.join(d, 'tu_tao.json'), JSON.stringify({ ...mau, ...rieng })); } catch { /* app ghi lại lúc vẽ */ }
const lan = demLan(); if (ca) rmSync(anhCa, { force: true }); if (giay.length) rmSync(anhSoi, { force: true });
// Máy ít bộ nhớ: chờ xưởng hay phim khác dùng xong. Chờ quá mười phút thì làm luôn, kẻo lệnh của Claude hết hạn. Khóa tự thả khi tiến trình này thoát.
await new Promise((r) => { KHOA.giu('dựng ảnh xem thử của phim đang viết', () => { r(); return new Promise(() => {}); }, { tinHieu: dung.signal, toiDa: 600000 }).catch(() => process.exit(1)); });
if (coNhanh()) {
  try {
    maCanh = readFileSync(canh, 'utf8'); const c = await chuanBiCanh({ canh, dai, rong, cao, chayPy }), cau = [];
    process.on('exit', giuCanh(c.thuMuc)); // chương khác dựng cảnh cùng lúc thì đừng dọn mất bản đang vẽ này
    cau.push(...await Promise.all([ca && anhDai(c), giay.length && anhGiay(c)].filter(Boolean))); // hai tấm vẽ cùng lúc: phần lâu nhất là mở trang vẽ, không phải tô hình
    xong(cau, c);
  } catch (e) {
    if (e.taiCanh) thoat(`LỖI: ${e.message}`);
    if (dung.signal.aborted) process.exit(1);
    console.error(`Máy vẽ nhanh không dùng được (${e.message}), chuyển sang cách vẽ cũ.`);
  }
}
if (!giay.length) thoat('Xem thử nhiều cú chỉ có khi máy vẽ nhanh chạy được. Dùng: node app/xem_thu.mjs <mã việc> <giây>');
const lyDo = [];
const kq = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xem', canh, giay[0], String(dai), String(rong), String(cao)], {
  cwd: d, env: envDung(), hanGiay: 900,
  dong: (s) => {
    if (s.startsWith('CẢNH BÁO:')) console.log(s);
    if (s.startsWith('@@NTV ')) { const e = JSON.parse(s.slice(6)); if (e.loi) lyDo.push(e.loi); }
  },
});
if (kq.ma !== 0 || !existsSync(anhSoi)) thoat(`LỖI: ${lyDo[0] ?? kq.loi ?? kq.duoi.slice(-8).join('\n')}`);
xong([`Đã dựng xong ảnh ở giây ${giay[0]}: du_an/${cho}/xem_thu.png.${giay.length > 1 || ca ? ' Cách vẽ này mỗi lần chỉ ra một ảnh.' : ''}`]);
