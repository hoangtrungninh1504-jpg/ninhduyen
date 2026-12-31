// Hậu kỳ: phụ đề, logo, màn mở đầu và màn kết, ảnh bìa, ảnh cho bảng phân cảnh. Chạy trên phim đã vẽ xong nên bật tắt được
// mà không phải vẽ lại: bản chưa có chữ và logo giữ ở phim_sach.mp4, bản cho người xem là phim.mp4.
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { doiTen, hoi } from './tien_trinh.mjs';
import { ghiBen } from './ben_vung.mjs';
import { APP, PHIM3D, timFfmpeg } from './moi_truong.mjs';
import { SaiYeuCau } from './kho.mjs';
import { chonMaHoa, laHetDia } from './ve_nhanh.mjs';

export const PHONG = path.join(APP, 'web', 'phong', 'be-vietnam-pro-bold.ttf');
const FPS = 24, MAN = 1.6, HOA = .4; // màn logo dài 1,6 giây, hòa vào phim .4 giây

/* ── Logo của người dùng: để cạnh món tự tạo, dùng lại cho mọi phim sau ── */

const KHO = () => process.env.NTV_TU_TAO || path.join(PHIM3D, 'tu_tao');
export const tepLogo = () => path.join(KHO(), 'logo.png');
const tepCai = () => path.join(KHO(), 'logo.json');
const GOC = new Set(['phai', 'trai', 'khong']);

export function docCachDat(d) {
  if (d === null || d === undefined) return null;
  if (typeof d !== 'object' || !GOC.has(d.goc)) throw new SaiYeuCau('Chỗ đặt logo không hợp lệ.');
  const r = { goc: d.goc, mo_dau: d.mo_dau === true, ket: d.ket === true };
  return r.goc === 'khong' && !r.mo_dau && !r.ket ? null : r;
}
/** { goc, mo_dau, ket, sang, luc } hoặc null khi chưa có logo. */
export function layLogo() {
  if (!existsSync(tepLogo())) return null;
  let c = {}; try { c = JSON.parse(readFileSync(tepCai(), 'utf8')); } catch { /* chưa ghi cách đặt */ }
  return { goc: GOC.has(c.goc) ? c.goc : 'phai', mo_dau: c.mo_dau === true, ket: c.ket === true, sang: c.sang === true, luc: Number(c.luc) || 0 };
}
const ghiCai = (c) => { mkdirSync(KHO(), { recursive: true }); const x = ghiBen(tepCai(), JSON.stringify(c)); x.catch((e) => console.error('Chưa ghi được cách đặt logo:', e.message)); return x; };
/** Trang web đã đổi mọi loại ảnh thành PNG nhỏ hơn 1024 điểm; ở đây kiểm lại đầu tệp. sang: logo màu sáng, cần nền tối ở màn mở đầu. */
export async function luuLogo(d) {
  const b = Buffer.from(String(d?.png ?? ''), 'base64');
  if (b.length < 60 || b.length > 4e6 || b.toString('latin1', 0, 8) !== '\x89PNG\r\n\x1a\n' || b.toString('latin1', 12, 16) !== 'IHDR') throw new SaiYeuCau('Ảnh logo không đọc được. Hãy chọn ảnh PNG hoặc JPG.');
  const r = b.readUInt32BE(16), c = b.readUInt32BE(20); if (r < 16 || c < 16 || r > 2048 || c > 2048) throw new SaiYeuCau('Ảnh logo quá nhỏ hoặc quá lớn.');
  const cu = layLogo(); mkdirSync(KHO(), { recursive: true });
  const tam = `${tepLogo()}.tam`; writeFileSync(tam, b);
  const ff = timFfmpeg(), x = ff && await hoi(ff, ['-v', 'error', '-nostdin', '-f', 'png_pipe', '-i', tam, '-frames:v', '1', '-f', 'null', '-']); // đầu tệp đúng mà ruột hỏng thì tới lúc ghép phim mới lỗi
  if (x && x.ma > 0) { rmSync(tam, { force: true }); throw new SaiYeuCau('Ảnh logo không đọc được. Hãy chọn ảnh PNG hoặc JPG.'); }
  await doiTen(tam, tepLogo());
  await ghiCai({ goc: cu?.goc ?? 'phai', mo_dau: cu?.mo_dau ?? false, ket: cu?.ket ?? false, sang: d.sang === true, luc: Date.now() });
  return layLogo();
}
export const nhoCachDat = (c) => { const cu = layLogo(); if (cu) ghiCai({ ...cu, ...(c ?? { goc: 'khong', mo_dau: false, ket: false }) }); };
export const xoaLogo = () => { for (const f of [tepLogo(), tepCai(), `${tepCai()}.cu`]) rmSync(f, { force: true }); };

