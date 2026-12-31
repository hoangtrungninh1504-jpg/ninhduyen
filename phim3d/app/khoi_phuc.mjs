// Đọc một phim trong du_an lúc mở app: tệp hỏng thì cứu từ bản .cu, không cứu được mà còn phim.mp4 thì dựng lại mục.
import { closeSync, existsSync, openSync, readFileSync, readSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { docBen, thayHong } from './ben_vung.mjs';
import { CHAT_LUONG, DAI, HIEU_UNG } from './kho.mjs';

const MA_APP = /^20\d{12}[0-9a-f]{6}$/; // mã do app đặt; thư mục tên khác là của người dùng, không tự nhận là phim
/** Phim có thật: mất điện có thể để lại tệp rỗng hoặc toàn byte 0. */
const coDuLieu = (f) => { let h; try { const s = statSync(f), b = Buffer.alloc(12); if (!s.isFile()) return null; h = openSync(f, 'r'); readSync(h, b, 0, 12, 0); return b.some((x) => x) ? s : null; } catch { return null; } finally { if (h !== undefined) closeSync(h); } };

/** Tệp mp4 bị cụt (mất điện, chép dở): khối cuối vượt quá cỡ tệp, hoặc thiếu mục lục. Tệp không phải mp4 thì không kết luận gì. */
export function mp4Cut(f) {
  let h; try {
    const nang = statSync(f).size, b = Buffer.alloc(16); h = openSync(f, 'r'); let coMucLuc = false;
    for (let o = 0; o < nang;) {
      if (nang - o < 8) return o > 0; // vài byte lẻ ở đầu thì chưa phải mp4
      const n = readSync(h, b, 0, 16, o), loai = b.toString('latin1', 4, 8); if (o === 0 && loai !== 'ftyp') return false;
      let dai = b.readUInt32BE(0); if (dai === 0) return !coMucLuc && loai !== 'moov'; if (dai === 1) { if (n < 16) return true; dai = Number(b.readBigUInt64BE(8)); }
      if (dai < 8 || o + dai > nang) return true; coMucLuc ||= loai === 'moov'; o += dai;
    }
    return nang > 0 && !coMucLuc;
  } catch { return false; } finally { if (h !== undefined) closeSync(h); }
}

/** Độ dài cả tệp (giay), độ dài riêng phần hình (hinh) và cỡ hình của mp4; không đọc được thì bỏ trống. */
export function docMp4(f) {
  const ra = {}; let h, nhip = 0;
  try {
    h = openSync(f, 'r'); const nang = statSync(f).size, dau = Buffer.alloc(16); let b = Buffer.alloc(0);
    for (let o = 0; o + 8 <= nang;) { // phần mục lục (moov) có thể nằm đầu hoặc cuối tệp
      readSync(h, dau, 0, 16, o); let dai = dau.readUInt32BE(0); if (dai === 1) dai = Number(dau.readBigUInt64BE(8)); if (dai < 8) break;
      if (dau.toString('latin1', 4, 8) === 'moov') { b = Buffer.alloc(Math.min(dai, nang - o, 64 << 20)); readSync(h, b, 0, b.length, o); break; }
      o += dai;
    }
    const di = (a, z) => {
      while (a + 8 <= z) {
        const dai = b.readUInt32BE(a), loai = b.toString('latin1', a + 4, a + 8), het = Math.min(z, a + dai); if (dai < 8) return;
        if (loai === 'moov' || loai === 'trak') di(a + 8, het);
        else if (loai === 'mvhd') { const v = b[a + 8] === 1; nhip = b.readUInt32BE(a + (v ? 28 : 20)); ra.giay = (v ? Number(b.readBigUInt64BE(a + 32)) : b.readUInt32BE(a + 24)) / nhip; }
        else if (loai === 'tkhd' && !ra.cao && b.readUInt16BE(het - 4)) Object.assign(ra, { rong: b.readUInt16BE(het - 8), cao: b.readUInt16BE(het - 4), hinh: (b[a + 8] === 1 ? Number(b.readBigUInt64BE(a + 36)) : b.readUInt32BE(a + 28)) / nhip });
        a += dai;
      }
    };
    di(0, b.length);
  } catch { /* tệp lạ */ } finally { if (h !== undefined) closeSync(h); }
  return ra;
}

function dungLai(d, id, phim) {
  const doc = (t) => { try { return readFileSync(path.join(d, t), 'utf8'); } catch { return ''; } }, docJson = (t) => { try { const x = JSON.parse(doc(t)); return x && typeof x === 'object' && !Array.isArray(x) ? x : undefined; } catch { return undefined; } };
  // phim.mp4 có thể gồm cả màn logo: độ dài lấy theo bản sạch, rồi tới giờ ghi trong cảnh.
  const m = docMp4(path.join(d, 'phim.mp4')), sach = docMp4(path.join(d, 'phim_sach.mp4')), py = doc('canh.py').replace(/^\s*#.*$/gm, ''), co = (ten) => [...py.matchAll(new RegExp(`\\b${ten}\\s*\\([^,()]*,\\s*(?:giay\\s*=\\s*)?(\\d+(?:\\.\\d+)?)`, 'g'))].map((x) => Number(x[1])), doan = co('Doan'), ghi = doan.length ? doan.reduce((a, b) => a + b, 0) : co('Phim')[0];
  const dai = Math.round(sach.hinh || ghi || m.hinh || m.giay || 6), luc = Math.round(phim.mtimeMs);
  const rieng = docJson('tu_tao.json'), am = docJson('am_thanh.json'), tn = docJson('tai_nguyen.json'), muc = docJson('hieu_ung.json')?.muc, ngan = Math.min(m.rong ?? 0, m.cao ?? 0), tl = m.rong / m.cao;
  const dy = docJson('dan_y.json'); return {
    id, tieu_de: 'Phim khôi phục', prompt: 'Không còn lời kể gốc vì tệp thông tin của phim bị hỏng.', boi_canh: 'tu_chon', dai: dy?.den ?? Math.min(DAI.max, Math.max(DAI.min, dai)), ...(dy?.chuong ? { chuong: { tong: dy.chuong.length, xong: 0 } } : {}), model: 'tu_dong', nhan_vat: [],
    chat_luong: Object.keys(CHAT_LUONG).find((k) => CHAT_LUONG[k].cao === ngan) ?? 'nhap', ...(ngan === 720 ? { nhap_net: true } : {}), ...(tl < .8 ? { ti_le: 'doc' } : tl < 1.3 ? { ti_le: 'vuong' } : {}), loi_thoai: readdirSync(d).filter((t) => /^giong_\d+\.wav$/.test(t)).sort().map((tep) => ({ ai: null, loi: '', tep })), ...(rieng ? { rieng } : {}), ...(am?.mon && typeof am.mon === 'object' ? { am_thanh: am } : {}), ...(tn ? { tai_nguyen: tn } : {}), ...(muc === 'tat' || Object.hasOwn(HIEU_UNG, muc ?? '') ? { hieu_ung: muc } : {}),
    trang_thai: 'xong', buoc: 'Xong', canh_xong: !!dy || existsSync(path.join(d, 'canh.py')), khoi_phuc: true, tao_luc: luc, xep_luc: luc, xong_luc: luc,
  };
}

/** Trả về thông tin phim, hoặc null khi thư mục không phải phim hay không cứu được (khi đó để nguyên, không xóa). */
export function docPhim(d, id) {
  const f = path.join(d, 'viec.json'), phim = coDuLieu(path.join(d, 'phim.mp4'));
  const k = docBen(f, (x) => x.id === id && typeof x.trang_thai === 'string' && ['string', 'undefined'].includes(typeof x.tieu_de)); let v = k.du, moi = k.cu;
  if (!v) {
    if (k.giu) { console.error(`Phim ${id}: tệp thông tin đang bị chương trình khác giữ. Đóng app rồi mở lại là phim hiện ra.`); return null; } // tệp có thể vẫn lành, đừng dựng mục mới đè lên
    if (!phim || !MA_APP.test(id)) { if (k.hong) console.error(`Phim ${id}: không đọc được viec.json và không có phim.mp4 nên bỏ qua.`); return null; }
    v = dungLai(d, id, phim); moi = true; console.error(`Phim ${id}: mất viec.json, đã dựng lại mục từ phim.mp4.`);
  } else if (k.cu) console.error(`Phim ${id}: viec.json hỏng, đã lấy bản viec.json.cu.`);
  // Vẽ xong mà chưa ghép phụ đề, logo (ve_xong mà thiếu hau_xong) thì để người dùng bấm Làm tiếp, chỉ ghép nốt.
  // phim.mp4 chỉ hiện ra khi đã ghép xong. Tắt máy ngay sau đó, hoặc phải lấy bản .cu, thì trạng thái còn ghi là đang vẽ.
  if (v.trang_thai === 'render' && (!v.ve_xong || v.hau_xong) && phim && v.bat_dau && phim.mtimeMs >= v.bat_dau) { Object.assign(v, { trang_thai: 'xong', buoc: 'Xong', xong_luc: Math.round(phim.mtimeMs), con_lai: undefined }); moi = true; }
  if (moi && !k.giu) thayHong(f, v, k.hong);
  // Đang dùng bản dự phòng vì tệp chính bị giữ: ai tự ghi lại lúc mở app phải chừa phim này ra, kẻo đè mất tệp còn lành.
  if (k.giu) Object.defineProperty(v, 'dangBiGiu', { value: true });
  return v;
}

/** Nói đúng chuyện sẽ xảy ra khi bấm Làm tiếp: máy vẽ nhanh vẽ lại từ đầu, Blender vẽ nốt khung thiếu. */
export function cauGianDoan(v) {
  if (v.chuong) return `App đã tắt khi đang làm phim. Bấm Làm tiếp để làm tiếp từ chỗ dở${v.chuong.xong ? `, ${v.chuong.xong} chương đã xong vẫn còn nguyên` : ''}.`;
  if (v.trang_thai !== 'render') return 'App đã tắt khi Claude đang viết cảnh. Bấm Làm tiếp để Claude viết tiếp.';
  return v.may === 'NHANH' ? 'App đã tắt khi đang vẽ. Bấm Làm tiếp để vẽ lại từ đầu, không phải chờ Claude viết lại cảnh.' : 'App đã tắt khi đang vẽ. Bấm Làm tiếp để vẽ tiếp từ chỗ dở.';
}
