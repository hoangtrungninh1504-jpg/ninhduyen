// Card đồ họa: máy có card nào, bắt trình duyệt vẽ bằng đúng card đã chọn, đo tốc độ, và câu báo khi phải giảm mức vẽ.
// Không tin tham số mở trình duyệt: chọn card nào cũng mở thử rồi đọc tên card trình duyệt thật sự dùng. Không khớp thì nói thẳng là chưa chuyển được.
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync } from 'node:fs';
import path from 'node:path';
import { APP, MOI_TRUONG, envDung, pythonMoiTruong, thieuNhanh, timFfmpeg } from './moi_truong.mjs';
import { chuanBiCanh } from './canh_nhanh.mjs';
import { CHAT_LUONG, SaiYeuCau } from './kho.mjs';
import { KHOA, cauCho } from './khoa_nang.mjs';
import { ghiBen } from './ben_vung.mjs';
import { hoi } from './tien_trinh.mjs';
import { dsTrinhDuyet, tenTrinhDuyet, thuTrinhDuyet, veNhanh } from './ve_nhanh.mjs';

const TEP = path.join(MOI_TRUONG, 'card.json'), WIN = process.platform === 'win32', DAI_MAU = 12, FPS = 24;
const HANG = { 0x10de: 'NVIDIA', 0x1002: 'AMD', 0x1022: 'AMD', 0x8086: 'Intel' };
const doc = () => { try { const x = JSON.parse(readFileSync(TEP, 'utf8')); return x && typeof x === 'object' ? x : {}; } catch { return {}; } };
const ghi = async (them) => { mkdirSync(MOI_TRUONG, { recursive: true }); await ghiBen(TEP, JSON.stringify({ ...doc(), ...them })); };

/* ── Card của máy ── */
let dsNho = null;
/** Card thật trong máy: [{ ma, ten, hang, bo_nho, ... }]. Hỏi lại mỗi lần mở app vì số LUID của Windows đổi sau khi khởi động lại. */
export async function dsCard({ lai = false, hoiMay = async () => { const r = await hoi(pythonMoiTruong(), [path.join(APP, 'do_card.py')], { env: envDung(), hanGiay: 30 }), m = /^@@CARD (.*)$/m.exec(r.ra); return m ? JSON.parse(m[1]) : null; } } = {}) {
  if (dsNho && !lai) return dsNho;
  let tho; try { tho = await hoiMay(); } catch (e) { console.error('Không liệt kê được card:', e.message); } if (!Array.isArray(tho)) return dsNho ?? [];
  const dem = {}; return (dsNho = tho.filter((c) => !c.phan_mem).map((c) => { const k = `${c.hang.toString(16)}_${c.thiet_bi.toString(16)}`; dem[k] = (dem[k] ?? 0) + 1; return { ...c, ma: `${k}_${dem[k]}`, hang_ten: HANG[c.hang] ?? '' }; }));
}
/** Chuỗi của ANGLE có phải card này không. Direct3D ghi cả mã thiết bị; chỗ khác thì so tên. */
export function laCard(chuoi, c) {
  const s = String(chuoi ?? ''), m = /\(0x([0-9a-f]+)\)/i.exec(s); if (m && parseInt(m[1], 16)) return parseInt(m[1], 16) === c.thiet_bi;
  const gon = (x) => x.toLowerCase().replace(/\((?:r|tm)\)|corporation|graphics|geforce|radeon|nvidia|intel|amd/g, ' ').replace(/[^a-z0-9]+/g, ''), t = gon(c.ten); return t.length > 1 && gon(s).includes(t);
}

