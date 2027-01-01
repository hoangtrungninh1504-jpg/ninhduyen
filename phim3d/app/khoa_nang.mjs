// Khóa chung cho việc ăn nhiều bộ nhớ: vẽ phim, xưởng tạo nhân vật và bối cảnh, đọc mô hình 3D, ảnh xem thử của Claude.
// Mỗi việc cần 2 đến 3 GB. Máy từ 16 GB trở lên chạy cùng lúc được; máy ít hơn thì làm từng việc một, ai tới trước làm trước.
// Ảnh xem thử chạy ở tiến trình khác nên khóa là một tệp; bên giữ khóa chết ngang thì khóa tự hết hiệu lực.
import { mkdirSync, readFileSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import { totalmem } from 'node:os';
import path from 'node:path';
import { MOI_TRUONG } from './moi_truong.mjs';

const conSong = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
const ngu = (ms, th) => new Promise((r) => { const h = setTimeout(x, ms); function x() { clearTimeout(h); th?.removeEventListener('abort', x); r(); } th?.addEventListener('abort', x, { once: true }); });
export const cauCho = (ten) => `Đang chờ ${ten} xong. Máy này ít bộ nhớ nên app làm từng việc nặng một.`;

export class KhoaNang {
  constructor({ gb = Number(process.env.NTV_RAM_GB) || totalmem() / 2 ** 30, tep = path.join(MOI_TRUONG, 'viec_nang.json'), nhip = 400, cu = 120000 } = {}) { Object.assign(this, { gb, tep, nhip, cu }); this.hang = []; this.dang = null; process.once('exit', () => this.tha()); }
  /** Card tích hợp giữ riêng một hai GB nên máy 16 GB có khi chỉ báo chừng 14. */
  get chung() { return this.gb >= 13; }
  doc() { try { return JSON.parse(readFileSync(this.tep, 'utf8')); } catch { return null; } }
  chiem(x) {
    for (let i = 0; i < 2; i++) try {
      mkdirSync(path.dirname(this.tep), { recursive: true }); writeFileSync(this.tep, JSON.stringify({ pid: process.pid, viec: x.viec }), { flag: 'wx' }); this.dang = x;
      x.nhip = setInterval(() => { try { const n = new Date(); utimesSync(this.tep, n, n); } catch { /* tệp bị xóa: thôi */ } }, 15000); x.nhip.unref(); return true;
    } catch (e) {
      if (e.code !== 'EEXIST' && e.code !== 'EPERM') { console.error('Không đặt được khóa việc nặng:', e.message); return true; } // khóa hỏng thì vẫn phải làm được phim
      const d = this.doc(); let tuoi = 0; try { tuoi = Date.now() - statSync(this.tep).mtimeMs; } catch { /* vừa được thả */ }
      if (d ? conSong(d.pid) && d.pid !== process.pid && tuoi < this.cu : tuoi < 5000) return false;
      try { rmSync(this.tep, { force: true }); } catch { return false; }
    }
    return false;
  }
  tha(x = this.dang) { if (!x || this.dang !== x) return; clearInterval(x.nhip); this.dang = null; try { if (this.doc()?.pid === process.pid) rmSync(this.tep, { force: true }); } catch { /* Windows đang giữ: lần sau thấy khóa của chính mình thì gỡ */ } }
  /** Việc nào đang phải chờ và chờ gì, để trang web nói cho người dùng. */
  dsCho() { return this.hang.filter((x) => x.cho).map(({ loai, cho }) => ({ loai, cho })); }
  /** Chờ tới lượt rồi chạy f. khiCho(tên việc đang giữ) gọi lại đều trong lúc chờ. toiDa: chờ quá chừng này mili giây thì làm luôn. */
  async giu(viec, f, { loai, tinHieu, khiCho, toiDa = Infinity } = {}) {
    if (this.chung) return f();
    const x = { viec, loai, cho: null }, t0 = Date.now(); this.hang.push(x);
    try {
      for (;;) {
        if (tinHieu?.aborted) throw Object.assign(new Error('Đã dừng.'), { name: 'AbortError' });
        if (this.hang[0] === x && this.chiem(x) || Date.now() - t0 > toiDa) break;
        x.cho = this.dang?.viec ?? this.doc()?.viec ?? this.hang[0].viec; khiCho?.(x.cho); await ngu(this.nhip, tinHieu);
      }
      x.cho = null; return await f();
    } finally { this.hang.splice(this.hang.indexOf(x), 1); this.tha(x); }
  }
}
export const KHOA = new KhoaNang();
