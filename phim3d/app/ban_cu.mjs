// Lấy phim và món tự tạo từ bản app cũ: chỉ chép, không xóa gì ở bản cũ, không ghi đè gì ở bản này, dừng giữa chừng thì chép tiếp được.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, realpathSync, statSync } from 'node:fs';
import * as fsp from 'node:fs/promises';
import { homedir } from 'node:os';
import path from 'node:path';
import { doiTen } from './tien_trinh.mjs';
import { DU_AN, PHIM3D } from './moi_truong.mjs';
import { MA } from './viec.mjs';
import { MA_RIENG, TU_TAO, docCongThuc } from './tu_tao.mjs';
import { SaiYeuCau } from './kho.mjs';
import { KHO_COVER, MA_CV } from './cover.mjs';
import { docBen, ghiBen } from './ben_vung.mjs';
import { powershell } from './powershell.mjs';

const WIN = process.platform === 'win32', DU_PHONG = 200e6;
const CON = { phim: 'du_an', mon: 'tu_tao', kho_am: 'kho_am', kho_tn: 'kho_tn', cover: 'cover' };
const DICH = { phim: DU_AN, mon: TU_TAO, kho_am: process.env.NTV_KHO_AM || path.join(PHIM3D, 'kho_am'), kho_tn: process.env.NTV_KHO_TN || path.join(PHIM3D, 'kho_tn'), cover: KHO_COVER };
const TEP_CHINH = { phim: 'viec.json', mon: 'cong_thuc.json', cover: 'thong_tin.json' };
const KIEU_MA = { phim: MA, mon: MA_RIENG, cover: MA_CV }, CT_COVER = 'cong_thuc.json', COVER_TAM = /^(tam_ve|bat_tam|dong_tac_moi)([\\/]|$)/;
const HET_DIA = (e) => ['ENOSPC', 'EDQUOT'].includes(e?.code);
const dungLuong = (b) => (b >= 1e9 ? `${(b / 1e9).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} GB` : `${Math.max(1, Math.round(b / 1e6)).toLocaleString('vi-VN')} MB`);
const laThuMuc = (d) => { try { return statSync(d).isDirectory(); } catch { return false; } };
// .moi_truong cũng có thư mục cover (bộ công cụ), nên riêng cover thì phải đứng cạnh app.
const coKho = (d) => Object.values(CON).some((t) => laThuMuc(path.join(d, t)) && (t !== CON.cover || existsSync(path.join(d, 'app', 'server.mjs'))));
const long = (cha, con) => { const r = path.relative(cha, con); return r === '' || (!r.startsWith('..') && !path.isAbsolute(r)); };
const maTrong = { phim: (j) => j.id, mon: (j) => j.ma, cover: (j) => j.ma };

