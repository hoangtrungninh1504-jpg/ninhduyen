// Động tác bắt từ video mẫu -> diễn viên có tay chân: đoán người nào là vai nào, cắt động tác theo từng cú máy, viết lời dặn cho cảnh.
import { createHash } from 'node:crypto';
import { loaiDV } from './kho.mjs';
import { FPS, so3 } from './cover_viet.mjs';

/** Loại diễn viên có hai tay hai chân nên theo được động tác của người. */
const TAY_CHAN = new Set(['nguoi', 'hai_chan', 'robot', 'quai_vat', 'ngoai_hanh_tinh', 'do_vat']);
export const dienDuoc = (m) => TAY_CHAN.has(loaiDV(m));

/** Mỗi người bắt được là vai nào: cú nào có đúng một vai, một người thì chắc; cú đông thì chia phiếu. Hai người cùng lúc trong hình không thể là một vai.
 *  dt: [{tep, cu: [{tu, den}]}] giờ của video. cu: [{tu, den, vai: [mã]}] cùng giờ. Trả về Map(tep -> { vai, chac }). */
export function doanVai(dt, cu) {
  const chung = (a, b) => Math.min(a.den, b.den) - Math.max(a.tu, b.tu), phieu = dt.map(() => new Map());
  for (const c of cu) { const co = dt.flatMap((d, i) => { const g = d.cu.reduce((a, q) => a + Math.max(0, chung(q, c)), 0); return g > .25 ? [[i, g]] : []; }); for (const [i, g] of co) for (const v of c.vai) phieu[i].set(v, (phieu[i].get(v) ?? 0) + g / c.vai.length / co.length); }
  const cap = phieu.flatMap((m, i) => [...m].map(([v, d]) => ({ i, v, d }))).sort((a, b) => b.d - a.d), ra = new Map(), canh = (a, b) => dt[a].cu.some((p) => dt[b].cu.some((q) => chung(p, q) > .25));
  const gan = new Array(dt.length).fill(null); for (const { i, v } of cap) if (!gan[i] && !gan.some((g, k) => g === v && canh(i, k))) gan[i] = v;
  dt.forEach((d, i) => { const m = gan[i] && phieu[i].get(gan[i]), nhi = Math.max(0, ...[...phieu[i]].filter(([v]) => v !== gan[i]).map(([, x]) => x)); ra.set(d.tep, { vai: gan[i], chac: !!m && m > nhi * 1.5 }); }); return ra;
}

/** Trong từng cú, ai là vai nào. Claude kể vai từ trái sang phải ở hình đầu cú, máy đo được mỗi người đứng đâu: số người bằng số vai và đứng tách nhau thì ghép thẳng, không phụ thuộc máy có nối đúng người qua chỗ cắt hay không.
 *  Cùng khuôn với doanVai, thêm cu[].x là chỗ đứng trên hình. Trả về Map(tep -> [vai của từng cu]); undefined: cú đó không biết chắc, theo vai chung của tệp. */
export function vaiTungCu(dt, cu) {
  const ra = new Map(dt.map((d) => [d.tep, d.cu.map(() => undefined)])), chung = (a, b) => Math.min(a.den, b.den) - Math.max(a.tu, b.tu);
  for (const c of cu) {
    const co = dt.flatMap((d) => { const ds = d.cu.map((q, k) => ({ q, k })).filter(({ q }) => chung(q, c) > Math.min(.25, (c.den - c.tu) / 2)); return ds.length ? [{ tep: d.tep, ds, x: ds[0].q.x, tre: ds[0].q.tu - c.tu }] : []; });
    if (!co.length || co.length !== c.vai.length || co.some((o) => !Number.isFinite(o.x) || o.tre > .5)) continue;
    co.sort((a, b) => a.x - b.x); if (co.some((o, i) => i && o.x - co[i - 1].x < .05)) continue;
    co.forEach((o, i) => { for (const { k } of o.ds) ra.get(o.tep)[k] = c.vai[i]; });
  }
  return ra;
}
/** Vai của một người trong khoảng [tu, den) giây của video: vai riêng của cú đó, không có thì vai chung. */
export function vaiLuc(d, tu, den) {
  let tot = null, m = 0; for (const q of d.cu ?? []) { const g = Math.min(q.den, den) - Math.max(q.tu, tu); if (g > m) { m = g; tot = q; } } return tot && tot.ai !== undefined ? tot.ai : d.vai ?? null;
}

