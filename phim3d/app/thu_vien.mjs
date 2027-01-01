// Thư viện: gom các bản của một phim, Thùng rác, sửa một đoạn, ghép nhiều phim, ảnh bìa, dung lượng.
import { spawn } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { readdir, stat } from 'node:fs/promises';
import path from 'node:path';
import { hoi } from './tien_trinh.mjs';
import { timFfmpeg } from './moi_truong.mjs';
import { laHetDia } from './ve_nhanh.mjs';
import { CHAT_LUONG, SaiYeuCau, docDai, coHinh, docTen, tieuDe } from './kho.mjs';
import { doiTen } from './tien_trinh.mjs';
import { chacDan, chepTep, nhipNghi, xoaDan } from './khong_dung.mjs';
import { docMp4, mp4Cut } from './khoi_phuc.mjs';
import { lechKet } from './hau_ky.mjs';
import { banDangCan } from './phim_dai.mjs';

const FPS = 24, NGAY = 86400e3, GHEP_NHIEU_NHAT = 40, MO_DAN = .5;
export const GIU_NGAY = 30;

/** Tệp video còn lành trên máy; tệp rỗng hay bị cụt do mất điện coi như đã mất. Nhớ theo cỡ và giờ của tệp để kho nhiều phim không phải đọc lại. */
const daSoi = new Map();
const lanh = (f) => { try { const s = statSync(f); if (!s.size) return false; const k = `${s.size} ${s.mtimeMs}`, c = daSoi.get(f); if (c?.k === k) return c.tot; const tot = !mp4Cut(f); daSoi.set(f, { k, tot }); return tot; } catch { daSoi.delete(f); return false; } };
const coPhim = (hang, id) => lanh(hang.d(id, 'phim.mp4'));

/** Ảnh bìa người dùng tự chọn được giữ qua lần vẽ lại. */
export function traBia(hang, v) { const f = hang.d(v.id, 'bia_giu.png'); try { if (existsSync(f)) renameSync(f, hang.d(v.id, 'bia.png')); } catch (e) { console.error('Không trả lại được ảnh bìa:', e.message); } }

