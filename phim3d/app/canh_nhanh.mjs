// Dựng cảnh một lần cho máy vẽ nhanh rồi giữ lại: ảnh xem thử, bản nháp và bản 1080p của cùng một canh.py dùng chung.
import { createHash, randomBytes } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { APP, MOI_TRUONG, PHIM3D, envDung, pythonMoiTruong, thuMucGiong, thuMucGiongAnh } from './moi_truong.mjs';
import { chay, doiTen } from './tien_trinh.mjs';
import { chepTep } from './khong_dung.mjs';

const KHO_PHIM = path.join(MOI_TRUONG, 'canh_nhanh'), GIU = 3;
/** Cảnh đủ tệp và đọc được. Mất điện lúc vừa ghi có thể để lại tệp rỗng hoặc cụt: coi như chưa có để dựng lại. */
const du = (d) => {
  try {
    const doc = (f) => JSON.parse(readFileSync(path.join(d, f), 'utf8')), n = statSync(path.join(d, 'canh.bin')).size, t = doc('them.json');
    return n > 0 && doc('canh.json').khung > 0 && Array.isArray(t.tieng) && (t.dai_bin === undefined || t.dai_bin === n)
      && (!t.doan || (doc('phim.json').khung > 0 && t.doan.every(([g, b]) => statSync(path.join(d, g, 'canh.bin')).size === b && doc(path.join(g, 'canh.json')).khung > 0)));
  } catch { return false; }
};

/** Chương của phim dài trộn tiếng sau, từ giong_doc cạnh canh.py: bản cất trỏ tới tệp giọng đã bị dọn thì phải dựng lại. */
const duGiong = (d, noi) => {
  let k; try { k = JSON.parse(readFileSync(path.join(d, 'ke_hoach.json'), 'utf8')); } catch { return true; } // phim ngắn: tiếng nằm sẵn trong bản cất
  return k.lop.every((l) => !l.tep || existsSync(path.resolve(noi, l.tep)));
};

/** Giọng đọc đang có trên máy: cài thêm giọng thì cảnh phải dựng lại mới có tiếng nói. */
function dauGiong(anh) {
  const g = anh ? thuMucGiongAnh() : thuMucGiong(); if (!g) return '';
  try { return readdirSync(g, { recursive: true }).filter((f) => f.endsWith('.onnx') && f.startsWith('en_') === anh).sort().map((f) => `${f}|${statSync(path.join(g, f)).size}`).join('\n'); } catch { return ''; }
}

/** Mọi tệp quyết định hình và tiếng dựng ra: mã Python và các bảng tùy chọn. */
export function tepMaDung() {
  const nguon = path.join(PHIM3D, 'nguon');
  return [path.join(APP, 'chay_canh.py'), ...readdirSync(nguon).filter((f) => /\.py$|^tuy_chon_.*\.json$|^xe_.*\.npz$/.test(f)).sort().map((f) => path.join(nguon, f)), ...[path.join(PHIM3D, 'do_san', 'do_san.json')].filter((f) => existsSync(f))]; // thẻ kho đồ vật có dấu của từng lưới
}

/** Đổi khi cảnh, giọng nói, âm thanh, đồ vật, hình ảnh, độ dài hoặc bộ dựng hình đổi. tieng_phim.wav là thứ dựng ra nên không tính. */
export function khoaCanh(canh, dai, cao = 1080, rong = Math.round((cao * 16) / 9)) {
  const h = createHash('sha256').update(`2|${dai}|${rong}x${cao}|`), d = path.dirname(canh);
  // Cảnh không tả máy quay thì app tự dựng theo kiểu quay của phim, nên kiểu quay cũng quyết định hình.
  try { h.update(`${JSON.parse(readFileSync(path.join(d, 'viec.json'), 'utf8')).kieu_quay ?? ''}|`); } catch { /* cảnh nằm ngoài thư mục phim */ }
  for (const f of [canh, ...readdirSync(d).filter((f) => /^(giong_\d+\.wav|tu_tao\.json|hieu_ung\.json|am_thanh\.json|am_[a-z0-9]{6}\.wav|tai_nguyen\.json|chuong\.json|dv_[a-z0-9]{6}\.npz|ha_[a-z0-9]{6}\.png)$/.test(f)).sort().map((f) => path.join(d, f)), ...tepMaDung()]) h.update(`${path.basename(f)}\0`).update(readFileSync(f));
  if (existsSync(path.join(d, 'am_thanh.json'))) { h.update(dauGiong(false)); if (/"ngon_ngu":\s*"en"/.test(readFileSync(path.join(d, 'am_thanh.json'), 'utf8'))) h.update(dauGiong(true)); }
  return h.digest('hex').slice(0, 24);
}

/** Bản cảnh đang được vẽ thì không dọn: Claude viết chương sau có thể dựng nhiều bản trong lúc app vẽ chương này. Trả về hàm thôi giữ. */
const DANG_DUNG = /^dang_dung\.(\d+)\.\w+$/;
export function giuCanh(thuMuc) {
  const f = path.join(thuMuc, `dang_dung.${process.pid}.${randomBytes(3).toString('hex')}`); try { writeFileSync(f, ''); } catch { /* không đánh dấu được thì vẫn vẽ */ }
  return () => { try { rmSync(f, { force: true }); } catch { /* Windows đang giữ: app thoát là hết hiệu lực */ } };
}
const dangDung = (d) => { try { return readdirSync(d).some((t) => { const m = DANG_DUNG.exec(t); if (!m || Date.now() - statSync(path.join(d, t)).mtimeMs > 24 * 3600e3) return false; try { process.kill(+m[1], 0); return true; } catch (e) { return e.code === 'EPERM'; } }); } catch { return false; } };