/* ── Phụ đề ── */

/** Xuống dòng cho cân, tối đa 2 dòng mỗi dòng n chữ cái; null khi không vừa. */
export function xuongDong(chu, n) {
  if (chu.length <= n) return [chu];
  const tu = chu.split(' '); let tot = null;
  for (let i = 1; i < tu.length; i++) {
    const a = tu.slice(0, i).join(' '), b = tu.slice(i).join(' '); if (a.length > n || b.length > n) continue;
    const lech = Math.abs(a.length - b.length) - (/[.!?…]$/.test(a) ? 16 : /[,;:]$/.test(a) ? 8 : 0); if (!tot || lech < tot.lech) tot = { lech, d: [a, b] };
  }
  return tot?.d ?? null;
}

/** Từ kéo dài ("GRỪMMMMMMM") không có chỗ xuống dòng nên tràn khung: bớt chữ lặp, vẫn dài thì cắt. */
export function rutTu(w, n) {
  const toi = Math.floor(w === w.toUpperCase() ? n * .6 : n * .9); if (w.length <= toi) return w;
  const dau = /[,.!?…:;"”]*$/.exec(w)[0], r = w.slice(0, w.length - dau.length).replace(/(\p{L}\p{M}*)\1{5,}/gu, (_, c) => `${c.repeat(6)}…`);
  return (r.length > toi ? `${r.slice(0, Math.max(3, toi - 1)).replace(/…$/, '')}…` : r) + (r.endsWith('…') ? dau.replace(/[.…]/g, '') : dau);
}

/** Chia một câu dài thành nhiều phụ đề vừa hai dòng, ngắt ở dấu câu nếu được; giờ chia theo số tiếng và chỗ nghỉ như phim.noi(). */
export function tachCau({ chu, tu, den, ...them }, n) {
  const ds = String(chu).replace(/\s+/g, ' ').trim().split(' ').filter(Boolean).map((w) => rutTu(w, n)); if (!ds.length) return [];
  const nang = ds.map((w) => (/[\p{L}\p{N}]/u.test(w) ? 1 : 0) + (/[,.!?…:;]$/.test(w) ? 1.3 : 0)), tong = nang.reduce((a, b) => a + b, 0) || 1, moc = [0]; for (const x of nang) moc.push(moc.at(-1) + x);
  const gio = (k) => tu + ((den - tu) * moc[k]) / tong, ra = [];
  const chia = (a, b) => {
    const s = ds.slice(a, b).join(' '), dong = xuongDong(s, n);
    if (dong || b - a === 1) return void ra.push({ ...them, tu: gio(a), den: gio(b), dong: dong ?? [s] });
    let tot = null; const giua = (moc[a] + moc[b]) / 2;
    for (let i = a + 1; i < b; i++) { const w = ds[i - 1], phat = Math.abs(moc[i] - giua) / (moc[b] - moc[a]) - (/[.!?…]$/.test(w) ? .25 : /[,;:]$/.test(w) ? .18 : 0); if (!tot || phat < tot.phat) tot = { phat, i }; }
    chia(a, tot.i); chia(tot.i, b);
  };
  chia(0, ds.length); return ra;
}

/** Mọi câu nói của phim thành phụ đề: giữ thêm một chút cho kịp đọc, không lấn câu sau; hai người nói chồng nhau thì mỗi người một gạch đầu dòng. */
export function xepPhuDe(loi, { dai, rong, cao, cat = [] }) {
  const k = khoChu(rong, cao), ds = loi.filter((l) => l.chu && l.tu < dai).flatMap((l) => tachCau(l, k.toiDa)).sort((a, b) => a.tu - b.tu);
  ds.forEach((d, i) => {
    const sau = ds.slice(i + 1).find((x) => x.tu > d.tu + .01), muon = Math.max(d.den + .25, d.tu + .8);
    if (sau && sau.tu < d.den && d.den - sau.tu < .35) d.den = sau.tu; else d.den = Math.min(muon, dai, sau && sau.tu >= d.den ? sau.tu : Infinity);
  });
  // Chữ tắt cùng lúc cắt máy thay vì vương vài khung sang cú sau.
  for (const d of ds) { const c = cat.find((x) => x > d.tu + .6 && x < d.den && d.den - x <= .3); if (c) d.den = c; }
  // Câu kéo quá lúc hết phim: mảnh nằm ngoài phim hoặc chỉ nháy lên thì gộp vào mảnh trước nếu còn vừa, không thì bỏ.
  for (let i = ds.length - 1; i >= 0; i--) {
    const d = ds[i], t = ds[i - 1]; if (d.tu < dai && d.den - d.tu >= .2) continue;
    const gop = t && t.ai === d.ai && Math.abs(d.tu - t.den) < .05 && d.tu < dai ? xuongDong([...t.dong, ...d.dong].join(' '), k.toiDa) : null; if (gop) Object.assign(t, { dong: gop, den: Math.min(dai, Math.max(t.den, d.den)) });
    ds.splice(i, 1);
  }
  for (const a of ds) for (const b of ds) if (a !== b && a.ai !== b.ai && a.tu < b.den - .01 && b.tu < a.den - .01) a.gach = true;
  return ds.map(({ gach, dong, ...d }) => ({ ...d, dong: gach ? dong.map((s, i) => (i ? s : `– ${s}`)) : dong }));
}

/** Cỡ chữ, lề và số chữ mỗi dòng theo khung hình. Khung dọc chừa phía dưới cho nút của TikTok, Reels, Shorts. */
export function khoChu(rong, cao) {
  const tl = rong / cao, [em, day, le, ngang] = tl < .8 ? [rong * .064, .2, .09, .1] : tl < 1.3 ? [cao * .056, .065, .06, .07] : [cao * .058, .06, .05, .12];
  return { em, day: Math.round(cao * day), tren: Math.round(cao * le), ngang: Math.round(rong * ngang), toiDa: Math.min(44, Math.floor((rong * (1 - 2 * ngang)) / (em * .56))) };
}

const hai = (x) => String(x).padStart(2, '0');
const gioSrt = (t) => { const ms = Math.max(0, Math.round(t * 1000)); return `${hai(Math.floor(ms / 3600000))}:${hai(Math.floor(ms / 60000) % 60)}:${hai(Math.floor(ms / 1000) % 60)},${String(ms % 1000).padStart(3, '0')}`; };
const gioAss = (t) => { const cs = Math.max(0, Math.round(t * 100)); return `${Math.floor(cs / 360000)}:${hai(Math.floor(cs / 6000) % 60)}:${hai(Math.floor(cs / 100) % 60)}.${hai(cs % 100)}`; };
export const vietSrt = (ds, cong = 0) => ds.map((d, i) => `${i + 1}\r\n${gioSrt(d.tu + cong)} --> ${gioSrt(d.den + cong)}\r\n${d.dong.join('\r\n')}\r\n`).join('\r\n');

export function vietAss(ds, { rong, cao, logoCao = 0 }) {
  const k = khoChu(rong, cao), so = (x) => x.toFixed(1);
  // libass tính cỡ chữ theo cả phần trên và dưới dòng; phông này cao 1,265 lần cỡ chữ.
  const kieu = (ten, cho, day, ngang = k.ngang) => `Style: ${ten},Be Vietnam Pro,${so(k.em * 1.265)},&H00FFFFFF,&H00FFFFFF,&H0038160A,&H9038160A,-1,0,0,0,100,100,0,0,1,${so(k.em * .085)},${so(k.em * .035)},${cho},${ngang},${ngang},${day},1`;
  const sach = (s) => s.replace(/\\/g, '/').replace(/\{/g, '(').replace(/\}/g, ')').replace(/[\r\n]+/g, ' ');
  return ['[Script Info]', 'ScriptType: v4.00+', `PlayResX: ${rong}`, `PlayResY: ${cao}`, 'WrapStyle: 0', 'ScaledBorderAndShadow: yes', 'YCbCr Matrix: TV.709', '',
    '[V4+ Styles]', 'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    kieu('Duoi', 2, k.day), rong / cao > 1.3 ? kieu('Tren', 8, k.tren, logoCao ? Math.round(rong * .18) : k.ngang) : kieu('Tren', 8, Math.max(k.tren, logoCao)) /* khung ngang: chữ nằm giữa hai góc; khung hẹp: chữ nằm dưới logo */, '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ...ds.map((d) => `Dialogue: 0,${gioAss(d.tu)},${gioAss(d.den)},${d.tren ? 'Tren' : 'Duoi'},,0,0,0,,${d.dong.map(sach).join('\\N')}`), ''].join('\n');
}

/* ── Ghép vào phim ── */

const dat709 = 'scale=out_color_matrix=bt709:out_range=tv';
const chan = (x) => 2 * Math.round(x / 2);
export const lechMoDau = (logo) => (logo?.mo_dau ? MAN - HOA : 0), lechKet = (logo) => (logo?.ket ? MAN - HOA : 0);

/** Tham số ffmpeg. Chạy trong thư mục có phu_de.ass và phông, để đường dẫn Windows không phải nằm trong bộ lọc. */
export function lenhHoanThien({ vao, tieng, ra, rong, cao, dai, phuDe, logo, tepLogo: tl, coTieng, maHoa }) {
  const ngan = Math.min(rong, cao), dung = logo && [logo.goc !== 'khong' && 'g', logo.mo_dau && 'm', logo.ket && 'k'].filter(Boolean), loc = [`[0:v]fps=${FPS},setsar=1,format=yuv420p,settb=1/${FPS}[p0]`];
  let phim = 'p0', t = dai;
  if (dung?.length) loc.push(`[1:v]format=rgba${dung.length > 1 ? `,split=${dung.length}` : ''}${dung.map((x) => `[${x}]`).join('')}`);
  if (dung?.includes('g')) {
    const o = oLogo(rong, cao);
    loc.push(`[g]colorchannelmixer=aa=0.94,scale=${chan(o.rong)}:${chan(o.cao)}:force_original_aspect_ratio=decrease:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuva420p[g1]`, `[${phim}][g1]overlay=${logo.goc === 'trai' ? o.x : `W-w-${o.x}`}:${o.y}:format=yuv420[p1]`); phim = 'p1';
  }
  if (phuDe) { loc.push(`[${phim}]ass=phu_de.ass:fontsdir=.[p2]`); phim = 'p2'; }
  const man = (vao_, ra_) => { const nen = logo.sang ? '0x0A1638' : 'white'; loc.push(`color=c=${nen}:s=${rong}x${cao}:r=${FPS}:d=${MAN},format=rgb24[n${ra_}]`, `[${vao_}]scale=${chan(ngan * .62)}:${chan(ngan * .4)}:force_original_aspect_ratio=decrease:flags=lanczos[l${ra_}]`, `[n${ra_}][l${ra_}]overlay=(W-w)/2:(H-h)/2:format=rgb,fade=t=in:d=0.35:color=${nen},${dat709},format=yuv420p,setsar=1,settb=1/${FPS}[${ra_}]`); };
  if (logo?.mo_dau) { man('m', 'm1'); loc.push(`[m1][${phim}]xfade=transition=fade:duration=${HOA}:offset=${(MAN - HOA).toFixed(3)}[p3]`); phim = 'p3'; t += MAN - HOA; }
  if (logo?.ket) { man('k', 'k1'); loc.push(`[${phim}][k1]xfade=transition=fade:duration=${HOA}:offset=${(t - HOA).toFixed(3)}[p4]`); phim = 'p4'; t += MAN - HOA; }
  // vao: tên tệp, hoặc sẵn các tham số đầu vào khi phim dài đọc nối các chương; khi đó tieng là tệp rãnh tiếng riêng, đứng sau ảnh logo.
  const ngoTieng = tieng ? `${dung?.length ? 2 : 1}:a` : '0:a', doiTieng = logo?.mo_dau || logo?.ket; if (coTieng && doiTieng) loc.push(`[${ngoTieng}]${logo.mo_dau ? `adelay=${Math.round(lechMoDau(logo) * 1000)}:all=1,` : ''}apad[a]`);
  loc.push(`[${phim}]format=${maHoa.at(-1)}[v]`);
  return ['-y', '-nostdin', '-loglevel', 'error', ...(Array.isArray(vao) ? vao : ['-i', vao]), ...(dung?.length ? ['-i', tl] : []), ...(tieng ? ['-i', tieng] : []), '-filter_complex', loc.join(';'), '-map', '[v]', ...(coTieng ? (doiTieng ? ['-map', '[a]', '-c:a', 'aac', '-b:a', '192k'] : ['-map', ngoTieng, '-c:a', 'copy']) : []),
    ...maHoa, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', '-t', t.toFixed(3), ra];
}
function oLogo(rong, cao) { const ngan = Math.min(rong, cao), doc = rong < cao; return { rong: ngan * .24, cao: ngan * .115, x: Math.round(rong * (doc ? .045 : .03)), y: Math.round(cao * (doc ? .07 : .045)) }; }

const hetDia = () => Object.assign(new Error('Ổ đĩa đã đầy nên không ghép được phim. Dọn bớt chỗ trống rồi bấm Làm lại.'), { hetDia: true });
/** Ghép phụ đề và logo vào goc, ghi ra. goc: tên tệp, hoặc { vao, tieng } của phim dài. chayFf(lệnh, tham số, tùy chọn) để người gọi giữ được tiến trình mà hủy. Trả về { nhac, boLogo } khi phải bỏ bớt. */
export async function hoanThien({ goc, ra, tam, rong, cao, dai, phuDe = [], logo, anhLogo, ffmpeg, chayFf, tinHieu, hanGiay = 1200 }) {
  for (const f of readdirSync(tam)) if (/^hk_\w{6}$/.test(f)) rmSync(path.join(tam, f), { recursive: true, force: true }); // app bị tắt ngang lần trước
  const d = mkdtempSync(path.join(tam, 'hk_'));
  try {
    const nhieu = typeof goc !== 'string', coTieng = nhieu ? !!goc.tieng : /Stream #0:\d+.*Audio:/.test((await hoi(ffmpeg, ['-hide_banner', '-nostdin', '-i', goc], { tinHieu })).ra), maHoa = await chonMaHoa({ ffmpeg, rong, cao, tinHieu }); // ffmpeg báo lỗi thiếu tệp ra: bình thường
    if (logo && !existsSync(anhLogo)) logo = null;
    if (phuDe.length) { copyFileSync(PHONG, path.join(d, 'phong.ttf')); const o = oLogo(rong, cao); writeFileSync(path.join(d, 'phu_de.ass'), vietAss(phuDe, { rong, cao, logoCao: logo && logo.goc !== 'khong' ? Math.round(o.y + o.cao * 1.1) : 0 })); }
    const lam = async (them) => {
      const r = await chayFf(ffmpeg, lenhHoanThien({ vao: nhieu ? goc.vao : goc, tieng: nhieu ? goc.tieng : null, ra, rong, cao, dai, phuDe: phuDe.length > 0, logo, tepLogo: anhLogo, coTieng, maHoa, ...them }), { cwd: d, hanGiay });
      if (r.ma === 0 && existsSync(ra) && statSync(ra).size > 0) return null;
      const ds = (r.duoi ?? []).filter((x) => !/^\w+=\s*\S*$/.test(x)); // bỏ các dòng số đo của -progress
      if (laHetDia(ds.join(' '))) throw hetDia();
      return ds.slice(-2).join(' ') || r.loi || `mã ${r.ma}`;
    };
    const lan = [[{}, null], ...(maHoa[1] !== 'libx264' ? [[{ maHoa: ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p'] }, null]] : []), ...(phuDe.length && logo ? [[{ logo: null }, 'Ảnh logo không đọc được nên phim chưa có logo.']] : []), ...(phuDe.length ? [[{ phuDe: false }, 'Bộ ghép video trên máy không in được chữ nên phim chưa có phụ đề. Tệp phụ đề .srt vẫn tải được.']] : [])];
    let loi; for (const [them, nhac] of lan) { if (them.phuDe === false && !logo) break; loi = await lam(them); if (!loi) return { nhac, boLogo: them.logo === null }; console.error('Ghép phụ đề, logo lỗi:', loi); }
    throw new Error(loi);
  } catch (e) { throw e.code === 'ENOSPC' ? hetDia() : e; } finally { rmSync(d, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); }
}

/** Một khung của phim ra ảnh PNG, cạnh dài tối đa rongToiDa điểm. */
export const lenhMotKhung = (vao, giay, ra, toiDa = 1280) => ['-y', '-nostdin', '-loglevel', 'error', '-ss', Math.max(0, giay).toFixed(3), '-i', vao, '-frames:v', '1', '-update', '1', '-vf', `scale='min(iw,${toiDa})':-2`, ra];
