// Đo thật từ lúc bấm Làm phim tới lúc xem được, bằng Claude thật và đúng hàng đợi của app. Mỗi lần một phim, máy phải đang rảnh.
//   node app/test/ci/do_toc_do.mjs <nhãn> <số lời kể 0..2> <thư mục kết quả> [thư mục phim3d khác, để đo bản cũ]
// Ghi <nhãn>_<số>_<giờ>.json (số đo từng chặng), .jsonl (luồng của Claude kèm giờ), và chép phim, bản xem trước, canh.py cạnh đó.
// Chính tệp này cũng đứng thay lệnh claude: gọi claude thật rồi chép luồng kèm dấu giờ.
import { spawn } from 'node:child_process';
import { appendFileSync, copyFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const TEP = fileURLToPath(import.meta.url);
/** Ba lời kể cố định: nhiều xe và thú rượt đuổi; người và con vật có tay chân; hai nhân vật, tình cảm. */
export const KE = [
  'Hổ và gấu nâu đuổi theo 3 chiếc xe: xe buýt màu xanh dương, xe cứu hỏa màu đỏ và xe đua màu vàng trên phố. Cuối cùng hóa ra hổ chỉ muốn trả lại chiếc mũ xe buýt đánh rơi.',
  'Bé gái và chú chó con chơi bóng trên bãi biển. Sóng cuốn mất quả bóng, một chú rùa biển mang bóng trả lại, cả ba cùng nhảy múa vui vẻ.',
  'Đêm Trung thu, đom đóm nhỏ bị lạc giữa rừng, sợ bóng tối. Bác xe buýt già đi ngang, bật đèn soi đường đưa đom đóm về nhà dưới ánh trăng.',
];

if (process.env.NTV_DO_LOG && process.env.NTV_DO_CLAUDE) {
  const ts = process.argv.slice(2), ghi = ts.includes('-p'), viet = (x) => ghi && appendFileSync(process.env.NTV_DO_LOG, `${x}\n`), t = spawn(process.env.NTV_DO_CLAUDE, ts, { stdio: ['pipe', 'pipe', 'inherit'] }); let b = '';
  process.stdin.pipe(t.stdin); t.stdin.on('error', () => {}); viet(JSON.stringify({ luc: Date.now(), mo: ts }));
  t.stdout.on('data', (d) => { process.stdout.write(d); b += d; for (let i; (i = b.indexOf('\n')) >= 0; b = b.slice(i + 1)) viet(`{"luc":${Date.now()},"e":${b.slice(0, i) || 'null'}}`); });
  for (const s of ['SIGTERM', 'SIGINT']) process.on(s, () => t.kill(s));
  t.on('close', (m) => { viet(JSON.stringify({ luc: Date.now(), het: m })); process.exitCode = m ?? 1; });
} else {
  const [nhan, so, ra, goc] = process.argv.slice(2), app = path.join(goc ? path.resolve(goc) : path.join(path.dirname(TEP), '..', '..', '..'), 'app');
  if (!/^[a-z0-9]+$/.test(nhan ?? '') || !KE[so] || !ra) { console.error('Dùng: node do_toc_do.mjs <nhãn> <0..2> <thư mục kết quả> [thư mục phim3d]'); process.exit(2); }
  const nap = (f) => import(pathToFileURL(path.join(app, f)).href), ma = `${nhan}_${so}_${Date.now().toString(36)}`, d = path.join(path.resolve(ra), ma); mkdirSync(path.dirname(d), { recursive: true });
  const c = (await nap('claude.mjs')).timClaude(); if (!c || c.truoc.length) { console.error('Cần lệnh claude chạy thẳng được.'); process.exit(2); }
  Object.assign(process.env, { NTV_CLAUDE: TEP, NTV_DO_CLAUDE: c.lenh, NTV_DO_LOG: `${d}.jsonl` });
  await (await nap('moi_truong.mjs')).mayNhanh(); // như app lúc mở: biết máy có card hay không trước khi người dùng bấm
  const h = new (await nap('viec.mjs')).HangDoi(), t0 = Date.now(), giay = () => +((Date.now() - t0) / 1000).toFixed(1), moc = []; let cu = '', dau = null;
  const v = h.tao({ prompt: KE[so], boi_canh: 'tu_chon', chat_luong: 'nhap', dai: 15, nhan_vat: [], loi_thoai: [], model: 'tu_dong', phu_de: true, am_thanh: { giong: true, tu_dong: true, chon: [] } });
  await new Promise((r) => { const k = setInterval(() => {
    const x = `${v.trang_thai}|${v.buoc}`; if (x.replace(/\d+/g, '') !== cu.replace(/\d+/g, '')) { moc.push([giay(), x]); cu = x; }
    if (dau === null && v.ban_dau?.luc) { dau = giay(); try { for (const [a, b] of [['ban_dau.mp4', '_dau.mp4'], ['ban_dau.py', '_dau.py']]) copyFileSync(h.d(v.id, a), d + b); } catch { /* vừa được thay */ } }
    if (['xong', 'loi', 'huy'].includes(v.trang_thai)) { clearInterval(k); r(); }
  }, 100); });
  const tong = giay(); for (const [a, b] of [['phim.mp4', '.mp4'], ['canh.py', '.py'], ['phan_canh.json', '_cu.json']]) if (existsSync(h.d(v.id, a))) copyFileSync(h.d(v.id, a), d + b);
  const kq = { ma, nhan, so: +so, id: v.id, trang_thai: v.trang_thai, loi: v.loi, xem_duoc_s: v.trang_thai === 'xong' ? dau ?? tong : dau, ban_dau_s: dau, xong_s: tong, viet_s: v.giay_viet, ve_s: v.giay_lam, hau_s: v.giay_hau, do_ve: v.do_ve, ghi_chu: v.ghi_chu, da_thay: v.da_thay, nhac_ve: v.nhac_ve, moc };
  writeFileSync(`${d}.json`, JSON.stringify(kq, null, 1)); console.log(JSON.stringify({ ...kq, moc: undefined })); process.exit(0);
}
