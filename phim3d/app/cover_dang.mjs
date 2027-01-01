/** Cover video: các con nằm, dựa vào nhau và con nhỏ đi trên mình con lớn. Nhận dáng từ mẫu rồi đổi thành lệnh p.tua_nhau, p.di_tren có sẵn của app. */
import { laDV } from './kho.mjs';

export const DANG = { dua_vai: 'ngồi sát nhau, ngả vào vai nhau', goi_dau: 'nằm, gối đầu lên mình nhau', gac_len: 'nằm sấp, gác nửa mình lên con khác', nam: 'nằm một mình' };
const DAT = (k) => typeof k === 'string' && Object.hasOwn(DANG, k), tenCo = (m) => typeof m === 'string' && m;

/** Câu dặn cho bước phân tích ảnh. */
export const DAN_DANG = `dang là dáng của các con thấy trong cú, chỉ ghi khi chúng thật sự nằm hoặc tựa mình vào nhau: ${Object.entries(DANG).map(([k, t]) => `${k}: ${t}`).join('; ')}; đứng, đi hay ngồi bình thường thì để trống. tren là [vai con nhỏ, vai con lớn] khi con nhỏ đứng hoặc đi trên mình con lớn đang nằm, không có thì để [].`;

/** Phần dáng của một cú trong câu trả lời phân tích; mv đổi mã vai của Claude sang mã của app. */
export function docDangMau(y, mv) {
  const t = Array.isArray(y.tren) ? y.tren.slice(0, 2).map(mv) : [], tren = t.length === 2 && t[0] && t[1] && t[0] !== t[1] ? t : null;
  return { ...(DAT(y.dang) ? { dang: y.dang } : {}), ...(tren ? { tren } : {}) };
}
/** Một dòng tả dáng của mẫu cho bước viết kịch bản. */
export const keDangMau = (p, ten) => `${p.dang ? ` | dáng ${p.dang} (${DANG[p.dang]})` : ''}${p.tren ? ` | ${ten(p.tren[0]) ?? 'con nhỏ'} ở trên mình ${ten(p.tren[1]) ?? 'con lớn'} đang nằm` : ''}`;
export const coDang = (cu) => cu.some((c) => c.dang || c.tren);

/** Dáng trong bản dựng: {kieu, nv} và [con nhỏ, con lớn]. Chỉ diễn viên có tay chân mới nằm được; Claude bỏ sót thì lấy theo mẫu. */
export function docDangDung(c, nv, mau) {
  const la = (m) => tenCo(m) && nv.includes(m) && laDV(m), d = c.dang && typeof c.dang === 'object' ? c.dang : {}, tr = Array.isArray(c.tren) ? c.tren.slice(0, 2) : [], tren = tr.length === 2 && tr.every(la) && tr[0] !== tr[1] ? tr : null;
  let kieu = DAT(d.kieu) ? d.kieu : mau?.dang, ds = [...new Set((Array.isArray(d.nv) ? d.nv : []).filter(la))]; if (!kieu && tren) kieu = 'nam';
  if (kieu && !ds.length) ds = tren && kieu === 'nam' ? [tren[1]] : nv.filter((m) => la(m) && m !== tren?.[0]);
  if (tren) { ds = ds.filter((m) => m !== tren[0]); if (!ds.includes(tren[1])) ds.unshift(tren[1]); }
  ds = ds.slice(0, 5); if (ds.length > 1 && kieu === 'nam') ds = tren ? [tren[1]] : ds.slice(0, 1); if (ds.length === 1 && kieu) kieu = 'nam';
  return { ...(kieu && ds.length ? { dang: { kieu, nv: ds } } : {}), ...(tren ? { tren } : {}) };
}

/** Gộp các cú liền nhau cùng dáng thành một lần nằm. cu: giờ tính từ đầu đoạn. Con đang nằm mà ở giữa có cú thấy nó đứng thì tính là hai lần. */
export function gopDang(cu) {
  const nam = [], tren = [], chung = (a, b) => a.some((m) => b.includes(m));
  for (const c of cu) {
    if (c.dang) { const g = nam.findLast((y) => chung(y.nv, c.dang.nv)); if (g && !g.dut && (g.kieu === c.dang.kieu || g.nv.length !== c.dang.nv.length) && new Set([...g.nv, ...c.dang.nv]).size <= 5) { g.den = c.den; for (const m of c.dang.nv) if (!g.nv.includes(m)) g.nv.push(m); if (g.kieu === 'nam') g.kieu = c.dang.kieu; } else nam.push({ kieu: c.dang.kieu, nv: [...c.dang.nv], tu: c.tu, den: c.den, san: !cu.some((k) => k.tu < c.tu && chung(k.nv, c.dang.nv)) }); }
    for (const g of nam) if (g.den < c.den - 1e-6 && !(c.dang && chung(g.nv, c.dang.nv)) && chung(g.nv, c.nv)) g.dut = true;
    if (c.tren) { const g = tren.at(-1); if (g && g.nho === c.tren[0] && g.lon === c.tren[1] && c.tu - g.den < 6) g.den = c.den; else tren.push({ nho: c.tren[0], lon: c.tren[1], tu: c.tu, den: c.den }); }
  }
  return { nam, tren };
}

/** Lời dặn dựng dáng cho một đoạn phim dài `dai` giây. s: viết số, ten: tên nhân vật. */
export function lenhDang(cu, dai, s, ten, nhom = {}) {
  const { nam, tren } = gopDang(cu), ra = [];
  for (const g of nam) {
    const het = g.dut ? g.den : dai, den = g.dut ? `, den=${s(g.den)}` : '', luc = g.san || g.tu < 3 ? '0' : null, ds = g.nv.flatMap((m) => (nhom[m] ? Array.from({ length: nhom[m] }, (_, i) => `${ten(m)} thứ ${i + 1}`) : [ten(m)])).slice(0, 5);
    const nhieu = ds.length > 1, lenh = nhieu ? `p.tua_nhau(${luc ?? 't'}, [${ds.join(', ')}], kieu='${g.kieu === 'nam' ? 'goi_dau' : g.kieu}'${den})` : `${ds[0]}.nam(${luc ?? 't'}, 'ngửa'${den})`;
    ra.push(`${lenh}: ${luc ? 'vào đoạn đã nằm sẵn' : `chọn t sớm hơn giây ${s(g.tu)} khoảng 3 giây, tới giây ${s(g.tu)} phải nằm xong`}${g.dut ? '' : ', nằm tới hết đoạn'}${nhieu ? '; con to nhất ghi đầu danh sách' : ''}`);
    for (const t of tren.filter((y) => g.nv.includes(y.lon) && y.tu < het)) { const a = Math.max(luc ? 0 : g.tu, Math.min(t.tu, dai - 2)), b = Math.min(het, Math.max(t.den, a + 2)); ra.push(`${ten(t.nho)}.di_tren(${s(a)}, ${ten(t.lon)}${b < dai - .05 ? `, den=${s(b)}` : ''}, tu='chân', toi='ngực'): ${ten(t.nho)} tạo bằng dien_vien với co=.42 cho đủ nhỏ`); }
  }
  return ra;
}
