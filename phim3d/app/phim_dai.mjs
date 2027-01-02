// Phim dài: chia thành nhiều chương, mỗi chương là một cảnh riêng tối đa 30 giây nằm trong du_an/<mã>/chuong_0001...
// Claude lập dàn ý cả phim (dan_y.json), viết từng chương dựa trên dàn ý và phần cuối chương trước; app vẽ xong chương nào cất chương đó rồi nối lại.
// Mỗi chương dùng lại đúng đường viết, vẽ của phim ngắn (viec.mjs): ở đó nó là một "v" có thêm cha, các ô tiến độ thì chuyển thẳng về phim.
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { link, mkdir, readdir, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { doiTen } from './tien_trinh.mjs';
import { lanNgu } from './gio_thuc.mjs';
import { docSuKien, dutNgang, giaiThichLoi, khongCoModel, maLoi, thamSoGoiY } from './claude.mjs';
import { APP, PHIM3D, coNhanh, envClaude, envDung, pythonMoiTruong, soLuong, timFfmpeg } from './moi_truong.mjs';
import { MAU, nhacMau } from './mau_san.mjs';
import { keDoSan } from './do_san.mjs';
import { AM_SAN, AN, BOI_CANH, CANH_DAI, DU_NGUOI, KIEU_QUAY, XE_MOT_CANH, SaiYeuCau, THU, XE, coHinh, laDV, laNhanVat, nhacAnh, noiAnh, tenCua } from './kho.mjs';
import { caNhom } from './thu_vien.mjs';
import { docBen, ghiBen } from './ben_vung.mjs';
import { chacDan, chepTep, nhipNghi, noiTep } from './khong_dung.mjs';
import { docMp4 } from './khoi_phuc.mjs';
import { laHetDia, veNhanh } from './ve_nhanh.mjs';
import { KHOA } from './khoa_nang.mjs';
import { canTrong } from './o_dia.mjs';
import { hoanThien, lechMoDau, lenhMotKhung } from './hau_ky.mjs';
import { SaiDanY, chiaKhoi, dauKhoi, docJson, docSoi, docVai, dsVai, duRam, gon, keSo, lechVai, luongTheoRam, nhacSoi, nhacVai, phanVai, uocSong } from './phim_song.mjs';

const FPS = 24, NGAN = 6, KHUC = 600, VIET = 240; // chương ngắn nhất; mỗi lần Claude lập dàn ý cho tối đa 10 phút phim; giây Claude viết một chương khi máy chưa có số đo
export const NOI = { cat: 'cắt thẳng', den: 'tối dần rồi sáng dần', trang: 'lóe trắng', tron: 'vòng tròn khép rồi mở', sao: 'ngôi sao khép rồi mở', soc: 'sọc màu quét qua', son: 'vệt sơn quét qua' };
const NOI_THEO = { cat: ['cat'], mo: ['cat', 'den', 'trang'] };
const so4 = (n) => String(n).padStart(4, '0');
export const maChuong = (id, ma) => `${id}c${so4(ma)}`;
export const gio = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const lauChu = (s) => (s < 60 ? `${s} giây` : `${Math.floor(s / 60)} phút${s % 60 ? ` ${s % 60} giây` : ''}`);

/* ── Dàn ý: đọc và kiểm ── */

export const docDy = (hang, id) => docBen(hang.d(id, 'dan_y.json'), (x) => Array.isArray(x.chuong)).du;
export const luuDy = (hang, id, dy) => { const x = ghiBen(hang.d(id, 'dan_y.json'), JSON.stringify(dy)); x.catch((e) => console.error('Chưa ghi được dàn ý:', e.message)); return x; };

/** Chỉnh số giây các chương cho cộng lại đúng tong, mỗi chương trong khoảng cho phép; giu(i): chương không được đổi; it(i): số giây ít nhất. Trả về null khi không cách nào vừa. */
export function chiaDai(ds, tong, giu = () => false, it = () => NGAN) {
  const r = ds.map((d, i) => (giu(i) ? d : Math.min(CANH_DAI, Math.max(it(i), Math.round(Number(d)) || 20)))), doi = r.map((_, i) => i).filter((i) => !giu(i));
  let du = Math.round((tong - r.reduce((a, b) => a + b, 0)) * FPS) / FPS;
  if (!du) return r;
  // Phim cover có chương lẻ khung: dồn phần lẻ vào một chương được đổi, còn lại chia từng giây như thường.
  const le = du - Math.trunc(du); if (le) { const i = doi.find((k) => r[k] + le <= CANH_DAI && r[k] + le >= it(k)); if (i === undefined) return null; r[i] += le; du = Math.trunc(du); if (!du) return r; }
  const cho = doi.reduce((n, i) => n + Math.max(0, Math.trunc((du > 0 ? CANH_DAI - r[i] : r[i] - it(i)) + 1e-6)), 0); if (cho < Math.abs(du)) return null;
  // Chương nào còn nhiều chỗ thì nhận nhiều, rồi rải nốt phần lẻ từng giây.
  const goc = du; for (const i of doi) { const c = Math.trunc(goc * Math.max(0, Math.trunc((goc > 0 ? CANH_DAI - r[i] : r[i] - it(i)) + 1e-6)) / cho); r[i] += c; du -= c; }
  for (let k = 0; du; k = (k + 1) % doi.length) { const i = doi[k], b = Math.sign(du); if (r[i] + b <= CANH_DAI + 1e-6 && r[i] + b >= it(i) - 1e-6) { r[i] += b; du -= b; } }
  return r;
}

const nhacCo = (v) => new Map([...(AM_SAN.nhac ?? []).map((x) => [x.ma, { ma: x.ma, ten: x.ten }]), ...Object.entries(v.am_thanh?.mon ?? {}).filter(([, x]) => x.loai === 'nhac' || (x.loai === 'tieng_dong' && x.dai > 8)).map(([ma, x]) => [ma, { ma, ten: x.ten, tep: x.tep, chon: x.chon }])]);
const noiCo = (v) => new Map([...['rung', 'pho'].map((m) => [m, BOI_CANH[m]]), ...[...MAU.values()].filter((x) => x.nhom === 'boi_canh').map((x) => [x.ma, x.ten]), ...Object.values(v.rieng ?? {}).filter((x) => x.nhom === 'boi_canh').map((x) => [x.ma, x.ten])]);
/** Buổi, mùa, không khí của một nơi, để chuyện đêm không bị đặt vào nơi ban ngày. */
const tinhNoi = (v, m) => v.rieng?.[m]?.tinh ?? MAU.get(m)?.tinh ?? 'ban ngày, trời xanh nắng đẹp';
const loaiNoi = (v, m) => v.rieng?.[m]?.loai ?? MAU.get(m)?.loai ?? m;
/** Các dòng liệt kê mẫu trong hướng dẫn diễn viên, để dàn ý dùng đúng mã. */
const dienVienCo = () => readFileSync(new URL('./DIEN_VIEN.md', import.meta.url), 'utf8').split('\n').filter((l) => /^\*\*(Người|Thú|Chim|Robot|Đồ vật)/.test(l)).join('\n');
const vaoDuoc = (v) => NOI_THEO[v.chuyen_canh] ?? Object.keys(NOI);

/** Một chương Claude trả về -> một chương dùng được, hoặc ném SaiDanY nói rõ sai chỗ nào. */
function docChuong(x, v, i) {
  const o = `Chương ${i + 1}`; if (!x || typeof x !== 'object') throw new SaiDanY(`${o} không phải một khối JSON.`);
  const viec = gon(x.viec, 3000), noi = String(x.noi ?? ''), tatNv = (Array.isArray(x.nhan_vat) ? x.nhan_vat : []).map(String), nv = tatNv.filter((m) => !laDV(m.trim(), v)), co = new Set();
  if (!viec) throw new SaiDanY(`${o} thiếu "viec".`);
  if (!noiCo(v).has(noi)) throw new SaiDanY(`${o}: "noi" phải là một trong ${[...noiCo(v).keys()].join(', ')}.`);
  const dien_vien = [...new Set([...tatNv.filter((m) => laDV(m.trim(), v)), ...(Array.isArray(x.dien_vien) ? x.dien_vien : [])].map((m) => gon(m, 40)).filter(Boolean))].slice(0, 8);
  if ((!nv.length && !dien_vien.length) || nv.length > XE_MOT_CANH) throw new SaiDanY(`${o}: phải có người diễn: "nhan_vat" tối đa ${XE_MOT_CANH} mục, hoặc "dien_vien" tối đa 8 mục.`);
  const nhan_vat = nv.map((m) => {
    const [cuoi, ten] = m.includes('+') ? m.split('+').map((y) => y.trim()) : [null, m.trim()];
    if (!(laNhanVat(ten, v, 'xe') || (!cuoi && laNhanVat(ten, v, 'thu'))) || (cuoi && !laNhanVat(cuoi, v, 'thu'))) throw new SaiDanY(`${o}: không có nhân vật "${m}". Dùng đúng mã trong danh sách; thú cưỡi xe viết "mã thú+mã xe".`);
    for (const k of [cuoi, ten]) if (k) { if (co.has(k)) throw new SaiDanY(`${o}: nhân vật "${k}" có hai lần.`); co.add(k); }
    return cuoi ? { ten, cuoi } : { ten };
  });
  const vao = vaoDuoc(v).includes(x.vao) ? x.vao : v.chuyen_canh === 'cat' ? 'cat' : 'den';
  return { ten: gon(x.ten, 80) || `Chương ${i + 1}`, dai: x.dai, noi, nhan_vat, ...(dien_vien.length ? { dien_vien } : {}), viec, ket: gon(x.ket, 600), vao: i ? vao : 'cat', nhac: nhacCo(v).has(x.nhac) ? x.nhac : '', thoai: (Array.isArray(x.thoai) ? x.thoai : []).map(Number).filter((n) => Number.isInteger(n) && n >= 1 && n <= (v.loi_thoai?.length ?? 0)), mon: (Array.isArray(x.mon) ? x.mon : []).filter((m) => typeof m === 'string' && (Object.hasOwn(v.am_thanh?.mon ?? {}, m) || Object.hasOwn(v.tai_nguyen ?? {}, m))) };
}

export function docDanY(chu, v, tong, truoc = 0) {
  const j = docJson(chu), ds = Array.isArray(j.chuong) ? j.chuong : null, it = Math.ceil(tong / CANH_DAI), nhieu = Math.max(1, Math.floor(tong / NGAN)); if (!ds?.length) throw new SaiDanY('Thiếu danh sách "chuong".');
  if (ds.length < it || ds.length > nhieu) throw new SaiDanY(`${lauChu(tong)} thì cần từ ${it} đến ${nhieu} chương, mỗi chương ${NGAN} đến ${CANH_DAI} giây; bạn đưa ${ds.length} chương.`);
  const c = ds.map((x, i) => docChuong(x, v, truoc + i)), dai = chiaDai(c.map((x) => x.dai), tong); c.forEach((x, i) => { x.dai = dai[i]; });
  return { chuong: c, mach: (Array.isArray(j.mach) ? j.mach : []).map((s) => gon(s, 1500)).filter(Boolean) };
}

/** Câu thoại và món người dùng tự tay chọn mà dàn ý bỏ sót: chia về chương hợp thứ tự, mỗi câu thoại đúng một chương. */
export function lapThieu(ds, v) {
  const co = new Map(); for (const c of ds) c.thoai = c.thoai.filter((n) => !co.has(n) && co.set(n, c));
  const n = v.loi_thoai?.length ?? 0; const so = new Map(ds.map((c, i) => [c, i])), toi = []; for (let k = n, s = ds.length - 1; k; k--) { toi[k] = s; if (co.has(k)) s = Math.min(s, so.get(co.get(k))); } // toi[k]: chương của câu sau nó, câu bù không được vượt qua
  for (let k = 1, cho = 0; k <= n; k++) { const i = co.has(k) ? so.get(co.get(k)) : Math.max(cho, Math.min(toi[k], Math.floor((k - 1) * ds.length / n))); if (!co.has(k)) ds[i].thoai.push(k); cho = Math.max(cho, i); }
  for (const c of ds) c.thoai.sort((a, b) => a - b);
  // Bản nhạc người dùng tự tay chọn là nhạc của phim: Claude bỏ sót thì thay cho mọi chương có nhạc, chọn mấy bản thì chia đều.
  const la = (m) => v.am_thanh?.mon?.[m]?.loai === 'nhac' && v.am_thanh.mon[m].chon, sot = Object.keys(v.am_thanh?.mon ?? {}).filter((m) => la(m) && !ds.some((c) => c.nhac === m)), cho = ds.filter((c) => !la(c.nhac) && (c.nhac || ds.every((x) => !x.nhac)));
  if (cho.length) cho.forEach((c, i) => { if (sot.length) c.nhac = sot[Math.floor(i * sot.length / cho.length)]; });
  const dung = new Set(ds.flatMap((c) => [...c.mon, c.nhac]));
  for (const [m, x] of [...Object.entries(v.am_thanh?.mon ?? {}), ...Object.entries(v.tai_nguyen ?? {})]) if ((x.chon || x.goi) && !dung.has(m)) { if (x.loai === 'nhac') { for (const c of ds) if (!c.nhac) c.nhac = m; if (!ds.some((c) => c.nhac === m)) ds[0].nhac = m; } else ds[0].mon.push(m); }
}

/* ── Lời nhắc ── */

const dongChuong = (c, i, tu, v, dayDu) => `${i + 1}. "${c.ten}", ${gio(tu)} đến ${gio(tu + c.dai)}${dayDu ? `, ở ${noiCo(v).get(c.noi) ?? c.noi}${c.nhan_vat.length ? `, có ${c.nhan_vat.map((n) => (n.cuoi ? `${tenCua(n.cuoi, v)} trên ${tenCua(n.ten, v)}` : tenCua(n.ten, v))).join(', ')}` : ''}${c.dien_vien?.length ? `, diễn viên có tay chân: ${c.dien_vien.join(', ')}` : ''}: ${c.viec}${c.ket ? ` Kết: ${c.ket}` : ''}${c.lan_sua?.length ? ` Sau đó đã sửa: ${c.lan_sua.join('; ')}.` : ''}${c.canh ? ` Mã cảnh đang có:\n${c.canh}\n` : ''}` : ''}`;
/** Sửa một chương mà không có bản tả mới thì ghi lại yêu cầu, để lần sau Claude hiểu đúng phim đang có. */
const ghiSua = (c, yc, luc = '') => { c.lan_sua = [...(c.lan_sua ?? []), gon(luc + yc, 400)].slice(-5); };
/** Khung cuối để chương sau nối: nối bằng hiệu ứng thì gần một giây cuối đã bị che dần nên lùi lại. */
const giayCuoi = (c) => c.dai - (JSON.parse(c.ranh).ra ? 1 : 1.5 / FPS);
const batDau = (ds) => { let t = 0; return ds.map((c) => { const x = t; t = Math.round((t + c.dai) * FPS) / FPS; return x; }); }; // chương của phim cover dài lẻ khung

/* Lời kể và lời thoại rất dài thì không vừa một lần hỏi Claude: mỗi khúc dàn ý chỉ gửi phần của khúc đó. */
const KE_MOT_LAN = 60000, THOAI_MOT_LAN = 150, CHUONG_MOT_LAN = 300;
/** Chỗ cắt lời kể gần vị trí p nhất mà không đứt câu: đầu đoạn, không có thì đầu câu, rồi tới dấu cách. */
function choCat(s, p) {
  if (p <= 0 || p >= s.length) return Math.max(0, Math.min(s.length, p)); const a = Math.max(0, p - 1500), doan = s.slice(a, p + 1500);
  for (const mau of [/\n+/g, /[.!?…]["”']?\s+/g, /\s+/g]) { const c = [...doan.matchAll(mau)].map((m) => a + m.index + m[0].length); if (c.length) return c.reduce((x, y) => (Math.abs(y - p) < Math.abs(x - p) ? y : x)); }
  return p;
}
/** Phần lời kể ứng với khúc [tu, den) của phim; lời kể vừa một lần hỏi thì null. Các khúc liền nhau nối lại đúng bằng cả lời kể. */
export function phanKe(v, tu, den) {
  const s = v.prompt ?? ''; if (s.length <= KE_MOT_LAN) return null; const [a, b] = [tu, den].map((t) => choCat(s, Math.round(s.length * t / v.dai)));
  return { ke: s.slice(a, b), truoc: s.slice(Math.max(0, a - 1200), a), sau: s.slice(b, b + 1200) };
}
/** Những câu thoại gửi cho khúc [tu, den): câu chưa chương nào dùng, đủ cho khúc này và dư một ít. */
export function phanThoai(v, { tu, den, dy }) {
  const ds = v.loi_thoai ?? [], da = new Set(dy.chuong.flatMap((c) => c.thoai ?? [])), con = ds.map((_, i) => i + 1).filter((k) => !da.has(k)); if (ds.length <= THOAI_MOT_LAN) return null;
  const can = Math.ceil(con.length * (den - tu) / Math.max(1, v.dai - tu)); return { can, so: den >= v.dai ? con : con.slice(0, Math.ceil(can * 1.3) + 10) };
}

/** phan: phanThoai của khúc đang lập; sua: đang hỏi sửa phim đã có, câu thoại đã chia xong nên quá nhiều thì không kể lại. */
function khoChuyen(v, { phan, sua } = {}) {
  const an = (m) => !AN.has(m), dong = (m, x) => `- '${m}': ${x.ten}${x.tinh ? `, ${x.tinh}` : ''}`, r = Object.values(v.rieng ?? {}).filter((x) => x.nhom === 'nhan_vat'), chon = v.nhan_vat ?? [], nhac = nhacCo(v), chinh = [...nhac.values()].filter((x) => x.chon), mon = [...Object.entries(v.am_thanh?.mon ?? {}).filter(([, x]) => x.loai !== 'nhac' && !x.gan), ...Object.entries(v.tai_nguyen ?? {})];
  const noi = v.boi_canh === 'tu_chon' ? '' : ` Người dùng chọn: ${[v.boi_canh, ...(v.boi_canh_them ?? [])].map((m) => `'${m}'`).join(', rồi ')}. Phim đi qua các nơi này theo thứ tự, chỉ thêm nơi khác khi câu chuyện nói rõ.`;
  return `NHÂN VẬT
${chon.length ? `Người dùng đã chọn dàn diễn viên, chỉ dùng những nhân vật này, chương nào cần ai thì ghi người đó: ${chon.map((n) => (n.cuoi ? `"${n.cuoi}+${n.ten}" (${tenCua(n.cuoi, v)} ngồi trên ${tenCua(n.ten, v)})` : `"${n.ten}" (${tenCua(n.ten, v)}${laDV(n.ten, v) ? ', có tay chân: ghi vào "dien_vien"' : ''})`)).join(', ')}` : `Bạn chọn từ kho, cả phim nên có 2 đến 5 nhân vật và giữ nguyên dàn đó:
Thú, mỗi con ngồi trên xe bánh lớn của mình:
${Object.entries(THU).filter(([m]) => an(m)).map(([m, x]) => dong(m, x)).join('\n')}
Xe biết nói:
${Object.entries(XE).filter(([m]) => an(m)).map(([m, x]) => dong(m, x)).join('\n')}
${nhacMau({ nhan_vat: true, an: AN })}${r.length ? `
Nhân vật riêng của người dùng, câu chuyện gọi tên thì bắt buộc dùng:
${r.map((x) => `- '${x.ma}': ${x.ten}${x.tinh ? `, ${x.tinh}` : ''} (${laDV(x.ma, v) ? 'có tay chân, ghi vào "dien_vien"' : x.loai === 'thu' ? 'thú trên xe bánh lớn' : 'xe biết nói'})`).join('\n')}` : ''}
Thú có thể cưỡi xe biết nói: viết "mã thú+mã xe".`}

DIỄN VIÊN CÓ TAY CHÂN, ghi mã vào "dien_vien", chỉ khi câu chuyện cần người, thú đi bằng chân, robot, đồ vật biết đi
${dienVienCo()}

NƠI CHỐN: ${[...noiCo(v)].filter(([m]) => an(m) || v.boi_canh === m || v.boi_canh_them?.includes(m)).map(([m, t]) => `\n- '${m}': ${t}, ${tinhNoi(v, m)}`).join('')}${noi}
Mỗi nơi chỉ có đúng buổi, mùa ghi ở trên và giữ nguyên suốt chương. Chọn "noi" theo buổi, mùa, thời tiết của câu chuyện: chuyện ban đêm thì mọi chương ban đêm phải ở nơi ban đêm. Máy vẽ được mưa rơi, tuyết rơi, trời u ám ở mọi nơi: chương nào có thì ghi rõ trong việc của cảnh đó ("trời đang mưa"), người dựng gọi p.thoi_tiet('mua'); cảnh liền nhau cùng cơn mưa thì cảnh nào cũng ghi.

${keDoSan(AN)}

NHẠC: ${v.am_thanh?.tu_dong || [...nhac.values()].some((x) => x.tep) ? 'mỗi chương ghi mã bản nhạc hợp tâm trạng, hoặc "" khi nên im' : 'người dùng không bật tiếng tự động, nên để "" trừ khi câu chuyện xin nhạc'}. Hai chương liền nhau cùng mã thì nhạc chạy tiếp không đứt, nên giữ một bản qua vài chương, chỉ đổi khi tâm trạng đổi. Mã: ${[...nhac.values()].map((x) => `'${x.ma}' (${x.ten}${x.tep ? ', của người dùng' : ''}${x.chon ? ', người dùng tự tay chọn' : ''})`).join(', ')}.${chinh.length ? ` ${chinh.map((x) => `'${x.ma}'`).join(', ')} do người dùng tự tay chọn nên phải là nhạc chính, dùng cho mọi chương có nhạc; chỉ chen bản khác khi câu chuyện nói rõ.` : ''}${mon.length ? `

MÓN CỦA NGƯỜI DÙNG, ghi mã vào "mon" của chương dùng tới nó: ${mon.map(([m, x]) => `'${m}' (${x.ten}${x.chon ? ', bắt buộc dùng' : ''})`).join(', ')}.` : ''}${v.loi_thoai?.length ? `

${sua && v.loi_thoai.length > THOAI_MOT_LAN ? `LỜI THOẠI NGƯỜI DÙNG VIẾT: ${v.loi_thoai.length} câu, đã chia hết vào các chương, giữ nguyên. Chương mới để "thoai" trống.` : `LỜI THOẠI NGƯỜI DÙNG VIẾT, mỗi câu ghi số của nó vào "thoai" của đúng một chương${phan ? `. Cả phim có ${v.loi_thoai.length} câu, đây là những câu kế tiếp chưa dùng. Phần này dùng khoảng ${phan.can} câu, lấy lần lượt từ trên xuống, không bỏ cách; câu còn dư để phần sau` : ''}:
${(phan?.so ?? v.loi_thoai.map((_, i) => i + 1)).map((k) => [k, v.loi_thoai[k - 1]]).map(([k, t]) => `${k}. ${t.ai ? tenCua(t.ai, v) : 'Nhân vật phù hợp'}: ${t.loi ? `"${t.loi}"` : '(giọng thu sẵn)'}`).join('\n')}`}` : ''}`;
}
const CACH = (v) => `MÁY LÀM PHIM NÀY LÀM ĐƯỢC GÌ
Phim hoạt hình 3D trên đường: có hai loại nhân vật. "nhan_vat" là thú lái xe và xe biết nói: chạy, dừng, phanh, vượt, rượt đuổi, nhảy dốc, đổi làn, quay sang nhìn nhau, nói chuyện, đủ nét mặt; không xuống xe đi bộ. "dien_vien" là người, thú, robot, đồ vật có tay chân: đi, chạy, nhảy múa, hát, ôm, bắt tay, cầm đồ, nói chuyện. Không vào trong nhà. Mỗi chương là một cảnh tại một nơi, một nhân vật có thể vắng mặt ở vài chương.

MỖI CHƯƠNG LÀ MỘT KHỐI
{"ten": tên ngắn, "dai": số giây chẵn từ ${NGAN} đến ${CANH_DAI}, nên 15 đến 28, "noi": mã nơi, "nhan_vat": [mã, tối đa ${XE_MOT_CANH}, để trống được nếu chỉ có diễn viên], "dien_vien": [mã, tối đa 8, để trống nếu không cần], "viec": 2 đến 5 câu kể đủ việc xảy ra theo thứ tự, ai làm gì, cảm xúc, lời thoại chính viết đúng từng chữ trong ngoặc kép, "ket": hình ảnh và tư thế cuối cùng của chương, "vao": cách nối từ chương trước sang chương này, "nhac": mã nhạc hoặc "", "thoai": [số câu thoại], "mon": [mã món]}
"vao" chọn một trong: ${vaoDuoc(v).map((k) => `"${k}" (${NOI[k]})`).join(', ')}. Việc chạy liền thì "cat"; đổi nơi, qua thời gian thì kiểu khác. Người dùng tả cách chuyển cảnh thì theo họ.

NGUYÊN TẮC
${DU_NGUOI} Với phim nhiều chương, "có mặt" là có trong "nhan_vat" hoặc "dien_vien" của ít nhất một chương, và những ai được kể là làm chung một việc thì ở chung chương đó.
Phim có mở, diễn biến tăng dần, cao trào, kết. Mỗi chương có một việc mới, không lặp lại trò của chương trước, và kết ở một chỗ khiến người xem muốn xem tiếp. Chương sau bắt đầu đúng từ "ket" của chương trước. Lời thoại vừa giờ: mỗi giây nói được khoảng 3 đến 4 tiếng, chừa chỗ cho hành động. Câu chuyện người dùng kể tới đâu thì giữ đúng tới đó; phần còn thiếu thì bạn sáng tác cho hợp, không kéo dài lê thê.${nhacAnh(v, ' Lời trong "viec" cũng viết sẵn bằng tiếng Anh; phần kể còn lại và "ten" vẫn tiếng Việt. Lời hát cũng vậy.')}`;

/** Máy viết được nhiều chương cùng lúc thì dàn ý nên có những chỗ tách rời, và kết của mỗi chương phải đủ cho người không thấy chương đó. */
const CACH_SONG = `
Các chương ở chỗ đổi nơi hoặc nối bằng hiệu ứng được viết cùng lúc, chương sau không chờ xem chương trước. Câu chuyện cho phép thì cứ 2 đến 4 chương đổi "noi" hoặc qua một quãng thời gian với "vao" là hiệu ứng; không bẻ câu chuyện vì việc này. "ket" của từng chương phải tả rõ ai đang ở đâu, tư thế, cảm xúc, đang cầm gì.`;
/** Dàn ý cho khúc [tu, den) của phim. dy: phần đã có. */
export function nhacDanY(v, { tu, den, dy, khuc, nhieu, loi, cu, song }) {
  const L = den - tu, ds = dy.chuong, t = batDau(ds), p = phanKe(v, tu, den), phan = phanThoai(v, { tu, den, dy }), dau = Math.max(0, ds.length - CHUONG_MOT_LAN);
  return `Bạn là biên kịch kiêm đạo diễn phim hoạt hình. Hãy lập dàn ý cho một phim dài ${lauChu(v.dai)}, chia thành các chương để viết và vẽ lần lượt. Không dùng công cụ nào, chỉ trả lời bằng một khối JSON.
<dan_y>
Độ dài phải lập lần này: ${L} giây${nhieu > 1 ? `, là phần ${khuc} trên ${nhieu} của phim, từ ${gio(tu)} đến ${gio(den)}` : ''}
Số chương: khoảng ${Math.max(1, Math.round(L / 22))}, ít nhất ${Math.ceil(L / CANH_DAI)}. Tổng "dai" của các chương phải đúng ${L}.
</dan_y>
Khung hình ${{ doc: 'dọc 9:16', vuong: 'vuông' }[v.ti_le] ?? 'ngang 16:9'}. Kiểu quay: ${KIEU_QUAY[v.kieu_quay]?.ten ?? 'Tự động'}.

${CACH(v)}${song ? CACH_SONG : ''}

${khoChuyen(v, { phan })}
${ds.length ? `
${nhieu > 1 ? `MẠCH CẢ PHIM\n${dy.mach.map((s, i) => `Phần ${i + 1}: ${s}`).join('\n')}\n` : ''}
CÁC CHƯƠNG ĐÃ CÓ, viết tiếp từ sau đó, không lặp lại
${dau ? `(${dau} chương đầu đã gói trong mạch ở trên)\n` : ''}${ds.map((c, i) => [c, i]).slice(dau).map(([c, i]) => dongChuong(c, i, t[i], v, i >= ds.length - 6)).join('\n')}
` : ''}
${p ? `CÂU CHUYỆN NGƯỜI DÙNG VIẾT rất dài nên gửi từng phần. Phần lập lần này kể đúng đoạn trong <cau_chuyen>, kể hết đoạn đó. Hai đoạn trước và sau chỉ để nối mạch, không dựng thành chương.
${p.truoc ? `<doan_truoc>\n${p.truoc}\n</doan_truoc>\n` : ''}<cau_chuyen>
${p.ke}
</cau_chuyen>${p.sau ? `\n<doan_sau>\n${p.sau}\n</doan_sau>` : '\nĐây là đoạn cuối, cho câu chuyện kết trọn vẹn.'}` : `CÂU CHUYỆN NGƯỜI DÙNG VIẾT
<cau_chuyen>
${v.prompt}
</cau_chuyen>`}
${loi ? `
Lần trước bạn trả lời chưa dùng được: ${loi} Sửa đúng chỗ đó rồi gửi lại cả khối JSON.
<lan_truoc>
${cu.slice(0, 20000)}
</lan_truoc>
` : ''}
Trả lời đúng mẫu: {${p ? '"mach": [một đoạn 2 đến 4 câu tóm tắt việc xảy ra trong phần này], ' : nhieu > 1 && !ds.length ? `"mach": [${nhieu} đoạn, mỗi đoạn 2 đến 4 câu tóm tắt việc xảy ra trong từng phần của cả phim], ` : ''}"chuong": [...]}`;
}

/** Người dùng xin sửa mà không chỉ rõ chỗ: hỏi xem phải động tới chương nào. */
export function nhacSuaDanY(v, dy, { loi, cu } = {}) {
  const t = batDau(dy.chuong), tong = Math.round(dy.chuong.reduce((a, c) => a + c.dai, 0) * FPS) / FPS;
  return `Bạn là biên kịch kiêm đạo diễn phim hoạt hình. Một phim dài ${lauChu(tong)} gồm ${dy.chuong.length} chương đã làm xong. Người dùng muốn sửa. Hãy chỉ ra đúng những chương phải làm lại. Yêu cầu nói một chỗ cụ thể thì càng ít chương càng tốt, vì mỗi chương làm lại đều tốn thời gian. Góp ý chung cả phim (nhạt quá, chậm quá, chưa buồn cười) thì chọn mọi chương mắc lỗi đó và nói rõ từng chương phải dàn dựng lại ra sao. Không dùng công cụ nào, chỉ trả lời bằng một khối JSON.
<sua_dan_y>
${v.dai !== tong ? `Độ dài mới của cả phim: ${v.dai} giây, đang là ${tong} giây. Thêm chương, bỏ chương hoặc đổi "dai" của vài chương cho cộng lại đúng số đó.${v.dai < NGAN ? ` Phim ngắn như vậy thì chỉ giữ một chương dài ${v.dai} giây, bỏ các chương khác.` : ''}` : `Giữ nguyên độ dài cả phim ${tong} giây.`}
</sua_dan_y>

${CACH(v)}

${khoChuyen(v, { sua: true })}

DÀN Ý HIỆN TẠI
${dy.chuong.map((c, i) => `${dongChuong(c, i, t[i], v, true)} (dài ${c.dai} giây, nhạc '${c.nhac}')`).join('\n')}

YÊU CẦU CỦA NGƯỜI DÙNG
<yeu_cau>
${v.den ? `Chỉ trong khoảng từ ${gio(v.tu)} đến ${gio(v.den)}. ` : ''}${v.yeu_cau}
</yeu_cau>
${loi ? `
Lần trước bạn trả lời chưa dùng được: ${loi} Sửa đúng chỗ đó rồi gửi lại cả khối JSON.
<lan_truoc>
${cu.slice(0, 20000)}
</lan_truoc>
` : ''}
Trả lời đúng mẫu: {"sua": [{"so": số chương, "yeu_cau": điều phải sửa trong riêng chương đó, kể đủ để người viết cảnh làm được ngay, "viec": nội dung cả chương sau khi sửa, "ket": hình ảnh cuối chương sau khi sửa, "dai": chỉ ghi khi đổi độ dài, "nhac": chỉ ghi khi đổi nhạc}], "them": [{"sau": thêm sau chương số mấy, 0 là đầu phim, cùng mọi ô của một chương mới}], "bo": [số chương bỏ hẳn]}
Số chương trong cả ba danh sách tính theo dàn ý hiện tại. Đổi nhạc thì chỉ ghi "nhac", để "yeu_cau" trống, cảnh không phải vẽ lại.`;
}

/** Áp câu trả lời của Claude vào dàn ý. Trả về { dy, sua: Map(mã chương -> { yeu_cau, dai_cu }) }. */
export function docSuaDanY(chu, v, dy) {
  const j = docJson(chu), n = dy.chuong.length, mang = (x) => (Array.isArray(x) ? x : []), so = (x) => { const k = Number(x); if (!Number.isInteger(k) || k < 1 || k > n) throw new SaiDanY(`Không có chương số ${x}.`); return k - 1; };
  const bo = new Set(mang(j.bo).map(so)), sua = new Map(), them = new Map(), dong = new Set(); let moi = Math.max(0, ...dy.chuong.map((c) => c.ma), dy.ma_cuoi ?? 0);
  const ds = dy.chuong.map((c) => ({ ...c }));
  for (const x of mang(j.sua)) { const i = so(x?.so), yc = gon(x.yeu_cau, 4000), dai = Number(x.dai); if (nhacCo(v).has(x.nhac) || x.nhac === '') ds[i].nhac = x.nhac; if (Number.isFinite(dai) && dai > 0 && dai !== ds[i].dai) { ds[i].dai = dai; dong.add(ds[i].ma); } if (yc) { const viec = gon(x.viec, 3000), ket = gon(x.ket, 600); sua.set(ds[i].ma, { yeu_cau: yc }); if (viec) { ds[i].viec = viec; ds[i].lan_sua = undefined; } else ghiSua(ds[i], yc); if (ket) ds[i].ket = ket; } }
  for (const x of mang(j.them)) { const k = Number(x?.sau); if (!Number.isInteger(k) || k < 0 || k > n) throw new SaiDanY('"sau" của chương thêm phải là số chương đang có, hoặc 0.'); const c = { ...docChuong(x, v, Math.max(1, k)), ma: ++moi }; dong.add(c.ma); (them.get(k) ?? them.set(k, []).get(k)).push(c); }
  if (!sua.size && !them.size && !bo.size && !dong.size && ds.every((c, i) => c.nhac === dy.chuong[i].nhac)) throw new SaiDanY('Chưa có chương nào được sửa.');
  const kq = [...(them.get(0) ?? []), ...ds.flatMap((c, i) => [...(bo.has(i) ? [] : [c]), ...(them.get(i + 1) ?? [])])]; if (!kq.length) throw new SaiDanY('Phim phải còn ít nhất một chương.');
  const it = Math.min(NGAN, v.dai), cu = new Map(dy.chuong.map((c) => [c.ma, c.dai])), coDan = (duoc) => chiaDai(kq.map((c) => c.dai), v.dai, (i) => !duoc(kq[i].ma), (i) => Math.min(it, cu.get(kq[i].ma) ?? it)), dai = coDan((m) => dong.has(m)) ?? coDan((m) => dong.has(m) || sua.has(m)); if (!dai) throw new SaiDanY(`Các chương cộng lại chưa đúng ${v.dai} giây; mỗi chương chỉ dài ${it} đến ${CANH_DAI} giây. Thêm, bỏ hoặc đổi "dai" của nhiều chương hơn.`);
  kq.forEach((c, i) => { c.dai = dai[i]; const d = cu.get(c.ma); if (d !== undefined && d !== c.dai) sua.set(c.ma, { yeu_cau: 'Co giãn cảnh cho vừa độ dài mới, giữ nguyên nội dung.', ...sua.get(c.ma), dai_cu: d }); }); kq[0].vao = 'cat';
  const d = { ...dy, chuong: kq, den: v.dai, ma_cuoi: moi }; lapThieu(kq, v); return { dy: d, sua };
}

/** Xe hết chương trước đang chạy khác thường thì chương sau viết s, lan, nguoc thế nào cho khớp. */
const noiChieu = (cuoi) => `${cuoi.some((x) => x.chieu === 'ngược chiều') ? ' Xe ngược chiều: p.them(..., nguoc=True) với đúng số làn đã ghi (lan dương là bên phải của xe chạy ngược), s đủ lớn vì s giảm dần.' : ''}${cuoi.some((x) => x.chieu === 'đang ở đường nhánh') ? ' Xe đang ở đường nhánh: chương này coi đường đó là đường chính, chạy xuôi bình thường (không nguoc), giữ đúng số làn đã ghi.' : ''}${cuoi.some((x) => x.toc < -.3) ? ' Xe đang lùi: bắt đầu với toc_do=0 rồi cho chạy tiếp.' : ''}`;

/** Tông màu còn lại ở cuối một chương, lấy lệnh p.mau_sac muộn nhất; không đọc chắc được thì null. */
export function mauCuoi(canh) {
  let m; try { m = [...readFileSync(canh, 'utf8').matchAll(/^[^#\n]*\.mau_sac\(\s*([^,]+),\s*['"](\w+)['"]/gm)]; } catch { return null; }
  m = m.filter((x) => x[2] !== 'buon'); // tên cũ, không đổi màu phim
  if (!m.length) return null; const t = m.map((x) => Number(x[1])); if (t.some(Number.isNaN)) return m.length === 1 ? m[0][2] : null; return m[t.lastIndexOf(Math.max(...t))][2];
}

/** Phần "phim dài" trong lời nhắc viết một chương. */
function phanDai(hang, v, dy, i, song) {
  const ds = dy.chuong, c = ds[i], t = batDau(ds), n = ds.length, tr = ds[i - 1], sau = ds[i + 1], nhac = nhacCo(v), th = (k) => `du_an/${hang.duong(maChuong(v.id, k.ma))}`, doc = (k, f) => { try { return JSON.parse(readFileSync(hang.d(maChuong(v.id, k.ma), f), 'utf8')); } catch { return null; } };
  const pc = tr && doc(tr, 'phan_canh.json'), cuoi = tr && doc(tr, 'ke_hoach.json')?.cuoi, noiCuoi = pc?.loi?.filter((l) => l.chu).at(-1), cuCuoi = pc?.cu?.at(-1), anh = tr && existsSync(hang.d(maChuong(v.id, tr.ma), 'cuoi.jpg')), mau = tr && mauCuoi(hang.d(maChuong(v.id, tr.ma), 'canh.py'));
  const bang = dy.vai && phanVai(dy.vai, c, (m) => tenCua(m, v), song?.sua), mu = tr && song?.mu, catXa = (k) => ds[k]?.vao === 'cat' && dauKhoi(ds, k); // mu: chương trước đang được viết cùng lúc nên chưa có gì để xem
  return `
PHIM DÀI
Cảnh này là chương ${i + 1} trên ${n} của một phim dài ${lauChu(v.dai)}, chiếm từ ${gio(t[i])} đến ${gio(t[i] + c.dai)}. Chỉ viết chương này; mọi giây trong cảnh tính từ 0 của chương. Các chương khác được viết riêng rồi app nối lại, nên người xem phải thấy một phim liền mạch.
Dàn ý cả phim:
${ds.map((x, k) => [x, k]).filter(([, k]) => Math.abs(k - i) <= 20).map(([x, k]) => `${dongChuong(x, k, t[k], v, Math.abs(k - i) <= 1)}${k === i ? ' (CHƯƠNG NÀY)' : ''}`).join('\n')}
${v.prompt.length <= 8000 ? `Câu chuyện đầy đủ người dùng kể, để giữ đúng tinh thần, không làm phần của chương khác:
<ca_phim>
${v.prompt}
</ca_phim>
` : ''}${bang ? `${bang}` : ''}${mu ? `Chương trước kết ở: ${tr.ket || tr.viec} Chương đó đang được viết cùng lúc nên chưa có mã, chưa có hình: đừng tìm tệp của nó, chỉ dựa vào câu kết này${bang ? ' và bảng chung' : ''}.
Nối vào chương này: ${NOI[c.vao]}${c.vao === 'cat' ? '. Hai chương ở hai nơi khác nhau: cú đầu là cú rộng cho thấy nơi mới' : ', app tự làm'}.` : tr ? `Chương trước kết ở: ${tr.ket || tr.viec}${cuCuoi ? ` Cú máy cuối: ${[cuCuoi.co, cuCuoi.ke].filter(Boolean).join(', ')}.` : ''}${noiCuoi ? ` Câu nói cuối: ${noiCuoi.ai}: "${noiCuoi.chu}".` : ''}${cuoi?.length ? ` Lúc hết chương: ${cuoi.map((x) => `${x.ten} ở làn ${x.lan}, ${x.chieu ? `${x.chieu}, ` : ''}${x.toc < -.3 ? `đang lùi, tốc độ ${-x.toc}` : `tốc độ ${x.toc}`}`).join('; ')}.${noiChieu(cuoi)}` : ''}
${anh ? `Khung hình cuối của chương trước: ${th(tr)}/cuoi.jpg, mở bằng Read để nối cho khớp. ` : ''}Mã của chương trước: ${th(tr)}/canh.py, chỉ đọc phần cuối khi cần giữ đúng làn, tốc độ, nét mặt.
Nối vào chương này: ${NOI[c.vao]}${c.vao === 'cat' ? `. Cú đầu phải khác hẳn cỡ hoặc góc so với cú cuối của chương trước${tr.noi === c.noi ? ', mà nhân vật vẫn giữ làn, chiều chạy, tốc độ, cảm xúc như lúc hết chương trước' : ''}${mau && tr.noi === c.noi ? `. Tông màu lúc hết chương trước là '${mau}': mở chương bằng đúng p.mau_sac(0, '${mau}') để ánh sáng không nhảy ở chỗ cắt; muốn đổi tông thì đổi ở một chỗ cắt sau đó` : ''}` : ', app tự làm'}.` : 'Đây là chương mở phim.'}
${sau ? `Chương này phải kết đúng ở: ${c.ket || 'chỗ để chương sau nối vào'}. Chương sau (${NOI[sau.vao]}): ${gon(sau.viec, 400)}
Đừng kết phim ở đây: không chào tạm biệt, không cho câu chuyện khép lại.${song && catXa(i + 1) ? ' Cú cuối là cú trung hoặc cận, không phải cú rộng, vì chương sau mở bằng cú rộng ở nơi khác.' : ''}` : 'Đây là chương cuối: cho câu chuyện kết trọn vẹn.'}
Không gọi p.chuyen ở giây 0${tr ? '' : ' trừ khi muốn mở phim bằng hiệu ứng'}${sau ? ` và ở giây ${c.dai}` : ''}: chỗ nối các chương do app lo.
Nhạc: ${c.nhac ? `app đã đặt "${nhac.get(c.nhac)?.ten}" chạy liền qua các chương, đừng gọi p.nhac` : 'chương này không có nhạc nền, đừng gọi p.nhac'}.
Đường ở mỗi chương lại tính từ đầu, dài 595 mét: chọn s và toc_do sao cho cả chương vẫn nằm trong 5 đến 595. Không cần nối số mét với chương trước.
${c.dien_vien?.length && bang ? `Diễn viên của chương này: ${c.dien_vien.join(', ')}. Đọc app/DIEN_VIEN.md rồi gọi p.dien_vien đúng như bảng chung.${c.nhan_vat.length ? '' : ' Không thêm xe hay thú lái xe.'}
` : c.dien_vien?.length ? `Diễn viên của chương này: ${c.dien_vien.join(', ')}. Đọc app/DIEN_VIEN.md rồi gọi p.dien_vien đúng các mã đó. Câu chuyện tả tuổi, màu tóc, màu áo của ai thì lấy mã đó làm mẫu rồi đổi cho đúng lời tả: p.dien_vien({'mau': mã, 'mau_ao': '#...'}, ...); đã có chương trước thì chép y công thức ở đó để không ai đổi áo giữa phim.${c.nhan_vat.length ? '' : ' Không thêm xe hay thú lái xe.'}
` : ''}${c.nhan_vat.length && !bang ? `Câu chuyện tả xe màu gì thì thêm mau='#...' vào p.them theo bảng mã ở app/HUONG_DAN_CLAUDE.md, chương nào xe đó cũng ghi cùng một mã.
` : ''}Phần <cau_chuyen> bên dưới là việc của riêng chương này.
`;
}

/* ── Chương như một phim con ── */

const CHUYEN_VE = ['trang_thai', 'card', 'may', 'giay_khung', 'giay_dung', 'nhac_ve', 'phan_mem', 'do_ve', 'model_that', 'model_dung', 'model_vi'];
const GIU = ['phien', 'canh_xong', 'dau_goc', 've_xong', 'hau_xong', 'bang_xong', 'loi_canh', 'ghi_chu', 'da_thay', 'giay_viet', 'giay_lam', 'da_hoi_am', 'co_cu', 'cu_luc', 'yeu_cau', 'dai_cu', 'tu', 'den', 'canh_nguyen', 'ma_hoa', 'sua_soi'];
const nhat = (o, ma) => { const r = Object.fromEntries(Object.entries(o ?? {}).filter(([m]) => ma.includes(m))); return Object.keys(r).length ? r : undefined; };
export const coPhim = (f) => { try { return statSync(f).size > 0; } catch { return false; } };
/** Hai tên cùng trỏ một tệp để không tốn thêm chỗ; ổ không cho (USB, FAT) thì chép. */
/** Liên kết giọng đọc rồi tới hình đã vẽ của một chương sang chỗ mới. Ổ không cho liên kết thì ném lỗi, để người gọi giữ cách lấy khi tới lượt. */
async function noiChuong(a, b) {
  const g = path.join(a, 'giong_doc'); if (existsSync(g)) { await mkdir(path.join(b, 'giong_doc'), { recursive: true }); for (const f of await readdir(g)) await link(path.join(g, f), path.join(b, 'giong_doc', f)); }
  await link(path.join(a, 'phim.mp4'), path.join(b, 'phim.mp4')); // sau cùng: có hình nghĩa là chương đã đủ
}

export class PhimDai {
  constructor(hang, v) { this.h = hang; this.v = v; this.doiDy(docDy(hang, v.id) ?? { chuong: [], mach: [], den: 0 }); }
  /** Những thứ phải thay ở mọi chương, mỗi thứ kể một lần. */
  gopThay() { const d = new Map(); this.dy.chuong.forEach((_, i) => { for (const t of this.lay(i).da_thay ?? []) if (!d.has(t.goc.toLowerCase())) d.set(t.goc.toLowerCase(), t); }); this.v.da_thay = d.size ? [...d.values()].slice(0, 12) : undefined; }
  doiDy(dy) { this.dy = dy; this.t = batDau(dy.chuong); this.capNhat(); }
  capNhat(them = {}) { this.v.chuong = { ...this.v.chuong, tong: this.dy.chuong.length, xong: this.v.chuong?.xong ?? 0, ...them }; }
  id(i) { return maChuong(this.v.id, this.dy.chuong[i].ma); }

  /** Chương thứ i như một v để viết, vẽ bằng đường của phim ngắn. Lưu ở viec.json trong thư mục chương.
   *  ngam: viết trước trong lúc chương khác đang vẽ, nên tiến độ giữ riêng, tới khi gọi c.hien() mới chuyển về phim. */
  lay(i, ngam = false) {
    const { h, v, dy } = this, x = dy.chuong[i], n = dy.chuong.length, sau = dy.chuong[i + 1], id = this.id(i), cu = docBen(h.d(id, 'viec.json')).du ?? {}, dau = Math.round(this.t[i] * FPS), that = this;
    const mon = [...x.mon], am = v.am_thanh && { giong: v.am_thanh.giong, tu_dong: v.am_thanh.tu_dong, mon: nhat(v.am_thanh.mon, mon) ?? {}, ...(noiAnh(v) ? { ngon_ngu: 'en' } : {}) };
    const c = { ...Object.fromEntries(GIU.filter((k) => cu[k] !== undefined).map((k) => [k, cu[k]])), id, cha: v.id, ten: x.ten, dai: x.dai, prompt: x.bang ?? x.viec /* chương của phim cover: bảng dựng đầy đủ */, boi_canh: x.noi, ...(x.noi_them?.length ? { boi_canh_them: x.noi_them } : {}), chuyen_canh: v.chuyen_canh, chat_luong: v.chat_luong, nhap_net: v.nhap_net, ti_le: v.ti_le, kieu_quay: v.kieu_quay, hieu_ung: v.hieu_ung, phu_de: v.phu_de, model: v.model, nhan_vat: x.nhan_vat, loi_thoai: x.thoai.map((k) => v.loi_thoai[k - 1]).filter(Boolean), rieng: cu.rieng || v.rieng ? { ...cu.rieng, ...v.rieng } : undefined /* cu.rieng: công thức mẫu mau_... chương đã dùng, bỏ đi thì chương bị coi là khác và phải vẽ lại */, am_thanh: am, tai_nguyen: nhat(v.tai_nguyen, mon), ve_lai: v.ve_lai };
    const an = (k, d) => Object.defineProperty(c, k, { enumerable: false, configurable: true, ...d }); let kin = ngam ? {} : null;
    for (const k of CHUYEN_VE) an(k, { get: () => (kin ? kin[k] : v[k]), set: (y) => { (kin ?? v)[k] = y; } });
    an('buoc', { get: () => (kin ?? v).buoc, set: (y) => { if (kin) { kin.buoc = y; that.baoSong(); } else v.buoc = `Chương ${i + 1} trên ${n}: ${/ghép video/.test(y) ? 'đang cất' : y}${that.cauVietTruoc()}`; } });
    an('khung', { get: () => (kin ? kin.khung ?? 0 : (v.khung ?? dau) - dau), set: (y) => { if (!kin) v.khung = dau + (y ?? 0); else if (that.song) { kin.khung = y ?? 0; that.baoSong(); } } }); an('so_kin', { get: () => kin });
    an('hien', { value: () => { const x = kin; if (!x) return; kin = null; c.khung = 0; for (const [k, y] of Object.entries(x)) c[k] = y; } }); an('thu', { value: i });
    an('tong', { get: () => Math.round(x.dai * FPS), set: () => {} });
    an('con_lai', { get: () => v.con_lai, set: (y) => { if (!kin) v.con_lai = y !== undefined ? Math.round(y + that.conSau(i)) : that.so?.ve.length ? Math.round(that.conSau(i - 1)) : undefined; } });
    const canh = (o, nua) => (o && o.vao !== 'cat' ? { kieu: o.vao, loai: loaiNoi(v, (nua ?? o).noi) } : null), ranh = { dau: i === 0, cuoi: !sau, vao: i ? canh(x) : null, ra: canh(sau) };
    an('ranh', { value: JSON.stringify(ranh) }); an('phim', { value: this }); an('san', { value: false, writable: true }); an('duyet', { value: false, writable: true });
    an('phan_dai', { get: () => phanDai(h, v, dy, i, that.song && { mu: i > 0 && !that.song.noi[i - 1], sua: !!c.yeu_cau && !c.sua_soi }) });
    return c;
  }

  /** Ghi các tệp nhỏ quyết định hình và tiếng của chương; đủ để biết chương vẽ rồi có còn dùng được không. */
  ghiTep(c) {
    const d = (t) => this.h.d(c.id, t), ghi = (t, x) => { if (x === undefined) return rmSync(d(t), { force: true }); const s = JSON.stringify(x); let cu = null; try { cu = readFileSync(d(t), 'utf8'); } catch { /* chưa có */ } if (cu !== s) writeFileSync(d(t), s); };
    mkdirSync(d(''), { recursive: true });
    ghi('chuong.json', { ma: c.id, ...JSON.parse(c.ranh) }); ghi('hieu_ung.json', { muc: c.hieu_ung }); ghi('am_thanh.json', c.am_thanh); ghi('tai_nguyen.json', c.tai_nguyen); ghi('tu_tao.json', c.rieng);
  }
  tepKem(c) { return [...Object.values(c.am_thanh?.mon ?? {}), ...Object.values(c.tai_nguyen ?? {}), ...c.loi_thoai].map((x) => x.tep).filter(Boolean); }
  async chuanBi(c) { this.ghiTep(c); for (const f of this.tepKem(c)) if (!existsSync(this.h.d(c.id, f))) { if (!existsSync(this.h.d(this.v.id, f))) throw new Error(`Phim thiếu tệp ${f} trong thư mục của nó.`); await noiTep(this.h.d(this.v.id, f), this.h.d(c.id, f)); } this.h.luu(c); }

  /** Bỏ mọi thứ trung gian của chương đã xong: chỉ còn cảnh, hình đã vẽ, số liệu và giọng đọc còn dùng. */
  don(c) {
    const d = this.h.d(c.id), dung = new Set(), xoa = (...t) => { try { rmSync(path.join(d, ...t), { recursive: true, force: true }); } catch { /* đang bị giữ */ } };
    try { for (const l of JSON.parse(readFileSync(path.join(d, 'ke_hoach.json'), 'utf8')).lop) if (l.tep) dung.add(path.posix.basename(l.tep)); } catch { return; }
    for (const f of readdirSync(d)) if (/^(xem_(thu|dai)\.png|xem_\w{6}|cu_\d\d\.png|tieng_phim\.wav|am_[a-z0-9]{6}\.wav|giong_\d+\.wav|dv_\w{6}\.npz|ha_\w{6}\.png|bia\.png|phim|khung\.txt|canh_goc\.py)$/.test(f)) xoa(f);
    if (existsSync(path.join(d, 'giong_doc'))) for (const f of readdirSync(path.join(d, 'giong_doc'))) if (!dung.has(f)) xoa('giong_doc', f);
  }

  /** Ước số giây còn lại sau chương i, theo những chương đã làm; chưa xong chương nào thì theo tốc độ của chương đang vẽ. */
  conSau(i) {
    const tong = (a) => a.reduce((x, y) => x + y, 0), { viet, ve, dai } = this.so, v = this.v, moi = viet.length ? tong(viet) / viet.length : this.nay?.giay_viet || (v.giay_viet ?? VIET) /* đang vẽ chương đầu thì theo giờ vừa viết chương đó */, dung = ve.length ? 0 : v.giay_dung ?? 0, giay = ve.length ? tong(ve) / tong(dai) : (v.giay_khung ?? 0) * FPS; let n = 0;
    for (let k = i + 1; k < this.dy.chuong.length; k++) { const a = this.da?.[k]?.viet ? 0 : moi, b = this.da?.[k]?.ve ? 0 : dung + giay * this.dy.chuong[k].dai; n += this.chong ? Math.max(a, b) : a + b; } // viết chương này trong lúc vẽ chương trước
    return n + this.dy.chuong.length * .4;
  }

  /** Chương vẽ rồi ở bản khác của cùng phim (bản trước khi sửa, bản nháp cũ) -> thư mục. */
  async timSan() {
    const m = new Map(), nghi = nhipNghi();
    for (const x of caNhom(this.h, this.v)) if (x.chuong && x !== this.v) for (const c of docDy(this.h, x.id)?.chuong ?? []) { await nghi(); const d = this.h.d(maChuong(x.id, c.ma)); try { const y = JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8')); if (y.ve_xong && y.hau_xong && coPhim(path.join(d, 'phim.mp4'))) m.set(y.ve_xong, { d, ma_hoa: y.ma_hoa, giay_lam: y.giay_lam }); } catch { /* chưa vẽ */ } }
    return m;
  }
  async laySan(c, dau) {
    const s = this.san?.get(dau); if (!s || !coPhim(path.join(s.d, 'phim.mp4'))) return false; const d = this.h.d(c.id);
    try {
      await noiTep(path.join(s.d, 'phim.mp4'), path.join(d, 'phim.mp4'));
      for (const f of readdirSync(s.d)) if (/^(phan_canh(_tho)?\.json|ke_hoach\.json|cuoi\.jpg|cu_\d\d\.jpg)$/.test(f)) await chepTep(path.join(s.d, f), path.join(d, f));
      if (existsSync(path.join(s.d, 'giong_doc'))) { mkdirSync(path.join(d, 'giong_doc'), { recursive: true }); for (const f of readdirSync(path.join(s.d, 'giong_doc'))) if (!existsSync(path.join(d, 'giong_doc', f))) await noiTep(path.join(s.d, 'giong_doc', f), path.join(d, 'giong_doc', f)); }
    } catch (e) { rmSync(path.join(d, 'phim.mp4'), { force: true }); console.error('Không dùng lại được chương đã vẽ:', e.message); return false; }
    Object.assign(c, { ma_hoa: s.ma_hoa, giay_lam: s.giay_lam, co_cu: true, cu_luc: Date.now(), san: true }); return true;
  }

  /** Chương vừa vẽ xong: ảnh từng cú, khung cuối cho chương sau nối, rồi dọn và cất. */
  async xongChuong(c, lan, laSan) {
    const h = this.h, phim = h.d(c.id, 'phim.mp4');
    if (!laSan) {
      const x = h.ghiPhanCanh(c), anh = async (t, f) => (await h.chayCho(lan, timFfmpeg(), lenhMotKhung(phim, t, h.d(c.id, f), 480), { hanGiay: 60 })).ma === 0;
      for (const f of readdirSync(h.d(c.id))) if (/^cu_\d\d\.jpg$/.test(f)) rmSync(h.d(c.id, f), { force: true });
      for (const [k, q] of (x?.cu ?? []).slice(0, 99).entries()) if (!(await anh(q.anh, `cu_${String(k + 1).padStart(2, '0')}.jpg`))) break;
      await anh(giayCuoi(c), 'cuoi.jpg'); c.ma_hoa = c.may === 'NHANH' ? c.do_ve?.ma_hoa : 'blender';
    }
    c.cu_luc = Date.now(); this.don(c); await chacDan(phim, h.d(c.id, 'canh.py'), h.d(c.id, 'ke_hoach.json')); c.hau_xong = true; await h.luu(c);
  }

  /* ── Viết chương sau trong lúc vẽ chương trước ── */

  /** Ảnh xem thử của Claude dựng thêm một cảnh nữa cạnh cảnh đang vẽ: máy ít bộ nhớ, hoặc dưới 16 GB mà vẽ lớn hơn 1080p, thì làm lần lượt như cũ. */
  duocVietTruoc(rong, cao) { return process.env.NTV_VIET_TRUOC !== '0' && KHOA.chung && (KHOA.gb >= 15 || rong * cao <= 1920 * 1080); }
  cauVietTruoc() { const p = this.h.dang?.v === this.v && this.h.dang.phu; return p && !p.xong && this.v.trang_thai === 'render' ? `. Claude đang viết chương ${p.k + 1}` : ''; }

  /** Vẽ riêng khung cuối của chương đã dựng cảnh, để chương sau nối cho khớp. Không được thì trả về false. */
  async khungCuoi(c, lan, canh, [rong, cao]) {
    const { h } = this, dung = new AbortController(), t = lan.t = { huy: () => dung.abort() }, r = 2 * Math.round(Math.min(480, rong) / 2), tam = h.d(c.id, 'cuoi_%02d.png'), anh = h.d(c.id, 'cuoi_01.png'), ra = h.d(c.id, 'cuoi.jpg');
    try {
      rmSync(ra, { force: true }); await veNhanh({ thuMucCanh: canh.thuMuc, tepRa: tam, rong: r, cao: 2 * Math.round(r * cao / rong / 2), anhTai: [Math.max(0, Math.round(giayCuoi(c) * FPS))], ffmpeg: timFfmpeg(), tinHieu: dung.signal });
      if (lan.t === t) lan.t = null; await h.chayCho(lan, timFfmpeg(), lenhMotKhung(anh, 0, ra, 480), { hanGiay: 60 }); if (!coPhim(ra)) throw new Error('không ghi được khung cuối'); return true;
    } catch (e) { if (lan.huy || h.tatHan) throw new Error('Đã hủy'); console.error('Chưa viết trước được chương sau:', e.message); return false; } finally { if (lan.t === t) lan.t = null; rmSync(anh, { force: true }); }
  }

  /** Chương c dựng cảnh xong, sắp vẽ từng khung: vẽ riêng khung cuối để chương sau nối cho khớp, rồi cho Claude viết chương sau luôn. */
  async vietTruoc(c, lan, canh, co) {
    if (this.song) return this.moKhoi(c, lan, canh, co);
    if (lan.phu || !this.duocVietTruoc(...co)) return; const { h } = this, i = c.thu, n = this.dy.chuong.length; let k = i + 1;
    while (k < n && this.da[k].ve) k++; if (k >= n || this.da[k].viet) return;
    if (k === i + 1 && !await this.khungCuoi(c, lan, canh, co)) return;
    const s = this.lay(k, true), p = lan.phu = { k, c: s, lan: { huy: false, t: null }, xong: false };
    p.hua = (async () => { canTrong(1, [h.goc], 'làm phim', 'bấm Làm lại'); await this.chuanBi(s); await h.vietCanh(s, p.lan, s.loi_canh?.cau); await h.luu(s); this.da[k].viet = true; })().then(() => null, (e) => e).finally(() => { p.xong = true; }); // lỗi để dành tới lượt của chương đó
  }
  /** Tới lượt chương đang được viết trước: cho hiện tiến độ của nó, chờ viết xong. */
  async nhanVietTruoc(lan) {
    const p = lan.phu, { h, v } = this; if (!p.xong) { p.c.hien(); h.luu(v); } const e = await p.hua; p.c.hien(); lan.phu = undefined;
    if (lan.huy || h.tatHan) throw new Error('Đã hủy'); if (e) { h.luu(p.c); throw e; }
  }


  /* ── Viết nhiều chương cùng lúc: khối nào sẵn sàng thì mở, vẽ thì từng chương một ── */

  luongMay() { return KHOA.chung ? luongTheoRam(KHOA.gb, this.h.coHinh(this.v).reduce((a, b) => a * b)) : 1; }
  loiChuong(e, i) { return Object.assign(e, { message: ['dang_nhap', 'het_luot', 'mang', 'model', 'chua_cai'].includes(e.maLoi) ? e.message : `Chương ${i + 1} (${this.dy.chuong[i].ten}): ${e.message}` }); }

  /** s.noi[i]: chương i đã đủ để chương sau trong khối nối vào. s.viet: số suất viết đang dùng. s.chay: chương đang làm -> { c, lan, pha, giu }. */
  async chaySong(lan, chiBang, xong) {
    const { h, v } = this, ds = this.dy.chuong, n = ds.length, dau = ds.map((_, i) => dauKhoi(ds, i)), da = this.da;
    await this.lapVai(lan); lan.con = new Set();
    const s = this.song = { so: this.luong, tt: xong.map((x) => (x ? 'xong' : 'cho')), noi: [...xong], viet: 0, choViet: [], ve: Promise.resolve(), soVe: 0, loi: null, chay: new Map(), xong, chiBang, lan, hen: null, thieuRam: false };
    const daiNoi = (i) => { let t = 0; for (let k = i; k < n && (k === i || !dau[k]); k++) t += !xong[k] && !da[k].viet; return t; };
    const san = () => ds.map((_, i) => i).filter((i) => s.tt[i] === 'cho' && (da[i].viet || dau[i] || s.noi[i - 1]));
    const mo = (i, giu) => {
      const c = this.lay(i, true), l = { huy: false, t: null }, x = { c, lan: l, pha: giu ? 'viet' : 'cho_ve', giu, luc: Date.now(), ve: 0 }, daViet = !!c.canh_xong; s.tt[i] = 'chay'; s.chay.set(i, x); lan.con.add(l);
      (async () => {
        canTrong(1, [h.goc], 'làm phim', 'bấm Làm lại'); await this.chuanBi(c); c.duyet = chiBang; await h.lamMot(c, l);
        if (chiBang) { c.bang_xong = h.dauVe(c); await this.anhNho(c, l); this.don(c); } this.xongSoi(c); await h.luu(c);
      })().then(() => {
        for (const k of CHUYEN_VE) if (k !== 'trang_thai' && (k === 'nhac_ve' || c.so_kin?.[k] !== undefined)) v[k] = c.so_kin?.[k];
        if (!daViet && c.giay_viet) this.so.viet.push(c.giay_viet); if (!c.san) { this.so.ve.push(Math.max(1, x.ve)); this.so.dai.push(c.dai); }
        xong[i] = s.noi[i] = true; s.tt[i] = 'xong'; da[i] = { viet: true, ve: true }; this.gopThay();
      }).catch((e) => {
        const huy = lan.huy || h.tatHan; if (!huy && this.traSoi(c, e)) { s.tt[i] = 'cho'; da[i].viet = true; return; }
        s.tt[i] = 'hong'; if (!huy) console.error(`Chương ${i + 1} dừng:`, e.message); if (!s.loi) Object.assign(s, { loi: e, loiO: i }); try { h.luu(c); } catch { /* phim đang bị xóa */ } // giữ phiên Claude để làm tiếp đúng chỗ
      }).finally(() => { s.chay.delete(i); lan.con.delete(l); this.thaSuat(x); try { this.uocCon(); this.baoSong(); h.luu(v); } catch (e) { console.error('Chưa ghi được tiến độ:', e.message); } s.bom(); });
    };
    let het; const xongHet = new Promise((r) => { het = r; });
    s.bom = () => {
      clearTimeout(s.hen); s.thieuRam = false;
      try {
        while (!s.loi && !lan.huy && !h.tatHan) {
          const ds_ = san(), ve = ds_.find((i) => da[i].viet); if (ve !== undefined && !s.soVe && ![...s.chay.values()].some((x) => x.pha === 'cho_ve')) { mo(ve, false); continue; } // đã viết, chỉ còn vẽ: từng chương một
          const viet = ds_.filter((i) => !da[i].viet); if (!viet.length || s.viet >= s.so) break;
          if (s.viet > 0 && !duRam([...s.chay.values()].filter((x) => x.giu && Date.now() - x.luc < 60000).length)) { s.thieuRam = !duRam(); s.hen = setTimeout(s.bom, 5000); break; } // máy đang đầy bộ nhớ: thôi mở thêm, chờ chương khác xong hoặc bộ nhớ trống lại
          s.viet++; mo(viet.reduce((a, b) => (daiNoi(b) > daiNoi(a) ? b : a)), true); // khối còn dài nhất trước, vì nó quyết định lúc xong cả phim
        }
        this.baoSong();
      } catch (e) { s.loi ??= e; }
      if (!s.chay.size) { clearTimeout(s.hen); het(); }
    };
    this.uocCon(); s.bom(); await xongHet; this.song = null; lan.con = undefined; this.capNhat({ dang: undefined, xong: xong.filter(Boolean).length });
    if (lan.huy || h.tatHan) throw new Error('Đã hủy');
    if (s.loi) { if (s.loiO !== undefined) this.capNhat({ nay: s.loiO + 1, ten: ds[s.loiO].ten }); throw s.loiO === undefined ? s.loi : this.loiChuong(s.loi, s.loiO); }
  }
  thaSuat(x) { const s = this.song; if (!x.giu || !s) return; x.giu = false; const k = s.choViet.shift(); if (k) k(); else s.viet--; }
  /** Một lượt Claude viết hoặc sửa cảnh: mỗi lúc không quá s.so lượt. Chương phải sửa cảnh lỗi thì được suất trước chương mới. */
  async luotViet(c, lan, f) {
    const s = this.song, x = s.chay.get(c.thu); if (!x.giu) { if (s.viet < s.so) s.viet++; else await new Promise((r) => s.choViet.push(r)); x.giu = true; }
    try { if (lan.huy || this.h.tatHan) throw new Error('Đã hủy'); Object.assign(x, { pha: 'viet', luc: Date.now() }); this.uocCon(); this.baoSong(); const r = await f(); x.pha = 'cho_ve'; this.thaSuat(x); this.baoSong(); s.bom(); return r; } catch (e) { x.pha = 'cho_ve'; throw e; } // hỏng (hết lượt, mất mạng): giữ suất tới khi chaySong ghi lỗi xong, kẻo mở thêm chương mới chỉ để hỏng tiếp
  }
  /** Dựng cảnh và vẽ: từng chương một, ai xong trước vẽ trước. */
  async luotVe(c, lan, f) {
    const s = this.song, x = s.chay.get(c.thu), truoc = s.ve; let tha; s.ve = new Promise((r) => { tha = r; }); s.soVe++;
    try { await truoc; if (lan.huy || this.h.tatHan) throw new Error('Đã hủy'); const t0 = Date.now(); x.pha = 've'; this.da[c.thu].viet = true; this.uocCon(); this.baoSong(); try { return await f(); } finally { x.ve += (Date.now() - t0) / 1000; } } finally { x.pha = 'xong_ve'; s.soVe--; tha(); }
  }
  /** Chương c vừa dựng cảnh xong: có khung cuối thì chương sau trong khối được viết ngay, không chờ vẽ hết chương này. */
  async moKhoi(c, lan, canh, co) { const s = this.song, k = c.thu + 1, ds = this.dy.chuong; if (k < ds.length && s.tt[k] === 'cho' && !this.da[k].viet && !dauKhoi(ds, k) && await this.khungCuoi(c, lan, canh, co)) { s.noi[c.thu] = true; s.bom(); } }

  /** Tiến độ cả phim từ các chương đang làm. */
  baoSong() {
    const s = this.song, { v, h } = this; if (!s || s.lan.huy || h.tatHan || !s.chay.size) return; const n = this.dy.chuong.length, chay = [...s.chay].sort((a, b) => a[0] - b[0]), viet = chay.filter(([, x]) => x.pha === 'viet'), ve = chay.find(([, x]) => x.pha === 've') ?? chay.find(([, x]) => x.pha !== 'viet'), nay = viet[0] ?? ve, doi = (b) => (/ghép video/.test(b ?? '') ? 'đang cất' : b);
    v.trang_thai = viet.length ? 'claude' : 'render'; const chuVe = ve && `chương ${ve[0] + 1}`;
    v.buoc = [s.loiO !== undefined && `Chương ${s.loiO + 1} gặp lỗi, app làm nốt phần đang dở rồi dừng`, viet.length ? `Claude đang viết chương ${keSo(viet.map(([i]) => i + 1))}${ve ? `, app đang vẽ ${chuVe}` : ''}` : `Chương ${ve[0] + 1} trên ${n}: ${doi(ve[1].c.buoc) ?? 'Đang chuẩn bị vẽ'}`, s.thieuRam && 'Máy đang đầy bộ nhớ nên tạm chưa mở thêm chương'].filter(Boolean).join('. ');
    v.khung = s.chiBang ? 0 : Math.round(chay.reduce((t, [i, x]) => t + (s.tt[i] === 'chay' && x.pha !== 'viet' ? Math.min(this.dy.chuong[i].dai * FPS, x.c.khung) : 0), this.dy.chuong.reduce((t, c, i) => t + (s.xong[i] ? c.dai * FPS : 0), 0)));
    if (s.het) v.con_lai = Math.max(1, Math.round((s.het - Date.now()) / 1000));
    this.capNhat({ xong: s.xong.filter(Boolean).length, nay: nay[0] + 1, ten: this.dy.chuong[nay[0]].ten, dang: chay.map(([i, x]) => ({ so: i + 1, ten: this.dy.chuong[i].ten, viet: x.pha === 'viet', buoc: doi(x.c.buoc) ?? '' })) });
  }
  /** Ước lại lúc xong, mỗi khi một chương bắt đầu hay xong một chặng. */
  uocCon() {
    const s = this.song; if (!s) return; const tong = (a) => a.reduce((x, y) => x + y, 0), { viet, ve, dai } = this.so, moi = viet.length ? tong(viet) / viet.length : this.v.giay_viet ?? VIET, giay = ve.length ? tong(ve) / tong(dai) : (this.v.giay_khung ?? .05) * FPS, nay = Date.now();
    const khoi = chiaKhoi(this.dy.chuong).map((k) => k.filter((i) => !s.xong[i]).map((i) => { const x = s.chay.get(i); return { viet: x?.pha === 'viet' ? Math.max(20, moi - (nay - x.luc) / 1000) : this.da[i].viet || (x && x.pha !== 'viet') ? 0 : moi, ve: s.chiBang ? 5 : giay * this.dy.chuong[i].dai }; })).filter((k) => k.length);
    s.het = nay + (uocSong(khoi, s.so) + (this.dy.can_soi ? 60 : 0) + this.dy.chuong.length * .4) * 1000;
  }

  /* ── Bảng chung trước khi chia việc, lượt soi sau khi mọi chương đã viết ── */

  laCover() { return this.dy.chuong.some((c) => c.bang); } // phim cover: bảng dựng của mẫu đã ghi đủ màu, lời, động tác
  async lapVai(lan) {
    const { h, v } = this, dy = this.dy; if (this.laCover()) return;
    if (!dy.vai || [...dsVai(dy.chuong).keys()].some((m) => !dy.vai.vai.some((x) => x.ma === m))) {
      const canh = (i) => { try { return readFileSync(h.d(this.id(i), 'canh.py'), 'utf8'); } catch { return null; } };
      const r = await this.hoi(lan, (q) => nhacVai(v, dy, { ten: (m) => tenCua(m, v), canh, ...q }), (x) => docVai(x, dy.chuong), 'Claude đang chốt màu, giọng, cách xưng hô của từng nhân vật');
      for (const [i, k] of r.ket) if (!dy.chuong[i].ket) dy.chuong[i].ket = k; dy.vai = { vai: r.vai, chung: r.chung };
    }
    dy.can_soi = v.yeu_cau ? false : dy.can_soi ?? true; await luuDy(h, v.id, dy); // chỉ soi phim viết mới, lần sửa thì chỉ động tới chỗ người dùng xin
  }
  /** Mọi chương đã viết: máy đối chiếu màu với bảng chung, Claude đọc liền cả phim tìm chỗ lặp, chỗ trái nhau. Trả về true khi có chương phải sửa. Soi không được thì phim vẫn ra. */
  async soi(lan) {
    const { h, v } = this, dy = this.dy; if (!dy.can_soi || !dy.vai) return false; const ten = (m) => tenCua(m, v), sua = new Map();
    const ds = dy.chuong.map((c, i) => { const p = h.docPhanCanh(this.id(i)); return { ten: c.ten, noi: c.noi, cu: (p?.cu ?? []).map((x) => gon(x.ke || [x.co, ...(x.ai ?? [])].filter(Boolean).join(', '), 200)), loi: (p?.loi ?? []).filter((l) => l.chu) }; });
    dy.chuong.forEach((c, i) => { try { const l = lechVai(dy.vai, c, readFileSync(h.d(this.id(i), 'canh.py'), 'utf8')); if (l.length) sua.set(i, l.map((x) => x.cau).join(' ')); } catch { /* không đọc được thì để Claude soi */ } });
    try { for (const [i, yc] of await this.hoi(lan, (q) => nhacSoi(dy.vai, ds, { ten, ...q }), (x) => docSoi(x, ds.length), 'Claude đang soi lại cả phim tìm chỗ lặp, chỗ trái nhau')) sua.set(i, [sua.get(i), yc].filter(Boolean).join(' ')); }
    catch (e) { if (lan.huy || h.tatHan) throw e; console.error('Chưa soi được cả phim:', e.message); this.nhacSoi = `App chưa soi lại được chỗ lặp giữa các chương. Xem phim thấy chỗ nào lặp thì bấm Sửa phim.`; }
    for (const [i, yc] of sua) {
      console.log(`Soi phim: sửa chương ${i + 1}: ${yc}`); const c = this.lay(i), canh = h.d(c.id, 'canh.py'); copyFileSync(canh, h.d(c.id, 'canh_truoc_soi.py'));
      Object.assign(c, { sua_soi: { ghi_chu: c.ghi_chu, da_thay: c.da_thay }, yeu_cau: `${yc} Giữ nguyên mọi thứ khác: nhân vật, số giây, chỗ nối với chương trước và chương sau.`, tu: undefined, den: undefined, dai_cu: undefined, loi_canh: undefined, canh_xong: false, hau_xong: undefined, da_hoi_am: undefined, dau_goc: h.dauVanTay(canh) }); await h.luu(c);
    }
    dy.can_soi = false; await luuDy(h, v.id, dy); this.capNhat({ luc: Date.now() }); h.luu(v); return sua.size > 0;
  }
  /** Chương app tự xin sửa sau lượt soi mà Claude sửa không được: về đúng bản trước, không để hỏng phim đang lành. */
  traSoi(c, e) {
    if (!c.sua_soi) return false; const cu = this.h.d(c.id, 'canh_truoc_soi.py'); if (!existsSync(cu)) return false; console.error(`Chưa sửa được chương ${c.thu + 1} sau lượt soi, giữ bản trước:`, e.message);
    copyFileSync(cu, this.h.d(c.id, 'canh.py')); Object.assign(c, c.sua_soi, { canh_xong: true, loi_canh: undefined }); this.xongSoi(c); this.h.luu(c); return true;
  }
  xongSoi(c) { if (!c.sua_soi) return; c.sua_soi = undefined; c.yeu_cau = undefined; c.dau_goc = undefined; rmSync(this.h.d(c.id, 'canh_truoc_soi.py'), { force: true }); this.h.luu(c); }

  /* ── Hỏi Claude về dàn ý ── */
  async hoi(lan, nhac, doc, buoc) {
    const { h, v } = this, c = h.timClaude(); if (!c) throw Object.assign(new Error('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.'), { maLoi: 'chua_cai' });
    Object.assign(v, { trang_thai: 'claude', buoc, con_lai: undefined }); h.luu(v);
    await h.hoiHelp(c, lan); let loi = null, cu = '';
    const goc = v.model === 'tu_dong' ? 'claude-opus-5-6' : v.model ?? 'mac_dinh', ds = v.model === 'tu_dong' ? [goc, 'claude-opus-5-5', 'mac_dinh'] : [goc];
    for (let lanThu = 0, m = 0, dut = 0; lanThu < 3;) {
      const ngu0 = lanNgu();
      let kq = null, mang = false, ts; try { ts = thamSoGoiY({ help: h.help, model: ds[m] }); } catch (e) { h.help = null; throw Object.assign(e, { maLoi: 'chua_cai' }); }
      const r = await h.chayCho(lan, c.lenh, [...c.truoc, ...ts], { cwd: PHIM3D, env: envClaude(), vao: nhac({ loi, cu }), hanGiay: 1800, dong: (d, tu) => { const e = tu === 'ra' && docSuKien(d); if (e?.model) v.model_that = e.model; if (e?.ketQua) kq = e.ketQua; if (e && !lan.huy) { if (e.goiLai) { v.buoc = e.buoc; mang = true; } else if (mang) { v.buoc = buoc; mang = false; } } } }); // mất mạng, hết lượt gọi thì nói ra, nối lại thì về câu cũ
      if (kq?.loi && khongCoModel(kq.chu) && m < ds.length - 1) { m++; continue; }
      if (dut < 3 && lanNgu() !== ngu0 && dutNgang({ kq, r })) { dut++; await new Promise((x) => setTimeout(x, 5000)); if (lan.huy || h.tatHan) throw new Error('Đã hủy'); continue; } // máy ngủ giữa chừng nên đứt mạng
      if (!kq || kq.loi || r.ma !== 0) { const chu = kq?.chu || r.loi || r.duoi.filter((d) => !d.startsWith('{')).slice(-3).join(' '); throw Object.assign(new Error(r.hetGio ? 'Claude lập dàn ý quá nửa giờ chưa xong nên app đã dừng. Bấm Làm lại để thử lại.' : giaiThichLoi(chu)), { maLoi: maLoi(chu), kyThuat: chu || 'không rõ lý do' }); }
      try { return doc(kq.chu); } catch (e) { if (!(e instanceof SaiDanY)) throw e; loi = e.message; cu = kq.chu; lanThu++; console.error('Dàn ý chưa dùng được:', loi); v.buoc = `${buoc}, đang chỉnh lại`; }
    }
    throw Object.assign(new Error(`Claude lập dàn ý ba lần đều chưa dùng được: ${loi} Bấm Làm lại, hoặc kể rõ hơn câu chuyện.`), { maLoi: 'canh' });
  }

  /** Lập dàn ý từng khúc, khúc nào xong cất khúc đó. */
  async lapDanY(lan) {
    const v = this.v, nhieu = Math.max(1, Math.ceil(v.dai / KHUC)), moc = Array.from({ length: nhieu + 1 }, (_, i) => Math.round(v.dai * i / nhieu));
    while (this.dy.den < v.dai) {
      const k = Math.max(0, moc.findLastIndex((m) => m <= this.dy.den)), [tu, den] = [this.dy.den, moc[k + 1]];
      const r = await this.hoi(lan, (q) => nhacDanY(v, { tu, den, dy: this.dy, khuc: k + 1, nhieu, song: this.luong > 1, ...q }), (s) => docDanY(s, v, den - tu, this.dy.chuong.length), nhieu > 1 ? `Claude đang lập dàn ý, phần ${k + 1} trên ${nhieu}` : 'Claude đang lập dàn ý cả phim');
      const ds = [...this.dy.chuong]; for (const c of r.chuong) ds.push({ ma: ds.length + 1, ...c });
      if (den === v.dai) lapThieu(ds, v);
      const mach = phanKe(v, tu, den) ? [...this.dy.mach, r.mach[0] ?? r.chuong.map((c) => c.ten).join(', ')] : this.dy.mach.length ? this.dy.mach : r.mach; // gửi từng phần thì mạch cũng gom dần
      this.doiDy({ mach, chuong: ds, den }); await luuDy(this.h, v.id, this.dy); this.capNhat({ luc: Date.now() }); this.h.luu(v);
    }
  }

  /** Lần sửa đang chờ: tìm chương phải làm lại, đánh dấu rồi mới viết. */
  async apSua(lan) {
    const { h, v } = this, s = v.sua_dai; if (!s) return;
    if (this.dy.da_sua !== s.khoa) {
      let sua = new Map(), dy = { ...this.dy, chuong: this.dy.chuong.map((c) => ({ ...c })) };
      if (s.chuong) { const c = dy.chuong.find((x) => x.ma === s.chuong), cu = c.dai; if (s.dai_chuong) c.dai = s.dai_chuong; ghiSua(c, v.yeu_cau); sua.set(c.ma, { yeu_cau: v.yeu_cau, ...(cu !== c.dai ? { dai_cu: cu } : {}) }); dy.den = v.dai; }
      else if (v.den && v.dai === this.dy.den) dy.chuong.forEach((c, i) => { const a = Math.max(0, v.tu - this.t[i]), b = Math.min(c.dai, v.den - this.t[i]); if (b - a > .05) ghiSua(c, v.yeu_cau, a > 0 || b < c.dai ? `giây ${+a.toFixed(1)} đến ${+b.toFixed(1)}: ` : ''); if (b - a > .05) sua.set(c.ma, { yeu_cau: v.yeu_cau, ...(a > 0 || b < c.dai ? { tu: +a.toFixed(2), den: +b.toFixed(2) } : {}) }); });
      else ({ dy, sua } = await this.hoi(lan, (q) => nhacSuaDanY(v, dy, q), (x) => docSuaDanY(x, v, dy), 'Claude đang tìm những chương cần sửa'));
      dy.vai = undefined; this.doiDy(dy); // bảng chung lập lại theo yêu cầu mới, khi có nhiều chương phải viết
      dy.chuong.forEach((x, i) => { const q = sua.get(x.ma); if (!q || !existsSync(h.d(this.id(i), 'canh.py'))) return; const c = this.lay(i); Object.assign(c, { yeu_cau: undefined, dai_cu: undefined, tu: undefined, den: undefined, loi_canh: undefined, ...q, canh_nguyen: v.canh_nguyen, canh_xong: false, hau_xong: undefined, da_hoi_am: undefined, dau_goc: h.dauVanTay(h.d(c.id, 'canh.py')) }); h.luu(c); });
      const con = new Set(dy.chuong.map((c) => `chuong_${so4(c.ma)}`)); for (const f of readdirSync(h.d(v.id))) if (/^chuong_\d{4}$/.test(f) && !con.has(f)) rmSync(h.d(v.id, f), { recursive: true, force: true });
      dy.da_sua = s.khoa; await luuDy(h, v.id, dy);
    }
    v.sua_dai = undefined; this.capNhat({ luc: Date.now() }); h.luu(v);
  }

  /** Như dauCanh, đọc dần: phim vài trăm chương trên ổ quay mất mấy giây. Hai hàm phải ra cùng một dấu. */
  async dauCanhDan() { const b = createHash('sha256'); for (let i = 0; i < this.dy.chuong.length; i++) b.update(`${this.dy.chuong[i].ma} ${await this.h.dauVanTayDan(this.h.d(this.id(i), 'canh.py'))}\n`); return b.digest('hex'); }
  dauCanh() { const b = createHash('sha256'); for (let i = 0; i < this.dy.chuong.length; i++) b.update(`${this.dy.chuong[i].ma} ${this.h.dauVanTay(this.h.d(this.id(i), 'canh.py'))}\n`); return b.digest('hex'); }

  async lam(lan) {
    const { h, v } = this; this.luong = Math.min(soLuong(), this.luongMay()); Object.assign(v, { khung: 0, tong: v.dai * FPS, con_lai: undefined }); this.so = { viet: [], ve: [], dai: [] }; this.capNhat({ dang: undefined });
    await this.apSua(lan); await this.lapDanY(lan); this.san = await this.timSan();
    const n = this.dy.chuong.length, duyet = v.duyet && v.da_duyet !== await this.dauCanhDan(); this.da = this.dy.chuong.map(() => ({}));
    try {
      if (duyet) { await this.chayQua(lan, true); if (await this.soi(lan)) await this.chayQua(lan, true); this.gopPhanCanh(); v.khung = undefined; return 'duyet'; }
      await this.chayQua(lan, false); if (await this.soi(lan)) await this.chayQua(lan, false); v.khung = v.tong; this.capNhat({ xong: n, nay: undefined, ten: undefined });
      this.gopPhanCanh(); await this.ghepTieng(lan); if (this.nhacSoi) v.nhac_am = [v.nhac_am, this.nhacSoi].filter(Boolean).join(' '); await this.ghepHet(lan);
    } finally { if (lan.phu) { lan.phu.lan.huy = true; lan.phu.lan.t?.huy(); await lan.phu.hua; lan.phu = undefined; } const tb = (a) => Math.round(a.reduce((x, y) => x + y, 0) / a.length); if (this.so.viet.length) v.giay_viet = tb(this.so.viet); }
  }

  /** Đi qua mọi chương: chương nào xong rồi thì bỏ qua. chiBang: mới viết và vẽ ảnh từng cú, chưa vẽ phim. */
  async chayQua(lan, chiBang) {
    this.chong = !chiBang && coNhanh() && this.duocVietTruoc(...coHinh(this.v));
    const { h, v } = this, n = this.dy.chuong.length, xong = [], nghi = nhipNghi();
    for (let i = 0; i < n; i++) { await nghi(); const c = this.lay(i); this.ghiTep(c); xong.push(!!c.canh_xong && (chiBang ? c.bang_xong === h.dauVe(c) && existsSync(h.d(c.id, 'phan_canh.json')) : !!c.hau_xong && c.ve_xong === h.dauVe(c) && coPhim(h.d(c.id, 'phim.mp4')))); this.da[i] = { viet: !!c.canh_xong, ve: xong[i] };
      if (xong[i] && !chiBang && c.giay_lam) { this.so.ve.push(c.giay_lam); this.so.dai.push(c.dai); if (c.giay_viet) this.so.viet.push(c.giay_viet); } // làm tiếp: đã có số đo của những chương trước
      if (!chiBang && c.ve_xong !== h.dauVe(c)) rmSync(h.d(c.id, 'phim.mp4'), { force: true }); } // hình lấy từ bản trước mà nay phải vẽ lại
    const con = chiaKhoi(this.dy.chuong).filter((k) => k.some((i) => !this.da[i].viet)).length; if (this.luong > 1 && con > 1) return this.chaySong(lan, chiBang, xong);
    for (let i = 0; i < n; i++) {
      this.capNhat({ xong: xong.filter(Boolean).length, nay: i + 1, ten: this.dy.chuong[i].ten }); if (xong[i]) continue; h.luu(v);
      const truoc = lan.phu?.k === i, c = truoc ? lan.phu.c : this.lay(i), daViet = !!c.canh_xong && !truoc; let t0 = Date.now(), viet0 = 0; if (!truoc) { canTrong(1, [h.goc], 'làm phim', 'bấm Làm lại'); await this.chuanBi(c); } c.duyet = chiBang; this.nay = c;
      try { if (truoc) { await this.nhanVietTruoc(lan); viet0 = c.giay_viet ?? 0; t0 = Date.now(); } await h.lamMot(c, lan); } catch (e) { if (lan.huy || h.tatHan) throw e; if (this.traSoi(c, e)) { i--; continue; } h.luu(c); throw this.loiChuong(e, i); }
      this.xongSoi(c);
      if (chiBang) { c.bang_xong = h.dauVe(c); await this.anhNho(c, lan); this.don(c); h.luu(c); }
      const viet = daViet ? 0 : c.giay_viet ?? 0; if (viet) this.so.viet.push(viet); if (!c.san) { this.so.ve.push(Math.max(1, (Date.now() - t0) / 1000 - (viet - viet0))); this.so.dai.push(c.dai); }
      this.gopThay(); xong[i] = true; this.da[i] = { viet: true, ve: true }; v.khung = chiBang ? 0 : Math.round((this.t[i] + c.dai) * FPS); h.luu(v);
    }
  }
  /** Ảnh phân cảnh PNG của phim ngắn -> JPG nhỏ, vì phim dài có hàng trăm cú. */
  async anhNho(c, lan) { for (const f of readdirSync(this.h.d(c.id))) if (/^cu_\d\d\.png$/.test(f)) { await this.h.chayCho(lan, timFfmpeg(), lenhMotKhung(this.h.d(c.id, f), 0, this.h.d(c.id, f.replace('png', 'jpg')), 480), { hanGiay: 60 }); } }

  /** Bảng phân cảnh, lời thoại của mọi chương gộp lại theo giờ cả phim. */
  gopPhanCanh() {
    const cu = [], loi = [], n = this.dy.chuong.length; let bia = this.v.dai / 2;
    for (const [i, x] of this.dy.chuong.entries()) { const p = this.h.docPhanCanh(this.id(i)), T = this.t[i], doi = (o) => ({ ...o, tu: +(o.tu + T).toFixed(3), den: +(o.den + T).toFixed(3) }); if (!p) continue; if (i === n >> 1 && p.bia >= 0) bia = p.bia + T; p.cu.forEach((c, k) => cu.push({ ...doi(c), anh: +(c.anh + T).toFixed(3), chuong: x.ma, so: k + 1 })); loi.push(...p.loi.map(doi)); }
    writeFileSync(this.h.d(this.v.id, 'phan_canh.json'), JSON.stringify({ cu, loi, bia })); if (cu.length) Object.assign(this.v, { co_cu: true, cu_luc: Date.now() });
  }

  /** Một rãnh tiếng cho cả phim, trộn lần lượt từng chương. Kế hoạch âm không đổi thì dùng lại. */
  async ghepTieng(lan) {
    const { h, v } = this, nhac = nhacCo(v), ds = this.dy.chuong.map((x, i) => ({ thu_muc: h.d(this.id(i)), khung: Math.round(x.dai * FPS), cat: i > 0 && x.vao === 'cat', nhac: x.nhac ? nhac.get(x.nhac) ?? null : null }));
    const dau = createHash('sha256').update(JSON.stringify(ds.map((c, i) => [this.dy.chuong[i].dai, c.cat, c.nhac, h.dauVanTay(path.join(c.thu_muc, 'ke_hoach.json'))]))).digest('hex'), ra = h.d(v.id, 'tieng.m4a'), tam = h.d(v.id, 'tieng_tam.m4a'), viec = h.d(v.id, 'tieng_viec.json');
    if (v.tieng_xong === dau && (!v.co_tieng || coPhim(ra))) return;
    Object.assign(v, { trang_thai: 'render', buoc: 'Đang trộn tiếng cả phim', con_lai: undefined, tieng_xong: undefined }); h.luu(v); writeFileSync(viec, JSON.stringify({ goc: h.d(v.id), chuong: ds })); let kq = null, loi = null;
    try {
      const r = await h.chayCho(lan, pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'tieng', viec, tam], { cwd: h.d(v.id), env: envDung(), dong: (d) => { if (d.startsWith('CHI TIẾT ÂM THANH:')) console.error(d); if (!d.startsWith('@@NTV ')) return; let e; try { e = JSON.parse(d.slice(6)); } catch { return; } if (e.loi) loi = e.loi; if (e.tieng && !lan.huy) v.buoc = `Đang trộn tiếng cả phim, ${Math.round(e.tieng * 100)}%`; if (e.buoc === 'xong') kq = e; } });
      if (r.ma !== 0 || !kq) { const chu = loi ?? r.loi ?? r.duoi.slice(-3).join(' '); throw Object.assign(new Error(laHetDia(chu) ? 'Ổ đĩa đã đầy nên không ghép được tiếng. Dọn bớt chỗ trống rồi bấm Làm lại.' : 'Chưa ghép được tiếng cho phim. Các chương đã vẽ vẫn còn, bấm Làm lại để ghép nốt.'), { kyThuat: chu }); }
      if (kq.co) { await chacDan(tam); await doiTen(tam, ra); } else rmSync(ra, { force: true });
    } finally { rmSync(viec, { force: true }); rmSync(tam, { force: true }); }
    h.ghiAmDung(v, kq.nhac_am, kq.am_kho); Object.assign(v, { co_tieng: kq.co, tieng_xong: kq.thieu_tieng ? undefined : dau });
  }

  async ghepHet(lan) {
    const { h, v } = this, nang = this.dy.chuong.reduce((n, _, i) => n + statSync(h.d(this.id(i), 'phim.mp4')).size, 0), t0 = Date.now(); canTrong(+(1 + nang * 1.2 / 2 ** 30).toFixed(1), [h.goc], 'nối phim', 'bấm Làm lại');
    v.nhac_hau = undefined; v.mo_dau_s = undefined; v.con_lai = undefined; v.buoc = 'Đang ghép các chương thành phim'; h.luu(v);
    await this.ghepLop((l, ts, o) => h.chayCho(lan, l, ['-progress', 'pipe:1', ...ts], { ...o, hanGiay: undefined, dong: (d) => { const m = /^frame=\s*(\d+)/.exec(d); if (m && !lan.huy) v.buoc = `Đang ghép các chương thành phim, ${Math.min(99, Math.floor(+m[1] / v.tong * 100))}%`; } }));
    const x = h.docPhanCanh(v.id); if ((await h.chayCho(lan, timFfmpeg(), this.lenhAnh(x?.bia ?? v.dai / 2, h.d(v.id, 'bia.png')), { hanGiay: 60 })).ma === 0) v.bia_luc = Date.now();
    v.giay_lam = Math.round(this.dy.chuong.reduce((n, _, i) => n + (this.lay(i).giay_lam ?? 0), 0) + (Date.now() - t0) / 1000); v.hau_xong = true;
  }
  /** Một khung của bản chưa có chữ và logo, lấy thẳng trong chương chứa giây đó. */
  lenhAnh(giay, ra) { const i = Math.max(0, this.t.findLastIndex((x) => x <= giay)); return lenhMotKhung(this.h.d(this.id(i), 'phim.mp4'), Math.min(giay - this.t[i], this.dy.chuong[i].dai - 1.5 / FPS), ra); }

  /** Các chương + rãnh tiếng + phụ đề, logo -> phim.mp4. Không có lớp nào thì nối thẳng, không mã hóa lại. phim.mp4 chỉ bị thay khi đã ghép xong. */
  async ghepLop(chayFf) {
    const { h, v } = this, phim = h.d(v.id, 'phim.mp4'), tam = h.d(v.id, 'phim_ghep.mp4'), ds = h.d(v.id, 'noi.txt'), tieng = v.co_tieng ? h.d(v.id, 'tieng.m4a') : null, [rong, cao] = h.coHinh(v), cau = h.cauPhuDe(v), logo = v.logo && existsSync(h.d(v.id, 'logo.png')) ? v.logo : null;
    const C = this.dy.chuong.map((_, i) => this.lay(i)), thieu = C.findIndex((c) => !coPhim(h.d(c.id, 'phim.mp4'))); if (thieu >= 0) throw new SaiYeuCau(`Tệp của chương ${thieu + 1} không còn trên máy.`);
    const vao = ['-f', 'concat', '-safe', '0', '-i', ds], cungMa = new Set(C.map((c) => c.ma_hoa)).size === 1; let xong = false, bo = false;
    writeFileSync(ds, C.map((c) => `file '${path.posix.basename(h.duong(c.id))}/phim.mp4'\n`).join(''));
    try {
      if (!logo && !(v.phu_de && cau.length) && cungMa) {
        const r = await chayFf(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', ...vao, ...(tieng ? ['-i', tieng] : []), '-map', '0:v', ...(tieng ? ['-map', '1:a'] : []), '-c', 'copy', '-movflags', '+faststart', tam]);
        if (r.ma !== 0 && laHetDia(r.duoi.join(' '))) throw Object.assign(new Error('Ổ đĩa đã đầy nên không ghép được phim. Dọn bớt chỗ trống rồi bấm Làm lại.'), { hetDia: true });
        xong = r.ma === 0 && Math.abs((docMp4(tam).hinh ?? 0) - v.dai) < 1.5 / FPS; if (!xong) console.error('Nối thẳng các chương chưa khớp, app mã hóa lại:', r.duoi.slice(-2).join(' '));
      }
      if (!xong) { const r = await hoanThien({ goc: { vao, tieng }, ra: tam, tam: h.d(v.id), rong, cao, dai: v.dai, phuDe: v.phu_de ? cau : [], logo, anhLogo: h.d(v.id, 'logo.png'), ffmpeg: timFfmpeg(), chayFf, hanGiay: Math.max(1200, v.dai * 60) }); v.nhac_hau = r.nhac ?? undefined; bo = r.boLogo; }
      v.thieu_logo = bo || undefined; await chacDan(tam); await doiTen(tam, phim); const cong = bo ? 0 : lechMoDau(logo); h.ghiSrt(v, cong, cau); v.mo_dau_s = cong || undefined; v.phim_luc = Date.now();
    } finally { rmSync(ds, { force: true }); rmSync(tam, { force: true }); }
  }

  /** Dữ liệu cho trang: các chương, chương nào đã vẽ, có ảnh. */
  async danhSach() {
    const luc = this.v.chuong?.luc ?? 0, chuong = [], nghi = nhipNghi();
    for (const [i, c] of this.dy.chuong.entries()) { await nghi(); const d = this.h.d(this.id(i)); chuong.push({ ma: c.ma, id: this.id(i), ten: c.ten, viec: [c.viec, ...(c.lan_sua ?? []).map((x) => `Đã sửa: ${x}`)].join('\n'), tu: this.t[i], dai: c.dai, noi: c.noi, vai: [...c.nhan_vat.map((n) => n.ten), ...(c.dien_vien ?? [])], xong: coPhim(path.join(d, 'phim.mp4')) && !!docBen(path.join(d, 'viec.json')).du?.hau_xong, co_cu: existsSync(path.join(d, 'cu_01.jpg')) }); }
    return { luc, chuong };
  }
}

/* ── Tạo bản mới từ phim đã có ── */

/** Chép mọi chương của phim c sang phim mới v. Hình đã vẽ cùng cỡ thì dùng chung tệp ngay, để xóa hẳn bản cũ cũng không phải vẽ lại.
 *  bao(phần đã chép) được gọi trước mỗi chương, ném lỗi thì thôi chép. Phim cũ có thể vẫn đang được vẽ trong lúc này, nên tệp vừa biến mất thì bỏ qua,
 *  và viec.json của chương chép trước các tệp khác: bản chép cùng lắm coi chương là chưa xong chứ không nhận nhầm là đã xong. */
export async function chepChuong(hang, c0, v, bao = () => {}) {
  const tu = c0.id, den = v.id, dy = docDy(hang, tu); let noi = String(hang.coHinh(c0)) === String(hang.coHinh(v)); if (!dy) throw new SaiYeuCau('Phim này chưa có dàn ý để dùng lại.');
  await writeFile(hang.d(den, 'dan_y.json'), JSON.stringify(dy));
  for (const [i, c] of dy.chuong.entries()) { bao(i / dy.chuong.length); noi = await chepMotChuong(hang, maChuong(tu, c.ma), maChuong(den, c.ma), noi); }
}
/** Chép một chương đã viết sang chỗ khác; noi: hình cùng cỡ nên dùng chung tệp được. Trả về noi, false khi ổ không cho dùng chung. */
export async function chepMotChuong(hang, tu, den, noi) {
  const a = hang.d(tu), b = hang.d(den); if (!existsSync(a)) return noi; await mkdir(b, { recursive: true });
  const ds = (await readdir(a, { withFileTypes: true })).filter((x) => x.isFile() && !/^phim\.mp4$|^am_\w{6}\.wav$|\.(tam|cu|hong)$/.test(x.name)).map((x) => x.name).sort((x, y) => (y === 'viec.json') - (x === 'viec.json'));
  for (const f of ds) try { await chepTep(path.join(a, f), path.join(b, f)); } catch (e) { if (existsSync(path.join(a, f))) throw e; }
  if (noi && coPhim(path.join(a, 'phim.mp4'))) try { await noiChuong(a, b); } catch (e) { await rm(path.join(b, 'phim.mp4'), { force: true }); if (e.code === 'ENOENT') return noi; /* phim cũ vừa vẽ lại chương này */ console.error('Ổ này không cho dùng chung tệp, hình đã vẽ sẽ được chép khi tới lượt:', e.message); return false; }
  return noi;
}
/** Nhân vật và nhạc có thật trong canh.py của phim ngắn, vì phim để Claude tự chọn thì viec.json không ghi. */
function docCanh(ma, v) {
  const py = ma.replace(/^\s*#.*$/gm, ''), nhan_vat = [], co = new Set(), chuoi = (s) => [...s.matchAll(/'([^']+)'|"([^"]+)"/g)].map((m) => m[1] ?? m[2]);
  for (const [, doi, mot] of py.matchAll(/\.them\(\s*(?:\(([^()]*)\)|(['"][^'"]+['"]))/g)) {
    const m = chuoi(doi ?? mot), n = m.length === 2 ? { ten: m[1], cuoi: m[0] } : { ten: m[0] };
    if (m.length > 2 || !(laNhanVat(n.ten, v, 'xe') || (!n.cuoi && laNhanVat(n.ten, v, 'thu'))) || (n.cuoi && !laNhanVat(n.cuoi, v, 'thu')) || m.some((x) => co.has(x))) continue;
    m.forEach((x) => co.add(x)); nhan_vat.push(n);
  }
  return { nhan_vat, nhac: [...py.matchAll(/\.nhac\(\s*['"]([^'"]+)['"]/g)].map((m) => m[1]).find((m) => nhacCo(v).has(m)) ?? '' };
}
/** Phim ngắn được kéo dài quá một cảnh: cảnh cũ thành chương đầu. */
export function ngansangDai(hang, c, v) {
  const canh = hang.d(c.id, 'canh.py'), that = docCanh(readFileSync(canh, 'utf8'), v), noi = hang.docPhanCanh(c.id)?.cu?.[0]?.boi_canh, d = hang.d(maChuong(v.id, 1)); mkdirSync(d, { recursive: true });
  const ch = { ma: 1, ten: gon(c.tieu_de, 80) || 'Mở đầu', dai: c.dai, noi: c.boi_canh !== 'tu_chon' ? c.boi_canh : noi ?? 'rung', nhan_vat: that.nhan_vat.length ? that.nhan_vat : c.nhan_vat, viec: gon(c.prompt, 3000), ket: '', vao: 'cat', nhac: that.nhac, thoai: c.loi_thoai.map((_, i) => i + 1), mon: [...Object.keys(c.am_thanh?.mon ?? {}), ...Object.keys(c.tai_nguyen ?? {})] };
  const ma = readFileSync(canh, 'utf8'); if (!ch.nhan_vat.length || /\.(dien_vien|doi_hinh)\(|\bmau\s*=/.test(ma)) ch.canh = ma.slice(0, 8000); // cảnh có người đi bộ, áo hay xe tả màu riêng, hay gọi nhân vật theo cách lạ: để Claude tự đọc
  writeFileSync(hang.d(v.id, 'dan_y.json'), JSON.stringify({ mach: [], chuong: [ch], den: c.dai })); copyFileSync(canh, path.join(d, 'canh.py')); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ canh_xong: true, phien: c.phien }));
}
/** Bản đang làm dở của cùng phim còn cần hình đã vẽ của v (ổ không cho dùng chung tệp nên chưa kịp chép sang); null khi không có. */
export async function banDangCan(hang, v, cungXoa = []) {
  if (!v.chuong) return null; const da = new Set(), nghi = nhipNghi();
  for (const c of docDy(hang, v.id)?.chuong ?? []) { await nghi(); const id = maChuong(v.id, c.ma), y = docBen(hang.d(id, 'viec.json')).du; if (y?.ve_xong && coPhim(hang.d(id, 'phim.mp4'))) da.add(y.ve_xong); }
  for (const x of caNhom(hang, v)) {
    if (x === v || !x.chuong || x.xoa_luc || x.trang_thai === 'xong' || cungXoa.includes(x)) continue;
    const p = new PhimDai(hang, x); for (const i of p.dy.chuong.keys()) { await nghi(); if (!coPhim(hang.d(p.id(i), 'phim.mp4')) && da.has(hang.dauVe(p.lay(i)))) return x; }
  }
  return null;
}
export const khoaSua = () => randomBytes(6).toString('hex');
