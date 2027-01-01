// Cover cả video dài: chia theo chỗ cắt thật của mẫu thành các chương tối đa 30 giây, rồi giao cho máy làm phim dài (phim_dai.mjs) viết, vẽ, làm tiếp và sửa từng chương.
import { createHash } from 'node:crypto';
import { CANH_DAI, laDV } from './kho.mjs';
import { CAU_CHUONG, FPS, chiaDoan, gopLoi, loiKe, monPhim, so3 } from './cover_viet.mjs';

const khung = (t) => Math.round(t * FPS);
export const XE_NHIEU = 4, DV_NHIEU = 8, CU_CHUONG = 22;

/** Cú dài quá một chương thì bẻ thành nhiều cú liền nhau cùng một góc: máy chỉ dựng được từng cảnh tối đa 30 giây. Chỗ bẻ dời về lúc không ai nói.
 *  lech: mảnh này bắt đầu ở giây thứ mấy của cú gốc. */
export function beCuDai(cu, loi = [], nhieu = CANH_DAI - 2) {
  const ra = []; for (const c of cu) {
    if (c.den - c.tu <= nhieu + .01) { ra.push(c); continue; } let a = khung(c.tu), k = 0; const het = khung(c.den), noi = loi.filter((l) => l.den > c.tu - 1 && l.tu < c.den + 1);
    while (het - a > nhieu * FPS + .5) {
      const con = Math.ceil((het - a) / FPS / (nhieu - 3)), muon = a + (het - a) / con, toi = a + nhieu * FPS; let tot = Math.round(Math.min(muon, toi)), diem = Infinity;
      for (let b = Math.round(Math.max(a + 6 * FPS, muon - 9 * FPS)); b <= Math.min(toi, het - 4 * FPS); b += 2) { const t = b / FPS, g = Math.min(1, ...noi.map((l) => (t > l.tu && t < l.den ? -Math.min(t - l.tu, l.den - t) : Math.max(l.tu - t, t - l.den)))), d = Math.abs(b - muon) / FPS / 9 + (g < 0 ? 5 - g : g < .15 ? .5 : 0); if (d < diem) { diem = d; tot = b; } }
      ra.push({ ...c, tu: so3(a / FPS), den: so3(tot / FPS), ...(k ? { vao: 'cat', chu: '' } : {}), be: k, lech: so3((a - khung(c.tu)) / FPS + (c.lech ?? 0)) }); a = tot; k++;
    }
    ra.push({ ...c, tu: so3(a / FPS), vao: 'cat', chu: '', be: k, lech: so3((a - khung(c.tu)) / FPS + (c.lech ?? 0)) });
  }
  return ra;
}

/** Chọn chỗ chia chương trong các chỗ cắt: mỗi chương tối đa 30 giây, chừng 24 giây là vừa; ưu tiên chỗ đổi nơi, tránh chỗ hòa mờ và chỗ đang có người nói.
 *  cu: [{tu, den, vao, noi, nv?}] liền nhau. loi: [{tu, den}]. Trả về [[đầu, cuối)] theo số thứ tự cú. */
