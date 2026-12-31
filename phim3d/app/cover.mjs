// Mục Cover video: cất video mẫu, mổ ra số liệu, nhờ Claude phân tích và viết bản dựng, rồi đưa vào hàng làm phim có sẵn.
// Mỗi video một thư mục cover/<mã>/. Video người dùng nạp là dữ liệu lạ: chỉ ffmpeg đọc, khóa định dạng và khóa mạng; mọi bước sau dùng bản mp4 app tự ghi lại.
import { randomBytes } from 'node:crypto';
import { copyFileSync, createReadStream, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { open } from 'node:fs/promises';
import path from 'node:path';
import { chay, doiTen } from './tien_trinh.mjs';
import { docHelp, docSuKien, giaiThichLoi, khongCoModel, thamSoGoiY, thamSoXemAnh, timClaude } from './claude.mjs';
import { APP, PHIM3D, envClaude, envDung, pythonMoiTruong, timFfmpeg } from './moi_truong.mjs';
import { AN, BOI_CANH, CHAT_LUONG, HIEU_UNG, RIENG, SaiYeuCau, THU, XE, docModel, tenCua } from './kho.mjs';
import { docBen, ghiBen } from './ben_vung.mjs';
import { canTrong } from './o_dia.mjs';
import { giuThuc } from './giu_thuc.mjs';
import { BoCongCu } from './cover_tai.mjs';
import { CHE_DO, CO, DAI_NHAT, DOC_DUOC, KIEU, TIENG, cauChep, chiaDoan, chu, docBanDung, docCheDo, docPhanTich, giuEdit, gopLoi, layJson, loiKe, nhacPhanTich, nhacViet, so3, tongMau, vaoKhung } from './cover_viet.mjs';
import { chamDiem, loiSua } from './cover_diem.mjs';

export const KHO_COVER = process.env.NTV_COVER || path.join(PHIM3D, 'cover');
export const MA_CV = /^cv_[a-z0-9]{8}$/, NANG_NHAT = 2 * 1024 ** 3, DAI_VIDEO = 600;
const MA_CT = /^ct_[a-z0-9]{8}$/, NHIEU = 100, SUA_NHIEU = 2;
const DA_DUNG = () => new SaiYeuCau('Đã dừng.');
/** Chỉ các hộp đựng video thường gặp, chỉ tệp trên máy: danh sách phát hay đường mạng giấu trong tệp đều bị từ chối. */
const DINH_DANG = 'mov,matroska,webm,avi,flv,asf,mpegts,mpeg,ogg', KHOA = ['-hide_banner', '-nostdin', '-protocol_whitelist', 'file', '-format_whitelist', DINH_DANG];
export const thamSoSach = (vao, ra) => [...KHOA, '-y', '-loglevel', 'error', '-i', vao, '-map', '0:v:0', '-map', '0:a:0?', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1', '-t', String(DAI_VIDEO), '-vf', "scale='trunc(min(1280,iw*sar)/2)*2':-2,setsar=1,fps=24,format=yuv420p", '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-g', '24', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-ar', '44100', '-movflags', '+faststart', ra];

const docJson = (f) => { try { return JSON.parse(readFileSync(f, 'utf8')); } catch { return null; } };
const so = (x, a, b, mac) => { const n = Number(x); return Number.isFinite(n) ? Math.min(b, Math.max(a, n)) : mac; };

/** Nhân vật và bối cảnh đang dùng được trong kho. */
export function layKho() {
  const r = [...RIENG.values()];
  return { nhan_vat: [...r.filter((c) => c.nhom === 'nhan_vat').map((c) => ({ ma: c.ma, ten: c.ten, tinh: c.tinh ?? '' })), ...Object.entries({ ...THU, ...XE }).filter(([m]) => !AN.has(m)).map(([ma, x]) => ({ ma, ten: x.ten, tinh: x.tinh }))],
    boi_canh: [...r.filter((c) => c.nhom === 'boi_canh').map((c) => ({ ma: c.ma, ten: c.ten })), ...['rung', 'pho'].filter((m) => !AN.has(m)).map((ma) => ({ ma, ten: BOI_CANH[ma] }))] };
}
/** Cao độ giữa của 10 giọng Supertonic 3, đo bằng cùng một câu; và của các nhân vật có sẵn. Để giọng trầm vào nhân vật to. */
const F0 = [208, 262, 198, 208, 192, 155, 112, 108, 128, 96], F0_NV = { ho: 142, soi: 212, te: 100, sau: 128, dom_dom: 262, lam_lam: 208, bac_buyt: 108, cuu_hoa: 198, ben_ut: 155, gio: 208 };
export function chiaGiong(nv, cao = {}) {
  const con = new Set(F0.keys()), ra = {};
  for (const m of nv) { const muon = F0_NV[m] ?? cao[m] ?? 180, g = [...con].reduce((a, i) => (Math.abs(Math.log(F0[i] / muon)) < Math.abs(Math.log(F0[a] / muon)) ? i : a)); ra[m] = g; con.delete(g); }
  return ra;
}

export class Cover {
  constructor({ hang, am, thuMuc = KHO_COVER, claude = timClaude, congCu = new BoCongCu(), coGiong = () => true, nhip = 2000 } = {}) {
    Object.assign(this, { hang, am, goc: thuMuc, timClaude: claude, cc: congCu, coGiong, help: null, viec: null, ds: new Map(), nhipMs: nhip });
    for (const m of existsSync(thuMuc) ? readdirSync(thuMuc) : []) { if (!MA_CV.test(m)) continue; const x = docBen(this.d(m, 'thong_tin.json'), (y) => y.ma === m).du; if (!x) continue; if (x.trang_thai === 'dang') Object.assign(x, { trang_thai: 'do_dang', buoc: 'App bị tắt lúc đang làm. Bấm Làm tiếp.' }); this.ds.set(m, x); }
    this.hen = setInterval(() => this.xemPhim().catch((e) => console.error('Chấm phim cover lỗi:', e)), nhip); this.hen.unref();
  }

  d(ma, ...t) { return path.join(this.goc, ma, ...t); }
  lay(ma) { const x = typeof ma === 'string' && MA_CV.test(ma) && this.ds.get(ma); if (!x) throw Object.assign(new SaiYeuCau('Không tìm thấy video này.'), { ma: 404 }); return x; }
  luu(x) { const r = ghiBen(this.d(x.ma, 'thong_tin.json'), JSON.stringify(x, null, 1)); r.catch((e) => console.error(`Cover ${x.ma}: chưa ghi được:`, e.message)); return r; }
  ghi(x, ten, v) { ghiBen(this.d(x.ma, ten), JSON.stringify(v)).catch((e) => console.error(`Cover ${x.ma}: chưa ghi được ${ten}:`, e.message)); }
  doc(x, ten) { return docBen(this.d(x.ma, ten)).du; }
  tepAnh(ma, ten) { this.lay(ma); return this.d(ma, 'anh', ten); }

  /* ── Danh sách, chi tiết ── */
  tomTat() { return { ds: [...this.ds.values()].sort((a, b) => b.tao_luc - a.tao_luc).map((x) => ({ ma: x.ma, ten: x.ten, tao_luc: x.tao_luc, dai: x.dai, cua: x.cua, nguon: x.nguon, trang_thai: x.trang_thai, buoc: x.buoc, loi: x.loi, co_anh: existsSync(this.d(x.ma, 'anh', 'cu_01.jpg')), so_phim: x.phim?.length ?? 0 })), cong_cu: this.cc.tinh(), dang: this.viec && { ma: this.viec.ma, buoc: this.viec.buoc, phan: this.viec.phan }, cong_thuc: this.congThuc().map(({ cu, ...c }) => ({ ...c, so_cu: cu.length })), che_do: CHE_DO, co: CO, kieu: KIEU, tieng: TIENG, doc_duoc: [...DOC_DUOC], dai_nhat: DAI_NHAT }; }
  chiTiet(ma) {
    const x = this.lay(ma), sl = this.doc(x, 'so_lieu.json');
    return { ...x, so_lieu: sl && { cu: sl.cu, dai: sl.dai, nhip: sl.nhip && { nhip: sl.nhip.nhip, tin: sl.nhip.tin }, mau: sl.mau }, cat_theo_nhip: sl && this.catTheoNhip(sl), loi_thoai: this.doc(x, 'loi.json'), phan_tich: this.doc(x, 'phan_tich.json'), ban_dung: this.doc(x, 'ban_dung.json'), co_nhac: existsSync(this.d(ma, 'nhac.wav')), co_giong: existsSync(this.d(ma, 'giong.wav')), dang: this.viec?.ma === ma ? { buoc: this.viec.buoc, phan: this.viec.phan } : null, phim: (x.phim ?? []).map((p) => ({ ...p, bd: undefined, sl: undefined, id: this.phimNay(p)?.id ?? null, trang_thai: this.phimNay(p)?.trang_thai ?? null })) };
  }
  /** Bao nhiêu phần chỗ cắt rơi đúng phách nhạc, để người dùng và Claude biết video cắt theo nhạc hay không. */
  catTheoNhip(sl) { if (!sl.nhip || sl.nhip.tin < .45 || sl.cu.length < 4) return null; const c = sl.cu.slice(1); return +(c.filter((x) => sl.nhip.phach.some((p) => Math.abs(p - x.tu) <= .085)).length / c.length).toFixed(2); }

  /* ── Mỗi lúc một việc nặng ── */
  async mot(ma, buoc, f) {
    if (this.viec) throw Object.assign(new SaiYeuCau('App đang làm một việc Cover khác. Chờ xong hoặc bấm Dừng rồi làm lại.'), { ma: 409 });
    const ac = new AbortController(), v = this.viec = { ma, buoc, phan: null, huy: () => ac.abort() };
    v.xong = giuThuc(() => f(ac.signal, (b, p = null) => { v.buoc = b ?? v.buoc; v.phan = p; })).finally(() => { this.viec = null; }); return v.xong;
  }
  /** Chạy ngầm: trang hỏi tiến độ theo nhịp. Lỗi nằm lại trong thẻ của video. */
  ngam(x, buoc, f, giuTrangThai) {
    if (this.viec) throw Object.assign(new SaiYeuCau('App đang làm một việc Cover khác. Chờ xong hoặc bấm Dừng rồi làm lại.'), { ma: 409 });
    const truoc = x.trang_thai; Object.assign(x, { trang_thai: 'dang', buoc, loi: undefined }); this.luu(x);
    const p = this.mot(x.ma, buoc, f).then(() => { Object.assign(x, { trang_thai: giuTrangThai ? truoc : 'san', buoc: '' }); }, (e) => { const dung = e.message === 'Đã dừng.'; if (!(e instanceof SaiYeuCau)) console.error('Cover lỗi:', e); Object.assign(x, { trang_thai: giuTrangThai ? truoc : dung ? 'do_dang' : 'loi', buoc: dung ? 'Đã dừng.' : '', loi: dung ? undefined : e instanceof SaiYeuCau ? e.message : e.code === 'ENOSPC' ? 'Ổ đĩa đã đầy. Dọn bớt chỗ trống rồi làm lại.' : 'App gặp lỗi khi làm việc này. Bấm Làm tiếp để thử lại.' }); }).then(() => { if (this.ds.has(x.ma)) this.luu(x); });
    this.cuoi = p; return x;
  }
  dungViec(ma) { if (this.viec && (!ma || this.viec.ma === ma)) this.viec.huy(); }
  async tat() { clearInterval(this.hen); this.cc.dung(); this.viec?.huy(); await this.viec?.xong?.catch(() => {}); }

  async chayTt(lenh, ts, tinHieu, tc = {}) {
    const r = await chay(lenh, ts, { env: envDung(), cwd: this.goc, tinHieu, hanGiay: 3600, ...tc }).xong; if (tinHieu.aborted) throw DA_DUNG();
    if (/no space left/i.test(r.duoi.join(' '))) throw Object.assign(new Error('đầy ổ'), { code: 'ENOSPC' }); return r;
  }
  async py(tep, ts, tinHieu, bao) {
    let kq = null; const r = await this.chayTt(pythonMoiTruong(), [path.join(APP, tep), ...ts.map(String)], tinHieu, { dong: (d) => { if (!d.startsWith('@@COVER ')) return; try { const e = JSON.parse(d.slice(8)); if (e.xong) kq = e.xong; bao?.(e); } catch { /* dòng lạ */ } } });
    if (r.ma !== 0) { console.error(`${tep} ${ts[0]}:`, r.loi ?? r.duoi.slice(-6).join(' | ')); throw new Error(r.loi ?? r.duoi.at(-1) ?? tep); } return kq;
  }

  /* ── Nạp video ── */
  async nhap(luong, { ten, cua, tinHieu } = {}) {
    if (!['toi', 'khac'].includes(cua)) throw new SaiYeuCau('Chọn video này là của bạn hoặc được phép, hay của người khác.');
    if (this.ds.size >= NHIEU) throw new SaiYeuCau(`Mục Cover giữ tối đa ${NHIEU} video. Xóa bớt rồi thêm.`);
    if (this.viec) throw Object.assign(new SaiYeuCau('App đang làm một việc Cover khác. Chờ xong rồi thêm video.'), { ma: 409 });
    if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Cần cài bộ dựng hình trước. Mở mục Cài đặt, bấm Cài phần còn thiếu.');
    canTrong(2, this.goc, 'mổ video', 'nạp lại');
    const ma = `cv_${randomBytes(4).toString('hex')}`, d = this.d(ma); mkdirSync(d, { recursive: true }); let n = 0;
    try {
      const h = await open(path.join(d, 'goc'), 'w');
      try { for await (const c of luong) { if ((n += c.length) > NANG_NHAT) throw Object.assign(new SaiYeuCau('Video này nặng hơn 2 GB. Cắt ngắn hoặc giảm độ nét rồi thêm lại.'), { ma: 413 }); await h.writeFile(c); } } finally { await h.close(); }
      if (tinHieu?.aborted) throw DA_DUNG(); if (!n) throw new SaiYeuCau('Tệp này rỗng.'); if (this.viec) throw Object.assign(new SaiYeuCau('App đang làm một việc Cover khác. Chờ xong rồi thêm video.'), { ma: 409 });
    } catch (e) { rmSync(d, { recursive: true, force: true }); if (e instanceof SaiYeuCau || e.code === 'ENOSPC') throw e; throw DA_DUNG(); }
    const x = { ma, ten: chu(String(ten ?? '').replace(/^.*[\\/]/, '').replace(/\.[a-z0-9]{2,5}$/i, ''), 70) || 'Video mẫu', tao_luc: Date.now(), cua, nguon: 'video', trang_thai: 'dang', buoc: '', phim: [] };
    this.ds.set(ma, x); this.moXe(x); return x;
  }

  /** Mổ từng bước, bước nào xong rồi thì bỏ qua, nên dừng giữa chừng làm tiếp được. */
  moXe(x) {
    if (x.nguon !== 'video') throw new SaiYeuCau('Mục này làm từ công thức nên không có video để mổ.');
    return this.ngam(x, 'Đang đọc video', async (th, bao) => {
      const d = (...t) => this.d(x.ma, ...t), ff = timFfmpeg();
      if (!existsSync(d('xem.mp4'))) {
        if (!existsSync(d('goc'))) throw new SaiYeuCau('Tệp video đã mất. Xóa mục này rồi nạp lại.');
        const r = await this.chayTt(ff, thamSoSach(d('goc'), d('xem_tam.mp4')), th, { cwd: d() }), noi = r.duoi.join(' ');
        if (r.loi) throw new SaiYeuCau('App chưa có phần đọc video. Mở mục Cài đặt rồi bấm Cài phần còn thiếu.');
        if (r.ma !== 0 || !existsSync(d('xem_tam.mp4')) || statSync(d('xem_tam.mp4')).size < 500) { console.error('Không đọc được video:', noi.slice(0, 500)); rmSync(d('xem_tam.mp4'), { force: true }); throw new SaiYeuCau(/matches no streams/i.test(noi) ? 'Tệp này không có hình. Hãy chọn một tệp video.' : 'Không đọc được video này. Hãy dùng MP4, MOV, MKV, WEBM hoặc AVI.'); }
        await doiTen(d('xem_tam.mp4'), d('xem.mp4')); rmSync(d('goc'), { force: true }); // bản gốc nặng không cần giữ
      }
      if (!existsSync(d('tieng.wav')) && x.co_tieng !== false) {
        bao('Đang lấy tiếng'); const r = await this.chayTt(ff, [...KHOA, '-y', '-loglevel', 'error', '-i', d('xem.mp4'), '-map', '0:a:0', '-ac', '2', '-ar', '44100', '-c:a', 'pcm_s16le', d('tieng_tam.wav')], th);
        x.co_tieng = r.ma === 0; if (x.co_tieng) await doiTen(d('tieng_tam.wav'), d('tieng.wav')); else rmSync(d('tieng_tam.wav'), { force: true });
      }
      const coTieng = x.co_tieng === true; x.thieu = [];
      if (coTieng && !existsSync(d('giong.wav'))) { if (this.cc.coPhan('tach')) { bao('Đang tách giọng khỏi nhạc', 0); await this.py('cover_ai.py', [this.cc.goc, 'tach', d('tieng.wav'), d('giong.wav'), d('nhac.wav')], th, (e) => e.phan !== undefined && bao(null, e.phan)); } else x.thieu.push('tach'); }
      if (!existsSync(d('so_lieu.json'))) {
        bao('Đang tìm chỗ cắt và đo máy quay', null); await this.py('cover_do.py', [ff, d('xem.mp4'), coTieng ? (existsSync(d('nhac.wav')) ? d('nhac.wav') : d('tieng.wav')) : '-', d('so_lieu.json')], th);
      }
      const sl = this.doc(x, 'so_lieu.json'); x.dai = sl.dai; x.so_cu = sl.cu.length;
      if (!existsSync(d('anh', 'xong'))) { bao('Đang chụp ảnh từng cú'); await this.chup(x, sl, th); }
      if (coTieng && !existsSync(d('loi.json'))) { if (this.cc.coPhan('nghe')) { bao('Đang nghe lời', 0); await this.py('cover_ai.py', [this.cc.goc, 'nghe', existsSync(d('giong.wav')) ? d('giong.wav') : d('tieng.wav'), d('loi.json'), '-', d('tieng.wav')], th, (e) => e.phan !== undefined && bao(null, e.phan)); } else x.thieu.push('nghe'); }
      x.tieng = this.doc(x, 'loi.json')?.tieng ?? null; x.doan ??= this.doanDau(sl);
    });
  }
  /** Đoạn mở đầu tối đa 30 giây, kết ở một chỗ cắt. */
  doanDau(sl) { if (sl.dai <= DAI_NHAT) return { tu: 0, den: sl.dai }; const c = sl.cu.filter((y) => y.den <= DAI_NHAT).at(-1); return { tu: 0, den: c && c.den > 4 ? c.den : DAI_NHAT }; }

  /** Ba khung mỗi cú: cu_01.jpg là khung giữa cho người dùng xem, tam_*.jpg là ảnh ghép cho Claude. */
  async chup(x, sl, th) {
    const d = (...t) => this.d(x.ma, 'anh', ...t); rmSync(d(), { recursive: true, force: true }); mkdirSync(d(), { recursive: true });
    const lay = sl.cu.slice(0, 500).map((c) => { const a = Math.round(c.tu * 24), b = Math.round(c.den * 24) - 1, le = Math.min(3, (b - a) >> 2); return [a + le, (a + b) >> 1, b - le]; }), kh = [...new Set(lay.flat())].sort((a, b) => a - b);
    const loc = `select='${kh.map((k) => `eq(n,${k})`).join('+')}',scale='if(gt(iw,ih),480,-2)':'if(gt(iw,ih),-2,480)'`;
    const r = await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-loglevel', 'error', '-i', this.d(x.ma, 'xem.mp4'), '-vf', loc, '-an', '-fps_mode', 'passthrough', '-q:v', '4', d('k_%05d.jpg')], th);
    if (r.ma !== 0) { console.error('Chụp ảnh lỗi:', r.duoi.slice(-3).join(' ')); throw new Error('chụp ảnh từng cú không được'); }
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

  /* ── Lời, đoạn: người dùng sửa ── */
  suaLoi(ma, d) {
    const x = this.lay(ma), dai = x.dai ?? 0, cau = (Array.isArray(d?.cau) ? d.cau : []).slice(0, 400).map((l) => ({ tu: +so(l?.tu, 0, dai, 0).toFixed(2), den: +so(l?.den, 0, dai, 0).toFixed(2), chu: chu(l?.chu, 400), tieng: typeof l?.tieng === 'string' && Object.hasOwn(TIENG, l.tieng) ? l.tieng : undefined, cao: so(l?.cao, 0, 1000, 0) })).filter((l) => l.chu);
    for (const l of cau) if (l.den <= l.tu) throw new SaiYeuCau(`Câu “${l.chu.slice(0, 40)}” có giây hết không lớn hơn giây bắt đầu.`);
    const tieng = typeof d?.tieng === 'string' && Object.hasOwn(TIENG, d.tieng) ? d.tieng : this.doc(x, 'loi.json')?.tieng ?? null; x.tieng = tieng; this.ghi(x, 'loi.json', { tieng, cau: cau.sort((a, b) => a.tu - b.tu) }); this.luu(x);
  }
  suaDoan(ma, d) {
    const x = this.lay(ma), sl = this.doc(x, 'so_lieu.json'); if (!sl) throw new SaiYeuCau('Chờ mổ video xong đã.'); if (this.viec?.ma === ma) throw new SaiYeuCau('App đang làm việc với video này. Chờ xong rồi đổi đoạn.');
    const tu = vaoKhung(so(d?.tu, 0, sl.dai, 0)), den = vaoKhung(so(d?.den, 0, sl.dai, sl.dai)); if (den - tu < 2) throw new SaiYeuCau('Đoạn cover phải dài ít nhất 2 giây.'); if (den - tu > DAI_NHAT + .01) throw new SaiYeuCau(`Mỗi phim dài tối đa ${DAI_NHAT} giây. Chọn đoạn ngắn hơn, làm xong thì làm tiếp đoạn sau rồi ghép trong Thư viện.`);
    if (x.doan?.tu !== tu || x.doan?.den !== den) { x.doan = { tu, den }; for (const f of ['phan_tich.json', 'ban_dung.json']) for (const h of ['', '.cu']) rmSync(this.d(ma, f + h), { force: true }); } this.luu(x);
  }
  suaTen(ma, d) { const x = this.lay(ma), t = chu(d?.ten, 70); if (!t) throw new SaiYeuCau('Tên không được để trống.'); x.ten = t; if (['toi', 'khac'].includes(d?.cua) && d.cua !== x.cua) { x.cua = d.cua; for (const h of ['', '.cu']) rmSync(this.d(ma, `ban_dung.json${h}`), { force: true }); } this.luu(x); }
  async xoa(ma) { const x = this.lay(ma); if (this.viec?.ma === ma) { this.viec.huy(); await this.viec?.xong?.catch(() => {}); await this.cuoi; } this.ds.delete(x.ma); rmSync(this.d(ma), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); }

  /** Số liệu và lời của riêng đoạn đang chọn, giờ tính lại từ 0. */
  layDoan(x) {
    const sl = this.doc(x, 'so_lieu.json'); if (!sl) throw new SaiYeuCau('Chờ mổ video xong đã.'); const { tu, den } = x.doan ?? this.doanDau(sl);
    const cu = sl.cu.filter((c) => Math.min(c.den, den) - Math.max(c.tu, tu) >= 2 / 24).map((c, i) => ({ ...c, goc: c.so, so: i + 1, tu: so3(Math.max(c.tu, tu) - tu), den: so3(Math.min(c.den, den) - tu) })); cu[0].tu = 0; cu.at(-1).den = so3(den - tu); for (let i = 1; i < cu.length; i++) cu[i].tu = cu[i - 1].den;
    if (cu.length > 40) throw new SaiYeuCau(`Đoạn này có ${cu.length} cú máy, mỗi phim tối đa 40. Chọn đoạn ngắn hơn.`);
    const loi = (this.doc(x, 'loi.json')?.cau ?? []).filter((l) => l.tu >= tu - .15 && l.tu < den - .2).map((l) => ({ ...l, tu: +Math.max(0, l.tu - tu).toFixed(2), den: +Math.min(den - tu, l.den - tu).toFixed(2) }));
    return { tu, den, sl: { ...sl, cu, dai: so3(den - tu), nhip: sl.nhip && { ...sl.nhip, phach: undefined } }, loi };
  }

  /* ── Gọi Claude ── */
  async hoiClaude(x, vao, th, { anh = false, model = 'tu_dong' } = {}) {
    const c = this.timClaude(); if (!c) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    this.help ??= await docHelp(c, { env: envClaude(), tinHieu: th }); if (th.aborted) throw DA_DUNG();
    const goi = async (m) => {
      let kq = null, ts; try { ts = (anh ? thamSoXemAnh : thamSoGoiY)({ help: this.help, model: m }); } catch (e) { this.help = null; throw e; }
      const r = await chay(c.lenh, [...c.truoc, ...ts], { cwd: this.d(x.ma), env: envClaude(), vao, hanGiay: 900, tinHieu: th, dong: (d, tu) => { const e = tu === 'ra' && docSuKien(d); if (e?.ketQua) kq = e.ketQua; } }).xong; return { r, kq };
    };
    const tuDong = model === 'tu_dong'; let { r, kq } = await goi(tuDong ? 'claude-opus-5-6' : model);
    for (const m of ['claude-opus-5-5', 'mac_dinh']) if (tuDong && kq?.loi && khongCoModel(kq.chu)) ({ r, kq } = await goi(m));
    if (th.aborted) throw DA_DUNG();
    if (!kq || kq.loi || r.ma !== 0) throw new SaiYeuCau(r.hetGio ? 'Claude trả lời quá lâu. Thử lại sau.' : giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((y) => !y.startsWith('{')).slice(-3).join(' '), 'nút vừa rồi'));
    const j = layJson(kq.chu); if (!j) throw new SaiYeuCau('Claude trả lời chưa đúng mẫu. Bấm lại một lần nữa.'); return j;
  }

  phanTich(ma, d) {
    const x = this.lay(ma), model = docModel(d?.model), { tu, den, sl, loi } = this.layDoan(x), kho = layKho(); if (x.nguon !== 'video') throw new SaiYeuCau('Mục này làm từ công thức nên không có video để xem.');
    return this.ngam(x, 'Claude đang xem video', async (th, bao) => { const anh = await this.ghepAnh(x, sl.cu, th); bao('Claude đang xem từng cú máy'); const pt = docPhanTich(await this.hoiClaude(x, nhacPhanTich({ sl, loi, kho, anh, tu, den }), th, { anh: true, model }), { sl, loi, kho }); this.ghi(x, 'phan_tich.json', pt); for (const h of ['', '.cu']) rmSync(this.d(ma, `ban_dung.json${h}`), { force: true }); x.chon = { ...x.chon, vai: Object.fromEntries(pt.vai.map((v) => [v.ma, v.goi_y])), noi: Object.fromEntries(pt.noi.map((v) => [v.ma, v.goi_y])) }; });
  }

  /** Lựa chọn của người dùng, đã kiểm. */
  docChon(x, d, pt) {
    const kho = layKho(), nv = new Set(kho.nhan_vat.map((n) => n.ma)), bc = new Set(kho.boi_canh.map((n) => n.ma)), cd = docCheDo(d?.che_do), vai = {}, noi = {}, dung = new Set(), cu = x.chon ?? {};
    for (const v of pt.vai) { const m = d?.vai?.[v.ma] ?? cu.vai?.[v.ma] ?? v.goi_y; if (m === '' || m === null) continue; if (typeof m !== 'string' || !nv.has(m)) throw new SaiYeuCau(`Nhân vật chọn cho “${v.ten}” không còn trong kho. Chọn lại.`); if (dung.has(m)) throw new SaiYeuCau('Mỗi vai phải là một nhân vật khác nhau.'); dung.add(m); vai[v.ma] = m; }
    if (!dung.size) throw new SaiYeuCau('Chọn ít nhất một nhân vật.');
    for (const n of pt.noi) { const m = d?.noi?.[n.ma] ?? cu.noi?.[n.ma] ?? n.goi_y; if (typeof m !== 'string' || !bc.has(m)) throw new SaiYeuCau(`Bối cảnh chọn cho “${n.ten}” không còn trong kho. Chọn lại.`); noi[n.ma] = m; }
    const goc = x.tieng && Object.hasOwn(TIENG, x.tieng) ? x.tieng : 'vi', tieng = typeof d?.tieng === 'string' && Object.hasOwn(TIENG, d.tieng) ? d.tieng : goc, cua = x.cua === 'toi', coLoi = !!this.doc(x, 'loi.json')?.cau.length;
    const them = Math.round(so(d?.them, 0, 20, 0)), yeu_cau = chu(d?.yeu_cau, 1500); if (cd.has('viet_them') && !yeu_cau && !them) throw new SaiYeuCau('Viết vài chữ cho Claude biết muốn viết thêm gì.');
    // Tiếng và nhạc gốc chỉ cho video của mình, và chỉ khi cover đúng lời của mẫu.
    return { che_do: [...cd], vai, noi, tieng, them: cd.has('viet_them') ? them : 0, yeu_cau, tieng_goc: cua && coLoi && d?.tieng_goc === true && cd.has('kich_ban') && tieng === goc, nhac_goc: cua && d?.nhac_goc === true && existsSync(this.d(x.ma, 'nhac.wav')), phu_de: d?.phu_de === true, model: docModel(d?.model), chat_luong: Object.hasOwn(CHAT_LUONG, d?.chat_luong) ? d.chat_luong : 'nhap', hieu_ung: Object.hasOwn(HIEU_UNG, d?.hieu_ung) ? d.hieu_ung : 'vua', ti_le: ['ngang', 'doc', 'vuong'].includes(d?.ti_le) ? d.ti_le : 'ngang' };
  }
  layPt(x) { const pt = this.doc(x, 'phan_tich.json'); if (!pt) throw new SaiYeuCau('Bấm Để Claude xem video trước đã.'); return pt; }

  viet(ma, d) {
    const x = this.lay(ma), pt = this.layPt(x), ch = this.docChon(x, d, pt), cd = new Set(ch.che_do), { sl, loi } = this.layDoan(x), kho = layKho(), co = giuEdit(cd), daiMau = sl.dai, dai = Math.min(DAI_NHAT, Math.max(2, Math.ceil(daiMau - .02) + ch.them)), them = ch.them ? so3(dai - daiMau) : 0;
    if (Math.ceil(daiMau - .02) + ch.them > DAI_NHAT) throw new SaiYeuCau(`Đoạn mẫu cộng phần viết thêm dài hơn ${DAI_NHAT} giây. Bớt số giây thêm, hoặc chọn đoạn ngắn hơn.`);
    const nv = Object.values(ch.vai), loiAi = loi.map((l, i) => ({ ...l, ai: pt.loi_ai[i] })), tenNv = Object.fromEntries(nv.map((m) => [m, `${m} (${kho.nhan_vat.find((n) => n.ma === m).ten}, ${kho.nhan_vat.find((n) => n.ma === m).tinh})`])), bc = [...new Set(Object.values(ch.noi))], giuLoi = x.cua === 'toi' && cd.has('kich_ban') && ch.tieng === (x.tieng ?? ch.tieng);
    x.chon = ch;
    return this.ngam(x, 'Claude đang viết kịch bản', async (th, bao) => {
      let bd, chep = null, tho = null;
      for (let lan = 0; lan < 2; lan++) {
        tho = await this.hoiClaude(x, nhacViet({ sl, loi: loiAi, pt, cd, cua: x.cua, vaiNv: ch.vai, noiBc: ch.noi, kho, tieng: ch.tieng, yeu_cau: ch.yeu_cau, dai, them, tenNv, chep }), th, { model: ch.model }); bd = docBanDung(tho, { sl, co, dai, them, nv, bc, noiCu: pt.cu.map((c) => ch.noi[c.noi]) });
        if (x.cua !== 'khac') break; chep = [...cauChep(bd.loi, loi).map((c) => bd.loi[c.i].chu), ...bd.cu.filter((c) => c.chu && pt.cu.some((p) => p.chu && cauChep([c], [p]).length)).map((c) => c.chu)]; if (!chep.length) break; bao('Có câu còn giống mẫu, Claude đang viết lại');
      }
      // Viết lại mà vẫn còn câu giống mẫu thì bỏ hẳn câu đó, không để lọt vào phim.
      if (x.cua === 'khac') { const s = new Set(cauChep(bd.loi, loi).map((c) => c.i)); bd.bo_cau = s.size || undefined; bd.loi = bd.loi.filter((_, i) => !s.has(i)); for (const c of bd.cu) if (c.chu && pt.cu.some((p) => p.chu && cauChep([c], [p]).length)) c.chu = ''; }
      if (giuLoi) bd.loi = [...loiAi.map((l) => ({ tu: l.tu, den: l.den, ai: ch.vai[l.ai] ?? nv[0], chu: l.chu, goc: true })), ...(them ? bd.loi.filter((l) => l.tu >= daiMau) : [])];
      bd.loi = gopLoi(bd.loi); this.ghi(x, 'ban_dung.json', bd);
    });
  }

  /** Người dùng sửa bản dựng: giây cắt theo mẫu vẫn giữ nguyên. */
  suaBanDung(ma, d) {
    const x = this.lay(ma), cu = this.doc(x, 'ban_dung.json'); if (!cu) throw new SaiYeuCau('Chưa có bản dựng để sửa.'); const nv = Object.values(x.chon.vai), bc = [...new Set(Object.values(x.chon.noi))], ds = Array.isArray(d?.cu) ? d.cu : [];
    if (ds.length !== cu.cu.length) throw new SaiYeuCau('Bản dựng gửi lên thiếu cú máy. Tải lại trang rồi sửa lại.');
    const sl = { cu: cu.cu.map((c) => ({ tu: c.tu, den: c.den })) }, bd = docBanDung({ ...d, cu: ds }, { sl, co: true, dai: cu.dai, nv, bc }), goc = this.layDoan(x).loi;
    if (x.cua === 'khac') { const c = cauChep(bd.loi, goc); if (c.length) throw new SaiYeuCau(`Câu “${bd.loi[c[0].i].chu.slice(0, 60)}” gần như giống video của người khác. Viết lại bằng lời của bạn.`); }
    else bd.loi = bd.loi.map((l) => (cu.loi.some((g) => g.goc && g.chu === l.chu && Math.abs(g.tu - l.tu) < .02) ? { ...l, goc: true } : l));
    if (bd.loi.length > 12) throw new SaiYeuCau('Mỗi phim nhận tối đa 12 câu thoại. Bỏ bớt câu.'); this.ghi(x, 'ban_dung.json', bd); return bd;
  }

  /* ── Làm phim ── */
  lam(ma) {
    const x = this.lay(ma), bd = this.doc(x, 'ban_dung.json'), ch = x.chon; if (!bd || !ch) throw new SaiYeuCau('Chưa có kịch bản. Bấm Viết kịch bản trước.');
    const kho = layKho(), nv = Object.values(ch.vai); for (const m of nv) if (!kho.nhan_vat.some((n) => n.ma === m)) throw new SaiYeuCau('Một nhân vật đã chọn không còn trong kho. Chọn lại rồi viết lại kịch bản.');
    if (!this.timClaude()) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    return this.ngam(x, 'Đang chuẩn bị tiếng', async (th, bao) => {
      const { sl, tu } = this.layDoan(x), { doan, gop } = chiaDoan(bd.cu), tam = this.d(ma, 'tieng'); rmSync(tam, { recursive: true, force: true }); mkdirSync(tam); const tep = bd.loi.map((_, i) => path.join(tam, `cau_${i + 1}.wav`)), nhac = [];
      const coDoc = this.cc.coPhan('doc') && DOC_DUOC.has(ch.tieng); let giongApp = false;
      if (bd.loi.length) {
        const conDoc = [];
        for (const [i, l] of bd.loi.entries()) {
          if (ch.tieng_goc && l.goc) { const nguon = existsSync(this.d(ma, 'giong.wav')) ? 'giong.wav' : 'tieng.wav', a = Math.max(0, tu + l.tu), r = await this.chayTt(timFfmpeg(), [...KHOA.slice(0, -2), '-y', '-loglevel', 'error', '-ss', a.toFixed(3), '-i', this.d(ma, nguon), '-t', (l.den - l.tu + .08).toFixed(3), '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', tep[i]], th); if (r.ma !== 0) throw new Error('cắt tiếng gốc không được'); } else conDoc.push(i);
        }
        if (conDoc.length) {
          if (ch.tieng === 'vi' && this.coGiong()) giongApp = true; // tiếng Việt đã có giọng riêng cho từng nhân vật
          else if (coDoc) { const cao = Object.fromEntries(nv.map((m) => [m, bd.loi.find((l) => l.ai === m)?.cao])), g = chiaGiong(nv, cao); writeFileSync(path.join(tam, 'viec.json'), JSON.stringify(conDoc.map((i) => ({ chu: bd.loi[i].chu, tieng: ch.tieng, giong: g[bd.loi[i].ai] ?? 0, dai: Math.max(.4, (bd.loi[i + 1]?.tu ?? bd.dai - .1) - bd.loi[i].tu - .05), ra: tep[i] })))); bao('Đang đọc lời thoại', 0); await this.py('cover_ai.py', [this.cc.goc, 'doc', path.join(tam, 'viec.json')], th, (e) => e.phan !== undefined && bao(null, e.phan)); }
          else nhac.push(ch.tieng === 'vi' ? 'Máy chưa có giọng đọc nên nhân vật chỉ mấp máy miệng.' : `Chưa có giọng đọc ${TIENG[ch.tieng].toLowerCase()} nên nhân vật chỉ mấp máy miệng. Tải phần Giọng đọc 31 thứ tiếng trong Cài đặt${DOC_DUOC.has(ch.tieng) ? '' : ', phần này cũng chưa đọc được thứ tiếng đó'}.`);
        }
      }
      let maNhac = null;
      if (ch.nhac_goc) { bao('Đang lấy nhạc'); const f = path.join(tam, 'nhac.wav'), r = await this.chayTt(timFfmpeg(), [...KHOA.slice(0, -2), '-y', '-loglevel', 'error', '-ss', String(tu), '-i', this.d(ma, 'nhac.wav'), '-t', String(bd.dai), '-c:a', 'pcm_s16le', f], th); if (r.ma !== 0) throw new Error('cắt nhạc gốc không được'); maNhac = (await this.am.nhap(createReadStream(f), { ten: `Nhạc của ${x.ten}`.slice(0, 56), loai: 'nhac', tinHieu: th })).ma; }
      if (th.aborted) throw DA_DUNG();
      if (gop) nhac.push('Phim chỉ dựng tối đa 3 nơi, mỗi nơi từ 2,5 giây, nên app đã gộp vài nơi quá ngắn.');
      const coWav = tep.some((f) => existsSync(f)), dungNv = nv.filter((m) => bd.cu.some((c) => c.nv.includes(m)) || bd.loi.some((l) => l.ai === m)), tenNv = Object.fromEntries(nv.map((m) => [m, tenCua(m)])), edit = giuEdit(new Set(ch.che_do));
      const prompt = loiKe({ bd, doan, tenNv, sl: { nhip: this.doc(x, 'so_lieu.json')?.nhip }, coWav, nhac: maNhac, tenBc: (m) => `'${m}'`, mauSac: edit ? tongMau(sl.mau) : null });
      const v = this.hang.tao({ prompt, boi_canh: doan[0].noi, boi_canh_them: doan.slice(1).map((d) => d.noi), chuyen_canh: 'cat', chat_luong: ch.chat_luong, hieu_ung: ch.hieu_ung, dai: bd.dai, ti_le: ch.ti_le, kieu_quay: 'tu_dong', phu_de: ch.phu_de, duyet: true, model: ch.model, nhan_vat: dungNv.map((ten) => ({ ten })), loi_thoai: bd.loi.map((l, i) => ({ ai: l.ai, loi: l.chu, ...(existsSync(tep[i]) ? { wav: readFileSync(tep[i]).toString('base64') } : {}) })), am_thanh: { giong: giongApp, tu_dong: true, ...(maNhac ? { chon: [maNhac] } : {}) } });
      this.hang.doiTen(v.id, bd.ten); rmSync(tam, { recursive: true, force: true });
      x.phim = [...(x.phim ?? []), { id: v.id, nhom: v.nhom ?? v.id, luc: Date.now(), ten: bd.ten, bd, sl: edit ? { cu: sl.cu, dai: sl.dai } : null, doan: { ...x.doan }, nhac, may_doc: coWav && !ch.tieng_goc, sua_lan: 0 }].slice(-20);
    }, true);
  }

  /* ── Chấm điểm và tự sửa ── */
  /** Bản mới nhất của phim: người dùng có thể đã sửa hay vẽ lại thành bản khác. */
  phimNay(p) { return [...this.hang.ds.values()].filter((v) => !v.xoa_luc && (v.id === p.id || v.nhom === p.nhom)).sort((a, b) => b.tao_luc - a.tao_luc)[0] ?? null; }
  async xemPhim() {
    if (this.dangXem) return; this.dangXem = true;
    try {
      for (const x of this.ds.values()) for (const p of x.phim ?? []) {
        const v = this.phimNay(p); if (!v || !['duyet', 'xong'].includes(v.trang_thai)) continue; const dau = `${v.id} ${v.trang_thai} ${v.cu_luc ?? 0} ${v.phim_luc ?? 0}`; if (p.da_cham === dau) continue;
        if (v.trang_thai === 'xong' && (this.viec || this.hang.dang)) continue; // đo phim nặng máy: chờ rảnh
        const pc = this.hang.docPhanCanh(v.id); if (!pc) { p.da_cham = dau; continue; } const canh = docChu(this.hang.d(v.id, 'canh.py')), bd = this.bdNay(p, v); let do_ = null;
        if (v.trang_thai === 'xong') do_ = await this.mot(x.ma, 'Đang so phim với mẫu', (th) => this.doPhim(v, th)).catch((e) => { console.error('Đo phim cover lỗi:', e.message); return null; });
        p.diem = { ...chamDiem({ bd, pc, do_, sl: p.sl, canh, edit: !!p.sl }), luc: Date.now(), id: v.id }; if (v.trang_thai === 'xong' && !do_) p.diem.chua_do = true; p.da_cham = dau;
        // Còn ở bảng phân cảnh thì sửa rẻ, chưa tốn công vẽ: nhờ Claude sửa ngay, tối đa hai lần, lần sau tệ hơn thì thôi.
        const nang = p.diem.muc.some((m) => ['so_cu', 'cat', 'loi', 'chu'].includes(m.ma) && m.lech.length) || p.diem.diem < 85, sua = loiSua(p.diem, bd);
        if (v.trang_thai === 'duyet' && !v.sua_hong && sua && nang && p.sua_lan < SUA_NHIEU && !(p.sua_lan && p.diem.diem <= (p.diem_truoc ?? 0))) { p.diem_truoc = p.diem.diem; p.sua_lan++; try { this.hang.sua(v.id, { yeu_cau: sua }); } catch (e) { console.error('Chưa nhờ sửa được:', e.message); } }
        this.luu(x);
      }
    } finally { this.dangXem = false; }
  }
  bdNay(p, v) { return v.dai === p.bd.dai ? p.bd : { ...p.bd, dai: v.dai }; }
  async doPhim(v, th) {
    const sach = this.hang.d(v.id, 'phim_sach.mp4'), f = existsSync(sach) ? sach : this.hang.d(v.id, 'phim.mp4'), tam = path.join(this.goc, `do_${randomBytes(4).toString('hex')}`); mkdirSync(tam);
    try { const w = path.join(tam, 't.wav'), r = await this.chayTt(timFfmpeg(), [...KHOA, '-y', '-loglevel', 'error', '-i', f, '-map', '0:a:0', '-ac', '2', '-ar', '44100', '-c:a', 'pcm_s16le', w], th); await this.py('cover_do.py', [timFfmpeg(), f, r.ma === 0 ? w : '-', path.join(tam, 'r.json')], th); return docJson(path.join(tam, 'r.json')); } finally { rmSync(tam, { recursive: true, force: true }); }
  }
  /** Người dùng bấm Sửa các chỗ lệch sau khi đã xem phim. */
  suaLech(ma, d) { const x = this.lay(ma), p = (x.phim ?? []).find((q) => q.id === d?.id || this.phimNay(q)?.id === d?.id), v = p && this.phimNay(p); if (!v) throw new SaiYeuCau('Phim này không còn trong Thư viện.'); const s = p.diem && loiSua(p.diem, this.bdNay(p, v)); if (!s) throw new SaiYeuCau('Phim không còn chỗ nào lệch.'); return { id: this.hang.sua(v.id, { yeu_cau: s, chat_luong: v.chat_luong }).id }; }

  /* ── Bắt chuyển động ── */
  dongTac(ma) {
    const x = this.lay(ma); if (x.nguon !== 'video') throw new SaiYeuCau('Mục này không có video.'); if (!this.cc.coPhan('dong_tac')) throw new SaiYeuCau('Chưa có phần Bắt chuyển động người. Mở mục Cài đặt để tải.'); const { tu, den } = this.layDoan(x), n = this.doc(x, 'so_lieu.json').nhip;
    return this.ngam(x, 'Đang bắt chuyển động', async (th, bao) => { const tong = (den - tu) * 24, r = await this.py('cover_ai.py', [this.cc.goc, 'bat', timFfmpeg(), this.d(ma, 'xem.mp4'), this.d(ma, 'dong_tac'), tu, den, n?.tin >= .45 ? n.nhip : 0, n?.phach?.[0] ?? 0], th, (e) => e.khung && bao(null, Math.min(1, e.khung / tong))); x.dong_tac = r?.nguoi ?? []; }, true);
  }

  /* ── Công thức dùng lại: chỉ giữ cách dựng, không giữ lời hay hình của mẫu ── */
  tepCt() { return path.join(this.goc, 'cong_thuc.json'); }
  congThuc() { const d = docBen(this.tepCt()).du; return Array.isArray(d?.ds) ? d.ds : []; }
  luuCt(ma, d) {
    const x = this.lay(ma), bd = this.doc(x, 'ban_dung.json'), sl = this.doc(x, 'so_lieu.json'); if (!bd) throw new SaiYeuCau('Viết kịch bản trước rồi mới lưu được công thức.'); const ten = chu(d?.ten, 60) || x.ten, ds = this.congThuc(); if (ds.length >= 100) throw new SaiYeuCau('Đã có 100 công thức. Xóa bớt rồi lưu.');
    ds.unshift({ ma: `ct_${randomBytes(4).toString('hex')}`, ten, luc: Date.now(), dai: bd.dai, ti_le: x.chon.ti_le, tieng: x.chon.tieng, che_do: x.chon.che_do, vai: Object.values(x.chon.vai), noi: [...new Set(Object.values(x.chon.noi))], nhip: sl?.nhip && { nhip: sl.nhip.nhip, tin: sl.nhip.tin }, mau: sl?.mau, cu: bd.cu.map((c, i) => ({ tu: c.tu, den: c.den, co: c.co, kieu: c.kieu, huong: c.huong, noi: c.noi, nv: c.nv, ten_may: sl?.cu[i]?.ten_may ?? '' })) });
    return ghiBen(this.tepCt(), JSON.stringify({ ds }));
  }
  xoaCt(ma) { const ds = this.congThuc(), c = ds.filter((y) => y.ma !== ma); if (c.length === ds.length) throw new SaiYeuCau('Không tìm thấy công thức này.'); return ghiBen(this.tepCt(), JSON.stringify({ ds: c })); }
  dungCt(ma, d) {
    const c = this.congThuc().find((y) => y.ma === ma); if (!c) throw new SaiYeuCau('Không tìm thấy công thức này.'); if (this.ds.size >= NHIEU) throw new SaiYeuCau(`Mục Cover giữ tối đa ${NHIEU} video. Xóa bớt rồi thêm.`);
    const kho = layKho(), mCv = `cv_${randomBytes(4).toString('hex')}`, mau = c.mau ?? { sang: .5, tuoi: .4, am: 0, mau: [] }, vai = c.vai.map((m, i) => ({ ma: `v${i + 1}`, cu: m, ten: `Vai ${i + 1}`, ta: '', goi_y: kho.nhan_vat.some((n) => n.ma === m) ? m : kho.nhan_vat.find((n) => !c.vai.includes(n.ma))?.ma })), noi = c.noi.map((m, i) => ({ ma: `n${i + 1}`, cu: m, ten: `Nơi ${i + 1}`, ta: '', goi_y: kho.boi_canh.some((n) => n.ma === m) ? m : 'rung' }));
    const sl = { fps: 24, dai: c.dai, khung: Math.round(c.dai * 24), cu: c.cu.map((k, i) => ({ so: i + 1, tu: k.tu, den: k.den, vao: i ? 'cat' : 'dau', chuyen: 0, may: null, ten_may: KIEU[k.kieu], mau })), mau, to: [], nhip: c.nhip && { ...c.nhip, phach: [] } };
    const pt = { tom_tat: 'Bảng dựng lấy từ công thức đã lưu, chưa có câu chuyện.', the_loai: '', khong_khi: '', kich_ban: [], cach_dung: `${c.cu.length} cú máy trong ${c.dai} giây.`, vai: vai.map(({ cu: _, ...v }) => v), noi: noi.map(({ cu: _, ...v }) => v), cu: c.cu.map((k, i) => ({ so: i + 1, co: k.co, huong: k.huong, may: KIEU[k.kieu], ke: '', vai: k.nv.map((m) => vai.find((v) => v.cu === m)?.ma).filter(Boolean), noi: noi.find((v) => v.cu === k.noi)?.ma ?? 'n1', chu: '' })), loi_ai: [] };
    const x = { ma: mCv, ten: chu(d?.ten, 70) || c.ten, tao_luc: Date.now(), cua: 'toi', nguon: 'cong_thuc', trang_thai: 'san', buoc: '', phim: [], dai: c.dai, so_cu: c.cu.length, co_tieng: false, tieng: c.tieng, doan: { tu: 0, den: c.dai }, chon: { che_do: ['edit', 'viet_them'], vai: Object.fromEntries(vai.map((v) => [v.ma, v.goi_y])), noi: Object.fromEntries(noi.map((v) => [v.ma, v.goi_y])), tieng: c.tieng, ti_le: c.ti_le, them: 0 } };
    mkdirSync(this.d(mCv), { recursive: true }); this.ds.set(mCv, x); this.ghi(x, 'so_lieu.json', sl); this.ghi(x, 'phan_tich.json', pt); this.luu(x); return x;
  }

  /* ── Đường dẫn của mục Cover; trả về undefined khi không phải việc của mình ── */
  xemDuong(url, { json, tep, taiVe }) {
    let m; if (url === '/api/cover') return json(this.tomTat()), true;
    if ((m = /^\/api\/cover\/(cv_[a-z0-9]{8})$/.exec(url))) return json(this.chiTiet(m[1])), true;
    if ((m = /^\/cover\/(cv_[a-z0-9]{8})\/xem\.mp4$/.exec(url))) { this.lay(m[1]); return tep(this.d(m[1], 'xem.mp4'), 'video/mp4'), true; }
    if ((m = /^\/cover\/(cv_[a-z0-9]{8})\/(cu_\d{2,3}\.jpg)$/.exec(url))) return tep(this.tepAnh(m[1], m[2]), 'image/jpeg'), true;
    if ((m = /^\/cover\/(cv_[a-z0-9]{8})\/(nguoi_\d)\.dongtac\.json$/.exec(url))) { const x = this.lay(m[1]); return tep(this.d(m[1], 'dong_tac', `${m[2]}.dongtac.json`), 'application/json', { 'content-disposition': taiVe(`${x.ten.replace(/[\\/:*?"<>|]/g, ' ')} ${m[2].replace('_', ' ')}.dongtac.json`, `${m[2]}.dongtac.json`) }), true; }
    return false;
  }
  /** Lệnh dạng JSON. Trả về { than, ma } hoặc null. */
  async lenh(url, d) {
    let m; if (url === '/api/cover/cong-cu/tai') { this.cc.tai(d.phan === undefined ? undefined : d.phan)?.catch?.(() => {}); return { than: null, ma: 202 }; }
    if (url === '/api/cover/cong-cu/dung') { this.cc.dung(); return { than: null }; }
    if ((m = /^\/api\/cover\/cong-thuc\/(ct_[a-z0-9]{8})\/(dung|xoa)$/.exec(url)) && MA_CT.test(m[1])) { if (m[2] === 'xoa') { await this.xoaCt(m[1]); return { than: null }; } return { than: { ma: this.dungCt(m[1], d).ma }, ma: 201 }; }
    if (!(m = /^\/api\/cover\/(cv_[a-z0-9]{8})\/(mo|dung|xoa|ten|loi|doan|phan-tich|viet|ban-dung|lam|sua-lech|dong-tac|cong-thuc)$/.exec(url))) return null; const [, ma, viec] = m;
    if (viec === 'xoa') await this.xoa(ma); else if (viec === 'dung') { this.lay(ma); this.dungViec(ma); } else if (viec === 'sua-lech') return { than: this.suaLech(ma, d), ma: 201 }; else if (viec === 'ban-dung') return { than: this.suaBanDung(ma, d) }; else if (viec === 'cong-thuc') await this.luuCt(ma, d);
    else if (viec === 'loi') this.suaLoi(ma, d); else if (viec === 'doan') this.suaDoan(ma, d); else if (viec === 'ten') this.suaTen(ma, d);
    else { ({ mo: () => this.moXe(this.lay(ma)), 'phan-tich': () => this.phanTich(ma, d), viet: () => this.viet(ma, d), lam: () => this.lam(ma), 'dong-tac': () => this.dongTac(ma) })[viec](); return { than: null, ma: 202 }; }
    return { than: null };
  }
}
const docChu = (f) => { try { return readFileSync(f, 'utf8'); } catch { return ''; } };
