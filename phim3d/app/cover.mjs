// Mục Cover video: cất video mẫu, mổ ra số liệu, nhờ Claude phân tích và viết bản dựng, rồi đưa vào hàng làm phim có sẵn.
// Mỗi video một thư mục cover/<mã>/. Video người dùng nạp là dữ liệu lạ: chỉ ffmpeg đọc, khóa định dạng và khóa mạng; mọi bước sau dùng bản mp4 app tự ghi lại.
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, createReadStream, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { open, readdir } from 'node:fs/promises';
import path from 'node:path';
import { chay, doiTen } from './tien_trinh.mjs';
import { docHelp, docSuKien, dutNgang, giaiThichLoi, khongCoModel, thamSoGoiY, thamSoXemAnh, timClaude } from './claude.mjs';
import { APP, PHIM3D, envClaude, envDung, pythonMoiTruong, timFfmpeg } from './moi_truong.mjs';
import { AM_SAN, AN, BOI_CANH, CHAT_LUONG, HIEU_UNG, RIENG, SaiYeuCau, THU, XE, docModel, tenCua } from './kho.mjs';
import { BANG_DV, MAU, laLoaiDV } from './mau_san.mjs';
import { docBen, ghiBen } from './ben_vung.mjs';
import { canTrong } from './o_dia.mjs';
import { giuThuc } from './giu_thuc.mjs';
import { quaNgu } from './gio_thuc.mjs';
import { BoCongCu } from './cover_tai.mjs';
import { DAI_NHAT, DAI_PHIM, DOC_DUOC, KHONG_CHU_LON, TIENG, VAI_DAI, VAI_NGAN, VAO, chepBanDung, chiaDoan, chu, docBanDung, docCheDo, docPhanTich, doiTenGoi, giuEdit, boChuLap, botTrenCao, laHat, tiengPhim, giuSoCau, gopLoi, gopTenGoi, KE_BANG, layJson, loiKe, nhacPhanTich, nhacTom, nhacViet, raKichBan, so3, tongMau, vaoKhung, vaoKichBan } from './cover_viet.mjs';
import { beCuDai, chiaKhuc, chiaPhan, khucViet, lapDanYCover } from './cover_dai.mjs';
import { dienDuoc, doanVai, dongTacPhan, ganCapGiua, ganGocMay, vaiLuc, vaiTungCu } from './cover_dien.mjs';
import { chepTep, xoaDan } from './khong_dung.mjs';
import { KHOA as KHOA_NANG, cauCho } from './khoa_nang.mjs';
import { chepMotChuong, docDy, maChuong } from './phim_dai.mjs';
import { chamDiem, choTrang, docCham, loiSua, loiSuaHinh } from './cover_diem.mjs';

export const KHO_COVER = process.env.NTV_COVER || path.join(PHIM3D, 'cover');
export const MA_CV = /^cv_[a-z0-9]{8}$/, NANG_NHAT = 16 * 1024 ** 3, DAI_VIDEO = DAI_PHIM;
const NHIEU = 100, SUA_NHIEU = 2;
const DA_DUNG = () => new SaiYeuCau('Đã dừng.');
/** Chỉ các hộp đựng video thường gặp, chỉ tệp trên máy: danh sách phát hay đường mạng giấu trong tệp đều bị từ chối. */
const DINH_DANG = 'mov,matroska,webm,avi,flv,asf,mpegts,mpeg,ogg', KHOA = ['-hide_banner', '-nostdin', '-protocol_whitelist', 'file', '-format_whitelist', DINH_DANG];
export const thamSoSach = (vao, ra) => [...KHOA, '-y', '-loglevel', 'error', '-i', vao, '-map', '0:v:0', '-map', '0:a:0?', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1', '-t', String(DAI_VIDEO), '-vf', "scale='trunc(min(1280,iw*sar)/2)*2':-2,setsar=1,fps=24,format=yuv420p", '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-g', '24', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-ar', '44100', '-movflags', '+faststart', ra];

const docJson = (f) => { try { return JSON.parse(readFileSync(f, 'utf8')); } catch { return null; } };
const so = (x, a, b, mac) => { const n = typeof x === 'number' || typeof x === 'string' && x.trim() ? Number(x) : NaN; return Number.isFinite(n) ? Math.min(b, Math.max(a, n)) : mac; };

/** Nhân vật và bối cảnh đang dùng được trong kho. */
export function layKho() {
  const r = [...RIENG.values()].filter((c) => !AN.has(c.ma)), mau = [...MAU.values()].filter((c) => !AN.has(c.ma)), gon = (c) => ({ ma: c.ma, ten: c.ten, tinh: c.tinh ?? '' });
  return { nhan_vat: [...r.filter((c) => c.nhom === 'nhan_vat').map((c) => ({ ma: c.ma, ten: c.ten, tinh: c.tinh ?? '' })), ...Object.entries({ ...THU, ...XE }).filter(([m]) => !AN.has(m)).map(([ma, x]) => ({ ma, ten: x.ten, tinh: x.tinh })), ...mau.filter((c) => c.nhom === 'nhan_vat' && !laLoaiDV(c.loai)).map(gon), ...mau.filter((c) => laLoaiDV(c.loai)).map((c) => ({ ma: c.ma, ten: c.ten, tinh: `${BANG_DV.loai[c.loai].ten.toLowerCase()}, có tay chân` }))],
    boi_canh: [...r.filter((c) => c.nhom === 'boi_canh').map((c) => ({ ma: c.ma, ten: c.ten })), ...['rung', 'pho'].filter((m) => !AN.has(m)).map((ma) => ({ ma, ten: BOI_CANH[ma] })), ...mau.filter((c) => c.nhom === 'boi_canh').map((c) => ({ ma: c.ma, ten: c.ten }))] };
}
/** Cao độ giữa của 10 giọng Supertonic 3, đo bằng cùng một câu; và của các nhân vật có sẵn. Để giọng trầm vào nhân vật to. */
const F0 = [208, 262, 198, 208, 192, 155, 112, 108, 128, 96], F0_NV = { ho: 142, soi: 212, te: 100, sau: 128, dom_dom: 262, lam_lam: 208, bac_buyt: 108, cuu_hoa: 198, ben_ut: 155, gio: 208, xe_may: 262, xe_dap: 262, canh_sat: 142, cuu_thuong: 208, may_xuc: 108, tau_hoa: 112, may_bay: 262, thuyen: 155, quai_thu: 96, quai_buyt: 96, quai_ham_doc: 128, quai_cop: 96, quai_bac_do: 112 };
export function chiaGiong(nv, cao = {}) {
  const con = new Set(F0.keys()), ra = {};
  for (const m of nv) { if (!con.size) for (const i of F0.keys()) con.add(i); const muon = F0_NV[m] ?? cao[m] ?? 180, g = [...con].reduce((a, i) => (Math.abs(Math.log(F0[i] / muon)) < Math.abs(Math.log(F0[a] / muon)) ? i : a)); ra[m] = g; con.delete(g); }
  return ra;
}

const BUOC = [['doc', 'Đọc video', .15], ['tieng', 'Tách giọng nói và nhạc', .25], ['cat', 'Tìm từng cú máy, đo máy quay', .15], ['loi', 'Nghe và chép lời', .25], ['claude', 'Claude tìm vai và nơi', .2]];
const MAY_TRANG = { 'đứng yên': 'yen', 'cầm tay': 'cam_tay', 'đẩy vào': 'day_vao', 'kéo ra': 'keo_ra', 'lia sang trái': 'lia', 'lia sang phải': 'lia', 'ngẩng lên': 'lia_doc', 'cúi xuống': 'lia_doc' };
const hai = (n) => String(n).padStart(2, '0');

/** Đưa hinh.json về khuôn so_lieu: mốc đúng khung 1/24, dấu theo hướng hình trôi, mỗi giây. null khi số liệu không dùng được. */
export function ghepHinh(sl, h) {
  const n = sl.khung, cu = Array.isArray(h?.cu) ? h.cu : []; if (!cu.length || Math.abs(h.dai - sl.dai) > .3) return null; const moc = [0]; for (const c of cu.slice(1)) { const k = Math.round(c.tu * 24); if (!(k - moc.at(-1) >= 2 && n - k >= 2)) return null; moc.push(k); } moc.push(n);
  const TEN = { tien: 'đẩy vào', lui: 'kéo ra', dung_yen: 'đứng yên', cam_tay: 'cầm tay', rung: 'cầm tay' }, LIA = { trai: 'lia sang trái', phai: 'lia sang phải', len: 'ngẩng lên', xuong: 'cúi xuống' };
  return { ...sl, cu: cu.map((c, i) => { const tu = moc[i], den = moc[i + 1], g = (den - tu) / 24, m = c.may ?? {}, gan = sl.cu.reduce((a, y) => { const d = Math.min(y.den * 24, den) - Math.max(y.tu * 24, tu); return d > a.d ? { d, y } : a; }, { d: -1, y: sl.cu[0] }).y, coSo = m.tin > .3 && [m.dx, m.dy, m.zoom].every(Number.isFinite) && m.zoom > 0;
    return { so: i + 1, tu: so3(tu / 24), den: so3(den / 24), vao: !i ? 'dau' : Object.hasOwn(VAO, c.chuyen) ? c.chuyen : 'hoa', chuyen: gan.chuyen, may: coSo ? { ngang: +(-m.dx / g).toFixed(4), doc: +(m.dy / g).toFixed(4), phong: +(Math.log(m.zoom) / g).toFixed(4), rung: m.rung ?? 0, tin: m.tin } : gan.may, ten_may: TEN[m.kieu] ?? (m.kieu === 'lia' ? LIA[m.huong] : null) ?? gan.ten_may, mau: gan.mau }; }) };
}

/** Cú dưới 5 khung là chớp sáng hay máy tìm nhầm chỗ cắt: dựng theo thì phim chớp một hình. Nhập vào cú dài hơn ở bên cạnh, số đo lấy của cú đó. */
export function gopCuNgan(cu, it = 5) {
  const ra = cu.map((c) => ({ ...c })), khung = (c) => Math.round((c.den - c.tu) * 24);
  for (;;) {
    const i = ra.findIndex((c) => khung(c) < it); if (i < 0 || ra.length < 2) break; const sau = i === 0 || i < ra.length - 1 && khung(ra[i + 1]) > khung(ra[i - 1]);
    if (sau) { ra[i + 1].tu = ra[i].tu; ra[i + 1].vao = ra[i].vao; } else ra[i - 1].den = ra[i].den; ra.splice(i, 1);
  }
  return ra.length === cu.length ? cu : ra.map((c, i) => ({ ...c, so: i + 1 }));
}

export class Cover {
  constructor({ hang, am, thuMuc = KHO_COVER, claude = timClaude, congCu = new BoCongCu(), coGiong = () => true, nhip = 2000 } = {}) {
    Object.assign(this, { hang, am, goc: thuMuc, timClaude: claude, cc: congCu, coGiong, help: null, viec: null, viecNhe: null, cho: [], dangCho: new Set(), batSom: new Set(), ds: new Map(), dangTat: false });
    for (const m of existsSync(thuMuc) ? readdirSync(thuMuc) : []) this.napMa(m);
    this.hen = setInterval(() => this.xemPhim().catch((e) => console.error('Chấm phim cover lỗi:', e)), nhip); this.hen.unref();
  }

  /** Đọc một video từ đĩa vào danh sách: lúc mở app, và lúc vừa lấy về từ bản cũ. */
  napMa(m) {
    if (!MA_CV.test(m)) return; const x = docBen(this.d(m, 'thong_tin.json'), (y) => y.ma === m).du;
    if (!x) { // app bị tắt lúc đang nhận tệp: chỉ còn video dở, không ai mở được nữa
      try { if (readdirSync(this.d(m)).every((f) => f === 'goc')) rmSync(this.d(m), { recursive: true, force: true }); } catch { /* lần sau dọn */ } return; }
    if (['cho', 'mo'].includes(x.trang_thai)) x.trang_thai = 'huy'; if (x.kb?.trang_thai === 'dang') x.kb = this.coTep(m, 'ban_dung.json') ? (x.chon = x.kb.truoc ?? x.chon, { trang_thai: 'xong' }) : { trang_thai: 'loi', loi: 'App bị tắt lúc Claude đang viết.' };
    this.ds.set(m, x);
  }

  d(ma, ...t) { return path.join(this.goc, ma, ...t); }
  coTep(ma, ten) { return !!docBen(this.d(ma, ten)).du; }
  lay(ma) { const x = typeof ma === 'string' && MA_CV.test(ma) && this.ds.get(ma); if (!x) throw Object.assign(new SaiYeuCau('Không tìm thấy video này.'), { ma: 404 }); return x; }
  /** Ghi hỏng (ổ đầy, tệp bị giữ) không được làm kẹt việc đang chạy: ghi nhật ký rồi đi tiếp. */
  ghi(x, ten, v) { if (!this.ds.has(x.ma)) return; try { ghiBen(this.d(x.ma, ten), JSON.stringify(v)).catch((e) => console.error(`Cover ${x.ma}: chưa ghi được ${ten}:`, e.message)); } catch (e) { console.error(`Cover ${x.ma}: chưa ghi được ${ten}:`, e.message); if (e instanceof SaiYeuCau) throw e; } }
  luu(x) { try { this.ghi(x, 'thong_tin.json', x); } catch { /* đã ghi nhật ký */ } }
  doc(x, ten) { return docBen(this.d(x.ma, ten)).du; }
  boTep(x, ...ds) { for (const f of ds) for (const h of ['', '.cu']) rmSync(this.d(x.ma, f + h), { force: true }); }

  /* ── Hàng chờ: mỗi lúc một việc nặng, việc sau tự chạy khi tới lượt ── */
  /** loai: mo | viet | ve | dong_tac | do. Trả về lời hứa của việc đó. */
  xep(ma, loai, f) {
    if (this.dangTat) throw new SaiYeuCau('App đang tắt.');
    const ac = new AbortController(), v = { ma, loai, phan: null, buoc: null, huy: () => ac.abort(), tinHieu: ac.signal };
    v.xong = new Promise((ok, hong) => { v.chay = () => giuThuc(() => { if (ac.signal.aborted) throw DA_DUNG(); return f(ac.signal, v); }).then(ok, hong); v.bo = () => hong(DA_DUNG()); }); v.xong.catch(() => {});
    if (loai !== 'do' && this.viec?.loai === 'do') this.viec.huy(); // đo phim là việc phụ, nhường việc người dùng vừa bấm
    this.cho.push(v); this.keTiep(); return v.xong;
  }
  /** Hai làn: 'viet' chỉ chờ Claude nên chạy riêng, không chặn việc nặng máy (mổ, vẽ, bắt động tác, đo); mỗi làn một việc một lúc. */
  keTiep() {
    for (const lan of ['viec', 'viecNhe']) {
      if (this[lan]) continue; const k = this.cho.findIndex((v) => (v.loai === 'viet') === (lan === 'viecNhe')); if (k < 0) continue;
      const v = this[lan] = this.cho.splice(k, 1)[0]; if (v.tiep) { const t = v.tiep; v.tiep = null; t(); continue; }
      v.chay().catch(() => {}); v.xong.catch(() => {}).then(() => { if (this[lan] === v) this[lan] = null; this.keTiep(); });
    }
  }
  dangCo(ma, loai) { return [this.viec, this.viecNhe, ...this.dangCho, ...this.cho].find((v) => v && v.ma === ma && (!loai || v.loai === loai)); }
  /** Dừng mọi việc của một video và chờ chúng dừng hẳn. */
  async dungHet(ma, loai) { const ds = [this.viec, this.viecNhe, ...this.dangCho, ...this.cho].filter((v) => v && (!ma || v.ma === ma) && (!loai || v.loai === loai)); this.cho = this.cho.filter((v) => !ds.includes(v)); for (const v of ds) if (v === this.viec || v === this.viecNhe || this.dangCho.has(v)) v.huy(); else v.bo(); await Promise.all(ds.map((v) => v.xong.catch(() => {}))); await new Promise((r) => setImmediate(r)); }
  async tat() { this.dangTat = true; clearInterval(this.hen); this.cc.dung(); await this.dungHet(); }
  noiLoi(e) { if (e instanceof SaiYeuCau) return e.message; console.error('Cover lỗi:', e); return e?.code === 'ENOSPC' ? 'Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi thử lại.' : 'App gặp lỗi khi làm việc này. Bấm thử lại.'; }

