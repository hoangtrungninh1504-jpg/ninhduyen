// Trình duyệt giả: đọc địa chỉ ở tham số cuối, làm như trang web3d rồi nằm chờ bị tắt. NTV_GIA chọn cách hỏng; mat_card và sap chỉ hỏng một lần, đánh dấu bằng tệp NTV_GIA_CO.
import { appendFileSync, existsSync, writeFileSync } from 'node:fs';
const url = new URL(process.argv.at(-1)), kieu = process.env.NTV_GIA ?? '', ma = url.searchParams.get('viec'), hoSo = process.argv.find((a) => a.startsWith('--user-data-dir=')).slice(16);
if (process.env.NTV_GIA_LOG) appendFileSync(process.env.NTV_GIA_LOG, `${JSON.stringify({ ts: process.argv.slice(2), pid: process.pid, coHoSo: existsSync(hoSo) })}\n`);
if (kieu === 'chet') { console.error('thiếu thư viện'); process.exit(7); }
setInterval(() => {}, 1000);
if (kieu === 'im') await new Promise(() => {});
const goi = (d, than, them = {}) => fetch(new URL(d, url), { method: than === undefined ? 'GET' : 'POST', body: than, headers: { 'x-viec': ma, ...them } });
const danhDau = () => { try { writeFileSync(process.env.NTV_GIA_CO, '', { flag: 'wx' }); return true; } catch { return false; } }; // nhiều trình duyệt cùng chạy: chỉ một cái được hỏng
const json = (d, x) => goi(d, JSON.stringify(x), { 'content-type': 'application/json' });
const trang = await (await fetch(url)).text();
if (!trang.includes('_giup.js')) await json('/loi', { loi: 'thiếu mã giúp' });
if (kieu === 'trang_sap') { const c = new AbortController(); fetch(new URL('/giu', url), { headers: { 'x-viec': ma }, signal: c.signal }).catch(() => {}); setTimeout(() => c.abort(), 200); await new Promise(() => {}); }
if (kieu === 'khong_webgl') { await json('/loi', { loi: 'Trình duyệt không mở được WebGL2', card: true }); await new Promise(() => {}); }
await json('/may', { may: process.argv.includes('--use-angle=swiftshader') ? 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)' : 'ANGLE (AMD, AMD Radeon 780M Graphics (0x000015BF) Direct3D11 vs_5_0 ps_5_0, D3D11)' });
const cpu = process.argv.includes('--use-angle=swiftshader');
if (kieu === 'het_nho' && url.searchParams.get('nhe') !== '1') { await json('/loi', { loi: 'Card đồ họa hết bộ nhớ khi nạp cảnh.' }); await new Promise(() => {}); }
if (kieu === 'card_hong' && !cpu) { await json('/loi', { loi: 'Card đồ họa ngắt giữa chừng', mat: true }); await new Promise(() => {}); }
const c = await goi('/canh.json').then((r) => r.json(), () => null);
if (c && url.searchParams.get('phim') === '1') { const p = await (await goi('/phim.json')).json(); Object.assign(c, { khung: p.khung, rong: p.rong, cao: p.cao }); for (const d of p.doan.slice(1)) await (await goi(`/${d}/canh.bin`)).arrayBuffer(); }
if (kieu === 'nhip') for (let i = 0; i < 12; i++) { await goi('/nhip', ''); await new Promise((r) => setTimeout(r, 200)); } // lâu chưa có khung nhưng vẫn báo còn sống
if (c?.khung) {
  await (await goi('/canh.bin')).arrayBuffer();
  const khung = (i) => { const b = Buffer.alloc(c.rong * c.cao * 4, 255); for (let y = 0; y < c.cao; y++) for (let x = 0; x < c.rong; x++) { const o = (y * c.rong + x) * 4, duoi = y < c.cao / 2; b[o] = Math.round(((i) * 255) / 48); b[o + 1] = duoi ? 0 : 200; b[o + 2] = duoi ? 200 : 0; } return b; };
  const ds = url.searchParams.get('ds')?.split(',').map(Number); if (ds) for (const [n, k] of ds.entries()) {
    if (kieu === 'dung' && n >= 4) await new Promise(() => {});
    if (kieu === 'sap' && n === 3 && danhDau()) { goi(`/khung/${k}`, new ReadableStream({ start(c) { c.enqueue(new Uint8Array(100)); } }), {}).catch(() => {}); setTimeout(() => process.exit(9), 50); await new Promise(() => {}); }
    if (kieu === 'sap_mai' && n === 3) process.exit(9);
    if (kieu === 'sap_lech' && ds.length < 12 && k % 4 === 0) process.exit(9); // cái đầu mở lại thì sập ngay, ba cái kia mở lại thì chạy tiếp
    if (kieu === 'sap_lech' && n === 3) { if (k % 4) { process.on('SIGTERM', () => setTimeout(() => process.exit(9), +process.env.NTV_GIA_LECH)); await json('/loi', { loi: 'Card đồ họa ngắt giữa chừng', mat: true }); await new Promise(() => {}); } process.exit(9); } // cái đầu sập, ba cái kia lỗi cùng lúc nhưng tắt chậm
    if (kieu === 'cham') await new Promise((r) => setTimeout(r, 100));
    await goi(`/khung/${k}`, khung(k), { 'x-lat': '1' });
  } // bảng phân cảnh: chỉ vài khung
  // Gửi lệch thứ tự từng cặp như ba khung gửi cùng lúc.
  const tu = +(url.searchParams.get('tu') ?? 0), den = +(url.searchParams.get('den') ?? c.khung);
  for (let i = ds ? den : tu; i < den; i += 2) {
    if (kieu === 'loi_trang' && i >= 4) { await json('/loi', { loi: 'TypeError: hỏng' }); break; }
    if (kieu === 'ngan' && i >= 4) { await goi(`/khung/${i}`, Buffer.alloc(100), { 'x-lat': '1' }); break; }
    if (kieu === 'dung_som' && i >= 4) { await json('/xong', {}); break; }
    if (['mat_card', 'sap'].includes(kieu) && i >= 4 && !existsSync(process.env.NTV_GIA_CO)) {
      writeFileSync(process.env.NTV_GIA_CO, '');
      if (kieu === 'mat_card') { await json('/loi', { loi: 'Card đồ họa ngắt giữa chừng', mat: true }); break; }
      goi(`/khung/${i}`, new ReadableStream({ start(c) { c.enqueue(new Uint8Array(100)); } }), {}).catch(() => {}); setTimeout(() => process.exit(9), 50); await new Promise(() => {});
    }
    if (kieu === 'dung' && i >= 4) await new Promise(() => {});
    if (kieu === 'cham') await new Promise((r) => setTimeout(r, 100));
    await Promise.all([i + 1, i].filter((k) => k < den).map((k) => goi(`/khung/${k}`, khung(k), { 'x-lat': '1' }).then((r) => { if (r.status !== 204) throw new Error(`khung ${k}: ${r.status}`); }))).catch((e) => console.error(e.message));
  }
  await json('/xong', {}).catch(() => {});
}
