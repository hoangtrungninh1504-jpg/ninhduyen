// NTVRenderVideoGame.bat gọi tệp này: khởi động máy chủ chạy ẩn, chờ cửa sổ app hiện ra rồi thoát, nên cửa sổ đen tự đóng.
// Thoát 0: app đã mở. 1: có lỗi lạ. 2: đã nói rõ việc cần làm.
import { spawn } from 'node:child_process';
import { closeSync, mkdirSync, openSync, readFileSync, realpathSync, renameSync, statSync, writeSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const APP = path.dirname(fileURLToPath(import.meta.url)), PHIM3D = path.dirname(APP);
const that = (f) => { try { return realpathSync.native(f); } catch { return path.resolve(f); } };
export const chuMo = (ten) => readFileSync(path.join(APP, 'chu_mo', `${ten}.txt`), 'utf8');
/** WinRAR, 7-Zip mở thẳng từ tệp nén thì bung cả gói vào thư mục tạm và xóa đi khi đóng. */
export const trongThuMucTam = (d, tam = tmpdir()) => { const r = path.relative(that(tam), that(d)); return r !== '' && !r.startsWith('..') && !path.isAbsolute(r); };

async function mo() {
  if (trongThuMucTam(PHIM3D) && !process.env.NTV_CHO_THU_MUC_TAM) { console.log(chuMo('giai_nen')); return 2; }
  const kho = process.env.NTV_MOI_TRUONG || path.join(PHIM3D, '.moi_truong'), nk = path.join(kho, 'app.log');
  let f;
  try { mkdirSync(kho, { recursive: true }); try { if (statSync(nk).size > 2e6) renameSync(nk, `${nk}.cu`); } catch { /* chưa có, hoặc app đang ghi */ } f = openSync(nk, 'a'); writeSync(f, `\n--- Mở app ${new Date().toLocaleString('vi-VN')}\n`); } catch (e) {
    console.log(`\n  App không ghi được vào thư mục ${PHIM3D}\n\n  Cách sửa: chép cả thư mục app sang nơi khác, ví dụ D:\\NTV, rồi mở lại.\n  Chi tiết: ${e.message}\n`); return 2;
  }
  console.log('\n  Đang mở NTV Render Video Game, chờ một chút.\n  Cửa sổ này sẽ tự đóng khi app mở xong.\n');
  const con = spawn(process.execPath, [path.join(APP, 'server.mjs')], { cwd: PHIM3D, env: { ...process.env, NTV_AN: '1' }, detached: true, windowsHide: true, stdio: ['ignore', f, f, 'ipc'] });
  closeSync(f);
  const kq = await new Promise((xong) => {
    con.on('message', (m) => { if (m?.cua_so !== undefined) xong(m); });
    con.once('error', (e) => xong({ loi: e.message })).once('exit', (ma) => xong({ loi: `Máy chủ của app dừng ngay khi mở, mã ${ma}.` }));
  });
  if (kq.loi) { let duoi = ''; try { duoi = readFileSync(nk, 'utf8').trim().split('\n').slice(-12).join('\n'); } catch { /* chưa có nhật ký */ } console.log(`  ${kq.loi}\n\n${duoi}`); return 1; }
  if (con.connected) con.disconnect(); con.unref();
  if (kq.cua_so) return 0;
  console.log(`  App đang chạy nhưng không tự mở được trình duyệt.\n  Hãy mở Edge hoặc Chrome, gõ vào ô địa chỉ:  ${kq.u}\n`);
  return 2;
}

/** Tệp này được chạy thẳng, không phải được nhập. So đường dẫn thật ở cả hai phía: thư mục có thể là liên kết hoặc tên ngắn kiểu RUNNER~1. */
export const chayThang = (url) => !!process.argv[1] && that(fileURLToPath(url)) === that(process.argv[1]);

if (chayThang(import.meta.url)) process.exit(await mo());
