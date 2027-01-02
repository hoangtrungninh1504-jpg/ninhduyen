// Máy ngủ rồi dậy giữa chừng: giờ hệ thống nhảy vọt nhưng app không tự tắt, không báo quá hạn, gọi lại Claude khi đứt mạng.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { gioThuc, henThuc, lanNgu, quaNgu } from '../gio_thuc.mjs';
import { DemCuaSo, canhVang } from '../cua_so.mjs';
import { chay } from '../tien_trinh.mjs';
import { dutNgang } from '../claude.mjs';

const that = Date.now, ngu = (ms) => new Promise((r) => { setTimeout(r, ms); }), may = (giay) => { const cu = Date.now; Date.now = () => cu() + giay * 1000; };
test.afterEach(() => { Date.now = that; gioThuc(); });

test('đồng hồ máy thức: ngủ tám tiếng thì giờ vẫn đứng, hẹn giờ không nổ oan nhưng vẫn nổ đúng lúc', async () => {
  const a = gioThuc(), n = lanNgu(); let no = 0; henThuc(() => no++, 400); await ngu(50); may(8 * 3600); await ngu(120);
  assert.ok(gioThuc() - a < 3000); assert.equal(lanNgu(), n + 1); assert.equal(no, 0, 'vừa dậy chưa tới giờ'); await ngu(600); assert.equal(no, 1);
  const h = henThuc(() => no++, 60); clearTimeout(h); await ngu(150); assert.equal(no, 1, 'thôi chờ');
});

test('máy ngủ dậy: app mất luồng cửa sổ trong chốc lát thì không tự tắt; vắng thật thì vẫn tắt', async () => {
  const dem = new DemCuaSo(); dem.tungCo = true; let tat = 0; const bo = canhVang({ dem, ban: () => false, tat: () => tat++, cho: 500, nhip: 20 });
  await ngu(60); may(8 * 3600); await ngu(200); assert.equal(tat, 0, 'ngủ dậy là tắt app'); await ngu(700); assert.equal(tat, 1, 'không ai dùng thì phải tắt'); bo(); clearInterval(dem.tim);
});

test('tiến trình con đang chạy mà máy ngủ: không tính giờ ngủ vào hạn', async () => {
  for (const tc of [{}, { tamDung: () => false }]) {
    const t = chay(process.execPath, ['-e', 'setTimeout(() => console.log("xong"), 900)'], { hanGiay: 20, ...tc }); await ngu(200); may(3600); const r = await t.xong; assert.equal(r.hetGio, false); assert.equal(r.ma, 0); Date.now = that; gioThuc();
  }
  const r = await chay(process.execPath, ['-e', 'setTimeout(() => {}, 20000)'], { hanGiay: .4 }).xong; assert.equal(r.hetGio, true, 'treo thật thì vẫn phải dừng');
});

test('Claude đứt mạng vì máy ngủ thì gọi lại; đứt mạng thường, hết lượt, chưa đăng nhập thì báo ngay', async () => {
  const kq = (chu, ma = 1) => ({ kq: { loi: ma !== 0, chu }, r: { ma, duoi: [] } }), cho = 5; let n = 0;
  const r = await quaNgu(async () => { if (!n++) { may(3600); return kq('fetch failed'); } return kq('ok', 0); }, dutNgang, { cho }); assert.equal(n, 2); assert.equal(r.kq.chu, 'ok');
  n = 0; await quaNgu(async () => { n++; return kq('fetch failed'); }, dutNgang, { cho }); assert.equal(n, 1, 'không ngủ thì không gọi lại');
  for (const chu of ['usage limit reached', 'Not logged in']) { n = 0; await quaNgu(async () => { n++; may(3600); return kq(chu); }, dutNgang, { cho }); assert.equal(n, 1, chu); }
  n = 0; await quaNgu(async () => { n++; may(3600); return kq('fetch failed'); }, dutNgang, { cho }); assert.equal(n, 4, 'không gọi mãi');
  n = 0; await quaNgu(async () => { n++; may(3600); return kq('fetch failed'); }, dutNgang, { cho, dung: () => true }); assert.equal(n, 1, 'người dùng đã hủy');
});

test('laptop ngủ theo màn hình thì xin giữ cả màn hình; máy khác thì để màn hình tắt', () => {
  const f = fileURLToPath(new URL('../giu_thuc.py', import.meta.url)), py = process.env.NTV_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
  const r = spawnSync(py, ['-c', `import runpy; m = runpy.run_path(${JSON.stringify(f)}); print(hex(m['co'](True)), hex(m['co'](False)))`], { encoding: 'utf8' }); assert.equal(r.stdout.trim(), '0x80000003 0x80000001', r.stderr);
});