/** Người dùng hay dán cả dấu ngoặc kép, dán tệp .bat, thư mục du_an, hoặc thư mục ngoài cùng sau khi giải nén. */
export function docThuMuc(s) {
  let d = String(s ?? '').normalize('NFC').trim().replace(/^["'“”]+|["'“”]+$/g, '').trim();
  if (!d) throw new SaiYeuCau('Hãy chọn hoặc dán thư mục của bản cũ.');
  if (!path.isAbsolute(d) || (WIN && /^[\\/](?![\\/])/.test(d))) throw new SaiYeuCau('Hãy dán đường dẫn đầy đủ, ví dụ D:\\NTV. Mở thư mục bản cũ, bấm vào ô địa chỉ phía trên rồi chép.');
  if (!existsSync(d) && existsSync(String(s).trim())) d = String(s).trim(); // tên thư mục lưu dấu kiểu tổ hợp
  d = path.resolve(d);
  if (!existsSync(d)) throw new SaiYeuCau('Không thấy thư mục này. Kiểm tra lại đường dẫn, hoặc cắm lại ổ đĩa chứa bản cũ.');
  if (!laThuMuc(d) || Object.values(CON).includes(path.basename(d).toLowerCase())) d = path.dirname(d);
  for (let i = 0; i < 2 && !coKho(d); i++) {
    let con = []; try { con = readdirSync(d).map((x) => path.join(d, x)).filter(laThuMuc); } catch { /* không đọc được */ }
    const co = con.filter(coKho); if (co.length > 1) throw new SaiYeuCau('Trong thư mục này có nhiều bản app. Chọn đúng một bản cần lấy phim.');
    if (co.length) d = co[0]; else if (con.length === 1) [d] = con; else break;
  }
  if (!coKho(d)) throw new SaiYeuCau('Thư mục này không có phim của app. Chọn thư mục có tệp NTVRenderVideoGame và thư mục du_an bên trong.');
  const a = path.resolve(d), that = (f) => { try { return realpathSync.native(f); } catch { return f; } };
  for (const [k, t] of Object.entries(CON)) {
    const nguon = that(path.join(a, t)), dich = that(DICH[k]);
    if (laThuMuc(nguon) && (long(nguon, dich) || long(dich, nguon))) throw new SaiYeuCau('Đây là thư mục của chính bản đang mở. Chọn thư mục của bản cũ.');
  }
  return a;
}

// Tệp trong OneDrive có thể được Node báo là liên kết, nên phải xem tệp thật phía sau chứ không bỏ qua.
async function lietKe(goc, con = '', sau = 0) {
  const ra = []; if (sau > 12) throw new Error('thư mục lồng quá sâu');
  for (const x of await fsp.readdir(path.join(goc, con), { withFileTypes: true })) {
    const r = con ? path.join(con, x.name) : x.name;
    if (/\.tam$/i.test(x.name)) continue;
    const s = await fsp.stat(path.join(goc, r));
    if (s.isDirectory()) ra.push(...await lietKe(goc, r, sau + 1)); else if (s.isFile()) ra.push({ r, co: s.size, luc: s.mtime });
  }
  return ra;
}

/** Tệp của một mục. Cover: bỏ thư mục nháp của việc đang dở. */
const lietMuc = async (loai, d) => (await lietKe(d)).filter((t) => loai !== 'cover' || !COVER_TAM.test(t.r));

/** Mã mới cho phim mà bản này chỉ có bản dở còn bản cũ đã xong; luôn ra cùng một mã để lấy lại không bị trùng. */
const maKhac = (ma) => `${MA_RIENG.test(ma) ? ma.slice(0, 3) : ma.slice(0, 34)}${createHash('sha256').update(ma).digest('hex').slice(0, 6)}`;
const docJson = (f) => JSON.parse(readFileSync(f, 'utf8'));

const congThucNay = () => { const d = docBen(path.join(KHO_COVER, CT_COVER)).du; return Array.isArray(d?.ds) ? d.ds : []; };
const congThucMoi = (ds) => { const co = congThucNay(), ma = new Set(co.map((c) => c.ma)); return ds.filter((c) => typeof c?.ma === 'string' && Array.isArray(c.cu) && !ma.has(c.ma)).slice(0, Math.max(0, 100 - co.length)); };

/** Xem có gì để lấy: { muc: [{ loai, ma, nguon, dich, tep, co }], da_co, hong, tong } */
export async function lapKeHoach(goc) {
  const muc = [], da_co = { phim: 0, mon: 0, cover: 0 }, hong = [], maPhim = {};
  for (const loai of ['phim', 'mon', 'cover']) {
    const d = path.join(goc, CON[loai]); if (!laThuMuc(d)) continue;
    for (const ma of (await fsp.readdir(d)).filter((t) => KIEU_MA[loai].test(t)).sort()) {
      const nguon = path.join(d, ma); let dich = path.join(DICH[loai], ma), maMoi = ma;
      if (!existsSync(path.join(nguon, TEP_CHINH[loai]))) continue;
      try {
        const j = docJson(path.join(nguon, TEP_CHINH[loai])), coDich = () => existsSync(path.join(dich, TEP_CHINH[loai])); if (maTrong[loai](j) !== ma) throw new Error('sai mã');
        if (coDich()) {
          let ban = null; try { ban = docJson(path.join(dich, TEP_CHINH[loai])); } catch { /* bản này hỏng: lấy thêm bản cũ */ }
          if (!ban || (loai === 'phim' && j.trang_thai === 'xong' && ban.trang_thai !== 'xong')) { maMoi = maKhac(ma); dich = path.join(DICH[loai], maMoi); if (loai === 'phim') maPhim[ma] = maMoi; }
          if (coDich()) { da_co[loai]++; continue; }
        }
        const tep = await lietMuc(loai, nguon); if (loai === 'phim' && j.trang_thai === 'xong' && !tep.some((t) => t.r === 'phim.mp4')) throw new Error('thiếu phim.mp4');
        muc.push({ loai, ma: maMoi, ten: j.tieu_de ?? j.ten ?? ma, nguon, dich, tep, co: tep.reduce((s, t) => s + t.co, 0), ...(loai === 'cover' ? { maPhim } : {}) });
      } catch (e) { console.error(`Bỏ qua ${ma} của bản cũ:`, e.message); hong.push(ma); }
    }
  }
  for (const loai of ['kho_am', 'kho_tn']) {
    const d = path.join(goc, CON[loai]); if (!laThuMuc(d)) continue;
    try { const tep = (await lietKe(d)).filter((t) => !existsSync(path.join(DICH[loai], t.r))); if (tep.length) muc.push({ loai, ma: loai, ten: loai, nguon: d, dich: DICH[loai], tep, co: tep.reduce((s, t) => s + t.co, 0) }); } catch (e) { console.error(`Không đọc được ${loai} của bản cũ:`, e.message); hong.push(loai); }
  }
  const ct = path.join(goc, CON.cover, CT_COVER); // công thức cắt dựng đã lưu: gộp thêm những cái bản này chưa có
  if (existsSync(ct)) { const ds = docBen(ct, (x) => Array.isArray(x?.ds)).du?.ds; if (!ds) hong.push('cong_thuc'); else { const moi = congThucMoi(ds); if (moi.length) muc.push({ loai: 'cong_thuc', ma: 'cong_thuc', ten: 'công thức', ds: moi, dich: KHO_COVER, tep: [], co: 0 }); } }
  const g = path.join(goc, CON.mon); // logo chọn một lần, phim sau tự dùng: bản này đã có logo thì giữ logo của bản này
  if (existsSync(path.join(g, 'logo.png')) && !existsSync(path.join(TU_TAO, 'logo.png'))) try {
    const tep = ['logo.png', 'logo.json'].filter((r) => existsSync(path.join(g, r)) && !existsSync(path.join(TU_TAO, r))).map((r) => { const s = statSync(path.join(g, r)); return { r, co: s.size, luc: s.mtime }; });
    muc.push({ loai: 'logo', ma: 'logo', ten: 'logo', nguon: g, dich: TU_TAO, tep, co: tep.reduce((s, t) => s + t.co, 0) });
  } catch (e) { console.error('Không đọc được logo của bản cũ:', e.message); hong.push('logo'); }
  return { goc, muc, da_co, hong, tong: muc.reduce((s, m) => s + m.co, 0) };
}

async function conTrong(d) {
  while (!existsSync(d) && path.dirname(d) !== d) d = path.dirname(d);
  try { const s = await fsp.statfs(d); return s.bavail * s.bsize; } catch { return Infinity; } // Node 18 đời đầu không có statfs: để lúc chép tự báo
}

/** Trạng thái phim lấy về: việc đang dở ở bản cũ không tự chạy ở bản này. */
export function suaViec(v) {
  return ['claude', 'render', 'cho'].includes(v.trang_thai) ? { ...v, trang_thai: 'gian_doan', buoc: 'Lấy từ bản cũ khi phim chưa làm xong. Bấm Làm tiếp để làm nốt.' } : v;
}

/** Bản cũ còn chạy ẩn thì phim của nó đang thay đổi: nhận ra qua dấu của thư mục, giống /api/song trong server.mjs. */
export async function banCuDangMo(goc, { tu = 4173, so = 20 } = {}) {
  let that = goc; try { that = realpathSync.native(goc); } catch { /* dùng nguyên đường dẫn */ }
  const dau = [goc, that].map((d) => createHash('sha256').update(d).digest('hex').slice(0, 16));
  const r = await Promise.all(Array.from({ length: so }, (_, i) => fetch(`http://127.0.0.1:${tu + i}/api/song`, { signal: AbortSignal.timeout(1500) }).then((x) => x.json(), () => null).catch(() => null)));
  return r.some((x) => dau.includes(x?.dau));
}

export class LayBanCu {
  constructor({ hang, xuong, am, kho, cover, trong = conTrong, chep = fsp.copyFile, dangMo = banCuDangMo } = {}) { Object.assign(this, { hang, xuong, am, kho, cover, trong, chep, dangMo }); this.tt = { chay: false, xong: null, loi: null }; this.dungLai = false; }
  get dang() { return this.tt.chay; }
  async kiemTat(goc) { if (await this.dangMo(goc)) throw new SaiYeuCau('Bản cũ vẫn đang chạy, có thể đang làm phim dở. Mở bản cũ, chờ phim xong rồi bấm Tắt app (bản chưa có nút đó thì đóng cửa sổ đen), sau đó lấy phim lại.'); }

  async xem(thuMuc) {
    const goc = docThuMuc(thuMuc); await this.kiemTat(goc); const k = await lapKeHoach(goc), dem = (l) => k.muc.filter((m) => m.loai === l);
    const trong = await this.trong(DU_AN);
    return { thu_muc: goc, phim: dem('phim').length, mon: dem('mon').length, cover: dem('cover').length, cong_thuc: k.muc.find((m) => m.loai === 'cong_thuc')?.ds.length ?? 0, logo: dem('logo').length, tep_kho: [...dem('kho_am'), ...dem('kho_tn')].reduce((s, m) => s + m.tep.length, 0), da_co: k.da_co, hong: k.hong.length, nang: dungLuong(k.tong), tong: k.tong, du_cho: trong >= k.tong + DU_PHONG, trong: Number.isFinite(trong) ? dungLuong(trong) : null };
  }

  async batDau(thuMuc) {
    if (this.dang) throw new SaiYeuCau('App đang lấy phim rồi. Chờ xong, hoặc bấm Dừng rồi chọn lại.');
    this.dungLai = false; this.tt = { chay: true, buoc: 'Đang xem bản cũ có gì', phan: null, loi: null, xong: null };
    let k;
    try {
      const goc = docThuMuc(thuMuc); await this.kiemTat(goc); k = await lapKeHoach(goc);
      if (!k.muc.length) throw new SaiYeuCau(k.da_co.phim + k.da_co.mon + k.da_co.cover && !k.hong.length ? 'Bản này đã có đủ phim và món tự tạo của bản cũ, không cần lấy nữa.' : k.hong.length ? 'Các tệp trong bản cũ bị hỏng hoặc không đọc được nên không lấy được gì. Hãy giữ lại bản cũ.' : 'Bản cũ chưa có phim hay món tự tạo nào để lấy.');
      const can = await this.canThem(k), trong = await this.trong(DU_AN);
      if (trong < can + DU_PHONG) throw new SaiYeuCau(`Ổ đĩa không đủ chỗ: cần khoảng ${dungLuong(can + DU_PHONG)}, chỉ còn trống ${dungLuong(trong)}. Dọn bớt ổ đĩa rồi bấm Lấy phim lại.`);
    } catch (e) { this.tt = { chay: false, xong: null, loi: null }; throw e; }
    this.viec = this.chepHet(k); return this.tt;
  }

  /** Chỗ trống còn cần, trừ phần lần trước đã chép. */
  async canThem(k) {
    let can = 0;
    for (const m of k.muc) for (const t of m.tep) if (!await this.daChep(this.choTam(m), t)) can += t.co;
    return can;
  }
  choTam(m) { return TEP_CHINH[m.loai] && !existsSync(m.dich) ? path.join(path.dirname(m.dich), `.lay_${m.ma}`) : m.dich; }
  async daChep(d, t) { try { const s = await fsp.stat(path.join(d, t.r)); return s.size === t.co && Math.abs(s.mtimeMs - t.luc.getTime()) < 2500; } catch { return false; } }

  dung() { if (this.dang) { this.dungLai = true; this.tt.buoc = 'Đang dừng'; } }

  async chepHet(k) {
    const dem = { phim: 0, mon: 0, cover: 0, cong_thuc: 0, logo: 0, tep_kho: 0, co: 0 }, hong = [...k.hong]; let da = 0;
    const nhip = (co) => { da += co; if (!this.dungLai) this.tt.phan = k.tong ? Math.min(1, da / k.tong) : null; this.tt.chu = `${dungLuong(da)} trên ${dungLuong(k.tong)}`; };
    let loi = null, dung = false;
    try {
      for (const m of k.muc) {
        if (this.dungLai) { dung = true; break; }
        const dau = da; this.tt.buoc = m.loai === 'phim' ? `Đang lấy phim “${m.ten}”` : m.loai === 'mon' ? `Đang lấy “${m.ten}”` : m.loai === 'cover' ? `Đang lấy video mẫu “${m.ten}”` : m.loai === 'cong_thuc' ? 'Đang lấy công thức cover' : m.loai === 'logo' ? 'Đang lấy logo' : 'Đang lấy kho đi kèm';
        try {
          if (m.loai === 'cong_thuc') { const them = congThucMoi(m.ds); await fsp.mkdir(m.dich, { recursive: true }); await ghiBen(path.join(m.dich, CT_COVER), JSON.stringify({ ds: [...congThucNay(), ...them] })); dem.cong_thuc = them.length; continue; }
          if (!TEP_CHINH[m.loai]) { if (!await this.chepKho(m, nhip, dem, hong, k.goc)) { dung = true; break; } continue; }
          if (!await this.chepMuc(m, nhip)) { dung = true; break; }
          dem[m.loai]++; dem.co += m.co;
        } catch (e) {
          if (HET_DIA(e)) throw e;
          if (!laThuMuc(k.goc)) throw Object.assign(new Error('mất thư mục bản cũ'), { matNguon: true });
          console.error(`Không lấy được ${m.ma}:`, e.message); hong.push(m.ma); nhip(m.co - (da - dau));
        }
      }
    } catch (e) { console.error('Lấy phim từ bản cũ dừng:', e.message); loi = e.matNguon ? 'Không thấy thư mục bản cũ nữa, có thể ổ đĩa vừa bị rút. Cắm lại rồi bấm Lấy phim lần nữa, app chép tiếp phần còn thiếu.' : HET_DIA(e) ? 'Ổ đĩa đã đầy nên app dừng lại. Dọn bớt ổ đĩa rồi bấm Lấy phim lần nữa, app chép tiếp phần còn thiếu.' : 'Lấy phim bị dừng giữa chừng. Bấm Lấy phim lần nữa, app chép tiếp phần còn thiếu.'; }
    const xong = { ...dem, nang: dungLuong(dem.co), da_co: k.da_co, hong: hong.length, dung };
    this.tt = { chay: false, loi, xong, chu: baoCao(xong) };
  }

  /** Chép một tệp: ghi ra tên tạm, đẩy hẳn xuống đĩa rồi mới đổi tên, để mất điện không để lại tệp rỗng ruột. */
  async chepTep(m, t, f) {
    await fsp.mkdir(path.dirname(f), { recursive: true });
    const tam = `${f}.tam`;
    try {
      await this.chep(path.join(m.nguon, t.r), tam); await fsp.chmod(tam, 0o644).catch(() => {}); // tệp chỉ đọc ở bản cũ
      if (t.r === TEP_CHINH[m.loai]) await this.suaChinh(m, tam); else await fsp.utimes(tam, t.luc, t.luc);
      const h = await fsp.open(tam, 'r+'); try { await h.sync(); } finally { await h.close(); }
      await doiTen(tam, f);
    } catch (e) { await fsp.rm(tam, { force: true }).catch(() => {}); throw e; }
  }

  /** Kho đi kèm: từng tệp riêng, tệp nào hỏng thì bỏ qua tệp đó. Trả về false khi người dùng bấm Dừng. */
  async chepKho(m, nhip, dem, hong, goc) {
    for (const t of m.tep) {
      if (this.dungLai) return false;
      const f = path.join(m.dich, t.r);
      if (!existsSync(f)) try { await this.chepTep(m, t, f); if (m.loai !== 'logo') dem.tep_kho++; else dem.logo = 1; dem.co += t.co; } catch (e) {
        if (HET_DIA(e) || !laThuMuc(goc)) throw e;
        console.error(`Không lấy được ${m.ma}/${t.r}:`, e.message); hong.push(t.r);
      }
      nhip(t.co);
    }
    this.nap(m); return true;
  }

  /** Một phim hay một món. Trả về false khi người dùng bấm Dừng. Chỉ hiện ra khi đã chép đủ mọi tệp và bản cũ không đổi trong lúc chép. */
  async chepMuc(m, nhip) {
    const chinh = TEP_CHINH[m.loai], d = this.choTam(m), dau = (ds) => JSON.stringify(ds.map((t) => [t.r, t.co, t.luc.getTime()]).sort());
    for (let lan = 1; ; lan++) {
      // Tệp chính đi cuối: còn thiếu nó thì lần sau app biết là chưa chép xong.
      for (const t of [...m.tep].sort((a, b) => (a.r === chinh) - (b.r === chinh))) {
        if (this.dungLai) return false;
        if (t.r === chinh && dau(await lietMuc(m.loai, m.nguon)) !== dau(m.tep)) break; // bản cũ vừa đổi: chép lại phần đã đổi
        const f = path.join(d, t.r);
        if (!await this.daChep(d, t) && !(d === m.dich && existsSync(f))) await this.chepTep(m, t, f);
        if (lan === 1) nhip(t.co);
      }
      const moi = await lietMuc(m.loai, m.nguon); if (dau(moi) === dau(m.tep)) break;
      if (lan >= 3) throw new Error('bản cũ đang thay đổi phim này');
      m.tep = moi;
    }
    if (d !== m.dich) await doiTen(d, m.dich);
    this.nap(m); return true;
  }

  async suaChinh(m, tam) {
    const j = JSON.parse(await fsp.readFile(tam, 'utf8'));
    if (m.loai === 'phim') return fsp.writeFile(tam, JSON.stringify({ ...suaViec(j), id: m.ma }, null, 1));
    if (m.loai === 'cover') return fsp.writeFile(tam, JSON.stringify({ ...j, ma: m.ma, ...(Array.isArray(j.phim) ? { phim: j.phim.map((p) => ({ ...p, id: m.maPhim[p.id] ?? p.id })) } : {}) })); // phim phải đổi mã khi lấy về thì video mẫu trỏ theo mã mới
    const trung = (t) => [...this.xuong.ds.values()].some((c) => c.nhom === j.nhom && c.ten.toLowerCase() === t.toLowerCase());
    docCongThuc(j); // loại mà bản này không có thì bỏ qua món đó
    const goc = String(j.ten ?? ''); let ten = goc;
    for (let i = 1; trung(ten); i++) ten = `${goc.slice(0, 28).trim()} (bản cũ${i > 1 ? ` ${i}` : ''})`;
    await fsp.writeFile(tam, JSON.stringify({ ...j, ma: m.ma, ten }, null, 1));
  }

  /** Cho hiện ngay trong app, không phải mở lại. */
  nap(m) {
    if (m.loai === 'phim') this.hang.ds.set(m.ma, JSON.parse(readFileSync(path.join(m.dich, 'viec.json'), 'utf8')));
    if (m.loai === 'mon') { const c = JSON.parse(readFileSync(path.join(m.dich, 'cong_thuc.json'), 'utf8')); this.xuong.ds.set(m.ma, { ...docCongThuc(c), ma: m.ma, luc: c.luc ?? 0 }); this.xuong.dangKy(); }
    if (m.loai === 'cover') this.cover?.napMa(m.ma);
    if (m.loai === 'kho_am') this.am?.napLai();
    if (m.loai === 'kho_tn') this.kho?.napLai();
  }
}

export function baoCao(x) {
  const co = [x.phim && `${x.phim} phim`, x.mon && `${x.mon} nhân vật, bối cảnh tự tạo`, x.cover && `${x.cover} video mẫu ở mục Cover`, x.cong_thuc && `${x.cong_thuc} công thức cover`, x.logo && 'logo của bạn', x.tep_kho && `${x.tep_kho} tệp trong kho đi kèm`].filter(Boolean), san = x.da_co.phim + x.da_co.mon + x.da_co.cover;
  return [co.length ? `Đã lấy ${co.join(', ')} (${x.nang}).` : 'Chưa lấy được gì.', san && `${san} mục bản này đã có sẵn nên giữ nguyên.`, x.hong && `${x.hong} mục không chép được nên bỏ qua. Hãy giữ lại bản cũ.`,
    x.dung ? 'Bạn đã dừng giữa chừng. Bấm Lấy phim lần nữa để lấy tiếp.' : null, 'Bản cũ vẫn còn nguyên.'].filter(Boolean).join(' ');
}

/** Tìm bản cũ ở những chỗ hay giải nén: cạnh bản này, màn hình nền, Tải về, Tài liệu, gốc các ổ đĩa. Có hạn giờ vì ổ mạng có thể treo. */
export async function timBanCu({ goc, han = 8000 } = {}) {
  const nha = homedir(), od = process.env.OneDrive, ra = new Map(), het = Date.now() + han;
  const cho = goc ?? [[path.dirname(PHIM3D), 2], [path.dirname(path.dirname(PHIM3D)), 2], ...[nha, od].filter(Boolean).flatMap((g) => ['Desktop', 'Downloads', 'Documents'].map((t) => [path.join(g, t), 3])), ...(WIN ? [...'CDEFGHIJKLMNOPQRSTUVWXYZ'].map((c) => [`${c}:\\`, 2]) : [])];
  const BO = /^(\.|\$)|^(windows|program files.*|programdata|appdata|node_modules|system volume information|recovery|bo_chay|perflogs|proc|sys|dev)$/i;
  const treo = (p, ms = 1500) => { let h; return Promise.race([p, new Promise((_, k) => { h = setTimeout(() => k(new Error('chờ lâu')), ms); })]).finally(() => clearTimeout(h)); };
  const xem = async (d, sau) => {
    if (Date.now() > het) return;
    let ds; try { ds = (await treo(fsp.readdir(d, { withFileTypes: true }))).filter((x) => !x.isFile()).map((x) => x.name); } catch { return; }
    if (ds.includes('app') && (ds.includes('du_an') || ds.includes('tu_tao') || ds.includes('cover')) && existsSync(path.join(d, 'app', 'server.mjs'))) {
      const r = path.resolve(d); if (!long(r, PHIM3D) && !ra.has(r.toLowerCase())) {
        const dem = async (t, m) => (await fsp.readdir(path.join(r, t)).catch(() => [])).filter((x) => m.test(x)).length, phim = await dem('du_an', MA), mon = await dem('tu_tao', MA_RIENG), cover = await dem('cover', MA_CV);
        if (phim + mon + cover) ra.set(r.toLowerCase(), { thu_muc: r, phim, mon, cover, luc: (await fsp.stat(path.join(r, ['du_an', 'tu_tao', 'cover'].find((t) => ds.includes(t))))).mtimeMs });
      }
      return;
    }
    if (sau > 0) for (const t of ds) if (!BO.test(t)) await xem(path.join(d, t), sau - 1);
  };
  await Promise.all(cho.map(([d, s]) => xem(d, s)));
  return [...ra.values()].sort((a, b) => b.luc - a.luc).slice(0, 8);
}

/** Hộp chọn thư mục của Windows. Trả về null khi người dùng bấm Hủy. */
export async function chonThuMuc() {
  if (!WIN) throw new SaiYeuCau('Máy này không có hộp chọn thư mục. Hãy dán đường dẫn vào ô bên cạnh.');
  try {
    return await powershell(`Add-Type -AssemblyName System.Windows.Forms
$cha = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true; ShowInTaskbar = $false; Opacity = 0; StartPosition = 'CenterScreen' }
$cha.Show(); $cha.Activate()
$h = New-Object System.Windows.Forms.FolderBrowserDialog -Property @{ Description = $env:NTV_CHU; ShowNewFolderButton = $false }
if ($h.ShowDialog($cha) -eq 'OK') { $h.SelectedPath }
$cha.Close()`, { NTV_CHU: 'Chọn thư mục của bản app cũ (thư mục có tệp NTVRenderVideoGame)' }, { hanGiay: 600 }) || null;
  } catch (e) { console.error('Hộp chọn thư mục lỗi:', e.message); throw new SaiYeuCau('Không mở được hộp chọn thư mục. Hãy dán đường dẫn vào ô bên cạnh.'); }
}