/* ── Cách mở trình duyệt ── */
/** Vẽ bằng bộ xử lý: SwiftShader đi kèm trình duyệt. */
const CACH_CPU = { bo: ['--use-angle=d3d11', '--force_high_performance_gpu'], them: ['--use-angle=swiftshader'] };
/** Những cách bắt trình duyệt dùng card c, cách chắc hơn đứng trước. Cách nào có tác dụng thì tùy bản trình duyệt nên đều phải thử. */
export function cacCach(c, { nen = process.platform } = {}) {
  if (nen === 'win32') return [...(c.luid ? [{ kieu: 'luid' }] : []), { kieu: 'manh' }, { kieu: 'tiet_kiem' }];
  if (nen !== 'linux') return [{ kieu: 'manh' }];
  return [{ kieu: 'manh' }, ...(c.hang === 0x10de ? [{ kieu: 'prime_nv' }] : []), ...(c.pci ? [{ kieu: 'prime' }] : [])];
}
/** Cách mở thành tham số và biến môi trường của tiến trình trình duyệt. */
export function raThamSo(kieu, c) {
  if (kieu === 'cpu') return CACH_CPU;
  if (kieu === 'luid') return { bo: ['--force_high_performance_gpu'], them: [`--use-adapter-luid=${c.luid[0]},${c.luid[1]}`] };
  if (kieu === 'tiet_kiem') return { bo: ['--force_high_performance_gpu'], them: ['--force_low_power_gpu'] };
  if (kieu === 'prime') return { env: { DRI_PRIME: `pci-${c.pci.replace(/[:.]/g, '_')}` } };
  if (kieu === 'prime_nv') return { env: { __NV_PRIME_RENDER_OFFLOAD: '1', __GLX_VENDOR_LIBRARY_NAME: 'nvidia' } };
  return {};
}
/** Lựa chọn đang dùng khi mở trình duyệt để vẽ; null khi để trình duyệt tự chọn. */
export async function cachVe() {
  const { chon } = doc(); if (!chon) return null; if (chon.ma === 'cpu') return { ...CACH_CPU, cpu: true, chon };
  const c = (await dsCard()).find((x) => x.ma === chon.ma); if (!c) return { chon, mat: true }; // card đã tháo hoặc tắt
  return { ...raThamSo(chon.kieu, c), chon, khop: (s) => laCard(s, c), trinhDuyet: chon.trinh_duyet };
}
/** Xếp trình duyệt đã thử được với card này lên đầu. */
export const xepTrinhDuyet = (ds, cach) => (cach?.trinhDuyet && ds.includes(cach.trinhDuyet) ? [cach.trinhDuyet, ...ds.filter((f) => f !== cach.trinhDuyet)] : ds);

/* ── Mức vẽ ── */
/** Mức đã phải hạ lần trước ở cỡ hình này: bắt đầu luôn từ đó, khỏi hỏng lại lần nữa. */
export const mucNho = (diem) => { const y = doc().yeu; return y && diem >= y.diem ? y.muc : 0; };
export const nhoMuc = (diem, muc, may) => { const y = doc().yeu; return ghi({ yeu: { diem: Math.min(diem, y?.diem ?? Infinity), muc: Math.max(muc, y?.muc ?? 0), may } }).catch(() => {}); };
/** Câu báo cho người dùng sau khi vẽ xong; '' khi không có gì đáng nói. */
export function cauBao({ muc = 0, lui = null, hetNho = false, tuCu = false, lech = null, mat = null, may = '' }) {
  const ra = [];
  if (mat) ra.push(`Không thấy card ${mat} bạn đã chọn, app dùng ${may}.`);
  if (lech && !lui) ra.push(`Bạn chọn ${lech} nhưng trình duyệt vẫn vẽ bằng ${may}.`);
  if (lui === 'cpu') ra.push('Card đồ họa bị lỗi giữa chừng nên app vẽ bằng bộ xử lý, lâu hơn và ít chi tiết hơn. Khởi động lại máy, hoặc cập nhật trình điều khiển card rồi bấm Làm lại.');
  else if (muc) ra.push(`${hetNho || tuCu ? 'Card không đủ bộ nhớ cho độ nét này' : 'Card bị lỗi khi vẽ đủ chi tiết'} nên app ${muc === 1 ? 'bỏ bớt phản chiếu và làm mịn cạnh ít hơn' : 'vẽ ở mức nhẹ: bóng thô hơn, không có phản chiếu'}. Chọn độ nét thấp hơn thì hình đủ chi tiết.`);
  return ra.join(' ');
}

/* ── Đo tốc độ ── */
/** Giây để làm một phim: dựng cảnh, mở máy vẽ, rồi vẽ từng khung. Hai cỡ đo được cho ra phần cố định và phần tăng theo số điểm ảnh. */
export function uocGiay(d, rong, cao, dai = 15) {
  const [a, b] = [d.nho, d.lon], k = Math.max(0, (b.khung - a.khung) / (b.diem - a.diem)), c0 = Math.max(0, a.khung - k * a.diem), diem = rong * cao;
  const khung = diem === b.diem ? b.khung : diem === a.diem ? a.khung : diem > b.diem ? b.khung * (diem / b.diem) : c0 + k * diem; // ngoài khoảng đã đo thì tính theo số điểm, thà dư còn hơn thiếu
  return d.dung + d.mo + dai * FPS * khung;
}
/** Độ nét nên dùng: cao nhất mà phim 15 giây vẫn xong trong 5 phút. */
export function nenDung(d) {
  const uoc = Object.fromEntries(Object.entries(CHAT_LUONG).map(([m, c]) => [m, Math.round(uocGiay(d, c.rong, c.cao))])), du = Object.keys(CHAT_LUONG).filter((m) => m !== 'nhap' && uoc[m] <= 300 && !(d.phan_mem && m !== 'dep')); return { uoc, nen: du.at(-1) ?? 'nhap' };
}