function don(giu, KHO) {
  const ds = readdirSync(KHO).map((t) => { const f = path.join(KHO, t); try { return { t, f, luc: statSync(f).mtimeMs }; } catch { return null; } }).filter(Boolean).sort((a, b) => b.luc - a.luc);
  let n = 0;
  for (const x of ds) if (x.t.endsWith('.dang') ? Date.now() - x.luc > 3600e3 : x.t !== giu && !dangDung(x.f) && ++n >= GIU) try { rmSync(x.f, { recursive: true, force: true }); } catch { /* đang bị giữ: lần sau dọn */ }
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

/** Trả về { thuMuc, tieng, nhac, nhacAm, amKho (mã âm trong kho có trong phim), amQuen, coSan }. chayPy(lệnh, tham số, tùy chọn) để người gọi giữ được tiến trình mà hủy. */
export async function chuanBiCanh({ canh, dai, rong, cao, bao, kho: KHO = KHO_PHIM, chayPy = (...t) => chay(...t).xong }) {
  // Bộ chuyển cảnh bỏ vật nhỏ hơn một điểm ảnh, nên mọi cỡ tới 1080p cùng tỉ lệ khung dùng chung một bản chuyển cho 1080p.
  const ngan = Math.min(rong, cao); if (ngan < 1080) { rong = Math.round((rong * 1080) / ngan); cao = Math.round((cao * 1080) / ngan); }
  const khoa = khoaCanh(canh, dai, cao, rong), chinh = path.join(KHO, khoa); let dich = chinh;
  const doc = (coSan) => { const n = new Date(); utimesSync(dich, n, n); don(path.basename(dich), KHO); const t = JSON.parse(readFileSync(path.join(dich, 'them.json'), 'utf8')); 
    // Tiếng nằm sẵn trong bản cất này. Cảnh cất từ bản app cũ chưa có thì lấy trong thư mục việc hiện tại.
    const tieng = t.tieng.map(([g, f, ...q]) => { const ten = path.basename(f.replace(/\\/g, '/')); return [g, [path.join(dich, ten), path.join(path.dirname(canh), ten)].find((o) => existsSync(o)) ?? f, ...q]; });
    const kh = path.join(dich, 'ke_hoach.json'); if (existsSync(kh)) copyFileSync(kh, path.join(path.dirname(canh), 'ke_hoach.json')); // chương của phim dài: tiếng trộn sau, từ đúng kế hoạch của bản cảnh này
    return { thuMuc: dich, tieng, nhac: t.nhac, nhacAm: t.nhac_am ?? [], amKho: t.am_kho, amQuen: t.am_quen ?? null, phanCanh: t.phan_canh ?? null, gioThat: t.gio_that ?? [], coSan }; };
  if (du(dich) && duGiong(dich, path.dirname(canh))) return doc(true);
  const tam = `${dich}.${randomBytes(4).toString('hex')}.dang`; mkdirSync(tam, { recursive: true });
  try {
    const [kq, dong] = docBao(bao);
    const r = await chayPy(pythonMoiTruong(), [path.join(APP, 'chay_canh.py'), 'nhanh', canh, String(rong), String(cao), String(dai), tam], { cwd: path.dirname(canh), env: envDung(), dong, hanGiay: 2400 });
    if (r.ma !== 0) throw Object.assign(new Error(kq.loi ?? (r.hetGio ? 'dựng cảnh quá 40 phút' : r.loi ?? r.duoi.slice(-3).join(' '))), { taiCanh: kq.taiCanh });
    if (!du(tam)) throw new Error('bộ dựng hình không ghi đủ tệp cảnh');
    // Cất tiếng cùng cảnh: tieng_phim.wav cạnh canh.py bị ghi đè ở lần dựng sau, và mất khi phim gốc bị xóa.
    const them = path.join(tam, 'them.json'), t = JSON.parse(readFileSync(them, 'utf8'));
    for (const [i, x] of t.tieng.entries()) { const [g, f] = x, ten = `tieng_${i + 1}${path.extname(f)}`; await chepTep(path.resolve(path.dirname(canh), f), path.join(tam, ten)); t.tieng[i] = [g, ten]; }
    writeFileSync(them, JSON.stringify(t));
    // Máy trục trặc nên thiếu tiếng: vẫn dùng cho lần này, nhưng cất dưới tên riêng để lần sau dựng lại chứ không lấy bản câm.
    if (t.thieu_tieng) dich = path.join(KHO, `${khoa}.thieu.${randomBytes(4).toString('hex')}`);
    // Một lần xem thử chạy song song có thể vừa dựng xong đúng cảnh này: giữ bản đó, có thể đang được đọc.
    if (!du(dich)) { rmSync(dich, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); await doiTen(tam, dich); }
  } finally { rmSync(tam, { recursive: true, force: true }); }
  return doc(false);
}
