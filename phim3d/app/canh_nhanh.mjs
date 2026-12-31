// Dựng cảnh một lần cho máy vẽ nhanh rồi giữ lại: ảnh xem thử, bản nháp và bản 1080p của cùng một canh.py dùng chung.
import { createHash, randomBytes } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, utimesSync } from 'node:fs';
import path from 'node:path';
import { APP, MOI_TRUONG, PHIM3D, envDung, pythonMoiTruong } from './moi_truong.mjs';
import { chay, doiTen } from './tien_trinh.mjs';

const KHO_PHIM = path.join(MOI_TRUONG, 'canh_nhanh'), GIU = 3;
/** Cảnh đủ tệp và đọc được. Mất điện lúc vừa ghi có thể để lại tệp rỗng hoặc cụt: coi như chưa có để dựng lại. */
const du = (d) => {
  try {
    const doc = (f) => JSON.parse(readFileSync(path.join(d, f), 'utf8')), n = statSync(path.join(d, 'canh.bin')).size, t = doc('them.json');
    return n > 0 && doc('canh.json').khung > 0 && Array.isArray(t.tieng) && (t.dai_bin === undefined || t.dai_bin === n);
  } catch { return false; }
};

/** Mọi tệp quyết định hình dựng ra: mã Python và các bảng tùy chọn. */
export function tepMaDung() {
  const nguon = path.join(PHIM3D, 'nguon');
  return [path.join(APP, 'chay_canh.py'), ...readdirSync(nguon).filter((f) => /\.py$|^tuy_chon_.*\.json$/.test(f)).sort().map((f) => path.join(nguon, f))];
}

/** Đổi khi cảnh, giọng nói, độ dài hoặc bộ dựng hình đổi. */
export function khoaCanh(canh, dai, cao = 1080, rong = Math.round((cao * 16) / 9)) {
  const h = createHash('sha256').update(`2|${dai}|${rong}x${cao}|`), d = path.dirname(canh);
  // Cảnh không tả máy quay thì app tự dựng theo kiểu quay của phim, nên kiểu quay cũng quyết định hình.
  try { h.update(`${JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8')).kieu_quay ?? ''}|`); } catch { /* cảnh nằm ngoài thư mục phim */ }
  for (const f of [canh, ...readdirSync(d).filter((f) => /^(giong_\d+\.wav|tu_tao\.json)$/.test(f)).sort().map((f) => path.join(d, f)), ...tepMaDung()]) h.update(`${path.basename(f)}\0`).update(readFileSync(f));
  return h.digest('hex').slice(0, 24);
}

function don(giu, KHO) {
  const ds = readdirSync(KHO).map((t) => { const f = path.join(KHO, t); try { return { t, f, luc: statSync(f).mtimeMs }; } catch { return null; } }).filter(Boolean).sort((a, b) => b.luc - a.luc);
  let n = 0;
  for (const x of ds) if (x.t.endsWith('.dang') ? Date.now() - x.luc > 3600e3 : x.t !== giu && ++n >= GIU) try { rmSync(x.f, { recursive: true, force: true }); } catch { /* đang bị giữ: lần sau dọn */ }
}

/** Đọc các dòng @@NTV của chay_canh.py. */
export function docBao(khi) {
  const kq = { loi: null, taiCanh: false };
  return [kq, (d) => {
    if (!d.startsWith('@@NTV ')) return void khi?.({ dong: d });
    let e; try { e = JSON.parse(d.slice(6)); } catch { return; }
    if (e.loi) { kq.loi = e.loi; kq.taiCanh = e.tai_canh === true; }
    khi?.(e);
  }];
}

/** Trả về { thuMuc, tieng, nhac, coSan }. chayPy(lệnh, tham số, tùy chọn) để người gọi giữ được tiến trình mà hủy. */
export async function chuanBiCanh({ canh, dai, rong, cao, bao, kho: KHO = KHO_PHIM, chayPy = (...t) => chay(...t).xong }) {
  // Bộ chuyển cảnh bỏ vật nhỏ hơn một điểm ảnh, nên mọi cỡ tới 1080p cùng tỉ lệ khung dùng chung một bản chuyển cho 1080p.
  const ngan = Math.min(rong, cao); if (ngan < 1080) { rong = Math.round((rong * 1080) / ngan); cao = Math.round((cao * 1080) / ngan); }
  const khoa = khoaCanh(canh, dai, cao, rong), dich = path.join(KHO, khoa);
  const doc = (coSan) => { const n = new Date(); utimesSync(dich, n, n); don(khoa, KHO); const t = JSON.parse(readFileSync(path.join(dich, 'them.json'), 'utf8')); 
    // Cảnh có thể dựng từ thư mục của bản nháp: giọng nói lấy trong thư mục việc hiện tại.
    const tieng = t.tieng.map(([g, f]) => { const o = path.join(path.dirname(canh), path.basename(f.replace(/\\/g, '/'))); return [g, existsSync(o) ? o : f]; });
    return { thuMuc: dich, tieng, nhac: t.nhac, phanCanh: t.phan_canh ?? null, coSan }; };
  if (du(dich)) return doc(true);
  const tam = `${dich}.${randomBytes(4).toString('hex')}.dang`; mkdirSync(tam, { recursive: true });
  try {
    const [kq, dong] = docBao(bao);
    const r = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'nhanh', canh, String(rong), String(cao), String(dai), tam], { cwd: path.dirname(canh), env: envDung(), dong, hanGiay: 900 });
    if (r.ma !== 0) throw Object.assign(new Error(kq.loi ?? (r.hetGio ? 'dựng cảnh quá 15 phút' : r.loi ?? r.duoi.slice(-3).join(' '))), { taiCanh: kq.taiCanh });
    if (!du(tam)) throw new Error('bộ dựng hình không ghi đủ tệp cảnh');
    // Một lần xem thử chạy song song có thể vừa dựng xong đúng cảnh này: giữ bản đó, có thể đang được đọc.
    if (!du(dich)) { rmSync(dich, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); await doiTen(tam, dich); }
  } finally { rmSync(tam, { recursive: true, force: true }); }
  return doc(false);
}