export function chiaChuong(cu, loi = [], { muon = 24, xe = (m) => !laDV(m), nhieuNoi = 3 } = {}) {
  const n = cu.length, re = new Array(n + 1).fill(Infinity), tu = new Array(n + 1).fill(-1), nang = (i) => { // giá của việc cắt chương ngay trước cú i
    if (!i) return 0; const t = cu[i].tu; return (cu[i].vao && cu[i].vao !== 'cat' ? 4 : 0) + (cu[i].noi !== cu[i - 1].noi ? -1 : 0) + (cu[i].be ? 6 : 0) + (loi.some((l) => l.tu < t - .04 && l.den > t + .04) ? 60 : 0); };
  const soCau = cu.map((c) => loi.filter((l) => l.tu >= c.tu - 1e-6 && l.tu < c.den - 1e-6).length), gia = Array.from({ length: n }, (_, i) => nang(i)); re[0] = 0;
  for (let b = 1; b <= n; b++) {
    const nv = new Set(); let doi = 0, cau = soCau[b - 1], chuViet = (cu[b - 1].ke?.length ?? 0) + 170;
    for (let a = b - 1; a >= 0; a--) {
      const L = cu[b - 1].den - cu[a].tu; if (L > CANH_DAI + .01 && a < b - 1) break;
      for (const m of cu[a].nv ?? []) nv.add(m); if (a < b - 1 && cu[a].noi !== cu[a + 1].noi) doi++;
      const soXe = [...nv].filter(xe).length, soDv = nv.size - soXe; if (a < b - 1 && (b - a > CU_CHUONG || soXe > XE_NHIEU || soDv > DV_NHIEU || doi > nhieuNoi - 1 || (cau += soCau[a]) > CAU_CHUONG || (chuViet += (cu[a].ke?.length ?? 0) + 170) > 10500)) break;
      const c = re[a] + gia[a] + 4 + ((L - muon) / 9) ** 2 + (L < 6 ? 8 : 0); if (c < re[b]) { re[b] = c; tu[b] = a; }
    }
  }
  const ra = []; for (let b = n; b > 0; b = tu[b]) ra.unshift([tu[b], b]); return ra;
}

/** Phần của bản dựng nằm trong một chương, giờ tính lại từ 0. dai: độ dài chương, đúng tới khung. */
export function phanBanDung(bd, [a, b], tong) {
  const o = bd.cu[a].tu, het = b === bd.cu.length ? tong : bd.cu[b].tu, dai = (khung(het) - khung(o)) / FPS, lui = (t) => so3((khung(t) - khung(o)) / FPS), luiLoi = (t) => +Math.max(0, t - khung(o) / FPS).toFixed(2);
  const cu = bd.cu.slice(a, b).map((c, i) => ({ ...c, so: i + 1, tu: lui(c.tu), den: i === b - a - 1 ? so3(dai) : lui(c.den), ...(i ? {} : { vao: 'cat' }) }));
  const loi = bd.loi.map((l, i) => ({ ...l, i })).filter((l) => l.tu >= o - 1e-6 && (l.tu < het - 1e-6 || b === bd.cu.length)).map((l) => ({ ...l, tu: luiLoi(l.tu), den: Math.min(so3(dai), luiLoi(l.den)) }));
  return { ten: bd.ten, tom_tat: cu.slice(0, 3).map((c) => c.ke).join('. ').slice(0, 500), cu, loi, am: bd.am, dai, dau: o };
}

/** Bản dựng cả phim -> các phần, lời trong mỗi phần đã gộp cho vừa. Mỗi câu trong phan[k].loi là một câu sẽ đọc, có dau_phim là giây của nó trong cả phim. */
export function chiaPhan(bd) {
  const cu = beCuDai(bd.cu, bd.loi), b0 = { ...bd, cu }; let gopNoi = false;
  const phan = chiaChuong(cu.map((c) => ({ ...c, nv: [...c.nv, ...bd.loi.filter((l) => l.tu >= c.tu - 1e-6 && l.tu < c.den).map((l) => l.ai)] })), bd.loi).map((q) => { const p = phanBanDung(b0, q, bd.dai), { doan, gop } = chiaDoan(p.cu); gopNoi ||= gop; p.loi = gopLoi(p.loi, CAU_CHUONG, false).map((l) => ({ ...l, dau_phim: so3(p.dau + l.tu) })); return { ...p, doan, vao: q[0] ? cu[q[0]].vao : 'cat' }; });
  return { phan, cu, gopNoi };
}

