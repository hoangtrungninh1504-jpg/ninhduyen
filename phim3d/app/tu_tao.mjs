// Xưởng tự tạo: công thức nhân vật và bối cảnh của người dùng, xem thử và nhờ Claude điền giúp. Công thức chỉ là dữ liệu, không có mã.
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { chay, hoi } from './tien_trinh.mjs';
import { docSuKien, giaiThichLoi, khongCoModel, thamSoGoiY, timClaude } from './claude.mjs';
import { APP, MOI_TRUONG, PHIM3D, coNhanh, envClaude, envDung, pythonMoiTruong, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh, docBao } from './canh_nhanh.mjs';
import { veNhanh } from './ve_nhanh.mjs';
import { RIENG, SaiYeuCau, docModel } from './kho.mjs';

export const TU_TAO = process.env.NTV_TU_TAO || path.join(PHIM3D, 'tu_tao');
const NHOM = { nhan_vat: ['nv_', 'tuy_chon_nv.json'], boi_canh: ['bc_', 'tuy_chon_bc.json'] };
export const BANG = Object.fromEntries(Object.entries(NHOM).map(([k, [, f]]) => [k, JSON.parse(readFileSync(path.join(PHIM3D, 'nguon', f), 'utf8'))]));
export const MA_RIENG = /^(nv|bc)_[a-z0-9]{6}$/;
const NHIEU_MON = 200;