/** Trạng thái và lệnh của mục Card đồ họa trong Cài đặt. */
export class Card {
  constructor({ hang, kiem = async () => {}, ds = dsCard, mo = thuTrinhDuyet, trinhDuyet = () => dsTrinhDuyet().slice(0, 2), ve = veNhanh, dungCanh = chuanBiCanh, nen = process.platform }) { Object.assign(this, { hang, kiem, ds, mo, trinhDuyet, ve, dungCanh, nen }); this.viec = null; this.loi = null; }
  get dang() { return !!this.viec; }
  async xem() {
    const x = doc(), { chon = null, toc = null } = x, ds = (await this.ds()).map(({ ma, ten, hang_ten, bo_nho }) => ({ ma, ten, hang: hang_ten, bo_nho, hong: x.khong?.[ma] ? true : undefined }));
    return { win: WIN, ds, chon: chon && { ma: chon.ma, ten: chon.ten, mat: chon.ma !== 'cpu' && !ds.some((c) => c.ma === chon.ma) }, yeu: !!x.yeu, toc: toc && { ...toc, ...nenDung(toc) }, viec: this.viec && { kieu: this.viec.kieu, buoc: this.viec.buoc, phan: this.viec.phan }, loi: this.loi };
  }
  batDau(kieu, buoc, viec) {
    if (this.viec) throw new SaiYeuCau('App đang thử card. Chờ xong đã.'); if (this.hang?.dang || this.hang?.dangChay?.()) throw new SaiYeuCau('App đang làm phim nên đo lúc này không đúng. Chờ phim xong đã.');
    const v = this.viec = { kieu, buoc, phan: null, dung: new AbortController() }; this.loi = null;
    v.xong = KHOA.giu('đo tốc độ card', () => viec(v), { loai: 'card', tinHieu: v.dung.signal, khiCho: (ten) => { v.buoc = cauCho(ten); } }).catch((e) => { if (!v.dung.signal.aborted) { this.loi = e instanceof SaiYeuCau ? e.message : `Chưa làm được: ${String(e.message).slice(0, 300)}`; console.error('Mục card đồ họa:', e.message); } }).finally(() => { this.viec = null; });
  }
  dungLai() { this.viec?.dung.abort(); return this.viec?.xong; }
  /** ma: 'tu_dong' | 'cpu' | mã card. Mở thử từng cách cho tới khi trình duyệt báo đúng card đó. */
  async chon(ma) {
    if (this.viec) throw new SaiYeuCau('App đang thử card. Chờ xong đã.');
    if (ma === 'tu_dong') return void this.batDau('chon', 'Đang chuyển về tự động', async () => { await ghi({ chon: null, yeu: null, toc: null }); await this.kiem(); });
    const c = ma === 'cpu' ? { ma, ten: 'bộ xử lý' } : (await this.ds()).find((x) => x.ma === ma); if (!c) throw new SaiYeuCau('Không thấy card này trên máy.');
    const tds = this.trinhDuyet(); if (!tds.length) throw new SaiYeuCau('Không thấy Microsoft Edge hay Google Chrome trên máy.');
    this.batDau('chon', `Đang thử vẽ bằng ${c.ten}`, async (v) => {
      let nay = null;
      for (const { kieu } of ma === 'cpu' ? [{ kieu: 'cpu' }] : cacCach(c, { nen: this.nen })) for (const td of tds) {
        let r; try { r = await this.mo({ trinhDuyet: td, cach: raThamSo(kieu, c), tinHieu: v.dung.signal, hanMoMs: 60000 }); } catch (e) { if (v.dung.signal.aborted) return; console.error(`Thử ${c.ten} (${kieu}, ${tenTrinhDuyet(td)}):`, e.message); continue; }
        nay ??= r.mayVe; if (!(ma === 'cpu' ? r.phanMem : !r.phanMem && laCard(r.chuoi, c))) continue;
        const khong = { ...doc().khong }; delete khong[ma]; await ghi({ chon: { ma, ten: c.ten, kieu, trinh_duyet: td }, yeu: null, toc: null, khong }); await this.kiem(); return;
      }
      await ghi({ khong: { ...doc().khong, [ma]: true } });
      throw new SaiYeuCau(nay ? `Chưa chuyển được sang ${c.ten}: đã thử mọi cách nhưng trình duyệt vẫn vẽ bằng ${nay}. App giữ lựa chọn cũ.` : `Trình duyệt không mở được khi dùng ${c.ten}. App giữ lựa chọn cũ.`);
    });
  }
  /** Vẽ cảnh mẫu thật ở hai cỡ, mỗi cỡ tối đa chừng 15 giây, rồi suy ra thời gian của cả phim. */
  doToc() {
    const thieu = thieuNhanh(); if (thieu) throw new SaiYeuCau(`${thieu}, nên chưa đo được.`); if (!existsSync(pythonMoiTruong())) throw new SaiYeuCau('Cần cài bộ dựng hình trước. Bấm Cài phần còn thiếu ở đầu trang.');
    this.batDau('do', 'Đang dựng cảnh mẫu', async (v) => {
      const d = path.join(MOI_TRUONG, 'do_toc'), th = v.dung.signal, canh = path.join(d, 'canh.py'), t0 = Date.now(); mkdirSync(d, { recursive: true }); copyFileSync(path.join(APP, 'mau', '1_ruot_duoi.py'), canh); await ghi({ yeu: null });
      const { chay } = await import('./tien_trinh.mjs'), c = await this.dungCanh({ canh, dai: DAI_MAU, rong: 1920, cao: 1080, kho: path.join(d, 'kho'), chayPy: (l, t, o) => chay(l, t, { ...o, tinHieu: th }).xong }); if (th.aborted) return;
      const dung = c.coSan ? doc().dung_mau ?? 60 : (Date.now() - t0) / 1000; if (!c.coSan) await ghi({ dung_mau: dung });
      const ra = path.join(d, 'thu.mp4'), do1 = async (rong, cao, buoc, tu) => {
        Object.assign(v, { buoc, phan: tu }); const moc = [], dung1 = new AbortController(), ngat = () => dung1.abort(); th.addEventListener('abort', ngat, { once: true }); let may = {}, mo, kq = null; const t = Date.now(), chuan = 15000;
        try {
          kq = await this.ve({ thuMucCanh: c.thuMuc, tepRa: ra, rong, cao, tong: DAI_MAU * FPS, ffmpeg: timFfmpeg(), tinHieu: dung1.signal, baoMay: (m) => { may = m; moc.length = 0; }, baoKhung: (n) => { moc.push(Date.now()); const qua = Date.now() - moc[0]; v.phan = tu + Math.min(1, Math.max(qua / chuan, n / (DAI_MAU * FPS))) * .5; if (this.hang?.dang) this.loi = 'Có phim bắt đầu làm nên app dừng đo. Xong phim thì đo lại.'; if (this.hang?.dang || (qua > chuan && moc.length >= 6)) ngat(); } });
        } catch (e) { if (!dung1.signal.aborted) throw e; } finally { th.removeEventListener('abort', ngat); }
        if (th.aborted || this.loi) return null; const bo = moc.length > 12 ? 4 : 1; mo = (moc[0] - t) / 1000; return { may, mo, diem: rong * cao, khung: (moc.at(-1) - moc[bo]) / 1000 / (moc.length - 1 - bo), muc: kq?.muc ?? 0 }; // vài khung đầu còn nạp nên không tính
      };
      try {
        const n = CHAT_LUONG.nhap, l = CHAT_LUONG.dep, nho = await do1(n.rong, n.cao, 'Đang vẽ thử bản nháp', 0), lon = nho && await do1(l.rong, l.cao, 'Đang vẽ thử 1080p', .5); if (!lon) return;
        const gon = (x) => ({ diem: x.diem, khung: +x.khung.toFixed(4) }); await ghi({ toc: { luc: Date.now(), may: lon.may.mayVe, phan_mem: lon.may.phanMem === true, dung: +dung.toFixed(1), mo: +lon.mo.toFixed(1), nho: gon(nho), lon: gon(lon) } });
      } finally { rmSync(ra, { force: true }); }
    });
  }
  /** Nối vào máy chủ. Trả false khi không phải đường của mục này. */
  async lam(url, d, json) {
    if (url === '/api/card/chon') { await this.chon(typeof d.ma === 'string' ? d.ma : ''); json(null, 202); } else if (url === '/api/card/do') { this.doToc(); json(null, 202); } else if (url === '/api/card/dung') { await this.dungLai(); json(null); } else if (url === '/api/card/tim-lai') { await this.ds({ lai: true }); json(null); } else return false; return true;
  }
}
