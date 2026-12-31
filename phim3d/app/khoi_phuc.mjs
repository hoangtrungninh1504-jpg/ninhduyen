// Đọc một phim trong du_an lúc mở app: tệp hỏng thì cứu từ bản .cu, không cứu được mà còn phim.mp4 thì dựng lại mục.
import { closeSync, existsSync, openSync, readFileSync, readSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { docBen, thayHong } from './ben_vung.mjs';
import { CHAT_LUONG, DAI } from './kho.mjs';

const MA_APP = /^20\d{12}[0-9a-f]{6}$/; // mã do app đặt; thư mục tên khác là của người dùng, không tự nhận là phim
/** Phim có thật: mất điện có thể để lại tệp rỗng hoặc toàn byte 0. */
const coDuLieu = (f) => { let h; try { const s = statSync(f), b = Buffer.alloc(12); if (!s.isFile()) return null; h = openSync(f, 'r'); readSync(h, b, 0, 12, 0); return b.some((x) => x) ? s : null; } catch { return null; } finally { if (h !== undefined) closeSync(h); } };

/** Độ dài và chiều cao ghi trong phần đầu của mp4; không đọc được thì bỏ trống. */
export function docMp4(f) {
  const ra = {}; let h;
  try {
    h = openSync(f, 'r'); const b = Buffer.alloc(Math.min(1 << 20, statSync(f).size)); readSync(h, b, 0, b.length, 0);
    const di = (a, z) => {
      while (a + 8 <= z) {
        const dai = b.readUInt32BE(a), loai = b.toString('latin1', a + 4, a + 8), het = Math.min(z, a + dai); if (dai < 8) return;
        if (loai === 'moov' || loai === 'trak') di(a + 8, het);
        else if (loai === 'mvhd') { const v = b[a + 8] === 1; ra.giay = v ? Number(b.readBigUInt64BE(a + 32)) / b.readUInt32BE(a + 28) : b.readUInt32BE(a + 24) / b.readUInt32BE(a + 20); }
        else if (loai === 'tkhd') ra.cao ||= b.readUInt16BE(het - 4);
        a += dai;
      }
    };
    di(0, b.length);
  } catch { /* tệp lạ */ } finally { if (h !== undefined) closeSync(h); }
  return ra;
}

function dungLai(d, id, phim) {
  const m = docMp4(path.join(d, 'phim.mp4')), doc = (t) => { try { return readFileSync(path.join(d, t), 'utf8'); } catch { return ''; } };
  const dai = Math.round(m.giay || Number(/\bgiay\s*=\s*(\d+(?:\.\d+)?)/.exec(doc('canh.py'))?.[1]) || 6), luc = Math.round(phim.mtimeMs);
  let rieng; try { rieng = JSON.parse(doc('tu_tao.json')); } catch { /* phim không dùng món tự tạo */ }
  return {
    id, tieu_de: 'Phim khôi phục', prompt: 'Không còn lời kể gốc vì tệp thông tin của phim bị hỏng.', boi_canh: 'tu_chon', dai: Math.min(DAI.max, Math.max(DAI.min, dai)), model: 'tu_dong', nhan_vat: [],
    chat_luong: Object.keys(CHAT_LUONG).find((k) => CHAT_LUONG[k].cao === m.cao) ?? 'nhap', loi_thoai: readdirSync(d).filter((t) => /^giong_\d+\.wav$/.test(t)).sort().map((tep) => ({ ai: null, loi: '', tep })), ...(rieng ? { rieng } : {}),
    trang_thai: 'xong', buoc: 'Xong', canh_xong: existsSync(path.join(d, 'canh.py')), khoi_phuc: true, tao_luc: luc, xep_luc: luc, xong_luc: luc,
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
  if (v.trang_thai !== 'render') return 'App đã tắt khi Claude đang viết cảnh. Bấm Làm tiếp để Claude viết tiếp.';
  return v.may === 'NHANH' ? 'App đã tắt khi đang vẽ. Bấm Làm tiếp để vẽ lại từ đầu, không phải chờ Claude viết lại cảnh.' : 'App đã tắt khi đang vẽ. Bấm Làm tiếp để vẽ tiếp từ chỗ dở.';
}