/* ── Các bản của một phim ── */
export const nhomCua = (v) => v.nhom ?? v.id;
export const caNhom = (hang, v) => [...hang.ds.values()].filter((x) => nhomCua(x) === nhomCua(v)).sort((a, b) => a.tao_luc - b.tao_luc);
export const banMoi = (hang, v) => Math.max(1, ...caNhom(hang, v).map((x) => x.ban ?? 1)) + 1;
const tenGoc = (t) => t.replace(/ \(sửa.*$/, '').replace(/(?: \((?:bản đẹp|1080p|2K|4K)\))+$/, '');

/** Phim làm từ trước khi có số bản: suy ra nhóm, số bản và tên gốc rồi ghi lại. Trả về số phim vừa suy. */
export function suyBan(hang) {
  // Tập ghép chỉ có phim.mp4 khi đã nối xong, nên còn tệp nghĩa là xong dù app tắt trước lúc kịp ghi.
  for (const v of hang.ds.values()) if (v.ghep && v.trang_thai === 'gian_doan' && coPhim(hang, v.id)) Object.assign(v, { trang_thai: 'xong', buoc: 'Xong', xong_luc: v.xong_luc ?? v.tao_luc });
  const cu = [...hang.ds.values()].filter((v) => !v.nhom || !v.ban).sort((a, b) => a.tao_luc - b.tao_luc);
  if (!cu.length) return 0;
  const goc = (v) => { // đi ngược tới phim đầu tiên; mất giữa chừng thì lấy mã của phim đã mất, để các bản cùng gốc vẫn về một nhóm
    const qua = new Set();
    while (!v.nhom && v.goc && !qua.has(v.id)) { qua.add(v.id); const c = hang.ds.get(v.goc); if (!c) return v.goc; v = c; }
    return nhomCua(v);
  };
  const nhom = new Map(cu.map((v) => [v, goc(v)]));
  // Bản ở giữa đã bị xóa thì chuỗi đứt: phim cùng phiên Claude và cùng lời kể vẫn là một phim.
  const dau = (v) => (v.phien ? `${v.phien}|${v.prompt}` : null), theoPhien = new Map();
  for (const v of [...hang.ds.values()].sort((a, b) => a.tao_luc - b.tao_luc)) { const k = dau(v), n = nhom.get(v) ?? nhomCua(v); if (k && (!theoPhien.has(k) || (hang.ds.has(n) && !hang.ds.has(theoPhien.get(k))))) theoPhien.set(k, n); }
  for (const [v, n] of nhom) if (!hang.ds.has(n) && ![...hang.ds.values()].some((x) => x.nhom === n)) nhom.set(v, theoPhien.get(dau(v)) ?? n);
  for (const [v, n] of nhom) v.nhom = n;
  for (const n of new Set(nhom.values())) {
    const ds = caNhom(hang, { nhom: n }), moi = ds.filter((v) => nhom.has(v));
    let so = 0;
    for (const v of ds) {
      if (v.goc && !v.yeu_cau) v.xuat = true;
      if (!v.ban) v.ban = v.xuat && so ? ds.find((x) => x.id === v.goc)?.ban ?? so : so + 1;
      so = Math.max(so, v.ban);
    }
    if (!moi.some((v) => v.goc)) continue;
    // Tên người dùng tự đặt cho bản mới nhất được ưu tiên; không có thì lấy tên của bản cũ nhất.
    const ten = ds.map((v) => { const t = String(v.tieu_de ?? ''); return v.goc ? tenGoc(t) : t; }), rieng = ten.filter((t, i) => t && !t.endsWith('…') && t !== tieuDe(ds[i].prompt ?? ''));
    const chon = (rieng.at(-1) ?? ten.find(Boolean)) || tieuDe(ds[0].prompt ?? '') || 'Phim';
    for (const v of ds) if (v.tieu_de !== chon) { if (v.tieu_de) v.tieu_de_cu = v.tieu_de; v.tieu_de = chon; }
  }
  for (const v of cu) if (!v.dangBiGiu) try { hang.luu(v); } catch (e) { console.error('Không ghi được số bản:', e.message); }
  return cu.length;
}

/** "Hổ đua xe - ban 2 - 1080p.mp4". Bỏ ký tự Windows không cho đặt tên tệp. */
export function tenTai(v) {
  const ten = v.tieu_de.replace(/[\\/:*?"<>|\u0000-\u001f]/g, ' ').replace(/[. ]+$/, '').trim() || 'phim';
  return `${[...ten.toWellFormed()].slice(0, 100).join('').trim()} - ban ${v.ban ?? 1} - ${v.chat_luong === 'nhap' ? 'nhap' : CHAT_LUONG[v.chat_luong]?.ten ?? 'phim'}${{ doc: ' doc', vuong: ' vuong' }[v.ti_le] ?? ''}.mp4`;
}

/* ── Sửa một đoạn ── */
/** Đọc tu, den (giây trong phim đang có) và dai (độ dài mới của cả phim). Để trống là sửa cả phim, giữ độ dài. */
export function docDoan(d, v) {
  const co = (x) => x !== undefined && x !== null && x !== '', ra = {};
  const so = (x, ten) => { if (typeof x === 'string' && /^\s*\d+(:[0-5]?\d){1,2}([.,]\d+)?\s*$/.test(x)) return Math.round(x.trim().replace(',', '.').split(':').reduce((t, k) => t * 60 + Number(k), 0) * 100) / 100; const n = typeof x === 'number' || (typeof x === 'string' && /^\d+([.,]\d+)?$/.test(x.trim())) ? Number(String(x).replace(',', '.')) : NaN; if (!Number.isFinite(n) || n < 0) throw new SaiYeuCau(`Ô ${ten} phải là số giây, hoặc phút:giây như 1:25.`); return Math.round(n * 100) / 100; };
  if (co(d?.dai)) {
    const n = docDai(so(d.dai, 'Độ dài'));
    if (n !== v.dai) Object.assign(ra, { dai: n, dai_cu: v.dai });
  }
  if (co(d?.tu) || co(d?.den)) {
    const het = Math.max(v.dai, ra.dai ?? 0), tu = co(d.tu) ? so(d.tu, 'Từ') : 0, den = co(d.den) ? so(d.den, 'Đến') : het;
    if (tu >= het || den > het) throw new SaiYeuCau(`Phim chỉ dài ${String(het).replace('.', ',')} giây, hãy chọn đoạn nằm trong đó.`);
    if (den <= tu) throw new SaiYeuCau('Giây ở ô Đến phải lớn hơn giây ở ô Từ.');
    if (tu > 0 || den < het) Object.assign(ra, { tu, den });
  }
  return ra;
}

/* ── Ghép nhiều phim thành một tập ── */
const loiFf = (r, dau) => { const s = `${r.loi ?? ''} ${r.duoi.join(' ')}`; return laHetDia(s) ? new Error('Ổ đĩa đã đầy nên không ghép được. Dọn bớt chỗ trống rồi bấm Làm lại.') : new Error(`${dau}: ${r.duoi.filter((x) => !/^\w+=/.test(x)).slice(-2).join(' ').slice(0, 300) || r.loi || 'ffmpeg dừng giữa chừng'}`); };

/** Độ dài hình thật của phim.mp4, gồm cả màn logo mở đầu và kết; tệp không đọc được thì tính từ lựa chọn trong v. */
function daiThat(hang, v) {
  const tinh = v.dai + (v.mo_dau_s ?? 0) + (v.logo && !v.thieu_logo && existsSync(hang.d(v.id, 'phim_sach.mp4')) ? lechKet(v.logo) : 0), do_ = docMp4(hang.d(v.id, 'phim.mp4')).hinh;
  return Math.round((do_ > 0 ? do_ : tinh) * FPS) / FPS;
}
/** Mọi phim cùng khung thì tập giữ khung đó, khác nhau thì khung ngang. */
const khungChung = (ds) => { const k = new Set(ds.map((v) => v?.ti_le ?? 'ngang')); return k.size === 1 ? [...k][0] : 'ngang'; };
const congDai = (ds) => Math.round(ds.reduce((n, g) => n + g.dai, 0) * 1000) / 1000;

/** Chuẩn hóa từng phim về cùng cỡ, đúng số khung, luôn có tiếng (phim câm thì rãnh im), rồi nối thẳng không mã hóa lại hình. */
export async function ghepPhim(hang, v, lan) {
  // Người dùng có thể bật tắt logo hoặc vẽ lại một phim trong lúc tập chờ tới lượt, nên đo lại ngay trước khi ghép.
  for (const g of v.ghep) { const x = hang.ds.get(g.id); if (x && coPhim(hang, g.id)) g.dai = daiThat(hang, x); }
  v.dai = congDai(v.ghep); v.ti_le ??= khungChung(v.ghep.map((g) => hang.ds.get(g.id)));
  const [rong, cao] = coHinh(v), ff = timFfmpeg(), tam = hang.d(v.id, 'ghep'), ra = hang.d(v.id, 'ghep', 'tap.mp4');
  const tong = v.ghep.reduce((n, g) => n + Math.round(g.dai * FPS), 0), t0 = Date.now();
  Object.assign(v, { trang_thai: 'render', buoc: 'Đang ghép các phim', khung: 0, tong, con_lai: undefined }); hang.luu(v);
  rmSync(tam, { recursive: true, force: true }); mkdirSync(tam, { recursive: true });
  try {
    let xong = 0;
    for (const [i, g] of v.ghep.entries()) {
      const f = hang.d(g.id, 'phim.mp4'), n = Math.round(g.dai * FPS), giay = n / FPS, mo = Math.min(MO_DAN, giay / 3), ten = `Phim “${g.ten}”`;
      if (!coPhim(hang, g.id)) throw new Error(`${ten} không còn tệp video. Vẽ lại phim đó hoặc ghép tập mới không có nó.`);
      const tin = await hang.chayCho(lan, ff, ['-hide_banner', '-nostdin', '-i', f], { hanGiay: 60 }), cau = tin.duoi.join('\n');
      if (!/Stream #.*: Video:/.test(cau)) throw loiFf(tin, `${ten} bị hỏng`);
      const am = /Stream #.*: Audio:/.test(cau);
      const hinh = [`scale=${rong}:${cao}:force_original_aspect_ratio=decrease:out_color_matrix=bt709:out_range=tv`, `pad=${rong}:${cao}:(ow-iw)/2:(oh-ih)/2`, 'setsar=1', `fps=${FPS}`, 'tpad=stop=-1:stop_mode=clone', `trim=end_frame=${n}`, 'setpts=PTS-STARTPTS', `fps=${FPS}`, // ffmpeg 7.0 quên tốc độ khung sau setpts nên phải nhắc lại
        ...(v.chuyen === 'mo' && i > 0 ? [`fade=t=in:st=0:d=${mo}`] : []), ...(v.chuyen === 'mo' && i < v.ghep.length - 1 ? [`fade=t=out:st=${giay - mo}:d=${mo}`] : []), 'format=yuv420p', 'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709']; // từ ffmpeg 7.1 thẻ màu phải nằm trên khung hình
      const r = await hang.chayCho(lan, ff, ['-y', '-nostdin', '-loglevel', 'error', '-progress', 'pipe:1', '-i', f, ...(am ? [] : ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']),
        '-filter_complex', `[0:v:0]${hinh.join(',')}[v];[${am ? '0:a:0' : '1:a:0'}]aresample=48000:async=1:first_pts=0,aformat=sample_fmts=s16:channel_layouts=stereo,apad,atrim=end_sample=${n * 2000},asetpts=PTS-STARTPTS[a]`, '-map', '[v]', '-map', '[a]',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-video_track_timescale', '12288', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'pcm_s16le', path.join(tam, `doan_${i}.mov`)],
      { dong: (d) => { const m = /^frame=\s*(\d+)/.exec(d); if (!m || lan.huy) return; v.khung = Math.min(tong, xong + +m[1]); const s = (Date.now() - t0) / 1000; if (v.khung) v.con_lai = Math.round((s / v.khung) * (tong - v.khung)); } });
      if (r.ma !== 0) throw loiFf(r, `Không ghép được ${ten.toLowerCase()}`);
      v.khung = xong += n;
    }
    v.con_lai = undefined; v.buoc = 'Đang nối thành một tập';
    writeFileSync(path.join(tam, 'ds.txt'), v.ghep.map((_, i) => `file 'doan_${i}.mov'\n`).join(''));
    const r = await hang.chayCho(lan, ff, ['-y', '-nostdin', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(tam, 'ds.txt'), '-map', '0:v', '-map', '0:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', ra]);
    if (r.ma !== 0) throw loiFf(r, 'Không nối được các phim');
    await chacDan(ra); await doiTen(ra, hang.d(v.id, 'phim.mp4'));
    const bia = v.ghep.map((g) => ['bia.png', 'xem_thu.png'].map((f) => hang.d(g.id, f)).find((f) => existsSync(f))).find(Boolean);
    if (bia) await chepTep(bia, hang.d(v.id, 'bia.png'));
    v.giay_lam = Math.round((Date.now() - t0) / 1000); v.card = 'phần ghép video';
  } finally { await xoaDan(tam, { retryDelay: 100 }).catch(() => { /* đang bị giữ */ }); }
}

/** Mở thư mục bằng trình quản lý tệp của máy. dir do app tự ghép từ mã phim, không lấy chữ của người gửi. */
export function moThuMuc(dir) {
  if (process.env.NTV_KHONG_MO) return Promise.resolve();
  const win = process.platform === 'win32', lenh = win ? path.win32.join(process.env.SystemRoot || 'C:\\Windows', 'explorer.exe') : 'xdg-open';
  return new Promise((ok, hong) => {
    // explorer tách tham số ở dấu phẩy nên phải tự bọc ngoặc kép; tên thư mục trên Windows không thể có ngoặc kép.
    const con = spawn(lenh, [win ? `"${dir}"` : dir], { stdio: 'ignore', detached: true, windowsVerbatimArguments: win });
    con.on('error', () => hong(new SaiYeuCau(`Không mở được thư mục. Bạn tự mở theo đường dẫn: ${dir}`))).on('spawn', () => { con.unref(); ok(); });
  });
}

export class ThuVien {
  constructor(hang, { mo = moThuMuc, don = true } = {}) { this.hang = hang; this.mo = mo; this.nho = new Map(); this.dangDon = null; if (don) this.donRac().catch((e) => console.error('Chưa dọn được Thùng rác:', e.message)); }

  /** Mã phim người dùng gửi; caNhom thì gồm mọi bản của những phim đó. */
  docIds(d, caNhomLuon = false) {
    if (!Array.isArray(d?.ids) || !d.ids.length) throw new SaiYeuCau('Hãy chọn ít nhất một phim.');
    if (d.ids.length > 20000) throw new SaiYeuCau('Chọn quá nhiều phim một lần, hãy chia làm vài lượt.');
    const ds = d.ids.map((id) => this.hang.lay(id)); // mã lạ thì lay() báo không tìm thấy
    return [...new Set(caNhomLuon || d.ca_nhom === true ? ds.flatMap((v) => caNhom(this.hang, v)) : ds)].filter((v) => !this.hang.dangXoa.has(v.id));
  }

  /** Ghi ra đĩa trước, được rồi mới đổi trong bộ nhớ: lỗi ghi thì hai bên vẫn giống nhau. */
  ghi(v, doi) { this.hang.luu({ ...v, ...doi }); Object.assign(v, doi); for (const k of Object.keys(doi)) if (doi[k] === undefined) delete v[k]; }

  /** Bỏ vào Thùng rác: kiểm hết rồi mới ghi, vướng giữa chừng thì trả lại. Trả về đúng những mã vừa bỏ, dùng cho Hoàn tác. */
  bo(d) {
    const ds = this.docIds(d).filter((v) => !v.xoa_luc), luc = Date.now(), dang = ds.find((v) => this.hang.dang?.v === v), xong = [];
    if (dang) throw new SaiYeuCau(`“${dang.tieu_de}” đang được làm. Bấm Dừng vẽ ở trang của phim đó trước, rồi hãy xóa.`);
    try {
      for (const v of ds) { const cu = { trang_thai: v.trang_thai, buoc: v.buoc, xoa_luc: undefined, xoa_cho: undefined }; this.ghi(v, { xoa_luc: luc, ...(v.trang_thai === 'cho' ? { trang_thai: 'huy', buoc: 'Đã hủy', xoa_cho: true } : {}) }); xong.push([v, cu]); }
    } catch (e) { for (const [v, cu] of xong) try { this.ghi(v, cu); } catch { /* đĩa vẫn lỗi: phim nằm trong Thùng rác, còn lấy lại được */ } throw e; }
    return ds.map((v) => v.id);
  }

  /** Hoàn tác ngay thì phim đang chờ được trả về hàng chờ; lấy lại từ Thùng rác thì vẫn là đã hủy. */
  khoiPhuc(d) {
    if (Array.isArray(d?.ids) && d.ids.some((id) => this.hang.dangXoa.has(id))) throw new SaiYeuCau('Phim này đang được xóa hẳn nên không lấy lại được nữa.');
    const ds = this.docIds(d).filter((v) => v.xoa_luc);
    for (const v of ds) this.ghi(v, { xoa_luc: undefined, sap_don: undefined, xoa_cho: undefined, ...(d.hoan_tac === true && v.xoa_cho ? { trang_thai: 'cho', buoc: 'Đang chờ tới lượt' } : {}) });
    this.hang.keTiep(); return ds.map((v) => v.id);
  }

  /** Xóa hẳn các phim được chọn, trả lời khi đã xóa xong. Bấm đúp thì lần sau chờ cùng lượt đang xóa. */
  async xoaHan(d) {
    const h = this.hang, cu = Array.isArray(d?.ids) ? [...new Set(d.ids.filter((id) => h.dangXoa.has(id)))] : [], cho = new Set(cu.map((id) => h.dangXoa.get(id))), moi = cu.length ? d.ids.filter((id) => !cu.includes(id)) : d?.ids;
    const ds = cu.length && !moi.length ? [] : this.docIds({ ...d, ids: moi });
    if (ds.some((v) => !v.xoa_luc)) throw new SaiYeuCau('Chỉ xóa hẳn được phim đang ở Thùng rác.');
    for (const v of ds) h.khongBan(v.id);
    const hua = ds.length ? this.xoaLoat(ds, async () => { for (const v of ds) { const x = await banDangCan(h, v, ds); if (x) throw new SaiYeuCau(`“${v.tieu_de}” còn những chương đã vẽ mà bản ${x.ban ?? 1} đang làm dở sẽ dùng lại. Làm xong bản đó, hoặc xóa luôn bản đó, rồi hãy xóa hẳn bản này.`); } return ds; }) : null;
    const hong = (await Promise.all([...cho, hua])).flatMap((x) => x ?? []).filter((id) => cu.includes(id) || ds.some((v) => v.id === id)).length;
    if (hong) throw new SaiYeuCau(`Còn ${hong} phim chưa xóa được vì tệp đang mở ở chương trình khác. Đóng chương trình đó rồi thử lại.`);
    return [...cu, ...ds.map((v) => v.id)];
  }

  /** Xóa lần lượt từng phim, lượt sau chờ lượt trước. Ngay từ đầu mọi phim trong lượt đã thôi hiện và không lấy lại được; phim nào xóa không được thì hiện lại trong Thùng rác.
   *  loc(): xem lại lần cuối, trả về những phim được xóa. Trả về mã các phim xóa không được. */
  xoaLoat(ds, loc) {
    const h = this.hang, truoc = this.dangDon; h.tienXoa = { xong: h.tienXoa?.xong ?? 0, tong: (h.tienXoa?.tong ?? 0) + ds.length };
    const hua = this.dangDon = (async () => {
      await truoc?.catch(() => {}); let con = ds.length; const hong = [], xong = (v) => { h.dangXoa.delete(v.id); con--; h.tienXoa.xong++; };
      try {
        const xoa = await loc(); for (const v of ds) if (!xoa.includes(v)) xong(v);
        for (const v of xoa) { try { if (h.tatHan) throw new Error('App đang tắt'); await this.xoaTep(v.id); } catch (e) { hong.push(v.id); console.error(`Chưa xóa được phim ${v.id}:`, e.message); } xong(v); }
        return hong;
      } finally { for (const v of ds) h.dangXoa.delete(v.id); h.tienXoa.xong += con; if (this.dangDon === hua) { this.dangDon = null; h.tienXoa = null; } }
    })();
    for (const v of ds) h.dangXoa.set(v.id, hua); return hua;
  }

  /** Xóa phim.mp4 trước (tệp hay bị chương trình khác mở nhất) và viec.json sau cùng: vướng thì phim còn nguyên trong Thùng rác. */
  async xoaTep(id) {
    const h = this.hang, d = h.d(h.lay(id, true).id), xoa = (f) => xoaDan(path.join(d, f), { maxRetries: 3, retryDelay: 100 }); h.khongBan(id);
    if (existsSync(d)) { await xoa('phim.mp4'); for (const f of await readdir(d)) if (f !== 'viec.json') await xoa(f); }
    await h.xoaThuMuc(id); this.nho.delete(id);
  }

  /** Đồng hồ máy có thể sai: lần đầu thấy quá hạn chỉ đánh dấu, mở app lại sau đó ít nhất một ngày mà vẫn quá hạn mới xóa. Đánh dấu thì làm ngay, xóa thì làm dần; trả về số phim đã xóa. */
  async donRac(nay = Date.now()) {
    const ds = [];
    for (const v of [...this.hang.ds.values()]) {
      if (typeof v.xoa_luc !== 'number') continue;
      try {
        if (v.xoa_luc > nay || v.xoa_luc < v.tao_luc) this.ghi(v, { xoa_luc: nay, sap_don: undefined });
        else if (nay - v.xoa_luc <= GIU_NGAY * NGAY || v.sap_don > nay) { if (v.sap_don) this.ghi(v, { sap_don: undefined }); }
        else if (!v.sap_don) this.ghi(v, { sap_don: nay });
        else if (nay - v.sap_don >= NGAY && !this.hang.dangXoa.has(v.id)) ds.push(v);
      } catch (e) { console.error('Chưa dọn được Thùng rác:', e.message); }
    }
    if (!ds.length) return 0; let duoc = [];
    const hong = await this.xoaLoat(ds, async () => { for (const v of ds) if (!await banDangCan(this.hang, v)) duoc.push(v); return duoc; }); return duoc.length - hong.length;
  }

  sao(d) { const sao = d.sao === true, ds = this.docIds(d, true); for (const v of ds) if (!!v.sao !== sao) this.ghi(v, { sao: sao || undefined }); }

  /** Vẽ lại từ cảnh đã có (hoặc ghép lại), không gọi Claude. */
  veLai(id) {
    const v = this.dungDuoc(id);
    if (v.trang_thai !== 'xong') throw new SaiYeuCau('Phim này chưa làm xong.');
    if (coPhim(this.hang, id)) throw new SaiYeuCau('Phim vẫn còn tệp, không cần vẽ lại.');
    if (!v.ghep && !this.hang.coCanh(id)) throw new SaiYeuCau('Tệp cảnh của phim cũng đã mất nên không vẽ lại được. Hãy làm phim mới từ lời kể cũ.');
    mkdirSync(this.hang.d(id), { recursive: true });
    // Bỏ tệp cụt trước, kẻo hàng đợi thấy còn tệp mà tưởng đã vẽ xong. Bản chưa chữ còn lành thì chỉ phải ghép lại, không vẽ lại.
    for (const t of ['phim.mp4', 'phim_sach.mp4']) if (!lanh(this.hang.d(id, t))) rmSync(this.hang.d(id, t), { force: true });
    if (v.bia_luc && existsSync(this.hang.d(id, 'bia.png'))) copyFileSync(this.hang.d(id, 'bia.png'), this.hang.d(id, 'bia_giu.png'));
    this.hang.doiVaGhi(v, { trang_thai: 'cho', buoc: 'Đang chờ tới lượt', xep_luc: Date.now(), canh_xong: true, ve_lai: true, khung: undefined, loi: undefined, ma_loi: undefined, loi_ky_thuat: undefined });
    this.hang.keTiep();
  }

  dungDuoc(id) { const v = this.hang.lay(id); if (v.xoa_luc) throw new SaiYeuCau('Phim đang ở Thùng rác. Khôi phục rồi làm tiếp.'); return v; }

  ghep(d) {
    if (!Array.isArray(d?.ids) || d.ids.length < 2) throw new SaiYeuCau('Chọn ít nhất hai phim để ghép.');
    if (d.ids.length > GHEP_NHIEU_NHAT) throw new SaiYeuCau(`Mỗi tập ghép tối đa ${GHEP_NHIEU_NHAT} phim.`);
    if (!['thang', 'mo'].includes(d.chuyen)) throw new SaiYeuCau('Kiểu chuyển cảnh không hợp lệ.');
    const ds = d.ids.map((id) => this.dungDuoc(id));
    for (const v of ds) if (v.trang_thai !== 'xong' || !coPhim(this.hang, v.id)) throw new SaiYeuCau(`Phim “${v.tieu_de}” chưa có tệp video để ghép.`);
    const cl = ds.map((v) => v.chat_luong).sort((a, b) => CHAT_LUONG[b].cao - CHAT_LUONG[a].cao)[0], ghep = ds.map((v) => ({ id: v.id, ten: v.tieu_de, dai: daiThat(this.hang, v) }));
    return this.hang.them({ prompt: `Ghép ${ds.length} phim: ${ds.map((v) => v.tieu_de).join(', ')}`.slice(0, 6000), tieu_de: docTen(d.ten || tieuDe(`Tập phim: ${ds[0].tieu_de}`)), boi_canh: 'tu_chon', nhan_vat: [], loi_thoai: [], chat_luong: cl, nhap_net: ds.some((v) => v.nhap_net) || undefined, ti_le: khungChung(ds), dai: congDai(ghep), chuyen: d.chuyen, ghep }, () => {});
  }

  /** Lấy khung hình đang xem làm ảnh bìa. */
  async datBia(id, giay) {
    const v = this.dungDuoc(id), f = this.hang.d(id, 'phim.mp4');
    if (v.trang_thai !== 'xong' || !coPhim(this.hang, id)) throw new SaiYeuCau('Phim chưa có tệp video.');
    if (typeof giay !== 'number' || !(giay >= 0 && giay <= v.dai + .5)) throw new SaiYeuCau('Khung hình không nằm trong phim.');
    const k = Math.min(Math.round(v.dai * FPS) - 1, Math.floor(giay * FPS + 1e-3)), tam = this.hang.d(id, `bia_${randomBytes(4).toString('hex')}.png`);
    try {
      const r = await hoi(timFfmpeg(), ['-y', '-nostdin', '-loglevel', 'error', '-ss', String(Math.max(0, (k - .5) / FPS)), '-i', f, '-frames:v', '1', '-update', '1', '-vf', "scale='min(1280,iw)':-2", tam], { hanGiay: 60 });
      if (r.ma !== 0 || !existsSync(tam)) throw new SaiYeuCau('Không lấy được khung hình này. Thử dừng ở chỗ khác.');
      await doiTen(tam, this.hang.d(id, 'bia.png'));
    } finally { rmSync(tam, { force: true }); }
    v.bia_luc = Date.now(); this.hang.luu(v);
  }

  async dungLuong(v) {
    const khoa = [v.trang_thai, v.xong_luc, v.bia_luc].join('|'), cu = this.nho.get(v.id);
    if (cu?.khoa === khoa) return cu.byte;
    const dem = async (d) => { let n = 0; for (const x of await readdir(d, { withFileTypes: true }).catch(() => [])) { const f = path.join(d, x.name); n += x.isDirectory() ? await dem(f) : x.isFile() ? await stat(f).then((s) => s.size / (s.nlink || 1), () => 0) : 0; } return n; };
    const byte = Math.round(await dem(this.hang.d(v.id))); // chương dùng chung với bản khác thì chia đều cho các bản
    if (this.hang.dang?.v !== v) this.nho.set(v.id, { khoa, byte });
    return byte;
  }

  /** Những thứ phải đọc ổ đĩa, nên trang chỉ hỏi khi mở Thư viện chứ không hỏi mỗi giây. */
  async tongQuan() {
    const dung_luong = {}, mat_tep = [], con = (v) => !this.hang.dangXoa.has(v.id) && this.hang.ds.has(v.id), ds = [...this.hang.ds.values()].filter(con), nghi = nhipNghi();
    for (const v of ds) { await nghi(); if (v.trang_thai === 'xong' && con(v) && !coPhim(this.hang, v.id)) { mat_tep.push(v.id); this.nho.delete(v.id); } }
    await Promise.all(ds.map(async (v) => { dung_luong[v.id] = await this.dungLuong(v); }));
    const thung_rac = ds.filter((v) => v.xoa_luc && con(v)).sort((a, b) => b.xoa_luc - a.xoa_luc || a.tao_luc - b.tao_luc).map(({ id, nhom, ban, xuat, tieu_de, chat_luong, dai, trang_thai, xoa_luc, bia_luc }) => ({ id, nhom, ban, xuat, tieu_de, chat_luong, dai, trang_thai, xoa_luc, bia_luc, co_bia: this.hang.bia(id) !== null }));
    return { dung_luong, mat_tep, thung_rac, giu_ngay: GIU_NGAY };
  }

  thuMuc(id) { const d = this.hang.d(this.hang.lay(id).id); if (!existsSync(d)) throw new SaiYeuCau('Thư mục của phim này không còn trên máy.'); return d; }

  /** Lệnh gửi lên máy chủ. Trả về { ma, than } hoặc null khi không phải việc của Thư viện. */
  async lenh(url, d) {
    let m;
    if ((m = /^\/api\/thu-vien\/(bo|khoi-phuc|xoa-han|sao|ghep)$/.exec(url))) {
      if (m[1] === 'bo') return { than: { ids: this.bo(d) } };
      if (m[1] === 'khoi-phuc') return { than: { ids: this.khoiPhuc(d) } };
      if (m[1] === 'xoa-han') return { than: { ids: await this.xoaHan(d) } };
      if (m[1] === 'ghep') return { ma: 201, than: { id: this.ghep(d).id } };
      this.sao(d); return { than: null };
    }
    if (url === '/api/mo-thu-muc') { await this.mo(d.id === undefined ? this.hang.goc : this.thuMuc(d.id)); return { than: null }; }
    if ((m = /^\/api\/viec\/([a-z0-9]{6,40})\/(ve-lai|mo-thu-muc|dat-bia)$/.exec(url))) {
      const [, id, lam] = m;
      if (lam === 've-lai') this.veLai(id);
      if (lam === 'dat-bia') await this.datBia(id, d.giay);
      if (lam === 'mo-thu-muc') await this.mo(this.thuMuc(id));
      return { than: null };
    }
    return null;
  }
}
