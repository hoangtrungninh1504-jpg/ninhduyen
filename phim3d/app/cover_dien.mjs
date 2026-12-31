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

/** Cắt khung [tu, den) giây của video ra một tệp động tác riêng. null khi đoạn đó không thấy rõ người. */
export function catTep(d, tu, den) {
  const dau = Number(d.bat_dau) || 0, a = Math.max(0, Math.round((tu - dau) * FPS)), b = Math.min(d.khop.length, Math.round((den - dau) * FPS)); if (b - a < 6) return null;
  const k = d.khop.slice(a, b), ro = k.filter((f) => Array.isArray(f) && [11, 12, 23, 24].filter((j) => f[j]?.[3] >= .3).length >= 2).length; if (ro < k.length * .5) return null;
  const goc = Array.isArray(d.goc) ? d.goc.slice(a, b) : undefined; return { loai: d.loai, phien_ban: d.phien_ban, ten: d.ten, fps: d.fps, he_truc: d.he_truc, khop: k, ...(goc?.every((g) => Array.isArray(g)) ? { goc } : {}), lap: false, guong: d.guong === true, nguon: 'bắt từ video mẫu', tre: a - Math.round((tu - dau) * FPS) };
}

/** Động tác cho một phần phim. cu: các cú của phần (giờ của phần), doan: các Doan; nguon(c) -> giây bắt đầu của cú đó trong video, hoặc null. nguoi: [{ nv, doc() }].
 *  Trả về { them: lời dặn, tep: Map(tên tệp -> nội dung) }. */
export function dongTacPhan({ cu, doan, nguon, nguoi, ten = (m) => m }) {
  const tep = new Map(), dong = [];
  for (const c of cu) {
    const g = nguon(c); if (g === null) continue; const dau = doan.find((d) => c.tu >= d.tu - 1e-6 && c.tu < d.den - 1e-6)?.tu ?? 0;
    for (const n of nguoi) {
      if (!c.nv.includes(n.nv) || !dienDuoc(n.nv)) continue; const d = n.doc(); if (!d) continue; const x = catTep(d, g, g + c.den - c.tu); if (!x) continue;
      const { tre, ...noi } = x, s = JSON.stringify(noi), f = `dt_${n.nv}_${createHash('sha256').update(s).digest('hex').slice(0, 8)}.dongtac.json`; if ([...dong].some((y) => y.so === c.so && y.nv === n.nv)) continue;
      tep.set(f, s); dong.push({ so: c.so, nv: n.nv, chu: `Cú ${c.so}: ${ten(n.nv)} ('${n.nv}'): .lam(${so3(c.tu - dau + tre / FPS)}, '${f}', den=${so3(c.den - dau)}, vao=.08, ra=.08)` });
    }
  }
  return { tep, them: dong.length ? `\nĐỘNG TÁC BẮT TỪ MẪU, tệp đã nằm cạnh canh.py. Ở các cú sau, diễn viên phải diễn đúng tệp này: gọi nv.lam như ghi, không gọi thêm di(), dien() hay động tác khác cho người đó trong cùng cú; đặt chỗ đứng, hướng quay và máy cho thấy trọn người. Báo lỗi tệp thì dùng động tác có sẵn gần giống nhất.\n${dong.map((d) => d.chu).join('\n')}` : '' };
}