/** Cắt khung [tu, den) giây của video ra một tệp động tác riêng. null khi đoạn đó không thấy rõ người. */
export function catTep(d, tu, den) {
  const dau = Number(d.bat_dau) || 0, a = Math.max(0, Math.round((tu - dau) * FPS)), b = Math.min(d.khop.length, Math.round((den - dau) * FPS)); if (b - a < 6) return null;
  const k = d.khop.slice(a, b), ro = k.filter((f) => Array.isArray(f) && [11, 12, 23, 24].filter((j) => f[j]?.[3] >= .3).length >= 2).length; if (ro < k.length * .5) return null;
  // Ngón tay, nét mặt đi cùng từng khung; quãng chỉ thấy nửa người trên ghi bằng giây của video.
  const khuc = (x) => (Array.isArray(x) && x.slice(a, b).some(Boolean) ? x.slice(a, b) : null), tay = ['T', 'P'].flatMap((k) => { const y = khuc(d.ngon?.[k]); return y ? [[k, y]] : []; }), ngon = tay.length ? Object.fromEntries(tay) : null, gt = khuc(d.net_mat?.gia_tri), mat = gt && Array.isArray(d.net_mat.nut) ? { nut: d.net_mat.nut, gia_tri: gt } : null, tu_ = dau + a / FPS, den_ = dau + b / FPS;
  const nua = Array.isArray(d.nua_tren) ? d.nua_tren.filter((q) => q?.den > tu_ && q.tu < den_).map((q) => ({ tu: so3(Math.max(tu_, q.tu)), den: so3(Math.min(den_, q.den)) })) : null;
  const goc = Array.isArray(d.goc) ? d.goc.slice(a, b) : undefined; return { loai: d.loai, phien_ban: d.phien_ban, ten: d.ten, fps: d.fps, he_truc: d.he_truc, khop: k, ...(goc?.every((g) => Array.isArray(g)) ? { goc } : {}), lap: false, guong: d.guong === true, nguon: 'bắt từ video mẫu', bat_dau: so3(dau + a / FPS), ...(ngon ? { ngon } : {}), ...(mat ? { net_mat: mat } : {}), ...(nua?.length ? { nua_tren: nua } : {}), tre: a - Math.round((tu - dau) * FPS) };
}

/** Động tác cho một phần phim. cu: các cú của phần (giờ của phần), doan: các Doan; nguon(c) -> giây bắt đầu của cú đó trong video, hoặc null. nguoi: [{ nv, doc(), trong(tu, den): lúc đó có đúng là người này }].
 *  Trả về { them: lời dặn, tep: Map(tên tệp -> nội dung) }. */
export function dongTacPhan({ cu, doan, nguon, nguoi, loi = [], ten = (m) => m }) {
  const tep = new Map(), dong = [];
  for (const c of cu) {
    const g = nguon(c); if (g === null) continue; const dau = doan.find((d) => c.tu >= d.tu - 1e-6 && c.tu < d.den - 1e-6)?.tu ?? 0;
    for (const n of nguoi) {
      if (!c.nv.includes(n.nv) || !dienDuoc(n.nv) || n.trong && !n.trong(g, g + c.den - c.tu)) continue; const d = n.doc(); if (!d) continue; const x = catTep(d, g, g + c.den - c.tu); if (!x) continue;
      const { tre, ...noi } = x; if (noi.net_mat && loi.some((l) => l.ai === n.nv && l.tu < c.den && l.den > c.tu)) { const giu = noi.net_mat.nut.map((t) => !['ham', 'tron'].includes(t)); noi.net_mat = { nut: noi.net_mat.nut.filter((_, i) => giu[i]), gia_tri: noi.net_mat.gia_tri.map((v) => v && v.filter((_, i) => giu[i])) }; } // đang nói lời mới thì miệng theo lời mới, không theo miệng của mẫu
      const s = JSON.stringify(noi), f = `dt_${n.nv}_${createHash('sha256').update(s).digest('hex').slice(0, 8)}.dongtac.json`; if ([...dong].some((y) => y.so === c.so && y.nv === n.nv)) continue;
      tep.set(f, s); dong.push({ so: c.so, nv: n.nv, chu: `Cú ${c.so}: ${ten(n.nv)} ('${n.nv}'): .lam(${so3(c.tu - dau + tre / FPS)}, '${f}', den=${so3(c.den - dau)}, vao=.08, ra=.08)` });
    }
  }
  return { tep, them: dong.length ? `\nĐỘNG TÁC BẮT TỪ MẪU, tệp đã nằm cạnh canh.py. Ở các cú sau, diễn viên phải diễn đúng tệp này: gọi nv.lam như ghi, không gọi thêm di(), dien() hay động tác khác cho người đó trong cùng cú; đặt chỗ đứng, hướng quay và máy cho thấy trọn người. Báo lỗi tệp thì dùng động tác có sẵn gần giống nhất.\n${dong.map((d) => d.chu).join('\n')}` : '' };
}

/* ── Hướng người so với máy trong mẫu → góc đặt máy ── */
const DO = 180 / Math.PI, tron360 = (g) => ((g + 540) % 360) - 180;
/** Trung bình các góc (độ) và độ tụ 0..1: 1 là mọi khung cùng một hướng. */
function gopGoc(ds) { const x = ds.reduce((a, g) => a + Math.cos(g / DO), 0) / ds.length, y = ds.reduce((a, g) => a + Math.sin(g / DO), 0) / ds.length; return { g: Math.atan2(y, x) * DO, tu: Math.hypot(x, y) }; }
/** Hướng thân người so với máy, đo từ các khung động tác: 0 là nhìn thẳng vào máy, 90 là quay về bên phải hình, 180 là quay lưng. dau: chỉ đo lúc mới vào cú.
 *  Trả về số độ, hoặc null khi không chắc: khớp mờ, nằm hay cúi gập, hông và vai quay hai phía, người xoay liên tục. */