  async chayTt(lenh, ts, tinHieu, tc = {}) {
    const r = await chay(lenh, ts, { env: envDung(), cwd: this.goc, tinHieu, hanGiay: 3600, ...tc }).xong; if (tinHieu?.aborted) throw DA_DUNG();
    if (/no space left/i.test(r.duoi.join(' '))) throw Object.assign(new Error('đầy ổ'), { code: 'ENOSPC' }); return r;
  }
  /** Tách tiếng, nghe lời, bắt động tác, đo phim đều ăn vài GB bộ nhớ: máy dưới 16 GB thì xếp hàng chung với vẽ phim, xưởng, mô hình 3D.
   *  Khóa chỉ giữ quanh từng lần chạy Python, không quanh cả việc: việc 've' còn gọi sang hàng đợi vẽ phim, giữ khóa lúc đó thì hai bên chờ nhau mãi. */
  async py(tep, ts, tinHieu, bao) {
    const v = [this.viec, this.viecNhe, ...this.dangCho ?? []].find((k) => k && k.tinHieu === tinHieu), ten = `${{ mo: 'mổ video', dong_tac: 'bắt chuyển động trong video', ve: 'đọc lời cho phim cover', do: 'chấm phim cover' }[v?.loai] ?? 'việc ở mục Cover'}${v && this.ds.get(v.ma)?.ten ? ` “${this.ds.get(v.ma).ten}”` : ''}`;
    try { return await KHOA_NANG.giu(ten, () => { if (v) v.cho_may = undefined; return this.pyThat(tep, ts, tinHieu, bao); }, { loai: 'cover', tinHieu, khiCho: (t) => { if (v) v.cho_may = cauCho(t); } }); } catch (e) { throw tinHieu?.aborted ? DA_DUNG() : e; } finally { if (v) v.cho_may = undefined; }
  }
  async pyThat(tep, ts, tinHieu, bao) {
    let kq = null; const r = await this.chayTt(pythonMoiTruong(), [path.join(APP, tep), ...ts.map(String)], tinHieu, { dong: (d) => { if (!d.startsWith('@@COVER ')) return; try { const e = JSON.parse(d.slice(8)); if (e.xong) kq = e.xong; bao?.(e); } catch { /* dòng lạ */ } } });
    if (r.ma !== 0) { console.error(`${tep} ${ts[0]}:`, r.loi ?? r.duoi.slice(-6).join(' | ')); if (/No module named '(numpy|scipy|PIL)/.test(r.duoi.join(' '))) throw new SaiYeuCau('Bộ dựng hình cài chưa xong. Mở mục Cài đặt, bấm Cài phần còn thiếu, xong rồi bấm Thử lại.'); throw new Error(r.loi ?? r.duoi.at(-1) ?? tep); } return kq;
  }

  /* ── Danh sách, chi tiết theo hợp đồng với trang ── */
  phimCua(x) { const p = x.phim?.at(-1), v = p && this.phimNay(p); return v ? { p, v } : null; }
  phanMo(x) { const v = this.dangCo(x.ma, 'mo'); if (x.trang_thai === 'xong') return 1; let n = 0; for (const [ma, , w] of BUOC) { const t = this.buocXong(x, ma); n += t ? w : v && v === this.viec && v.buoc === ma ? w * (v.phan ?? .3) : 0; } return Math.min(1, +n.toFixed(3)); }
  buocXong(x, b) { const co = (f) => existsSync(this.d(x.ma, f)); return { doc: () => co('xem.mp4') && x.co_tieng !== undefined, tieng: () => x.co_tieng === false || co('giong.wav') || x.bo?.includes('tieng'), cat: () => co('so_lieu.json') && co('anh/xong'), loi: () => x.co_tieng === false || co('loi.json') || x.bo?.includes('loi'), claude: () => co('phan_tich.json') }[b](); }
  tom(x) { const f = this.phimCua(x); return { ma: x.ma, ten: x.ten, dai: x.dai ?? 0, byte: x.byte ?? 0, tao_luc: x.tao_luc, cua_toi: x.cua_toi, trang_thai: x.trang_thai, phan: this.phanMo(x), buoc: BUOC.find(([b]) => b === this.dangCo(x.ma, 'mo')?.buoc)?.[1] ?? null, loi: x.loi ?? null, co_bia: existsSync(this.d(x.ma, 'bia.jpg')), nguon: x.nguon, kich_ban: x.kb?.trang_thai ?? 'chua', phim: f?.v.id ?? null, diem: f && f.p.diem && f.p.diem.giai_doan === 'phim' ? f.p.diem.diem : null }; }
  tomTat() { return { cong_cu: this.cc.tinh(), gioi_han: { byte: NANG_NHAT, giay: DAI_VIDEO, phim_giay: DAI_PHIM, canh: DAI_NHAT, vai: [VAI_NGAN, VAI_DAI] }, tieng: TIENG, doc_duoc: [...DOC_DUOC], video: [...this.ds.values()].sort((a, b) => b.tao_luc - a.tao_luc).map((x) => this.tom(x)), cong_thuc: this.congThuc().map((c) => ({ ma: c.ma, ten: c.ten, so_cu: c.cu.length, dai: c.dai, bpm: c.nhip?.tin >= .45 ? c.nhip.nhip : null, tao_luc: c.luc, co_bia: false })) }; }
  chiTiet(ma) {
    const x = this.lay(ma), v = this.dangCo(ma, 'mo'), sl = this.doc(x, 'so_lieu.json'), pt = this.doc(x, 'phan_tich.json'), lo = this.doc(x, 'loi.json'), bd = this.doc(x, 'ban_dung.json'), f = this.phimCua(x), chu_ = { tieng: x.co_tieng === false ? 'Video không có tiếng' : x.bo?.includes('tieng') ? 'Không tách, nghe thẳng tiếng của video' : 'Đã tách giọng và nhạc', loi: x.co_tieng === false ? 'Video không có tiếng' : x.bo?.includes('loi') ? 'Chưa tải công cụ nghe lời, bạn tự gõ lời được' : `Chép được ${lo?.cau.length ?? 0} câu`, doc: x.rong ? `Hình ${x.rong} × ${x.cao}` : '', cat: sl ? `Tìm thấy ${sl.cu.length} cú máy` : '', claude: pt ? `Thấy ${pt.vai.length} vai, ${pt.noi.length} nơi` : '' };
    const cac_buoc = BUOC.map(([b, ten]) => { const xong = this.buocXong(x, b), dang = v && (v === this.viec || v.cho) && v.buoc === b; return { ma: b, ten, trang_thai: dang ? 'dang' : xong ? (x.bo?.includes(b) || (['tieng', 'loi'].includes(b) && x.co_tieng === false) ? 'bo' : 'xong') : x.trang_thai === 'loi' && x.buoc_loi === b ? 'loi' : 'cho', phan: dang ? v.phan : null, chu: xong && !dang ? chu_[b] : dang && v.cho ? v.cho : '' }; });
    const cuPt = new Map((pt?.cu ?? []).map((c) => [c.goc, c])), nhip = sl?.nhip?.tin >= .45 ? sl.nhip : null, wav = (t) => x.cua_toi === true && existsSync(this.d(ma, t));
    return { ...this.tom(x), cac_buoc, doan: x.doan ?? null, co_giong: wav('giong.wav') || wav('tieng.wav'), co_nhac: wav('nhac.wav'), chua_nghe: x.nguon === 'video' && !!x.bo?.includes('loi'), chua_tach: x.nguon === 'video' && !!x.bo?.includes('tieng'), dong_tac: x.dong_tac ?? null, dong_tac_dang: !!this.dangCo(ma, 'dong_tac'), loi_viec: x.loi_viec ?? null, ve_luon: x.ve_luon === true || x.phim?.at(-1)?.ve_luon === true, dang_ve: !!this.dangCo(ma, 've'), cho_may: this.dangCo(ma)?.cho_may ?? null, tieng_phim: this.tiengNen(x, pt),
      hinh: sl && { rong: x.rong ?? 16, cao: x.cao ?? 9, fps: 24, dai: sl.dai, cu: sl.cu.map((c) => { const p = cuPt.get(c.so); return { tu: c.tu, den: c.den, anh: x.nguon === 'video' ? [`cu_${hai(c.so)}.jpg`, `cu_${hai(c.so)}_a.jpg`, `cu_${hai(c.so)}_c.jpg`] : [], co_canh: p?.co ?? null, may: { kieu: MAY_TRANG[c.ten_may] ?? c.ten_may, dx: c.may?.ngang ?? 0, dy: c.may?.doc ?? 0, zoom: c.may?.phong ?? 0, xoay: 0 }, chuyen: c.vao === 'dau' ? 'cat' : c.vao, mau: c.mau?.mau ?? [], chu: p?.chu ? [{ tu: c.tu, den: c.den, noi_dung: p.chu, vi_tri: null, kieu: null }] : [], so_nguoi: p ? p.vai.length : null, ta: p?.ke ?? null }; }) },
      tieng: x.co_tieng === false || (!sl && !lo) ? null : { ngon_ngu: x.tieng ?? null, loi: (lo?.cau ?? []).map((l) => ({ tu: l.tu, den: l.den, chu: l.chu, nguoi: l.nguoi ?? null, tin: 1 })), nhac: nhip && sl.dai ? [{ tu: 0, den: sl.dai, bpm: nhip.nhip, nhip: nhip.phach }] : [], tieng_dong: [], da_bo: lo?.bo ?? [], am_luong: (sl?.to ?? []).map((d) => +(10 ** (d / 20)).toFixed(4)), tep: { giong: wav('giong.wav') ? 'giong.wav' : null, nhac: wav('nhac.wav') ? 'nhac.wav' : null, khac: null } },
      phan_tich: pt && { tom_tat: pt.tom_tat, the_loai: pt.the_loai, khong_khi: pt.khong_khi, kich_ban: pt.kich_ban, cach_dung: pt.cach_dung, nguoi: pt.vai.map((n) => { const c = pt.cu.filter((k) => k.vai.includes(n.ma)); return { ma: n.ma, ten: n.ten, ta: n.ta, so_cu: c.length, giay: +c.reduce((a, k) => a + (sl?.cu[k.goc - 1] ? sl.cu[k.goc - 1].den - sl.cu[k.goc - 1].tu : 0), 0).toFixed(1), goi_y: n.goi_y, ly_do: n.ly_do || n.ta }; }), noi: pt.noi.map((n) => ({ ma: n.ma, ten: n.ten, ta: n.ta, so_cu: pt.cu.filter((k) => k.noi === n.ma).length, goi_y: n.goi_y, ly_do: n.ly_do || n.ta })) },
      lua_chon: x.chon ? { ...x.chon, chon: x.chon.che_do } : {}, kich_ban_ct: { trang_thai: x.kb?.trang_thai ?? 'chua', loi: x.kb?.loi ?? null, tiep: x.kb?.trang_thai === 'loi' && x.chon ? { xong: this.doc(x, 'ban_dung_do.json')?.phan?.length ?? 0, tong: this.doc(x, 'ban_dung_do.json')?.tong ?? 0 } : null, cho: x.kb?.trang_thai === 'dang' && ![this.viec, this.viecNhe].includes(this.dangCo(ma, 'viet')), phan: x.kb?.phan ?? null, buoc: x.kb?.buoc ?? null, ...(bd ? raKichBan(bd) : {}) },
      cham: !f ? { trang_thai: 'chua' } : f.p.diem && f.p.diem.id === f.v.id && f.p.da_cham === this.dauPhim(f.v) ? { ...choTrang(f.p.diem, f.p.bd), sua_lan: f.p.sua_lan, may_doc: f.p.may_doc, nhac: [this.baoSuaHinh(f.p), ...(f.p.nhac ?? []), ...(x.bo?.includes('loi') && !f.p.bd.loi.length ? ['App chưa nghe được lời của video gốc nên điểm này chưa tính lời thoại.'] : [])].filter(Boolean).join(' ') || null } : f.p.khong_cham && f.p.da_cham === this.dauPhim(f.v) ? { trang_thai: 'loi', loi: 'Phim này không có bảng phân cảnh nên chưa chấm được.' } : { trang_thai: ['duyet', 'xong'].includes(f.v.trang_thai) ? 'dang' : 'chua', nhac: this.baoSuaHinh(f.p) } };
  }

  /* ── Nạp video ── */
  async nhap(luong, { ten, tinHieu } = {}) {
    if (this.ds.size >= NHIEU) throw new SaiYeuCau(`Mục Cover giữ tối đa ${NHIEU} video. Xóa bớt rồi thêm.`);
    if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Cần cài bộ dựng hình trước. Mở mục Cài đặt, bấm Cài phần còn thiếu.');
    canTrong(2, this.goc, 'mổ video', 'nạp lại');
    const ma = `cv_${randomBytes(4).toString('hex')}`, d = this.d(ma); mkdirSync(d, { recursive: true }); let n = 0;
    try {
      const h = await open(path.join(d, 'goc'), 'w');
      try { for await (const c of luong) { if ((n += c.length) > NANG_NHAT) throw Object.assign(new SaiYeuCau('Video này nặng hơn 16 GB. Cắt ngắn hoặc giảm độ nét rồi thêm lại.'), { ma: 413 }); await h.writeFile(c); } } finally { await h.close(); }
      if (tinHieu?.aborted) throw DA_DUNG(); if (!n) throw new SaiYeuCau('Tệp này rỗng.');
      const k = await this.xemQua(path.join(d, 'goc'), path.join(d, 'bia.jpg'), tinHieu); if (k.dai > DAI_VIDEO + 1) throw new SaiYeuCau(`Video này dài ${(k.dai / 3600).toFixed(1).replace('.', ',')} giờ, app nhận tối đa ${DAI_VIDEO / 3600} giờ. Cắt lấy đoạn bạn muốn cover rồi thêm lại.`);
      if (k.dai && k.dai < 2) throw new SaiYeuCau('Video này ngắn hơn 2 giây, không đủ để cover.');
      const x = { ma, ten: chu(String(ten ?? '').replace(/^.*[\\/]/, '').replace(/\.[a-z0-9]{2,5}$/i, ''), 70) || 'Video mẫu', tao_luc: Date.now(), byte: n, dai: k.dai, rong: k.rong, cao: k.cao, cua_toi: null, nguon: 'video', trang_thai: 'hoi', kb: { trang_thai: 'chua' }, phim: [] };
      this.ds.set(ma, x); this.ghi(x, 'thong_tin.json', x); return x;
    } catch (e) { this.ds.delete(ma); rmSync(d, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); if (e instanceof SaiYeuCau || e.code === 'ENOSPC') throw e; if (!tinHieu?.aborted) console.error('Nhận video bị ngắt:', e.message); throw DA_DUNG(); }
  }
  /** Mở thử tệp lạ: lấy ảnh bìa, độ dài, cỡ hình. Không mở được thì từ chối ngay, chưa hỏi gì người dùng. */
  async xemQua(tep, bia, th) {
    const r = await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-i', tep, '-map', '0:v:0', '-frames:v', '1', '-vf', "scale='trunc(iw*sar/2)*2':ih,setsar=1,scale=640:-2", '-q:v', '4', '-f', 'image2', '-update', '1', bia], th, { hanGiay: 90 }), noi = r.duoi.join('\n');
    if (r.loi) { console.error('Không chạy được ffmpeg:', r.loi); throw new SaiYeuCau('App chưa có phần đọc video. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.'); }
    if (r.ma !== 0 || !existsSync(bia)) { console.error('Không đọc được video:', noi.slice(-400)); throw new SaiYeuCau(/matches no streams/i.test(noi) ? 'Tệp này không có hình. Hãy chọn một tệp video.' : 'App không đọc được video này. Hãy dùng MP4, MOV, MKV, WEBM hoặc AVI.'); }
    const t = /Duration: (\d+):(\d+):([\d.]+)/.exec(noi), c = /Video:.*?\b(\d{2,5})x(\d{2,5})\b/.exec(noi); return { dai: t ? +(t[1] * 3600 + t[2] * 60 + +t[3]).toFixed(2) : 0, rong: c ? +c[1] : 0, cao: c ? +c[2] : 0 };
  }
  async cuaToi(ma, d) {
    const x = this.lay(ma); if (typeof d?.cua_toi !== 'boolean') throw new SaiYeuCau('Chọn video này là của bạn hoặc được phép, hay của người khác.');
    if (x.cua_toi !== null && x.cua_toi !== d.cua_toi) { // đổi ý: dừng việc đang chạy theo câu trả lời cũ, bỏ kịch bản có thể còn lời gốc
      x.cua_toi = d.cua_toi; await this.dungHet(ma, 'viet'); await this.dungHet(ma, 've'); this.boTep(x, 'ban_dung.json', 'ban_dung_do.json'); x.kb = { trang_thai: 'chua' }; if (x.chon) Object.assign(x.chon, { tieng_goc: false, nhac_goc: false }); if (x.trang_thai === 'xong') return this.luu(x);
    }
    x.cua_toi = d.cua_toi; if (x.trang_thai !== 'xong' && !this.dangCo(ma, 'mo')) this.moXe(x); else this.luu(x);
  }

  /** Mổ từng bước, bước nào có tệp rồi thì bỏ qua, nên dừng giữa chừng làm tiếp được. */
  moXe(x) {
    if (x.nguon !== 'video') throw new SaiYeuCau('Mục này làm từ công thức nên không có video để mổ.'); if (x.cua_toi === null) throw new SaiYeuCau('Trả lời câu hỏi video này của ai trước đã.'); if (this.dangCo(x.ma, 'mo')) return;
    Object.assign(x, { trang_thai: 'cho', loi: undefined, buoc_loi: undefined }); this.luu(x); let nay = null;
    this.xep(x.ma, 'mo', async (th, v) => {
      x.trang_thai = 'mo'; this.luu(x); const buoc = (b) => { nay = v.buoc = b; v.phan = null; }, d = (...t) => this.d(x.ma, ...t), ff = timFfmpeg(), phan = (e) => { if (e.phan !== undefined) v.phan = e.phan; };
      buoc('doc'); if (!existsSync(d('xem.mp4'))) {
        if (!existsSync(d('goc'))) throw new SaiYeuCau('Tệp video đã mất. Xóa mục này rồi nạp lại.');
        const r = await this.chayTt(ff, [...thamSoSach(d('goc'), d('xem_tam.mp4')).slice(0, -1), '-progress', 'pipe:1', d('xem_tam.mp4')], th, { cwd: d(), hanGiay: 6 * 3600, dong: (s) => { const m = /^out_time_us=(\d+)/.exec(s); if (m && x.dai) v.phan = Math.min(1, m[1] / 1e6 / x.dai); } });
        if (r.ma !== 0 || !existsSync(d('xem_tam.mp4')) || statSync(d('xem_tam.mp4')).size < 500) { console.error('Không đổi được video:', r.duoi.slice(-4).join(' ')); rmSync(d('xem_tam.mp4'), { force: true }); throw new SaiYeuCau('Không đọc hết được video này, có thể tệp bị hỏng. Lưu lại thành MP4 rồi nạp lại.'); }
        await doiTen(d('xem_tam.mp4'), d('xem.mp4')); }
      if (!existsSync(d('tieng.wav')) && x.co_tieng !== false) {
        const r = await this.chayTt(ff, [...KHOA, '-y', '-loglevel', 'error', '-i', d('xem.mp4'), '-map', '0:a:0', '-ac', '2', '-ar', '44100', '-c:a', 'pcm_s16le', '-f', 'wav', d('tieng_tam')], th);
        x.co_tieng = r.ma === 0; if (x.co_tieng) await doiTen(d('tieng_tam'), d('tieng.wav')); else rmSync(d('tieng_tam'), { force: true }); }
      if (existsSync(d('goc'))) { try { rmSync(d('goc'), { force: true }); } catch { /* trang còn đang chiếu tệp này: lần mổ sau xóa */ } } this.luu(x);
      const coTieng = x.co_tieng === true; x.bo = [];
      buoc('tieng'); if (coTieng && !existsSync(d('giong.wav'))) { await this.choCongCu('tach', v, th); if (this.cc.coPhan('tach')) await this.py('cover_ai.py', [this.cc.goc, 'tach', d('tieng.wav'), d('giong.wav'), d('nhac.wav')], th, phan); else x.bo.push('tieng'); }
      buoc('cat'); let sl = this.doc(x, 'so_lieu.json'); if (!sl?.cu?.length) { await this.py('cover_do.py', [ff, d('xem.mp4'), coTieng ? (existsSync(d('nhac.wav')) ? d('nhac.wav') : d('tieng.wav')) : '-', d('so_lieu.json')], th, (e) => { if (e.khung && x.dai) v.phan = Math.min(.9, e.khung / 24 / x.dai); }); sl = this.doc(x, 'so_lieu.json'); const h = await this.moHinh(x, th); if (h) { const moi = ghepHinh(sl, h); if (moi) { sl = moi; this.ghi(x, 'so_lieu.json', sl); } } const gon = gopCuNgan(sl.cu); if (gon !== sl.cu) { sl = { ...sl, cu: gon }; this.ghi(x, 'so_lieu.json', sl); } }
      if (sl.dai < 2) throw new SaiYeuCau('Video này ngắn hơn 2 giây, không đủ để cover.'); x.dai = sl.dai; if (!existsSync(d('anh', 'xong'))) await this.chup(x, sl, th);
      buoc('loi'); if (coTieng && (x.nghe_lai || !this.doc(x, 'loi.json'))) { await this.choCongCu('nghe', v, th); await this.choCongCu('nghe_ro', v, th); if (this.cc.coPhan('nghe')) { await this.nghe(x, th, phan); const l = this.doc(x, 'loi_nghe.json'); l.hat = l.cau.filter((c) => laHat(c.chu)).map((c) => ({ tu: c.tu, den: c.den })); l.bo = [...(l.bo ?? []), ...l.cau.filter((c) => laHat(c.chu)).map((c) => c.chu)]; l.cau = l.cau.filter((c) => !laHat(c.chu)); this.ghi(x, 'loi_nghe.json', l); x.tieng = l.tieng; this.ghi(x, 'loi.json', l); x.nghe_lai = undefined; } else x.bo.push('loi'); }
      if (sl.cu.some((c) => c.den - c.tu > 28.01)) { // cú quá dài: bẻ ngay từ đây, để Claude xem hình và viết riêng từng khúc
        const cu = beCuDai(sl.cu, this.doc(x, 'loi.json')?.cau ?? []).map((c, i) => ({ ...c, so: i + 1, lech: undefined })); sl = { ...sl, cu }; this.ghi(x, 'so_lieu.json', sl); await this.chup(x, sl, th); }
      x.doan ??= this.doanDau(sl); this.luu(x); buoc('claude'); if (!this.doc(x, 'phan_tich.json')) await this.phanTich(x, th, v);
    }).then(() => Object.assign(x, { trang_thai: 'xong', loi: undefined }), (e) => Object.assign(x, e.message === 'Đã dừng.' ? { trang_thai: 'huy' } : { trang_thai: 'loi', loi: this.noiLoi(e), buoc_loi: nay })).then(() => this.luu(x));
  }
  /** Video dài thì nghe bản 16 kHz một kênh cho nhẹ bộ nhớ: một giờ còn 115 MB trên đĩa thay vì 635 MB. */
  async nghe(x, th, phan) {
    const d = (f) => this.d(x.ma, f), nho = async (f, ra) => { if (x.dai < 300) return d(f); const r = await this.chayTt(timFfmpeg(), [...KHOA.slice(0, -2), '-y', '-loglevel', 'error', '-i', d(f), '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', d(ra)], th); if (r.ma !== 0) throw new Error('đổi tiếng để nghe không được'); return d(ra); };
    try { const goc = await nho('tieng.wav', 'nghe_goc.wav'), vao = existsSync(d('giong.wav')) ? await nho('giong.wav', 'nghe_giong.wav') : goc; await this.py('cover_ai.py', [this.cc.goc, 'nghe', vao, d('loi_nghe.json'), '-', goc], th, phan); } finally { for (const f of ['nghe_goc.wav', 'nghe_giong.wav']) rmSync(d(f), { force: true }); }
  }
  /** Công cụ đang tải dở thì chờ, đừng bỏ qua phần tiếng. Trong lúc chờ nhường hàng đợi cho video khác. Bấm Tạm dừng tải hay dừng mổ thì thôi chờ. */
  async choCongCu(phan, v, th) {
    if (this.cc.coPhan(phan) || !this.cc.dang?.cac.includes(phan)) return; v.cho = 'Đang chờ tải xong bộ công cụ'; let thoi; this.dangCho.add(v); if (this.viec === v) this.viec = null; this.keTiep();
    try { await Promise.race([this.cc.dang.xong, new Promise((_, sai) => { thoi = () => sai(DA_DUNG()); if (th.aborted) thoi(); else th.addEventListener('abort', thoi, { once: true }); })]); } finally { th.removeEventListener('abort', thoi); v.cho = null; this.dangCho.delete(v); }
    await new Promise((ok) => { v.tiep = ok; this.cho.unshift(v); this.keTiep(); }); if (th.aborted) throw DA_DUNG();
  }
  /** Lúc mổ chưa có công cụ nghe, nay có rồi: nghe lại, rồi để Claude xem lại vì lời làm đổi cách hiểu video. */
  // Lời cũ giữ nguyên tới khi nghe xong (x.nghe_lai).
  ngheLai(ma) {
    const x = this.lay(ma); if (x.nguon !== 'video' || !x.bo?.length) throw new SaiYeuCau('Video này đã nghe rồi.'); if (this.dangCo(ma)) throw new SaiYeuCau('App đang làm việc với video này. Chờ xong rồi nghe lại.');
    if (!this.cc.coPhan('nghe') && !this.cc.dang?.cac.includes('nghe')) throw new SaiYeuCau('Chưa có công cụ nghe. Tải phần còn thiếu ở đầu trang Cover video rồi bấm lại.');
    this.boTep(x, 'phan_tich.json', 'phan_tich_rong.json', 'ban_dung.json'); x.kb = { trang_thai: 'chua' }; x.chon = undefined; x.bo = []; x.nghe_lai = true; this.moXe(x);
  }
  /** Bộ mổ hình riêng (nguon/cover_hinh.py) định tâm chỗ hòa mờ và hướng máy chắc hơn. Thiếu hay hỏng thì dùng số của cover_do.py. */
  async moHinh(x, th) {
    const f = path.join(PHIM3D, 'nguon', 'cover_hinh.py'), ra = this.d(x.ma, 'mo_hinh'); if (!existsSync(f)) return null; mkdirSync(ra, { recursive: true });
    try { const r = await this.chayTt(pythonMoiTruong(), [f, this.d(x.ma, 'xem.mp4'), ra, '--khong_anh'], th, { hanGiay: Math.max(900, (x.dai ?? 0) * 3) }); if (r.ma !== 0) console.error('cover_hinh.py:', r.duoi.slice(-3).join(' | ')); return r.ma === 0 ? docJson(path.join(ra, 'hinh.json')) : null; } finally { rmSync(ra, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); }
  }
  /** Mặc định cover cả video; người dùng thu lại được ở trang. */
  doanDau(sl) { return { tu: 0, den: sl.dai }; }

  /** Ba khung mỗi cú: cu_01.jpg là khung giữa cho người dùng xem, tam_*.jpg là ảnh ghép cho Claude. */
  async chup(x, sl, th) {
    const d = (...t) => this.d(x.ma, 'anh', ...t); rmSync(d(), { recursive: true, force: true }); mkdirSync(d(), { recursive: true });
    const lay = sl.cu.map((c) => { const a = Math.round(c.tu * 24), b = Math.round(c.den * 24) - 1, le = Math.min(3, (b - a) >> 2); return [a + le, (a + b) >> 1, b - le]; }), kh = [...new Set(lay.flat())].sort((a, b) => a - b);
    for (let i = 0; i < kh.length; i += 48) { // từng đợt 48 hình: ffmpeg mới không nhận biểu thức cộng quá dài (báo thiếu bộ nhớ), và khỏi giải mã lại cả video
      const ds = kh.slice(i, i + 48), a = ds[0], loc = `select='${ds.map((k) => `eq(n,${k - a})`).join('+')}',scale='if(gt(iw,ih),480,-2)':'if(gt(iw,ih),-2,480)'`;
      const r = await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-loglevel', 'error', ...(a ? ['-ss', ((a - .4) / 24).toFixed(4)] : []), '-i', this.d(x.ma, 'xem.mp4'), '-vf', loc, '-frames:v', String(ds.length), '-an', '-fps_mode', 'passthrough', '-q:v', '4', '-start_number', String(i + 1), d('k_%05d.jpg')], th);
      if (r.ma !== 0) { console.error('Chụp ảnh lỗi:', r.duoi.slice(-3).join(' ')); throw new Error('chụp ảnh từng cú không được'); }
    }
    const ten = (k) => d(`k_${String(kh.indexOf(k) + 1).padStart(5, '0')}.jpg`), hai = (n) => String(n).padStart(2, '0'); lay.forEach((ba, i) => { for (const [j, k] of ba.entries()) if (existsSync(ten(k))) copyFileSync(ten(k), d(`cu_${hai(i + 1)}${j === 1 ? '' : j ? '_c' : '_a'}.jpg`)); });
    for (const f of readdirSync(d())) if (f.startsWith('k_')) rmSync(d(f), { force: true }); writeFileSync(d('xong'), '');
  }
  /** Ảnh ghép của các cú trong đoạn đang chọn, mỗi ảnh bốn cú. */
  async ghepAnh(x, cu, th) {
    const d = (...t) => this.d(x.ma, 'anh', ...t), ra = []; for (const f of readdirSync(d())) if (f.startsWith('tam_')) rmSync(d(f), { force: true });
    for (let i = 0; i < cu.length; i += 4) {
      const ds = cu.slice(i, i + 4), tep = `tam_${String(i / 4 + 1).padStart(2, '0')}.jpg`, vao = ds.flatMap((c) => ['_a', '', '_c'].map((h) => d(`cu_${String(c.goc ?? c.so).padStart(2, '0')}${h}.jpg`))); if (!vao.every((f) => existsSync(f))) continue;
      const r = await this.chayTt(timFfmpeg(), ['-hide_banner', '-nostdin', '-y', '-loglevel', 'error', ...vao.flatMap((f) => ['-i', f]), '-filter_complex', `${vao.map((_, j) => `[${j}:v]`).join('')}concat=n=${vao.length}:v=1,tile=3x${ds.length}:padding=6:color=white`, '-frames:v', '1', '-update', '1', '-q:v', '4', d(tep)], th);
      if (r.ma === 0) ra.push({ tep, cu: ds.map((c) => c.so) }); else console.error('Ghép ảnh lỗi:', r.duoi.slice(-2).join(' '));
    }
    if (!ra.length) throw new Error('không ghép được ảnh cho Claude'); return ra;
  }
  /** Dòng có lời của hai người do Claude chẻ: app đo xem mỗi phần nằm ở giây nào. Không đo được thì để nguyên một dòng. */
  async cheCau(x, tat, ds, th) {
    if (!ds.length) return; const d = (f) => this.d(x.ma, f), wav = ['giong.wav', 'tieng.wav'].map(d).find((f) => existsSync(f)); if (!wav) return;
    try {
      writeFileSync(d('che.json'), JSON.stringify(ds.map(({ c, tach }) => ({ tu: c.tu, den: c.den, ds: tach.map((t) => t.chu) })))); await this.py('cover_ai.py', [this.cc.goc, 'che', wav, d('che.json'), d('che_ra.json')], th);
      const kq = docJson(d('che_ra.json')) ?? []; ds.forEach(({ c, tach }, k) => { const m = kq[k], i = tat.cau.indexOf(c); if (Array.isArray(m) && m.length === tach.length && i >= 0) tat.cau.splice(i, 1, ...tach.map((t, j) => ({ ...c, ...m[j], chu: t.chu, nguoi: t.nguoi }))); });
    } catch (e) { if (th.aborted) throw e; console.error('Chưa chẻ được câu:', e.message); } finally { for (const f of ['che.json', 'che_ra.json']) rmSync(d(f), { force: true }); }
  }
  /** Hình giữa mỗi câu nói (câu dài thì hai hình, có thể là lời của hai người), tám ô một ảnh, để Claude đọc phụ đề. Không ghép được thì thôi, bước này chỉ giúp thêm. */
  async ghepAnhLoi(x, loi, dau, th) {
    const ra = [], o = loi.flatMap((l, k) => (l.den - l.tu > 2.8 ? [.25, .8] : [.5]).map((p) => ({ so: k + 1, giay: l.tu + (l.den - l.tu) * p }))); for (let i = 0; i < Math.min(o.length, 24); i += 8) {
      const ds = o.slice(i, i + 8).map((q) => ({ so: q.so, kh: Math.max(0, Math.round((dau + q.giay) * 24)) })).sort((a, b) => a.kh - b.kh); for (let k = 1; k < ds.length; k++) ds[k].kh = Math.max(ds[k].kh, ds[k - 1].kh + 1);
      const tep = `tam_loi_${i / 8 + 1}.jpg`, r = await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-loglevel', 'error', '-i', this.d(x.ma, 'xem.mp4'), '-vf', `select='${ds.map((d) => `eq(n,${d.kh})`).join('+')}',scale='if(gt(iw,ih),640,-2)':'if(gt(iw,ih),-2,640)',tile=2x${Math.ceil(ds.length / 2)}:padding=6:color=white`, '-frames:v', '1', '-update', '1', '-q:v', '4', this.d(x.ma, 'anh', tep)], th);
      if (r.ma === 0 && existsSync(this.d(x.ma, 'anh', tep))) ra.push({ tep, cau: ds.map((d) => d.so) }); else console.error('Ghép ảnh phụ đề lỗi:', r.duoi.slice(-2).join(' '));
    }
    return ra;
  }
  /** Máy chỉ đoán có mấy người và ai là ai: người dùng đổi tên, thêm người, gộp hai người làm một. */
  suaNguoi(ma, d) {
    const x = this.lay(ma), pt = this.doc(x, 'phan_tich.json'), tim = (m) => pt.vai.find((v) => v.ma === m) ?? (() => { throw new SaiYeuCau('Người này không còn trong danh sách. Tải lại trang.'); })(); if (!pt) throw new SaiYeuCau('Chờ mổ video xong đã.'); if (this.dangCo(ma)) throw new SaiYeuCau('App đang làm việc với video này. Chờ xong rồi sửa.');
    if (d?.viec === 'ten') { const v = tim(d.ma), t = chu(d.ten, 40); if (!t) throw new SaiYeuCau('Tên không được để trống.'); v.ten = t; }
    else if (d?.viec === 'them') { const { tu, den } = this.layDoan(x), nhieu = den - tu > DAI_NHAT ? VAI_DAI : VAI_NGAN; if (pt.vai.length >= nhieu) throw new SaiYeuCau(`Phim này tối đa ${nhieu} vai. Gộp bớt rồi thêm.`); const so_ = pt.ma_cuoi = Math.max(pt.ma_cuoi ?? 0, ...pt.vai.map((v) => +v.ma.slice(1))) + 1, dung = new Set(pt.vai.map((v) => v.goi_y)); pt.vai.push({ ma: `n${so_}`, ten: chu(d.ten, 40) || `Người ${so_}`, ta: 'Người dùng thêm', goi_y: layKho().nhan_vat.find((n) => !dung.has(n.ma))?.ma ?? null, ly_do: 'Bạn tự thêm' }); }
    else if (d?.viec === 'gop') {
      const a = tim(d.ma), b = tim(d.vao); if (a === b) throw new SaiYeuCau('Chọn hai người khác nhau để gộp.'); pt.ma_cuoi = Math.max(pt.ma_cuoi ?? 0, ...pt.vai.map((v) => +v.ma.slice(1))); pt.vai = pt.vai.filter((v) => v !== a); for (const c of pt.cu) c.vai = [...new Set(c.vai.map((m) => (m === a.ma ? b.ma : m)))];
      const lo = this.doc(x, 'loi.json'); if (lo) { for (const l of lo.cau) if (l.nguoi === a.ma) l.nguoi = b.ma; this.ghi(x, 'loi.json', lo); } this.boTep(x, 'ban_dung.json'); x.kb = { trang_thai: 'chua' }; x.chon = undefined; /* kịch bản cũ còn vai đã mất */ for (const y of x.dong_tac ?? []) { if (y.vai === a.ma) y.vai = b.ma; for (const q of y.cu ?? []) if (q.ai === a.ma) q.ai = b.ma; }
    } else throw new SaiYeuCau('Chưa rõ muốn sửa gì.'); if (d.viec !== 'ten') this.boTep(x, 'phan_tich_rong.json'); this.ghi(x, 'phan_tich.json', pt); this.luu(x);
  }


  /* ── Người dùng sửa ── */
  suaLoi(ma, d) {
    const x = this.lay(ma), dai = x.dai ?? 0, cu = this.doc(x, 'loi.json'), vai = new Set((this.doc(x, 'phan_tich.json')?.vai ?? []).map((v) => v.ma)), cau = (Array.isArray(d?.loi) ? d.loi : []).slice(0, 400).map((l) => ({ tu: +so(l?.tu, 0, dai, 0).toFixed(2), den: +so(l?.den, 0, dai, 0).toFixed(2), chu: chu(l?.chu, 400), nguoi: vai.has(l?.nguoi) ? l.nguoi : null, cao: cu?.cau.find((g) => Math.abs(g.tu - so(l?.tu, 0, dai, -9)) < .3)?.cao ?? 0 })).filter((l) => l.chu);
    for (const l of cau) if (l.den <= l.tu) throw new SaiYeuCau(`Câu “${l.chu.slice(0, 40)}” có giây hết không lớn hơn giây bắt đầu.`);
    if (typeof d?.tieng === 'string' && Object.hasOwn(TIENG, d.tieng)) x.tieng = d.tieng; this.ghi(x, 'loi.json', { tieng: x.tieng ?? null, cau: cau.sort((a, b) => a.tu - b.tu) }); this.luu(x);
  }
  async suaDoan(ma, d) {
    if (this.dangCo(ma, 'dong_tac')) { this.batSom.delete(ma); await this.dungHet(ma, 'dong_tac'); } // động tác của đoạn cũ không dùng nữa
    const x = this.lay(ma), sl = this.doc(x, 'so_lieu.json'); if (!sl || x.nguon !== 'video') throw new SaiYeuCau('Chờ mổ video xong đã.'); if (this.dangCo(ma)) throw new SaiYeuCau('App đang làm việc với video này. Chờ xong rồi đổi đoạn.');
    const tu = vaoKhung(so(d?.tu, 0, sl.dai, 0)), den = vaoKhung(so(d?.den, 0, sl.dai, sl.dai)); if (den - tu < 2) throw new SaiYeuCau('Đoạn cover phải dài ít nhất 2 giây.');
    if (x.doan?.tu === tu && x.doan?.den === den) return; const giu = this.catPhanTich(x, tu, den); x.doan = { tu, den }; this.boTep(x, 'phan_tich.json', 'ban_dung.json'); if (giu) this.ghi(x, 'phan_tich.json', giu); x.kb = { trang_thai: 'chua' }; x.chon = undefined; for (const p of x.phim ?? []) { const v = this.hang.ds.get(p.sua_hinh?.moi); if (v && ['cho', 'claude', 'render'].includes(v.trang_thai)) try { this.hang.huy(v.id); } catch (e) { console.error('Chưa dừng được bản tự sửa:', e.message); } } this.moXe(x); return { giu_vai: !!giu };
  }
  /** Đoạn mới nằm trong đoạn rộng đã xem rồi thì cắt từ bản đó: vai, tên, nhân vật đóng giữ nguyên giữa bản thử và cả video, khỏi chờ Claude xem lại. Không cắt được thì null. */
  catPhanTich(x, tu, den) {
    const nay = this.doc(x, 'phan_tich.json'), cu_ = x.doan; let r = this.doc(x, 'phan_tich_rong.json'), trong = (a, b) => b && a.tu >= b.tu - .01 && a.den <= b.den + .01;
    if (nay && cu_ && (!r || trong(r, cu_))) { r = { ...cu_, pt: nay }; this.ghi(x, 'phan_tich_rong.json', r); }
    else if (nay && r && trong(cu_, r)) { for (const v of nay.vai) { const w = r.pt.vai.find((y) => y.ma === v.ma); if (w) Object.assign(w, { ten: v.ten, ta: v.ta }); } this.ghi(x, 'phan_tich_rong.json', r); } // tên người dùng vừa đổi ở bản thử mang sang cả video
    if (!r || !trong({ tu, den }, r)) return null;
    if (trong(r, { tu, den })) return r.pt;
    const truoc = x.doan; x.doan = { tu, den }; let sl; try { ({ sl } = this.layDoan(x)); } finally { x.doan = truoc; }
    const theo = new Map(r.pt.cu.map((c) => [c.goc, c])), cu = sl.cu.map((c) => theo.get(c.goc)); if (cu.some((c) => !c)) return null;
    const dem = new Map(); for (const c of cu) for (const v of c.vai) dem.set(v, (dem.get(v) ?? 0) + 1); for (const l of this.doc(x, 'loi.json')?.cau ?? []) if (l.nguoi && l.tu >= tu - .15 && l.tu < den - .2) dem.set(l.nguoi, (dem.get(l.nguoi) ?? 0) + 1);
    const con = new Set([...dem].sort((a, b) => b[1] - a[1]).slice(0, den - tu > DAI_NHAT ? VAI_DAI : VAI_NGAN).map(([v]) => v)), noi = new Set(cu.map((c) => c.noi)), lech = r.tu - tu;
    return { ...r.pt, tom_tat: chu(cu.map((c) => c.ke).filter(Boolean).join(' '), 900) || r.pt.tom_tat, kich_ban: (r.pt.kich_ban ?? []).map((k) => ({ ...k, tu: +(k.tu + lech).toFixed(1), den: +(k.den + lech).toFixed(1) })).filter((k) => k.den > 0 && k.tu < den - tu), vai: r.pt.vai.filter((v) => con.has(v.ma)), noi: r.pt.noi.filter((n) => noi.has(n.ma)), cu: cu.map((c, i) => ({ ...c, so: i + 1, vai: c.vai.filter((v) => con.has(v)) })), ten_goi: (r.pt.ten_goi ?? []).filter((t) => con.has(t.vai)) };
  }
  doiTen(ma, d) { const x = this.lay(ma), t = chu(d?.ten, 120); if (!t) throw new SaiYeuCau('Tên không được để trống.'); x.ten = t; this.luu(x); }
  /** Video mẫu có thể nặng 2 GB nên xóa dần. thong_tin.json đi sau cùng: app tắt giữa chừng thì mục vẫn còn trong danh sách để xóa lại, không thành rác vô danh. */
  async xoa(ma) { const x = this.lay(ma), d = this.d(ma); await this.dungHet(ma); this.ds.delete(x.ma); for (const f of await readdir(d).catch(() => [])) if (f !== 'thong_tin.json') await xoaDan(path.join(d, f)); await xoaDan(d); }
  /** d.viec = 'viet': chỉ dừng việc viết kịch bản, việc khác của video này (bắt chuyển động) vẫn chạy. */
  async huy(ma, d) { const x = this.lay(ma); if (d?.viec === 'viet') { await this.dungHet(ma, 'viet'); if (this.batSom.delete(ma)) await this.dungHet(ma, 'dong_tac'); return; } /* lượt bắt động tác do chính việc viết mở ra thì dừng theo */ await this.dungHet(ma); if (['cho', 'mo'].includes(x.trang_thai)) { x.trang_thai = 'huy'; this.luu(x); } }

  /** Số liệu và lời của riêng đoạn đang chọn, giờ tính lại từ 0. goc: số cú trong cả video. */
  layDoan(x) {
    const sl = this.doc(x, 'so_lieu.json'); if (!sl) throw new SaiYeuCau('Chờ mổ video xong đã.'); const { tu, den } = x.doan ?? this.doanDau(sl);
    const cu = sl.cu.filter((c) => Math.min(c.den, den) - Math.max(c.tu, tu) >= 1.9 / 24).map((c, i) => ({ ...c, goc: c.so, so: i + 1, tu: so3(Math.max(c.tu, tu) - tu), den: so3(Math.min(c.den, den) - tu) })); cu[0].tu = 0; cu.at(-1).den = so3(den - tu); for (let i = 1; i < cu.length; i++) cu[i].tu = cu[i - 1].den;
    const loi = (this.doc(x, 'loi.json')?.cau ?? []).map((l, i) => ({ ...l, i })).filter((l) => l.tu >= tu - .15 && l.tu < den - .2).map((l) => ({ ...l, tu: +Math.max(0, l.tu - tu).toFixed(2), den: +Math.min(den - tu, l.den - tu).toFixed(2) }));
    const pt = new Map((this.doc(x, 'phan_tich.json')?.cu ?? []).map((c) => [c.goc, c])); for (const c of cu) { const p = pt.get(c.goc); if (p) { c.co = p.co; if (p.mat) c.mat = p.mat; if (p.than) c.than = p.than; if (p.phan) c.phan = p.phan; if (p.xuong) c.xuong = p.xuong; if (p.dang) c.dang = p.dang; if (p.tren) c.tren = p.tren; if (p.vai?.length > 1) c.vai = p.vai; } } // cỡ mặt Claude đo trên ảnh, để đặt máy cho đúng
    return { tu, den, sl: { ...sl, cu, dai: so3(den - tu), nhip: sl.nhip && { ...sl.nhip, phach: undefined } }, loi };
  }
  /** Mọi chữ của mẫu để so chép lời: cả bản máy nghe được lẫn bản người dùng sửa, của cả video. */
  chuGoc(x) { const l = [this.doc(x, 'loi_nghe.json'), this.doc(x, 'loi.json')].flatMap((y) => [...(y?.bo ?? []), ...(y?.cau ?? []).flatMap((c) => [c.chu, c.sua, ...(c.sua_tach ?? [])].filter(Boolean))]); return { loi: [...new Set([...l])], hinh: (this.doc(x, 'phan_tich.json')?.cu ?? []).map((c) => c.chu).filter(Boolean) }; }

  /* ── Gọi Claude ── */
  async hoiClaude(x, vao, th, { anh = false, model = 'tu_dong' } = {}) {
    const c = this.timClaude(); if (!c) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    this.help ??= await docHelp(c, { env: envClaude(), tinHieu: th }); if (th.aborted) throw DA_DUNG();
    const goi = async (m) => {
      let kq = null, ts; try { ts = (anh ? thamSoXemAnh : thamSoGoiY)({ help: this.help, model: m }); } catch (e) { this.help = null; throw e; }
      const r = await chay(c.lenh, [...c.truoc, ...ts], { cwd: this.d(x.ma), env: envClaude(), vao, hanGiay: 900, tinHieu: th, dong: (d, tu) => { const e = tu === 'ra' && docSuKien(d); if (e?.ketQua) kq = e.ketQua; } }).xong; return { r, kq };
    };
    const tuDong = model === 'tu_dong'; let { r, kq } = await quaNgu(() => goi(tuDong ? 'claude-opus-5-6' : model), dutNgang, { dung: () => th.aborted });
    for (const m of ['claude-opus-5-5', 'mac_dinh']) if (tuDong && kq?.loi && khongCoModel(kq.chu)) ({ r, kq } = await goi(m));
    if (th.aborted) throw DA_DUNG();
    if (!kq || kq.loi || r.ma !== 0) throw new SaiYeuCau(r.hetGio ? 'Claude trả lời quá lâu. Thử lại sau.' : giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((y) => !y.startsWith('{')).slice(-3).join(' '), 'thử lại'));
    const j = layJson(kq.chu); if (!j) throw new SaiYeuCau('Claude trả lời chưa đúng mẫu. Bấm lại một lần nữa.'); return j;
  }


  /** Bước cuối của việc mổ, cũng chạy lại khi đổi đoạn. */
  async phanTich(x, th, v = {}) {
    const { tu, den, sl, loi } = this.layDoan(x), dau = this.doc(x, 'loi.json')?.cau ?? [], kho = layKho(), khuc = chiaKhuc(sl.cu); let pt;
    const xem = async (cu, l, da) => { const s = { ...sl, cu }, anh = await this.ghepAnh(x, cu, th), anhLoi = await this.ghepAnhLoi(x, l, tu, th); return docPhanTich(await this.hoiClaude(x, nhacPhanTich({ sl: s, loi: l, kho, anh, anhLoi, tu, den, da }), th, { anh: true }), { sl: s, loi: l, kho, da }); };
    if (khuc.length === 1) pt = await xem(sl.cu, loi);
    else { // video dài: xem từng phần, phần nào xong cất phần đó để tắt app rồi làm tiếp được
      const khoa = createHash('sha256').update(JSON.stringify([tu, den, sl.cu.map((c) => c.tu), loi.map((l) => l.chu)])).digest('hex'); let d = this.doc(x, 'phan_tich_do.json'); if (d?.khoa !== khoa) d = { khoa, phan: [] };
      for (let k = d.phan.length; k < khuc.length; k++) {
        const [a, b] = khuc[k], cu = sl.cu.slice(a, b), l = loi.map((y, i) => ({ ...y, stt: i })).filter((y) => y.tu >= cu[0].tu - (k ? 0 : 1) && (k === khuc.length - 1 || y.tu < cu.at(-1).den)), tr = d.phan.at(-1); v.phan = k / khuc.length; v.cho = `Claude đang xem phần ${k + 1} trên ${khuc.length}`;
        const p = await xem(cu, l, { k: k + 1, n: khuc.length, vai: tr?.vai ?? [], noi: tr?.noi ?? [], nay: tr?.cu.at(-1)?.noi, tom_tat: d.phan.slice(-4).map((y) => y.tom_tat).join(' ') });
        d.phan.push({ ...p, tu: cu[0].tu, loi_ai: l.map((y, i) => [y.stt, p.loi_ai[i]]), sua_loi: p.sua_loi.map((y) => ({ ...y, i: l[y.i].stt })) }); this.ghi(x, 'phan_tich_do.json', d);
      }
      v.cho = 'Claude đang tóm tắt cả video'; const cuoi = d.phan.at(-1), tom = await this.hoiClaude(x, nhacTom(d.phan), th).catch((e) => { if (th.aborted) throw e; console.error('Tóm cả video lỗi:', e.message); return {}; }); v.cho = null; const ai = new Map(d.phan.flatMap((p) => p.loi_ai));
      const chang = (Array.isArray(tom.kich_ban) ? tom.kich_ban : []).slice(0, 16).map((y) => ({ tu: +Number(y?.tu || 0).toFixed(1), den: +Number(y?.den || 0).toFixed(1), y: chu(y?.y, 300) })).filter((y) => y.y);
      pt = { tom_tat: chu(tom.tom_tat, 2500) || d.phan.map((p) => p.tom_tat).join(' ').slice(0, 2500), the_loai: chu(tom.the_loai, 80) || d.phan[0].the_loai, khong_khi: chu(tom.khong_khi, 120) || d.phan[0].khong_khi, tieng_chu: d.phan.find((p) => p.tieng_chu)?.tieng_chu ?? '', kich_ban: chang.length ? chang : d.phan.flatMap((p) => p.kich_ban.slice(0, 2)), cach_dung: chu(tom.cach_dung, 700) || d.phan[0].cach_dung, vai: cuoi.vai, noi: cuoi.noi, cu: d.phan.flatMap((p) => p.cu), ten_goi: gopTenGoi(d.phan.flatMap((p) => p.ten_goi ?? [])), loi_ai: loi.map((_, i) => ai.get(i) ?? null), sua_loi: d.phan.flatMap((p) => p.sua_loi) };
    }
    pt.cu.forEach((c, i) => { c.goc = sl.cu[i].goc; }); for (const y of x.dong_tac ?? []) { delete y.tay; delete y.vai; for (const q of y.cu ?? []) { delete q.ai; delete q.tay; } } // mã vai có thể đã đổi nghĩa
    // Ai nói câu nào ghi ngay vào từng câu, để người dùng thêm bớt câu thì không bị lệch vai.
    const tat = this.doc(x, 'loi.json'); if (tat) {
      const cauNay = loi.map((l) => tat.cau.find((y) => y.tu === dau[l.i].tu && y.chu === dau[l.i].chu)); // người dùng có thể vừa thêm bớt câu trong lúc Claude xem
      cauNay.forEach((c, k) => { if (c) c.nguoi = pt.loi_ai[k]; });
      // Claude sửa chữ nghe sai theo phụ đề, chỉ ở câu người dùng chưa động tới. Bản nghe được vẫn giữ, kèm chữ đã sửa, để còn so chống chép.
      const canChe = [], nghe = this.doc(x, 'loi_nghe.json'); for (const s of pt.sua_loi) { const c = cauNay[s.i], g = c && nghe?.cau.find((y) => y.chu === c.chu && Math.abs(y.tu - c.tu) < .3); if (g) { g.sua = s.chu; c.chu = s.chu; if (s.tach) { g.sua_tach = s.tach.map((t) => t.chu); canChe.push({ c, tach: s.tach }); } } }
      await this.cheCau(x, tat, canChe, th); if (nghe) this.ghi(x, 'loi_nghe.json', nghe);
      this.ghi(x, 'loi.json', tat); } delete pt.loi_ai; delete pt.sua_loi; this.ghi(x, 'phan_tich.json', pt); this.boTep(x, 'ban_dung.json'); x.kb = { trang_thai: 'chua' }; x.chon = undefined;
  }

  /** Lựa chọn của người dùng, đã kiểm. */
  docChon(x, d, pt) {
    const kho = layKho(), nv = new Set(kho.nhan_vat.map((n) => n.ma)), bc = new Set(kho.boi_canh.map((n) => n.ma)), cd = docCheDo(d?.chon), vai = {}, noi = {};
    for (const v of pt.vai) { const m = d?.vai?.[v.ma] ?? v.goi_y; if (m === '' || m === null) continue; if (typeof m !== 'string' || !nv.has(m)) throw new SaiYeuCau(`Nhân vật chọn cho “${v.ten}” không còn trong kho. Chọn lại.`); vai[v.ma] = m; }
    if (!Object.keys(vai).length) { if (!kho.nhan_vat.length) throw new SaiYeuCau('Kho chưa có nhân vật nào.'); kho.nhan_vat.slice(0, 2).forEach((n, i) => { vai[`tu_${i + 1}`] = n.ma; }); }
    for (const n of pt.noi) { const m = d?.noi?.[n.ma] || n.goi_y; if (typeof m !== 'string' || !bc.has(m)) throw new SaiYeuCau(`Bối cảnh chọn cho “${n.ten}” không còn trong kho. Chọn lại.`); noi[n.ma] = m; }
    const gn = this.tiengNen(x, pt), goc = gn && Object.hasOwn(TIENG, gn) ? gn : 'vi', tieng = typeof d?.tieng === 'string' && Object.hasOwn(TIENG, d.tieng) ? d.tieng : goc, cua = x.cua_toi === true, coLoi = !!this.doc(x, 'loi.json')?.cau.length;
    const them = Math.round(so(d?.them, 0, 20, 0)), yeu_cau = chu(d?.yeu_cau, 3000); if (cd.has('viet_them') && !yeu_cau && !them) throw new SaiYeuCau('Viết vài chữ cho Claude biết muốn viết thêm gì.');
    const tl = x.rong && x.cao ? (x.rong / x.cao < .8 ? 'doc' : x.rong / x.cao < 1.25 ? 'vuong' : 'ngang') : 'ngang';
    // Tiếng và nhạc gốc chỉ cho video của mình; tiếng gốc chỉ khi giữ đúng lời và thứ tiếng của mẫu.
    return { che_do: [...cd], vai, noi, tieng, them: cd.has('viet_them') ? them : 0, yeu_cau, tieng_goc: cua && coLoi && d?.tieng_goc === true && cd.has('kich_ban') && tieng === goc, nhac_goc: cua && d?.nhac_goc === true && existsSync(this.d(x.ma, 'nhac.wav')), phu_de: d?.phu_de === true, dong_tac: d?.dong_tac !== false, model: docModel(d?.model), chat_luong: Object.hasOwn(CHAT_LUONG, d?.chat_luong) ? d.chat_luong : 'nhap', hieu_ung: Object.hasOwn(HIEU_UNG, d?.hieu_ung) ? d.hieu_ung : 'vua', ti_le: ['ngang', 'doc', 'vuong'].includes(d?.ti_le) ? d.ti_le : tl };
  }

  /** Viết dở mà app tắt hay Claude lỗi: gọi lại đúng lựa chọn lần trước thì các phần đã viết được dùng lại. */
  vietTiep(ma) {
    const x = this.lay(ma), ch = x.chon, pt = this.doc(x, 'phan_tich.json'); if (!ch || !pt) throw new SaiYeuCau('Không còn lựa chọn lần trước. Chọn lại rồi nhờ Claude viết.');
    return this.viet(ma, { ...ch, ve_luon: x.ve_luon === true, chon: ch.che_do, vai: { ...Object.fromEntries(pt.vai.map((v) => [v.ma, ''])), ...ch.vai } });
  }
  viet(ma, d) {
    const x = this.lay(ma), pt = this.doc(x, 'phan_tich.json'); if (pt) pt.cu = boChuLap(pt.cu); if (!pt || x.trang_thai !== 'xong') throw new SaiYeuCau('Chờ mổ video xong đã.'); if (this.dangCo(ma, 'viet') || this.dangCo(ma, 've')) throw new SaiYeuCau('App đang làm việc với kịch bản này. Chờ một chút.');
    const ch = this.docChon(x, d, pt), cd = new Set(ch.che_do), { sl, loi } = this.layDoan(x), kho = layKho(), co = giuEdit(cd), daiMau = sl.dai, tron = Math.max(2, Math.ceil(daiMau - .02)); 
    const dai = tron + ch.them, them = ch.them ? so3(dai - daiMau) : 0, nv = [...new Set(Object.values(ch.vai))], loiAi = loi.map((l) => ({ ...l, ai: l.nguoi })), tenNv = Object.fromEntries(nv.map((m) => { const n = kho.nhan_vat.find((y) => y.ma === m); return [m, `${m} (${n.ten}, ${n.tinh})`]; })), bc = [...new Set(Object.values(ch.noi))], khac = x.cua_toi !== true, giuLoi = !khac && cd.has('kich_ban') && ch.tieng === (x.tieng ?? ch.tieng);
    const truoc = this.coTep(ma, 'ban_dung.json') ? x.chon : undefined; x.ve_luon = d.ve_luon === true; x.loi_viec = undefined; x.chon = ch; x.kb = { trang_thai: 'dang', truoc }; this.batSom.delete(ma); if (this.canDongTac(x)) this.batSom.add(ma); this.luu(x); // viết dở mà dừng thì kịch bản cũ còn nguyên, phải đi với lựa chọn cũ; phần viết dở nằm ở ban_dung_do.json, chọn lại như vậy thì viết tiếp
    this.xep(ma, 'viet', async (th) => {
      const dungCau = cd.has('kich_ban') && co && !cd.has('viet_them') && !x.bo?.includes('loi'), ep = dungCau && !ch.yeu_cau; // chọn viết thêm hay app chưa nghe được lời thì không giữ số câu; người dùng dặn riêng thì chỉ nhắc Claude, không cắt
      const goc = this.chuGoc(x), dai_ = dai > DAI_NHAT, bo = [], tenGoi = (pt.ten_goi ?? []).filter((t) => ch.vai[t.vai]).map((t) => ({ goi: t.goi, ten: tenCua(ch.vai[t.vai]) }));
      /** Một phần: Claude viết, chép quá thì viết lại một lần, vẫn chép thì bỏ. */
      const viet = async (o) => {
        let bd, chep = null; for (let lan = 0; lan < 2; lan++) {
          bd = docBanDung(await this.hoiClaude(x, nhacViet({ sl: o.sl, loi: o.loi, pt: o.pt, cd, cua: khac ? 'khac' : 'toi', vaiNv: ch.vai, noiBc: ch.noi, kho, tieng: ch.tieng, yeu_cau: ch.yeu_cau, dai: o.dai, them: o.them, tenNv, chep, phan: o.phan, dungCau }), th, { model: ch.model }), { sl: o.sl, co, dai: o.dai, them: o.them, nv, bc, noiCu: o.pt.cu.map((c) => ch.noi[c.noi]) });
          if (!khac) break; chep = chepBanDung(structuredClone(bd), goc).chep; if (!chep.length) break;
        }
        if (khac) { const k = chepBanDung(bd, goc, true); if (k.soCau) bo.push(k.soCau); }
        bd.cu = boChuLap(bd.cu); if (ep) bd.cu = botTrenCao(bd.cu, pt.cu); if (ep && !giuLoi) bd.loi = [...giuSoCau(bd.loi.filter((l) => !o.them || l.tu < o.dai - o.them), o.loi), ...(o.them ? bd.loi.filter((l) => l.tu >= o.dai - o.them) : [])];
        if (giuLoi) bd.loi = [...o.loi.map((l) => ({ tu: l.tu, den: l.den, ai: ch.vai[l.ai] ?? nv[0], chu: l.chu, goc: true })), ...(o.them ? bd.loi.filter((l) => l.tu >= o.dai - o.them) : [])];
        if (!ch.tieng_goc && tenGoi.length) { const d = (y) => doiTenGoi(y, tenGoi); for (const l of bd.loi) l.chu = d(l.chu); for (const c of bd.cu) { c.ke = d(c.ke); c.chu = d(c.chu); } bd.ten = d(bd.ten); bd.tom_tat = d(bd.tom_tat); } // vai đã đổi thì lời không gọi tên người trong mẫu nữa; dùng giọng gốc thì chữ phải khớp tiếng
        return bd;
      };
      let bd;
      if (!dai_) { bd = await viet({ sl, loi: loiAi, pt, dai, them }); bd.loi = gopLoi(bd.loi); }
      else {
        const khuc = khucViet({ sl, pt, loi: loiAi, co, dai: tron }); if (them && khuc.at(-1).den - khuc.at(-1).tu + them > DAI_NHAT && !co) khuc.push({ tu: tron, den: tron, cu: [] });
        const khoa = createHash('sha256').update(JSON.stringify([ch, x.cua_toi, x.doan, dai, loiAi, pt.cu, khuc])).digest('hex'); let d = this.doc(x, 'ban_dung_do.json'); if (d?.khoa !== khoa) d = { khoa, phan: [], tong: khuc.length, mach: '', bo: 0 };
        for (let k = d.phan.length; k < khuc.length; k++) {
          const q = khuc[k], cuoi = k === khuc.length - 1, lui = (t) => so3(Math.max(0, t - q.tu)), L = so3(q.den - q.tu + (cuoi ? ch.them : 0)); x.kb.phan = k / khuc.length; x.kb.buoc = `Đang viết phần ${k + 1} trên ${khuc.length}`;
          const p = await viet({ sl: { ...sl, cu: q.cu.map((i, n) => ({ ...sl.cu[i], so: n + 1, tu: lui(sl.cu[i].tu), den: Math.min(so3(q.den - q.tu), lui(sl.cu[i].den)) })), dai: so3(q.den - q.tu) }, pt: { ...pt, cu: q.cu.map((i) => pt.cu[i]) }, loi: loiAi.filter((l) => l.tu >= q.tu - (k ? 0 : 1) && (l.tu < q.den || cuoi)).map((l) => ({ ...l, tu: lui(l.tu), den: Math.min(L, lui(l.den)) })), dai: L, them: cuoi ? ch.them : 0, phan: { k: k + 1, n: khuc.length, dai, mach: d.mach, nhac: AM_SAN.nhac ?? [], nhacTruoc: d.phan.at(-1)?.nhac_nen, truoc: d.phan.slice(-2).map((y) => `${y.tom_tat} Cú cuối: ${y.cu.at(-1).ke}`) } });
          if (!k) d.mach = p.mach ?? ''; d.phan.push({ ...p, tu: q.tu }); d.bo = bo.reduce((a, b) => a + b, d.bo); bo.length = 0; this.ghi(x, 'ban_dung_do.json', d);
        }
        bd = { ten: d.phan[0].ten, tom_tat: (d.mach || d.phan.map((p) => p.tom_tat).join(' ')).slice(0, 2500), nhac_phan: d.phan.map((p) => ({ tu: p.tu, ma: p.nhac_nen ?? null })), am: d.phan[0].am, dai, cu: d.phan.flatMap((p, k) => p.cu.map((c, i) => ({ ...c, tu: so3(c.tu + p.tu), den: so3(c.den + p.tu), ...(k && !i ? { vao: co && Object.hasOwn(VAO, sl.cu[khuc[k].cu[0]]?.vao) ? sl.cu[khuc[k].cu[0]].vao : 'cat' } : {}) }))).map((c, i) => ({ ...c, so: i + 1 })), loi: d.phan.flatMap((p) => p.loi.map((l) => ({ ...l, tu: so3(l.tu + p.tu), den: so3(l.den + p.tu) }))) };
        for (let i = 1; i < bd.cu.length; i++) bd.cu[i - 1].den = bd.cu[i].tu; bd.cu.at(-1).den = dai; bo.push(...(d.bo ? [d.bo] : []));
      }
      const n = bo.reduce((a, b) => a + b, 0); bd.nhac = n ? [`Đã bỏ ${n} câu vì còn giống lời của video gốc.`] : []; // viết lại mà vẫn giống thì bỏ hẳn, không để lọt vào phim
      if (th.aborted) throw DA_DUNG(); this.ghi(x, 'ban_dung.json', bd); this.boTep(x, 'ban_dung_do.json');
      this.ganNguoi(x);
    }).then(() => { x.kb = { trang_thai: 'xong' }; if (!this.batSom.delete(ma)) this.canDongTac(x); }, (e) => { if (e.message === 'Đã dừng.' && truoc && this.coTep(ma, 'ban_dung.json')) x.chon = truoc; x.kb = e.message === 'Đã dừng.' ? { trang_thai: this.coTep(ma, 'ban_dung.json') ? 'xong' : 'chua' } : { trang_thai: 'loi', loi: this.noiLoi(e) }; if (e.message === 'Đã dừng.' && !this.dangTat) x.ve_luon = false; }).then(() => { this.luu(x); if (x.kb.trang_thai === 'xong' && x.ve_luon && !this.dangTat && this.ds.has(ma)) this.ve(ma).catch((e) => { x.ve_luon = false; x.loi_viec = e.message; this.luu(x); }); });
  }

  /** Người dùng sửa kịch bản trên trang. */
  suaKichBan(ma, d) {
    const x = this.lay(ma), cu = this.doc(x, 'ban_dung.json'); if (!cu || !x.chon) throw new SaiYeuCau('Chưa có kịch bản để sửa.'); if (this.dangCo(ma, 'viet')) throw new SaiYeuCau('Claude đang viết kịch bản mới. Chờ xong rồi sửa.');
    const bd = vaoKichBan(d, cu, { nv: [...new Set(Object.values(x.chon.vai))], bc: [...new Set(Object.values(x.chon.noi))] }); bd.nhac = cu.nhac ?? []; if (cu.nhac_phan) bd.nhac_phan = cu.nhac_phan;
    if (x.cua_toi !== true) { const c = chepBanDung(structuredClone(bd), this.chuGoc(x)).chep; if (c.length) throw new SaiYeuCau(`Chỗ “${c[0].slice(0, 60)}” gần như giống video của người khác. Viết lại bằng lời của bạn.`); }
    this.ghi(x, 'ban_dung.json', bd);
  }

  /* ── Làm phim ── */
  /** Video của mình thì theo đúng tiếng nghe được, để còn giữ tiếng gốc. */
  tiengNen(x, pt) { return x.cua_toi === true ? x.tieng ?? null : tiengPhim(x.tieng, this.doc(x, 'loi.json')?.cau ?? [], pt?.tieng_chu); }
  async ve(ma) {
    const x = this.lay(ma), ch = x.chon; if (!this.doc(x, 'ban_dung.json') || !ch) throw new SaiYeuCau('Chưa có kịch bản. Nhờ Claude viết kịch bản trước.'); if (this.dangCo(ma, 've')) throw new SaiYeuCau('App đang chuẩn bị phim này rồi.'); // đang bắt động tác thì cứ xếp hàng: hai việc chung một làn, bắt xong là vẽ
    const kho = layKho(), nv = [...new Set(Object.values(ch.vai))]; for (const m of nv) if (!kho.nhan_vat.some((n) => n.ma === m)) throw new SaiYeuCau('Một nhân vật đã chọn không còn trong kho. Chọn lại rồi viết lại kịch bản.');
    if (!this.timClaude()) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    return this.xep(ma, 've', async (th) => {
      const bd = this.doc(x, 'ban_dung.json'), cua = x.cua_toi === true, { sl, tu } = this.layDoan(x), nhac = [], dai = bd.dai > DAI_NHAT; // hỏi lại câu của ai ngay lúc làm, không tin lựa chọn cũ
      if (!cua) { const k = chepBanDung(bd, this.chuGoc(x), true); if (k.soCau) nhac.push(`Đã bỏ ${k.soCau} câu vì giống lời của video gốc.`); for (const l of bd.loi) delete l.goc; }
      if (KHONG_CHU_LON.has(ch.tieng) && bd.cu.some((c) => c.chu)) { for (const c of bd.cu) c.chu = ''; nhac.push(`App chưa vẽ được chữ lớn ${TIENG[ch.tieng].replace(/^T/, 't')} trên hình nên đã bỏ, phụ đề vẫn có.`); }
      if (!dai) bd.loi = gopLoi(bd.loi); const chia = dai ? chiaPhan(bd) : null, { doan, gop } = dai ? { gop: chia.gopNoi } : chiaDoan(bd.cu), cau = dai ? chia.phan.flatMap((p) => p.loi) : bd.loi, luc = (l) => l.dau_phim ?? l.tu;
      const tam = this.d(ma, 'tam_ve'), kho_ = this.d(ma, 'giong_may'); rmSync(tam, { recursive: true, force: true }); mkdirSync(tam); mkdirSync(kho_, { recursive: true }); const tep = cau.map(() => null);
      try {
        const coDoc = this.cc.coPhan('doc') && DOC_DUOC.has(ch.tieng), conDoc = [], goc = this.doc(x, 'loi.json')?.cau ?? []; let giongApp = false, coGoc = false;
        const dau = (...t) => createHash('sha256').update(JSON.stringify(t)).digest('hex').slice(0, 20), datTep = (i, d_) => { cau[i].dau_wav = d_; return (tep[i] = path.join(kho_, `${d_}.wav`)); }; // tệp đặt tên theo nội dung: vẽ bản mới thì câu không đổi khỏi đọc lại, chương không đổi khỏi vẽ lại
        for (const [i, l] of cau.entries()) {
          // Câu gốc có thể đã được dời chỗ trong phim: lấy tiếng ở đúng giây của câu đó trong video; chữ trùng nhau thì lấy câu gần giờ nhất.
          const g = cua && ch.tieng_goc && l.goc ? goc.filter((y) => l.chu.startsWith(y.chu)).sort((a, b) => Math.abs(a.tu - tu - luc(l)) - Math.abs(b.tu - tu - luc(l)))[0] : null; if (!g) { conDoc.push(i); continue; }
          let het = g.den; for (let k = goc.indexOf(g) + 1; k < goc.length && l.chu.includes(goc[k].chu) && goc[k].tu - het < 1.3; k++) het = goc[k].den; coGoc = true;
          const f = datTep(i, dau('goc', g.tu, het, existsSync(this.d(ma, 'giong.wav')))); if (existsSync(f)) continue;
          const r = await this.chayTt(timFfmpeg(), [...KHOA.slice(0, -2), '-y', '-loglevel', 'error', '-ss', Math.max(0, g.tu - .04).toFixed(3), '-i', this.d(ma, existsSync(this.d(ma, 'giong.wav')) ? 'giong.wav' : 'tieng.wav'), '-t', (het - g.tu + .12).toFixed(3), '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', '-f', 'wav', `${f}.tam`], th); if (r.ma !== 0) throw new Error('cắt tiếng gốc không được'); await doiTen(`${f}.tam`, f);
        }
        if (conDoc.length) {
          if (ch.tieng === 'vi' && this.coGiong()) giongApp = true; // tiếng Việt đã có giọng riêng cho từng nhân vật
          else if (coDoc) {
            const g = chiaGiong(nv), ds = conDoc.map((i) => ({ i, chu: cau[i].chu, tieng: ch.tieng, giong: g[cau[i].ai] ?? 0, dai: +Math.max(.4, (cau[i + 1] ? luc(cau[i + 1]) : bd.dai - .1) - luc(cau[i]) - .05).toFixed(1) })).map((o) => ({ ...o, ra: datTep(o.i, dau('may', o.chu, o.tieng, o.giong, Math.min(20, o.dai))) })).filter((o) => !existsSync(o.ra));
            for (let k = 0; k < ds.length; k += 40) { writeFileSync(path.join(tam, 'viec.json'), JSON.stringify(ds.slice(k, k + 40).map(({ i: _, ...o }) => o))); await this.py('cover_ai.py', [this.cc.goc, 'doc', path.join(tam, 'viec.json')], th); }
          } else nhac.push(ch.tieng === 'vi' ? 'Máy chưa có giọng đọc nên nhân vật chỉ mấp máy miệng.' : `Chưa có giọng đọc ${(TIENG[ch.tieng] ?? '').replace(/^T/, 't')} nên nhân vật chỉ mấp máy miệng.`);
        }
        let maNhac = null;
        let nhacDai = null; if (cua && ch.nhac_goc) { const f = path.join(tam, 'nhac.wav'), lau = bd.dai > 540, r = await this.chayTt(timFfmpeg(), [...KHOA.slice(0, -2), '-y', '-loglevel', 'error', '-ss', String(tu), '-i', this.d(ma, 'nhac.wav'), '-t', String(bd.dai), ...(lau ? ['-ar', '32000'] : []), '-c:a', 'pcm_s16le', f], th); if (r.ma !== 0) throw new Error('cắt nhạc gốc không được');
          if (lau) { nhacDai = f; maNhac = 'am_nhgoc'; } else /* Kho âm thanh nhận tối đa 10 phút: nhạc dài hơn đi thẳng vào thư mục phim */ maNhac = (await this.am.nhap(createReadStream(f), { ten: `Nhạc của ${x.ten}`.slice(0, 56), loai: 'nhac', tinHieu: th })).ma; }
        if (th.aborted) throw DA_DUNG(); if (gop) nhac.push(`${dai ? 'Mỗi phần phim' : 'Phim'} chỉ dựng tối đa 3 nơi, mỗi nơi từ 2,5 giây, nên app đã gộp vài nơi quá ngắn.`);
        const coTep = (i) => !!tep[i] && existsSync(tep[i]); cau.forEach((l, i) => { if (!coTep(i)) delete l.dau_wav; });
        const dungNv = nv.filter((m) => bd.cu.some((c) => c.nv.includes(m)) || cau.some((l) => l.ai === m)), tenNv = Object.fromEntries(nv.map((m) => [m, tenCua(m)])), edit = giuEdit(new Set(ch.che_do)), coWav = cau.some((_, i) => coTep(i)), nhom = Object.fromEntries((this.doc(x, 'phan_tich.json')?.vai ?? []).filter((v) => v.so_con && ch.vai[v.ma]).map((v) => [ch.vai[v.ma], v.so_con])), mauSac = edit ? tongMau(sl.mau) : null, dien = edit ? this.nguoiDien(x, ch) : [], doHuong = edit ? this.nguoiDien(x, ch, true) : [], cuMau = new Map(sl.cu.map((c) => [c.goc, c]));
        const nguon = (c) => { const m = cuMau.get(c.goc); return m ? tu + m.tu + (c.lech ?? 0) : null; }, dongTac = (cu, d_, loi) => (ganCapGiua(cu, (c) => (cuMau.get(c.goc)?.vai ?? []).map((v) => ch.vai[v])), ganGocMay({ cu, loi, nguon, nguoi: doHuong }), dien.length ? dongTacPhan({ cu, doan: d_, loi, nguon, nguoi: dien, ten: tenCua }) : { them: '', tep: new Map() }), tepDt = [];
        const chung = { chuyen_canh: 'cat', chat_luong: ch.chat_luong, hieu_ung: ch.hieu_ung, dai: bd.dai, ti_le: ch.ti_le, kieu_quay: 'tu_dong', phu_de: ch.phu_de, duyet: true, model: ch.model, nhan_vat: dungNv.map((ten) => ({ ten })), loi_thoai: cau.map((l, i) => ({ ai: l.ai, loi: l.chu, ...(coTep(i) ? { wav: dai ? readFileSync(tep[i]) : readFileSync(tep[i]).toString('base64'), so_tep: parseInt(l.dau_wav.slice(0, 12), 16) } : {}) })), am_thanh: { giong: giongApp, tu_dong: true, ...(maNhac && !nhacDai ? { chon: [maNhac] } : {}) } }; let v, bdPhim = bd;
        if (dai) {
          const { danY } = lapDanYCover({ phan: chia.phan, dai: bd.dai, tenNv, sl: edit ? { ...sl, nhom } : null, nhac: maNhac ?? ((p) => { const co = new Set((AM_SAN.nhac ?? []).map((n) => n.ma)), q = (bd.nhac_phan ?? []).filter((n) => n.tu <= p.dau + p.dai / 2 && co.has(n.ma)).at(-1)?.ma; return q ?? (co.has('nhac_vui') ? 'nhac_vui' : null); }), mauSac, them: (p) => { const d = dongTac(p.cu, p.doan, p.loi); tepDt.push(d.tep); return d.them; } }), noi = [...new Set(danY.chuong.flatMap((c) => [c.noi, ...(c.noi_them ?? [])]))]; bdPhim = { ...bd, cu: chia.cu.map((c, i) => ({ ...c, so: i + 1 })), loi: cau.map((l) => ({ ...l, tu: luc(l), den: so3(luc(l) + l.den - l.tu) })) };
          v = await this.hang.tao({ ...chung, prompt: `${bd.tom_tat}`.slice(0, 30000) || bd.ten, boi_canh: noi[0], boi_canh_them: noi.slice(1) }, { danY, chuanBi: async (moi) => { if (nhacDai) { await chepTep(nhacDai, this.hang.d(moi.id, 'am_nhgoc.wav')); moi.am_thanh.mon.am_nhgoc = { ten: `Nhạc của ${x.ten}`.slice(0, 56), loai: 'nhac', dai: bd.dai, tep: 'am_nhgoc.wav', chon: true }; writeFileSync(this.hang.d(moi.id, 'am_thanh.json'), JSON.stringify(moi.am_thanh)); } tepDt.forEach((m, k) => { if (!m.size) return; const d = this.hang.d(maChuong(moi.id, danY.chuong[k].ma)); mkdirSync(d, { recursive: true }); for (const [f, s] of m) writeFileSync(path.join(d, f), s); }); await this.dungLaiChuong(x, moi, danY); } });
        } else { const dt = dongTac(bd.cu, doan, bd.loi); v = await this.hang.tao({ ...chung, prompt: loiKe({ bd, them: dt.them, doan, tenNv, sl: { nhip: this.doc(x, 'so_lieu.json')?.nhip, cu: edit ? sl.cu : [], nhom }, coWav, nhac: maNhac, tenBc: (m) => `'${m}'`, mauSac }), boi_canh: doan[0].noi, boi_canh_them: doan.slice(1).map((d) => d.noi) }, { keToi: KE_BANG, chuanBi: (moi) => { for (const [f, s] of dt.tep) writeFileSync(this.hang.d(moi.id, f), s); } }); }
        this.hang.doiTen(v.id, bd.ten); x.phim = [...(x.phim ?? []), { id: v.id, nhom: v.nhom ?? v.id, luc: Date.now(), ten: bd.ten, bd: bdPhim, sl: edit ? { cu: sl.cu, dai: sl.dai } : null, doan: { ...x.doan }, nhac, may_doc: (coWav && (!coGoc || conDoc.length > 0)) || giongApp, sua_lan: 0, ...(x.ve_luon ? { ve_luon: true } : {}) }].slice(-20); x.ve_luon = false; this.luu(x);
        const con = new Set(tep.filter(Boolean)); for (const f of readdirSync(kho_)) if (!con.has(path.join(kho_, f))) rmSync(path.join(kho_, f), { force: true }); return { id: v.id };
      } finally { rmSync(tam, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); }
    }).catch((e) => { throw e instanceof SaiYeuCau ? e : new SaiYeuCau(this.noiLoi(e)); });
  }

  /** Vẽ bản mới của phim dài: chương nào bảng dựng, lời, giọng không đổi thì lấy lại cảnh và hình đã vẽ ở bản gần nhất. */
  async dungLaiChuong(x, moi, danY) {
    const cu = [...(x.phim ?? [])].reverse().map((p) => this.phimNay(p)).find((v) => v?.chuong && v.id !== moi.id && docDy(this.hang, v.id)); if (!cu) return;
    const co = new Map(docDy(this.hang, cu.id).chuong.filter((c) => c.khoa).map((c) => [c.khoa, c])); let noi = String(this.hang.coHinh(cu)) === String(this.hang.coHinh(moi));
    for (const c of danY.chuong) { const a = co.get(c.khoa); if (!a || Math.abs(a.dai - c.dai) > .01 || !existsSync(this.hang.d(maChuong(cu.id, a.ma), 'canh.py'))) continue; noi = await chepMotChuong(this.hang, maChuong(cu.id, a.ma), maChuong(moi.id, c.ma), noi); if (a.lan_sua) c.lan_sua = a.lan_sua; }
    writeFileSync(this.hang.d(moi.id, 'dan_y.json'), JSON.stringify(danY));
  }

  /* ── Chấm điểm và tự sửa ── */
  /** Bản mới nhất của phim: người dùng có thể đã sửa hay vẽ lại thành bản khác. */
  phimNay(p) { let m = null; for (const v of this.hang.ds.values()) if (!v.xoa_luc && (v.id === p.id || v.nhom === p.nhom) && !(v.id === p.sua_hinh?.moi && ['loi', 'huy'].includes(v.trang_thai)) && (!m || v.tao_luc >= m.tao_luc)) m = v; return m; }
  dauPhim(v) { return `${v.id} ${v.trang_thai} ${v.cu_luc ?? 0} ${v.phim_luc ?? 0}`; }
  async xemPhim() {
    if (this.dangXem || this.dangTat) return; this.dangXem = true;
    try {
      for (const x of [...this.ds.values()]) for (const p of (x.phim ?? []).slice(-3)) {
        const v = this.phimNay(p); if (!v || !['duyet', 'xong'].includes(v.trang_thai)) continue; const dau = this.dauPhim(v); if (p.da_cham === dau) continue;
        if (v.trang_thai === 'xong' && (this.viec || this.cho.length || this.hang.dang)) continue; // đo phim nặng máy: chờ rảnh
        const pc = this.hang.docPhanCanh(v.id); if (!pc) { p.da_cham = dau; p.diem = undefined; p.khong_cham = true; await this.tuDuyet(v, p, x); continue; } p.khong_cham = undefined; const canh = v.chuong ? (docDy(this.hang, v.id)?.chuong ?? []).map((c) => docChu(this.hang.d(maChuong(v.id, c.ma), 'canh.py'))).join('\n') : docChu(this.hang.d(v.id, 'canh.py')), bd = { ...p.bd, dai: v.dai }; let do_ = null;
        if (v.trang_thai === 'xong') try { do_ = await this.xep(x.ma, 'do', (th) => this.doPhim(v, th, x, p)); } catch (e) { if (e.message === 'Đã dừng.') continue; console.error('Đo phim cover lỗi:', e.message); } // bị nhường chỗ thì lát nữa đo lại
        if (!this.ds.has(x.ma)) continue; p.diem = { ...chamDiem({ bd, pc, do_, sl: p.sl, canh, edit: !!p.sl, them: do_?.them ?? null }), luc: Date.now(), id: v.id }; if (v.trang_thai === 'xong' && !do_) p.diem.chua_do = true; p.da_cham = dau;
        if (v.trang_thai === 'xong' && do_) await this.suaHoatAnh(v, p, x);
        if (v.id === p.sua_hinh?.moi) { if (v.trang_thai === 'duyet' && !v.sua_hong && !this.daQua(x, p)) try { await this.hang.ve(v.id); } catch (e) { console.error('Chưa vẽ lại được bản tự sửa:', e.message); } this.luu(x); continue; } // người dùng đã ưng vẽ phim này, bản app tự sửa khỏi hỏi lại
        // Còn ở bảng phân cảnh thì sửa rẻ, chưa tốn công vẽ: nhờ Claude sửa ngay, tối đa hai lần, không khá hơn thì thôi. Người dùng đã tự nhờ sửa thì tôn trọng, không kéo về bản cũ.
        const nang = p.diem.muc.some((m) => ['so_cu', 'cat', 'loi', 'chu'].includes(m.ma) && m.lech.length) || p.diem.diem < 80, sua = loiSua(p.diem, bd), cuaApp = v.id === p.id && (v.yeu_cau === undefined || v.yeu_cau === p.yeu_cau_app);
        if (v.chuong) { if (v.trang_thai === 'duyet' && (cuaApp || p.yeu_cau_app)) await this.suaChuong(v, p, pc, bd, canh); await this.tuDuyet(v, p, x); this.luu(x); continue; }
        if (p.yeu_cau_app && v.yeu_cau !== p.yeu_cau_app) p.thoi_sua = true;
        if (v.trang_thai === 'duyet' && cuaApp && !p.thoi_sua && !v.sua_hong && sua && nang && p.sua_lan < SUA_NHIEU && !(p.sua_lan && p.diem.diem <= (p.diem_truoc ?? 0))) { p.diem_truoc = p.diem.diem; p.sua_lan++; try { await this.hang.sua(v.id, { yeu_cau: sua }); p.yeu_cau_app = v.yeu_cau; } catch (e) { console.error('Chưa nhờ sửa được:', e.message); } }
        await this.tuDuyet(v, p, x); this.luu(x);
      }
    } finally { this.dangXem = false; }
  }
  /** Người dùng bấm Cover luôn ra phim: app chấm và tự sửa xong bảng phân cảnh thì vẽ, không dừng lại hỏi. Người dùng đã tự sửa gì thì thôi, để họ duyệt. */
  async tuDuyet(v, p, x) {
    if (!p.ve_luon || v.trang_thai !== 'duyet' || this.dangTat || this.daQua(x, p)) return; if (v.yeu_cau !== undefined && v.yeu_cau !== p.yeu_cau_app) { p.ve_luon = false; return; }
    try { await this.hang.ve(v.id); p.ve_luon = false; } catch (e) { x.loi_viec = e.message; console.error('Chưa tự vẽ được phim cover:', e.message); }
  }
  /** Phim dài: chương nào lệch hẳn thì nhờ Claude sửa riêng chương đó, mỗi chương một lần, khi người dùng chưa tự sửa gì. */
  async suaChuong(v, p, pc, bd) {
    const dy = docDy(this.hang, v.id); if (!dy || p.thoi_sua) return; let t = 0; p.da_sua ??= [];
    if (p.yeu_cau_app && v.yeu_cau !== p.yeu_cau_app && !v.sua_hong) { p.thoi_sua = true; return; } // người dùng vừa bấm Hủy lần app tự sửa: thôi hẳn
    for (const c of dy.chuong) {
      const o = t; t = Math.round((t + c.dai) * 24) / 24; if (p.da_sua.includes(c.ma)) continue; const trong = (y) => y.tu >= o - .02 && y.tu < t - .02, lui = (y) => ({ ...y, tu: so3(Math.max(0, y.tu - o)), den: so3(y.den - o) });
      const b = { ...bd, dai: c.dai, cu: bd.cu.filter(trong).map(lui).map((y, i) => ({ ...y, so: i + 1 })), loi: bd.loi.filter(trong).map(lui) }; if (!b.cu.length) continue;
      const d = chamDiem({ bd: b, pc: { cu: pc.cu.filter(trong).map(lui), loi: pc.loi.filter(trong).map(lui) }, sl: p.sl, canh: docChu(this.hang.d(maChuong(v.id, c.ma), 'canh.py')), edit: !!p.sl }), sua = loiSua(d, b);
      if (!sua || !(d.diem < 80 || d.muc.some((m) => ['so_cu', 'cat', 'loi', 'chu'].includes(m.ma) && m.lech.length))) continue;
      p.da_sua.push(c.ma); p.sua_lan++; try { await this.hang.sua(v.id, { yeu_cau: sua, chuong: c.ma }); p.yeu_cau_app = v.yeu_cau; } catch (e) { console.error('Chưa nhờ sửa được chương:', e.message); } return;
    }
  }
  /** Người dùng đã sang đoạn khác hay đang viết kịch bản mới: đừng bắt phim mới chờ bản sửa của phim cũ. */
  daQua(x, p) { return x.phim.at(-1) !== p || x.kb?.trang_thai === 'dang' || !!(p.doan && x.doan && (p.doan.tu !== x.doan.tu || p.doan.den !== x.doan.den)); }
  /** Phim vẽ xong mà hình có lỗi (nhấp nháy, giật, nhảy chỗ...): nhờ Claude sửa rồi vẽ lại, đúng một lần. Người dùng đã tự sửa bản khác thì thôi. */
  async suaHoatAnh(v, p, x) {
    const loi = (p.diem.them?.lech ?? []).filter((l) => l.hoat_anh >= 45); if (p.sua_hinh) { if (v.id === p.sua_hinh.moi) p.sua_hinh.con = loi.length; return; } if (!loi.length || v.id !== p.id || p.thoi_sua) return;
    if (this.daQua(x, p)) return;
    let chuong, ds = loi; const dy = v.chuong && docDy(this.hang, v.id);
    if (dy) { let t = 0; const o = dy.chuong.map((c) => { const a = t; t += c.dai; return { ma: c.ma, a, b: t }; }), cua = new Set(loi.map((l) => (o.find((c) => l.giay < c.b - .02) ?? o.at(-1)).ma)); if (cua.size === 1) { const c = o.find((y) => cua.has(y.ma)); chuong = c.ma; ds = loi.map((l) => ({ ...l, giay: so3(Math.max(0, l.giay - c.a)) })); } }
    try { const m = await this.hang.sua(v.id, { yeu_cau: loiSuaHinh(ds), ...(chuong === undefined ? {} : { chuong }), chat_luong: v.chat_luong }); p.sua_hinh = { cu: v.id, moi: m.id, loi: loi.length }; } catch (e) { console.error('Chưa nhờ sửa lỗi hoạt ảnh được:', e.message); }
  }
  /** Câu nói với người dùng về lần tự sửa đó. */
  baoSuaHinh(p) {
    const s = p?.sua_hinh; if (!s) return null; const v = this.hang.ds.get(s.moi); if (s.con === 0) return `App thấy ${s.loi} lỗi hoạt ảnh nên đã tự sửa và vẽ lại, bản này không còn lỗi rõ.${(p.diem?.them?.lech ?? []).some((l) => l.hoat_anh < 45) ? ' Chỗ nhẹ, có khi máy chấm nhầm, ghi ở danh sách bên dưới.' : ''}`; if (s.con > 0) return `App đã tự sửa lỗi hoạt ảnh một lần, vẫn còn ${s.con} chỗ. Xem ở danh sách chỗ lệch.`;
    return !v || ['loi', 'huy'].includes(v.trang_thai) ? `App thấy ${s.loi} lỗi hoạt ảnh, thử tự sửa nhưng chưa được. Đây là bản đã vẽ trước đó.` : `App thấy ${s.loi} lỗi hoạt ảnh nên đang tự sửa và vẽ lại một lần. Bản trước vẫn còn trong Thư viện.`;
  }
  async doPhim(v, th, x, p) {
    const sach = this.hang.d(v.id, 'phim_sach.mp4'), f = existsSync(sach) ? sach : this.hang.d(v.id, 'phim.mp4'), tam = path.join(this.goc, `do_${randomBytes(4).toString('hex')}`); mkdirSync(tam);
    try { const w = path.join(tam, 't.wav'), r = await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-loglevel', 'error', '-i', f, '-map', '0:a:0', '-ac', '2', '-ar', '44100', '-c:a', 'pcm_s16le', w], th); await this.py('cover_do.py', [timFfmpeg(), f, r.ma === 0 ? w : '-', path.join(tam, 'r.json')], th); const k = docJson(path.join(tam, 'r.json')); if (k) k.them = await this.chamThem(x, p, f, tam, th); return k; } finally { rmSync(tam, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); }
  }
  /** So hình với đúng đoạn mẫu đã cover: máy quay, màu, lỗi hoạt ảnh. Hỏng thì bảng điểm chỉ thiếu mấy mục đó. */
  async chamThem(x, p, phim, tam, th) {
    const v_dai = p.doan.den - p.doan.tu, cham = path.join(PHIM3D, 'nguon', 'cover_cham.py'), goc = this.d(x.ma, 'xem.mp4'), edit = !!p.sl; if (!existsSync(cham)) return null;
    try {
      const mau = path.join(tam, 'mau.mp4'), coMau = edit && existsSync(goc) && (await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-loglevel', 'error', '-ss', String(p.doan.tu), '-i', goc, '-t', String(p.doan.den - p.doan.tu), '-an', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '20', mau], th)).ma === 0;
      const r = await this.chayTt(pythonMoiTruong(), [cham, phim, tam, ...(coMau ? ['--mau', mau] : []), '--khong_chu'], th, { hanGiay: Math.max(600, v_dai * 8) }); if (r.ma !== 0) { console.error('cover_cham.py:', r.duoi.slice(-3).join(' | ')); return null; }
      return docCham(docJson(path.join(tam, 'bang_diem.json')), { edit: coMau });
    } catch (e) { if (th.aborted) throw e; console.error('Chấm thêm trên hình lỗi:', e.message); return null; }
  }
  chamLai(ma) { const x = this.lay(ma), f = this.phimCua(x); if (!f) throw new SaiYeuCau('Chưa có phim để chấm.'); f.p.da_cham = null; this.luu(x); }
  /** Người dùng bấm sửa các chỗ lệch sau khi đã xem phim. */
  async suaLech(ma) { const x = this.lay(ma), f = this.phimCua(x); if (!f) throw new SaiYeuCau('Phim này không còn trong Thư viện.'); const s = f.p.diem && loiSua(f.p.diem, { ...f.p.bd, dai: f.v.dai }, { caPhim: !!f.v.chuong }); if (!s) throw new SaiYeuCau('Phim không còn chỗ nào lệch.'); return { id: (await this.hang.sua(f.v.id, { yeu_cau: s, chat_luong: f.v.chat_luong })).id }; }

  /* ── Bắt chuyển động ── */
  dongTac(ma) {
    const x = this.lay(ma); if (x.nguon !== 'video') throw new SaiYeuCau('Mục này không có video.'); if (!this.cc.coPhan('dong_tac')) throw new SaiYeuCau('Chưa tải phần Bắt chuyển động người.'); if (this.dangCo(ma, 'dong_tac')) return; this.layDoan(x); x.loi_viec = undefined;
    this.xep(ma, 'dong_tac', (th, v) => this.batDongTac(x, th, (p) => { v.phan = p; })).catch((e) => { if (e.message !== 'Đã dừng.') x.loi_viec = this.noiLoi(e); }).then(() => this.luu(x));
  }
  /** Vai do diễn viên có tay chân đóng: bắt động tác của người trong mẫu, chạy song song lúc Claude viết kịch bản cho khỏi chờ thêm. Không bắt được thì phim vẫn làm, Claude tự tả động tác. */
  canDongTac(x) {
    const ch = x.chon; if (!ch?.dong_tac || x.nguon !== 'video' || !giuEdit(new Set(ch.che_do)) || !Object.values(ch.vai).some(dienDuoc) || !this.cc.coPhan('dong_tac') || this.dangTat) return false;
    const { tu, den } = this.layDoan(x); if (x.dong_tac_doan !== `${tu}-${den}`) try { const co = !!this.dangCo(x.ma, 'dong_tac'); this.dongTac(x.ma); return !co; } catch (e) { console.error('Chưa bắt được động tác:', e.message); } return false;
  }
  /** Bắt dáng mọi người trong đoạn, từng khúc chừng 4 phút cắt ở chỗ cắt cảnh (bộ bắt dáng nhận tối đa 5 phút), rồi đoán ai là vai nào. */
  async batDongTac(x, th, bao = () => {}) {
    const ma = x.ma, { tu, den, sl } = this.layDoan(x), khoa = `${tu}-${den}`, n = this.doc(x, 'so_lieu.json').nhip, nhip = n?.tin >= .45 ? n : null, env = { ...envDung(), PYTHONPATH: path.join(this.cc.goc, 'goi') }, moc = [tu], ds = [], tam = this.d(ma, 'bat_tam');
    const cat = sl.cu.map((c) => +(c.tu + tu).toFixed(4)); while (den - moc.at(-1) > 285) { const a = moc.at(-1); moc.push(cat.filter((t) => t > a + 120 && t <= a + 285).at(-1) ?? a + 240); } moc.push(den);
    const moi = this.d(ma, 'dong_tac_moi'); rmSync(moi, { recursive: true, force: true }); mkdirSync(moi);
    try {
      for (let k = 0; k + 1 < moc.length; k++) {
        rmSync(tam, { recursive: true, force: true }); mkdirSync(tam); writeFileSync(path.join(tam, 'hinh.json'), JSON.stringify({ cu: this.doc(x, 'so_lieu.json').cu.map((c) => ({ tu: c.tu, den: c.den })) })); // bộ bắt dáng đọc chỗ cắt ở đây để không nối người của hai cú
        let loi = null; const r = await this.chayTt(pythonMoiTruong(), [path.join(PHIM3D, 'nguon', 'cover_dong_tac.py'), this.d(ma, 'xem.mp4'), tam, '--mo_hinh', path.join(this.cc.goc, 'mo_hinh'), '--tu', String(moc[k]), '--den', String(moc[k + 1])], th, { env, dong: (s) => { if (s.startsWith('@@NTV ')) try { const e = JSON.parse(s.slice(6)); if (e.phan >= 0) bao((k + e.phan) / (moc.length - 1)); if (e.loi) loi = e.loi; } catch { /* dòng lạ */ } } });
        if (r.ma !== 0) { if (moc.length > 2 && loi) { console.error('Khúc này không bắt được dáng:', loi); continue; } console.error('cover_dong_tac.py:', r.duoi.slice(-3).join(' | ')); throw loi ? new SaiYeuCau(String(loi).slice(0, 300)) : new Error('bắt chuyển động hỏng'); }
        const co = path.join(tam, 'dong_tac'), bc = new Map((docJson(path.join(co, 'bao_cao.json'))?.nguoi ?? []).map((n) => [String(n?.tep).split('/').at(-1), n])); for (const f of (existsSync(co) ? readdirSync(co) : []).filter((y) => /^\d{1,2}\.dongtac\.json$/.test(y)).sort((a, b) => parseInt(a, 10) - parseInt(b, 10))) {
          const d = docJson(path.join(co, f)); if (!Array.isArray(d?.khop) || !d.khop.length || ds.length >= 200) continue; const bat = Number(d.bat_dau) || 0; // giây tính theo video gốc
          if (nhip) { const T = 60 / nhip.nhip; Object.assign(d, { bpm: nhip.nhip, nhip_dau: +((((nhip.phach?.[0] ?? 0) - bat) % T + T) % T).toFixed(3) }); }
          const tin = d.khop.flatMap((q) => q.map((p) => p?.[3] ?? 0)), ten = `${ds.length + 1}.dongtac.json`; writeFileSync(path.join(moi, ten), JSON.stringify(d));
          const n = bc.get(f), xem_lai = n?.nham_truoc_sau > 0 ? 'có lúc không rõ mặt trước hay sau lưng' : n?.tin < .45 ? 'dáng bắt được không chắc' : null;
          ds.push({ tep: ten, ...(xem_lai ? { xem_lai } : {}), ...(n?.chac_dung_nguoi < .7 ? { de_lan: true } : {}), tu: +bat.toFixed(2), den: +(bat + d.khop.length / 24).toFixed(2), tin: +(tin.reduce((a, c) => a + c, 0) / (tin.length || 1)).toFixed(2), cu: (Array.isArray(d.cu) && d.cu.length ? d.cu : [{ tu: bat, den: bat + d.khop.length / 24 }]).map((c) => ({ tu: Number(c.tu) || 0, den: Number(c.den) || 0, ...(Number.isFinite(c.ngang_hinh) ? { x: c.ngang_hinh } : {}) })) });
        }
      }
      rmSync(this.d(ma, 'dong_tac'), { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); await doiTen(moi, this.d(ma, 'dong_tac'));
    } finally { for (const f of [tam, moi]) rmSync(f, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); }
    x.dong_tac = ds; x.dong_tac_doan = khoa; this.ganNguoi(x);
  }
  ganNguoi(x) {
    const pt = this.doc(x, 'phan_tich.json'); if (!pt || !x.dong_tac?.length) return; const { tu, sl } = this.layDoan(x), cu = sl.cu.map((c, i) => ({ tu: c.tu + tu, den: c.den + tu, vai: pt.cu[i]?.vai ?? [] })), g = doanVai(x.dong_tac, cu), rieng = vaiTungCu(x.dong_tac, cu);
    for (const d of x.dong_tac) {
      if (d.tay) continue; if (d.xem_lai) { d.vai = null; d.chac = false; for (const q of d.cu) if (!q.tay) delete q.ai; continue; } // dáng không chắc thì không tự dùng, người dùng xem rồi chọn
      Object.assign(d, g.get(d.tep)); const r = rieng.get(d.tep), dem = new Map(); d.cu.forEach((q, k) => { if (r[k]) dem.set(r[k], (dem.get(r[k]) ?? 0) + q.den - q.tu); });
      if (dem.size) { const xep = [...dem].sort((a, b) => b[1] - a[1]); d.vai = xep[0][0]; d.chac = dem.size === 1; }
      d.cu.forEach((q, k) => { if (!q.tay) { if (r[k]) q.ai = r[k]; else delete q.ai; } });
    }
  }
  /** Người dùng chỉ lại động tác này là của vai nào: cả tệp, hoặc chỉ một cảnh (canh: thứ tự trong cu). */
  ganTay(ma, d) {
    const x = this.lay(ma), y = x.dong_tac?.find((k) => k.tep === d?.tep), pt = this.doc(x, 'phan_tich.json'); if (!y || !pt) throw new SaiYeuCau('Không tìm thấy động tác này.'); if (d.vai && !pt.vai.some((v) => v.ma === d.vai)) throw new SaiYeuCau('Không tìm thấy vai này.');
    if (d.canh !== undefined) { const q = y.cu?.[d.canh]; if (!Number.isInteger(d.canh) || !q) throw new SaiYeuCau('Không tìm thấy cảnh này.'); q.ai = d.vai || null; q.tay = true; return this.luu(x); }
    Object.assign(y, { vai: d.vai || null, chac: true, tay: true }); for (const q of y.cu ?? []) { delete q.ai; delete q.tay; } this.luu(x);
  }
  /** Bộ đọc động tác cho lúc làm phim: mỗi người đã gán vai, vai đã gán diễn viên. */
  nguoiDien(x, ch, moi = false) { // moi: kể cả nhân vật không theo được động tác, chỉ để đo hướng
    if (!ch.dong_tac || !x.dong_tac?.length || x.nguon !== 'video') return []; const nho = new Map();
    return x.dong_tac.flatMap((d) => [...new Set([d.vai, ...(d.cu ?? []).map((q) => q.ai)])].filter((v) => v && ch.vai[v] && (moi || dienDuoc(ch.vai[v]))).map((v) => ({ d, v }))).map(({ d, v }) => ({ nv: ch.vai[v], trong: (tu, den) => vaiLuc(d, tu, den) === v, doc: () => { if (!nho.has(d.tep)) { if (nho.size > 6) nho.clear(); nho.set(d.tep, docJson(this.d(x.ma, 'dong_tac', d.tep))); } return nho.get(d.tep); } }));
  }

  /* ── Công thức dùng lại: chỉ giữ cách dựng, không giữ lời hay hình của mẫu ── */
  tepCt() { return path.join(this.goc, 'cong_thuc.json'); }
  congThuc() { const d = docBen(this.tepCt()).du; return Array.isArray(d?.ds) ? d.ds : []; }
  /** Gộp người làm mã vai bị thủng, mà công thức cần n1, n2 liền nhau, nên đánh số lại (soVai). */
  luuCt(d) {
    const x = this.lay(d?.ma), pt = this.doc(x, 'phan_tich.json'); if (!pt) throw new SaiYeuCau('Chờ mổ video xong đã.'); const soVai = new Map(pt.vai.map((v, i) => [v.ma, `n${i + 1}`])); const { sl } = this.layDoan(x), ten = chu(d?.ten, 80) || x.ten, ds = this.congThuc(); if (ds.length >= 100) throw new SaiYeuCau('Đã có 100 công thức. Xóa bớt rồi lưu.');
    ds.unshift({ ma: `ct_${randomBytes(4).toString('hex')}`, ten, luc: Date.now(), dai: sl.dai, rong: x.rong, cao: x.cao, tieng: x.tieng ?? null, so_vai: Math.max(1, pt.vai.length), goi_y: pt.vai.map((v) => x.chon?.vai?.[v.ma] ?? v.goi_y), noi_y: pt.noi.map((n) => x.chon?.noi?.[n.ma] ?? n.goi_y), nhip: sl.nhip && { nhip: sl.nhip.nhip, tin: sl.nhip.tin }, mau: sl.mau, cu: sl.cu.map((c, i) => ({ tu: c.tu, den: c.den, vao: c.vao, co: pt.cu[i].co, huong: pt.cu[i].huong, vai: pt.cu[i].vai.map((m) => soVai.get(m)).filter(Boolean), noi: pt.cu[i].noi, may: c.may, ten_may: c.ten_may, mau: { sang: c.mau.sang, tuoi: c.mau.tuoi, am: c.mau.am, mau: c.mau.mau } })) });
    return ghiBen(this.tepCt(), JSON.stringify({ ds }));
  }
  xoaCt(ma) { const ds = this.congThuc(), c = ds.filter((y) => y.ma !== ma); if (c.length === ds.length) throw Object.assign(new SaiYeuCau('Không tìm thấy công thức này.'), { ma: 404 }); return ghiBen(this.tepCt(), JSON.stringify({ ds: c })); }
  dungCt(ma) {
    const c = this.congThuc().find((y) => y.ma === ma); if (!c) throw Object.assign(new SaiYeuCau('Không tìm thấy công thức này.'), { ma: 404 }); if (this.ds.size >= NHIEU) throw new SaiYeuCau(`Mục Cover giữ tối đa ${NHIEU} video. Xóa bớt rồi thêm.`);
    const kho = layKho(), m = `cv_${randomBytes(4).toString('hex')}`, nv = kho.nhan_vat.map((n) => n.ma), bc = kho.boi_canh.map((n) => n.ma), vai = Array.from({ length: c.so_vai }, (_, i) => ({ ma: `n${i + 1}`, ten: i ? `Vai phụ ${i}` : 'Vai chính', ta: '', ly_do: 'theo công thức', goi_y: nv.includes(c.goi_y[i]) ? c.goi_y[i] : nv[i % nv.length] })), noi = c.noi_y.map((b, i) => ({ ma: `b${i + 1}`, ten: `Nơi ${i + 1}`, ta: '', ly_do: 'theo công thức', goi_y: bc.includes(b) ? b : bc[0] }));
    const sl = { fps: 24, dai: c.dai, khung: Math.round(c.dai * 24), cu: c.cu.map((k, i) => ({ so: i + 1, tu: k.tu, den: k.den, vao: k.vao, chuyen: 0, may: k.may, ten_may: k.ten_may, mau: k.mau })), mau: c.mau, to: [], nhip: c.nhip && { ...c.nhip, phach: [] } };
    const pt = { tom_tat: 'Cách edit lấy từ công thức đã lưu, chưa có câu chuyện.', the_loai: '', khong_khi: '', kich_ban: [], cach_dung: `${c.cu.length} cú máy trong ${Math.round(c.dai)} giây.`, vai, noi, cu: c.cu.map((k, i) => ({ so: i + 1, goc: i + 1, co: k.co, huong: k.huong, may: k.ten_may, ke: '', vai: k.vai, noi: k.noi, chu: '' })) };
    const x = { ma: m, ten: c.ten.replace(/^Cách edit: /, ''), tao_luc: Date.now(), byte: 0, dai: c.dai, rong: c.rong, cao: c.cao, cua_toi: true, nguon: 'cong_thuc', trang_thai: 'xong', kb: { trang_thai: 'chua' }, phim: [], co_tieng: false, tieng: c.tieng, doan: { tu: 0, den: c.dai }, chon: { che_do: ['cach_edit'], vai: {}, noi: {}, yeu_cau: '' } };
    mkdirSync(this.d(m), { recursive: true }); this.ds.set(m, x); this.ghi(x, 'so_lieu.json', sl); this.ghi(x, 'phan_tich.json', pt); this.ghi(x, 'thong_tin.json', x); return { ma: m };
  }

  /* ── Đường dẫn của mục Cover ── */
  /** GET. Trả về true khi đã trả lời. */
  xemDuong(url, { json, tep, taiVe }) {
    let m; if (url === '/api/cover') return json(this.tomTat()), true; if (!(m = /^\/api\/cover\/(cv_[a-z0-9]{8})(?:\/(.+))?$/.exec(url))) return false; const [, ma, duoi] = m, x = this.lay(ma), d = (...t) => this.d(ma, ...t);
    if (!duoi) return json(this.chiTiet(ma)), true; if (duoi === 'video') return tep(existsSync(d('xem.mp4')) ? d('xem.mp4') : d('goc'), 'video/mp4'), true; if (duoi === 'bia') return tep(d('bia.jpg'), 'image/jpeg'), true;
    if ((m = /^cu\/(\d{2,5})\/([123])$/.exec(duoi))) return tep(d('anh', `cu_${hai(+m[1])}${['', '_a', '_c'][m[2] - 1]}.jpg`), 'image/jpeg'), true;
    if ((m = /^(nguoi|noi)\/([nb]\d{1,2})$/.exec(duoi))) { const pt = this.doc(x, 'phan_tich.json'), GAN = ['can', 'trung', 'dac_ta', 'toan', 'dai_canh'], c = (pt?.cu ?? []).filter((k) => (m[1] === 'noi' ? k.noi === m[2] : k.vai.includes(m[2]))).sort((a, b) => (m[1] === 'noi' ? GAN.indexOf(b.co) - GAN.indexOf(a.co) : a.vai.length - b.vai.length || GAN.indexOf(a.co) - GAN.indexOf(b.co)))[0]; return tep(c ? d('anh', `cu_${hai(c.goc)}.jpg`) : null, 'image/jpeg'), true; }
    if ((m = /^tieng\/(giong|nhac)$/.exec(duoi))) return tep(x.cua_toi === true ? d(`${m[1]}.wav`) : null, 'audio/wav'), true;
    if ((m = /^dong-tac\/(\d{1,3})\.dongtac\.json$/.exec(duoi))) return tep(d('dong_tac', `${m[1]}.dongtac.json`), 'application/json', { 'content-disposition': taiVe(`${x.ten.replace(/[\\/:*?"<>|]/g, ' ')} người ${m[1]}.dongtac.json`, `nguoi_${m[1]}.dongtac.json`) }), true;
    return false;
  }
  /** POST dạng JSON. Trả { than, ma } hoặc null khi không phải việc của mình. */
  async lenh(url, d) {
    let m; const xong = (than = null, ma = 200) => ({ than, ma });
    if (url === '/api/cover/cong-cu/tai') { this.cc.tai(d.phan)?.catch?.(() => {}); return xong(null, 202); } if (url === '/api/cover/cong-cu/dung') { this.cc.dung(); return xong(); }
    if (url === '/api/cover/cong-thuc/luu') { await this.luuCt(d); return xong(null, 201); } if ((m = /^\/api\/cover\/cong-thuc\/(ct_[a-z0-9]{8})\/(dung|xoa)$/.exec(url))) { if (m[2] === 'dung') return xong(this.dungCt(m[1]), 201); await this.xoaCt(m[1]); return xong(); }
    if (!(m = /^\/api\/cover\/(cv_[a-z0-9]{8})\/([a-z-]+)$/.exec(url))) return null; const [, ma, viec] = m;
    const NGAY = { 'cua-toi': () => this.cuaToi(ma, d), huy: () => this.huy(ma, d), xoa: () => this.xoa(ma), 'doi-ten': () => this.doiTen(ma, d), loi: () => this.suaLoi(ma, d), nguoi: () => this.suaNguoi(ma, d), 'kich-ban': () => this.suaKichBan(ma, d) }, SAU = { 'lam-lai': () => this.moXe(this.lay(ma)), 'nghe-lai': () => this.ngheLai(ma), 'dong-tac-ai': () => this.ganTay(ma, d), doan: () => this.suaDoan(ma, d), viet: () => this.viet(ma, d), 'viet-tiep': () => this.vietTiep(ma), cham: () => this.chamLai(ma), 'dong-tac': () => this.dongTac(ma) };
    if (Object.hasOwn(NGAY, viec)) { await NGAY[viec](); return xong(); } if (Object.hasOwn(SAU, viec)) { const r = viec === 'doan' ? await SAU.doan() : SAU[viec](); return xong(viec === 'doan' ? r ?? null : null, 202); }
    if (viec === 've') { // phim dài phải đọc hàng trăm câu: quá 20 giây thì trả lời trước, trang hỏi tiếp dang_ve
      const v = this.ve(ma), x = this.lay(ma); x.loi_viec = undefined; const r = await Promise.race([v, new Promise((q) => setTimeout(q, 20000, null))]); if (r) return xong(r, 201); v.catch((e) => { x.loi_viec = e.message; this.luu(x); }); return xong({ cho: true }, 202); } if (viec === 'sua-lech') return xong(await this.suaLech(ma), 201); return null;
  }
}
const docChu = (f) => { try { return readFileSync(f, 'utf8'); } catch { return ''; } };