/** Các phần -> dan_y.json. Câu có tệp giọng thì đã gắn dau_wav (dấu của tệp). Mỗi chương có khoa: trùng khoa là y nguyên, dùng lại hình đã vẽ được (không tính câu dặn chung, để app đổi câu dặn thì phim cũ khỏi vẽ lại). them(p, nv): dặn riêng cho phần đó. */
export function lapDanYCover({ phan, dai, tenNv, sl, nhac, mauSac, them = () => '', mon = [] }) { // mon: đồ vật đã chép vào phim
  const loi = [], chuong = phan.map((p, k) => {
    const nv = [...new Set([...p.cu.flatMap((c) => c.nv), ...p.loi.map((l) => l.ai)])], dv = nv.filter((m) => laDV(m)), doan = p.doan;
    const rieng = them(p, nv), bang = loiKe({ bd: p, doan, tenNv, sl: { cu: sl?.cu ?? [], nhip: null }, coWav: p.loi.some((l) => l.dau_wav), nhac: null, tenBc: (m) => `'${m}'`, mauSac, trongPhimDai: true, them: rieng });
    const c = { ma: k + 1, ten: `Phần ${k + 1}`, dai: p.dai, noi: doan[0].noi, ...(doan.length > 1 ? { noi_them: doan.slice(1).map((d) => d.noi) } : {}), nhan_vat: nv.filter((m) => !laDV(m)).map((m) => ({ ten: m })), ...(dv.length ? { dien_vien: dv } : {}), viec: p.cu.map((x) => x.ke).join('. ').slice(0, 1400), ket: p.cu.at(-1).ke.slice(0, 500), vao: k && ['den', 'trang'].includes(p.vao) ? p.vao : 'cat', nhac: (typeof nhac === 'function' ? nhac(p) : nhac) ?? '', thoai: p.loi.map((l) => loi.push(l)), mon: monPhim(p.cu).filter((m) => mon.includes(m)), bang };
    c.khoa = createHash('sha256').update(JSON.stringify([c.dai, c.noi, c.noi_them, c.nhan_vat, c.dien_vien, c.vao, nv.map((m) => tenNv[m]), p.tom_tat, p.am, doan, p.cu, mauSac, rieng, p.loi.map((l) => [l.ai, l.chu, l.dau_wav, l.tu, l.den])])).digest('hex').slice(0, 24); return c;
  });
  return { danY: { mach: [], chuong, den: dai }, loi };
}

/** Khúc để Claude xem hình: mỗi lần tối đa 28 cú và chừng một phút, cắt ở chỗ cắt. */
export function chiaKhuc(cu, nhieu = 28, giay = 120) {
  const ra = []; let a = 0; for (let b = 1; b <= cu.length; b++) if (b === cu.length || b - a >= nhieu || cu[b].den - cu[a].tu > giay) { ra.push([a, b]); a = b; }
  if (ra.length > 1 && ra.at(-1)[1] - ra.at(-1)[0] < 4 && ra.at(-1)[1] - ra.at(-2)[0] <= nhieu + 4) { const c = ra.pop(); ra.at(-1)[1] = c[1]; } return ra;
}
/** Khúc để Claude viết: mỗi khúc là một chương của mẫu. Tự do cách cắt thì chia đều theo giây chẵn. */
export function khucViet({ sl, pt, loi, co, dai }) {
  if (!co) { const n = Math.ceil(dai / 26), moc = Array.from({ length: n + 1 }, (_, i) => Math.round(dai * i / n)); return moc.slice(1).map((d, i) => ({ tu: moc[i], den: d, cu: sl.cu.flatMap((c, k) => (c.tu < d - .05 && c.den > moc[i] + .05 ? [k] : [])) })); }
  const ds = chiaChuong(sl.cu.map((c, i) => ({ ...c, noi: pt.cu[i].noi, nv: [] })), loi, { nhieuNoi: 99 }); return ds.map(([a, b], i) => ({ tu: sl.cu[a].tu, den: i === ds.length - 1 ? dai : sl.cu[b].tu, cu: Array.from({ length: b - a }, (_, k) => a + k) }));
}