const chu = (s, dai) => String(s ?? '').normalize('NFC').replace(/[\u0000-\u001f\u007f<>`]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, dai);

/** Đưa mọi giá trị về đúng kiểu, đúng khoảng; thiếu hay sai thì lấy mặc định. Trường lạ bị bỏ. */
export function docCongThuc(d) {
  const bang = typeof d?.nhom === 'string' && Object.hasOwn(BANG, d.nhom) ? BANG[d.nhom] : null;
  if (!bang) throw new SaiYeuCau('Chưa rõ tạo nhân vật hay bối cảnh.');
  if (typeof d.loai !== 'string' || !Object.hasOwn(bang.loai, d.loai)) throw new SaiYeuCau('Loại không hợp lệ.');
  const vao = d.gia_tri && typeof d.gia_tri === 'object' ? d.gia_tri : {}, gia_tri = {};
  for (const t of bang.loai[d.loai].truong) {
    let v = Object.hasOwn(vao, t.ma) ? vao[t.ma] : t.mac_dinh;
    if (t.kieu === 'so') { v = typeof v === 'number' && Number.isFinite(v) ? Math.min(t.max, Math.max(t.min, v)) : t.mac_dinh; }
    else if (t.kieu === 'chon') { if (!t.chon.some((c) => c.ma === v)) v = t.mac_dinh; }
    else if (t.kieu === 'mau') { v = typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v) ? v.toLowerCase() : t.mac_dinh; }
    else if (t.kieu === 'bat') { if (typeof v !== 'boolean') v = t.mac_dinh; }
    else v = typeof v === 'string' ? chu(v, t.dai ?? 20) : t.mac_dinh;
    gia_tri[t.ma] = v;
  }
  return { nhom: d.nhom, loai: d.loai, ten: chu(d.ten, 40), tinh: chu(d.tinh, 120), gia_tri };
}

/** Cảnh nhỏ để chụp ảnh xem thử, đi qua đúng đường dựng phim nên ảnh giống hệt trong phim. */
export function canhThu(ct) {
  if (ct.nhom === 'boi_canh') {
    return ct.loai === 'pho'
      ? `from phim import Phim\n\ndef tao():\n    p = Phim('bc_xem000', giay=2)\n    p.them('dom_dom', s=52, lan=-1.7, toc_do=0)\n    p.may_dung(p.ven_duong(28, 1.6, 3.2), p.ven_duong(70, 0, 3.4), 24)\n    return p\n`
      : `from phim import Phim\n\ndef tao():\n    p = Phim('bc_xem000', giay=2)\n    p.them('dom_dom', s=88, lan=-1.7, toc_do=0)\n    p.may_dung(p.ven_duong(62, 1.6, 3), p.ven_duong(100, 0, 3), 24)\n    return p\n`;
  }
  const may = ct.loai === 'thu' ? 'lech=(4.4, -8.6, 2.5), nhin=(0, -.4, 2), tieu_cu=34' : "lech=(3.4, -8.4, 2.2), nhin=(0, -.4, 1.1), tieu_cu=38";
  return `from phim import Phim\n\ndef tao():\n    p = Phim('phong', giay=2)\n    n = p.them('nv_xem000', s=100, toc_do=0)\n    n.cam_xuc(0, 'cuoi')\n    n.dat(0, nhin_x=.35)\n    n.dat(0, ham=.18)\n    p.may_theo(n, ${may}, rung=0)\n    return p\n`;
}

export class Xuong {
  constructor({ thuMuc = TU_TAO, claude = timClaude, ve } = {}) {
    this.goc = thuMuc; this.timClaude = claude; this.ds = new Map(); this.dang = {}; this.anhThu = path.join(MOI_TRUONG, 'xem_tu_tao'); this.ve = ve ?? ((...t) => this.veAnh(...t));
    mkdirSync(thuMuc, { recursive: true });
    for (const ma of readdirSync(thuMuc)) {
      if (!MA_RIENG.test(ma)) continue;
      try { const c = JSON.parse(readFileSync(this.d(ma, 'cong_thuc.json'), 'utf8')); if (c.ma === ma) this.ds.set(ma, { ...docCongThuc(c), ma, luc: c.luc ?? 0 }); } catch { /* thư mục hỏng: bỏ qua, không xóa */ }
    }
    this.dangKy();
  }

  d(ma, ...ten) { return path.join(this.goc, ma, ...ten); }
  dangKy() { RIENG.clear(); for (const c of this.ds.values()) RIENG.set(c.ma, c); }
  lay(ma) { const c = this.ds.get(ma); if (!c) throw Object.assign(new SaiYeuCau('Không tìm thấy món này.'), { ma: 404 }); return c; }
  danhSach() { return [...this.ds.values()].sort((a, b) => b.luc - a.luc).map((c) => ({ ...c, anh: existsSync(this.d(c.ma, 'anh.png')) })); }

  khoa(ct) { return createHash('sha256').update(JSON.stringify([ct.nhom, ct.loai, ct.gia_tri])).digest('hex').slice(0, 24); }
  tepThu(khoa) { return /^[a-f0-9]{24}$/.test(khoa) ? path.join(this.anhThu, `${khoa}.png`) : null; }

  /** Mỗi lúc một việc cho mỗi loại (xem thử, gợi ý): bấm lại thì việc cũ dừng, việc mới thay chỗ. */
  async mot(loai, tinHieu, f) {
    this.dang[loai]?.abort();
    const a = this.dang[loai] = new AbortController(), th = AbortSignal.any([a.signal, ...(tinHieu ? [tinHieu] : [])]);
    try { const r = await f(th); if (th.aborted) throw new Error(); return r; } catch (e) { if (th.aborted) throw new SaiYeuCau('Đã dừng.'); throw e; } finally { if (this.dang[loai] === a) delete this.dang[loai]; }
  }

  dung() { for (const a of Object.values(this.dang)) a.abort(); }

  async xem(d, tinHieu) {
    const ct = docCongThuc(d), khoa = this.khoa(ct), ra = this.tepThu(khoa);
    if (existsSync(ra)) return { khoa };
    return this.mot('xem', tinHieu, async (th) => {
      const tam = path.join(this.anhThu, `lam_${randomBytes(4).toString('hex')}`); mkdirSync(tam, { recursive: true });
      try {
        writeFileSync(path.join(tam, 'canh.py'), canhThu(ct));
        const ma = ct.nhom === 'boi_canh' ? 'bc_xem000' : 'nv_xem000';
        writeFileSync(path.join(tam, 'tu_tao.json'), JSON.stringify({ [ma]: { ...ct, ma } }));
        await this.ve(tam, path.join(tam, 'xem_thu.png'), th);
        renameSync(path.join(tam, 'xem_thu.png'), ra); this.donAnh();
        return { khoa };
      } finally { rmSync(tam, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }); }
    });
  }

  async veAnh(tam, anh, th) {
    if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Bộ dựng hình chưa được cài. Mở mục Cài đặt rồi bấm Cài đặt.');
    const canh = path.join(tam, 'canh.py'), chayPy = (l, t, c) => chay(l, t, { ...c, tinHieu: th }).xong;
    if (coNhanh()) {
      try {
        const c = await chuanBiCanh({ canh, dai: 2, rong: 640, cao: 360, chayPy, kho: path.join(this.anhThu, 'canh') });
        return void await veNhanh({ thuMucCanh: c.thuMuc, tepRa: anh, rong: 1280, cao: 720, anhTai: 24, ffmpeg: timFfmpeg(), tinHieu: th });
      } catch (e) { if (th.aborted) throw e; if (e.taiCanh) throw new SaiYeuCau(`Chưa dựng được mẫu này: ${e.message}`); console.error('Máy vẽ nhanh lỗi khi xem thử:', e.message); }
    }
    const [kq, dong] = docBao();
    const r = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'xem', canh, '1', '2'], { cwd: tam, env: envDung(), dong, hanGiay: 900 });
    if (r.ma !== 0 || !existsSync(anh)) throw new SaiYeuCau(`Chưa dựng được mẫu này: ${kq.loi ?? r.loi ?? r.duoi.at(-1) ?? 'không rõ lý do'}`);
  }

  donAnh() {
    const ds = readdirSync(this.anhThu).filter((f) => f.endsWith('.png')).map((f) => path.join(this.anhThu, f)).map((f) => [f, statSync(f).mtimeMs]).sort((a, b) => b[1] - a[1]);
    for (const [f] of ds.slice(60)) rmSync(f, { force: true });
  }

  /** Chỉ lưu khi đã dựng ra ảnh, nên món trong kho luôn dùng được khi làm phim. */
  async luu(d, tinHieu) {
    const ct = docCongThuc(d);
    if (!ct.ten) throw new SaiYeuCau('Hãy đặt tên trước khi lưu.');
    if (d.ma) { if (this.lay(d.ma).nhom !== ct.nhom) throw new SaiYeuCau('Loại không khớp với món đang sửa.'); } else if (this.ds.size >= NHIEU_MON) throw new SaiYeuCau(`Kho đã đủ ${NHIEU_MON} món. Xóa bớt món không dùng.`);
    if ([...this.ds.values()].some((c) => c.nhom === ct.nhom && c.ma !== d.ma && c.ten.toLowerCase() === ct.ten.toLowerCase())) throw new SaiYeuCau(`Đã có món tên “${ct.ten}”. Chọn tên khác.`);
    const { khoa } = await this.xem({ ...ct }, tinHieu);
    let ma = d.ma; while (!ma) { const m = NHOM[ct.nhom][0] + randomBytes(3).toString('hex'); if (!this.ds.has(m)) ma = m; }
    const c = { ...ct, ma, luc: Date.now() }; mkdirSync(this.d(ma), { recursive: true });
    copyFileSync(this.tepThu(khoa), this.d(ma, 'anh.png'));
    const f = this.d(ma, 'cong_thuc.json'); writeFileSync(`${f}.tam`, JSON.stringify(c, null, 1)); renameSync(`${f}.tam`, f);
    this.ds.set(ma, c); this.dangKy(); return { ma };
  }

  /** Phim đã làm giữ bản chép công thức riêng nên xóa ở đây không hỏng phim cũ. */
  xoa(ma) { this.lay(ma); rmSync(this.d(ma), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); this.ds.delete(ma); this.dangKy(); }

  async goiY(d, tinHieu) {
    const goc = docCongThuc(d), ta = String(d.mo_ta ?? '').normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, 2000);
    if (!ta) throw new SaiYeuCau('Hãy tả vài chữ về món bạn muốn tạo.');
    const model = docModel(d.model), c = this.timClaude();
    if (!c) throw new SaiYeuCau('Chưa thấy Claude Code trên máy này. Mở mục Cài đặt để xem cách cài.');
    return this.mot('goi_y', tinHieu, async (th) => {
      this.help ??= (await hoi(c.lenh, [...c.truoc, '--help'], { env: envClaude() })).ra;
      const goi = async (m) => {
        let kq = null;
        const r = await chay(c.lenh, [...c.truoc, ...thamSoGoiY({ help: this.help, model: m })], { cwd: PHIM3D, env: envClaude(), vao: nhacGoiY(goc, ta, d.sua === true), hanGiay: 300, tinHieu: th, dong: (x, tu) => { const e = tu === 'ra' && docSuKien(x); if (e?.ketQua) kq = e.ketQua; } }).xong;
        return { r, kq };
      };
      let { r, kq } = await goi(model === 'tu_dong' ? 'claude-sonnet-5-6' : model);
      if (model === 'tu_dong' && kq?.loi && khongCoModel(kq.chu)) ({ r, kq } = await goi('mac_dinh'));
      if (th.aborted) throw new Error();
      if (!kq || kq.loi || r.ma !== 0) throw new SaiYeuCau(r.hetGio ? 'Claude trả lời quá lâu. Thử lại sau.' : giaiThichLoi(kq?.chu || r.loi || r.duoi.filter((x) => !x.startsWith('{')).slice(-3).join(' ')));
      return docGoiY(kq.chu, goc);
    });
  }
}

export function docGoiY(s, goc) {
  let j = null;
  try { j = JSON.parse(s.slice(s.indexOf('{'), s.lastIndexOf('}') + 1)); } catch { /* xử lý ngay dưới */ }
  if (!j || typeof j !== 'object' || typeof j.gia_tri !== 'object') throw new SaiYeuCau('Claude chưa trả về đúng mẫu. Bấm lại lần nữa, hoặc tả rõ hơn.');
  const loai = Object.hasOwn(BANG[goc.nhom].loai, j.loai ?? '') ? j.loai : goc.loai;
  return { ...docCongThuc({ ...goc, ...j, nhom: goc.nhom, loai }), loi_nhan: chu(j.loi_nhan, 300) };
}

export function nhacGoiY(ct, ta, sua) {
  const bang = BANG[ct.nhom], mo = (t) => ({ chon: () => `một trong: ${t.chon.map((c) => `"${c.ma}" (${c.ten})`).join(', ')}`, so: () => `số từ ${t.min} đến ${t.max}`, mau: () => 'màu "#rrggbb"', bat: () => 'true hoặc false', chu: () => `chữ, tối đa ${t.dai ?? 20} ký tự` }[t.kieu]());
  const loai = sua ? { [ct.loai]: bang.loai[ct.loai] } : bang.loai;
  return `Bạn giúp người dùng app làm phim hoạt hình 3D tạo ${ct.nhom === 'boi_canh' ? 'một bối cảnh' : 'một nhân vật'} bằng cách điền bảng tùy chọn. Không dùng công cụ nào. Chỉ trả lời đúng một đối tượng JSON, không thêm chữ nào khác:
{"loai": "...", "ten": "tên tiếng Việt ngắn, vui, gốc", "tinh": "${ct.nhom === 'boi_canh' ? 'một câu tả nơi này' : 'tính cách, dưới 12 chữ'}", "gia_tri": {...}, "loi_nhan": "một câu cho người dùng, chỉ khi có điều họ xin mà bảng không làm được"}

Quy tắc:
- Phong cách game 3D tươi sáng, màu hài hòa, nhìn là nhận ra ngay. Điền mọi trường của loại đã chọn, chỉ dùng giá trị trong bảng.
- Chỉ tạo hình gốc. Nếu người dùng xin nhân vật, xe, thương hiệu hay địa danh có chủ (phim, game, đồ chơi), hãy làm một thiết kế khác hẳn về màu, chi tiết và tên, chỉ giữ ý chung như loài hay tính cách, và nói rõ trong loi_nhan.
${Object.entries(loai).map(([k, l]) => `\nLOẠI "${k}": ${l.ten}${l.ta ? `. ${l.ta}` : ''}\n${l.truong.map((t) => `- ${t.ma}: ${t.ten}, ${mo(t)}${t.ta ? `. ${t.ta}` : ''}`).join('\n')}`).join('\n')}
${sua ? `\nĐÂY LÀ LẦN SỬA. Giữ nguyên mọi giá trị người dùng không nhắc tới. Bản hiện tại:\n${JSON.stringify({ loai: ct.loai, ten: ct.ten, tinh: ct.tinh, gia_tri: ct.gia_tri })}\n` : ''}
NGƯỜI DÙNG TẢ
<mo_ta>
${ta}
</mo_ta>`;
}