export function huongNguoi(k, dau = false) {
  const do_ = (f, a, b) => { const p = f?.[a], q = f?.[b]; if (!(p?.[3] >= .5 && q?.[3] >= .5)) return null; const x = p[0] - q[0], y = p[1] - q[1], z = p[2] - q[2], ngang = Math.hypot(x, y); return ngang > .1 && Math.abs(z) < ngang ? Math.atan2(y, x) * DO : null; };
  const hong = [], vai = []; for (const f of dau ? k.slice(0, 10) : k) { const h = do_(f, 23, 24), v = do_(f, 11, 12); if (h !== null && v !== null) { hong.push(h); vai.push(v); } }
  if (hong.length < Math.max(4, (dau ? Math.min(10, k.length) : k.length) * .5)) return null;
  const h = gopGoc(hong), v = gopGoc(vai); return h.tu > .9 && v.tu > .9 && Math.abs(tron360(h.g - v.g)) < 40 ? (dau ? h.g : gopGoc([h.g, v.g]).g) : null; // phim căn người theo hông ở khung đầu nên góc lúc vào cú phải tính theo hông
}
/** Máy quay cận được nhiều nhất hai khuôn mặt. Cú cận cả nhóm từ ba con trở lên: gắn cap là hai con đứng giữa khung của mẫu. thuTu(c): nhân vật của cú từ trái sang phải trong mẫu. */
export function ganCapGiua(cu, thuTu) {
  for (const c of cu) {
    delete c.cap; if (c.kieu !== 'hai_nguoi' || !['can', 'dac_ta'].includes(c.co) || c.nv.length < 3) continue;
    const ds = [...new Set([...thuTu(c).filter((m) => c.nv.includes(m))])], x = ds.length > 1 ? ds : c.nv, k = Math.floor((x.length - 2) / 2); c.cap = [x[k], x[k + 1]];
  }
}
/** Gắn goc_may vào từng cú mà mẫu đo được chắc hướng người: góc đặt máy để phim thấy người ở đúng phía như mẫu. Không chắc thì không gắn, Claude tự chọn như trước.
 *  nguoi như dongTacPhan, kể cả nhân vật không theo được động tác. Người diễn theo tệp thì đầu tệp luôn nhìn thẳng trước mặt nên lấy hướng lúc vào cú; không thì lấy hướng thân ở đầu cú. Cú hai người thì ghi thêm trai_phai: ai đứng bên trái, bên phải hình. */
export function ganGocMay({ cu, nguon, nguoi, loi = [] }) {
  for (const c of cu) {
    delete c.goc_may; delete c.trai_phai; const cho = new Map(), t = nguon(c), ds = c.cap ?? (c.kieu === 'hai_nguoi' ? c.nv.slice(0, 2) : c.nv); if (t === null || !ds.length || ds.length > (c.kieu === 'hai_nguoi' ? 2 : 1)) continue;
    const g = ds.map((m) => { for (const n of nguoi) { if (n.nv !== m || n.trong && !n.trong(t, t + c.den - c.tu)) continue; const d = n.doc(), x = d?.he_truc === 'app' && !d.guong && catTep(d, t, t + c.den - c.tu); if (!x || x.tre > 12) continue; const q = d.cu?.find?.((y) => y.tu < t + 1 && y.den > t); if (Number.isFinite(q?.ngang_hinh)) cho.set(m, q.ngang_hinh); const than = huongNguoi(x.khop.slice(0, 36)) /* chỉ đầu cú: máy chạy theo người thì hướng đo trôi dần */, thang = than !== null && Math.abs(than) < 15; if (!dienDuoc(m)) return thang ? 0 : than; const dau = huongNguoi(x.khop, true); return dau === null ? null : thang ? dau - than : dau; } return null; }); // thân lệch dưới 15 độ là sai số đo: coi như chính diện và bù lại
    if (g.some((x) => x === null) || g.length === 2 && Math.abs(tron360(g[0] - g[1])) > 150) continue;
    let goc = -gopGoc(g).g; goc = Math.abs(goc) < 8 ? 0 : Math.round(goc / 5) * 5; if (Math.abs(goc) > 60 && loi.some((l) => ds.includes(l.ai) && l.tu < c.den && l.den > c.tu)) continue; // đang nói lời mới thì phải thấy mặt
    c.goc_may = goc; if (cho.size === 2 && Math.abs(cho.get(ds[0]) - cho.get(ds[1])) > .08) c.trai_phai = [...ds].sort((a, b) => cho.get(a) - cho.get(b));
  }
}
