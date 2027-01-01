// Bộ báo cáo thứ hai của lượt kiểm: đếm bài bị bỏ qua. Bài bỏ qua mà không có trong bo_qua_cho_phep.json thì cả job trượt,
// để một bài không lặng lẽ thôi chạy vì máy thiếu đồ.
import { readFileSync } from 'node:fs';
import path from 'node:path';

const CHO = JSON.parse(readFileSync(new URL('./bo_qua_cho_phep.json', import.meta.url), 'utf8'));
const he = process.platform === 'win32' ? 'windows' : 'linux', nhom = process.env.NTV_NHOM || '';
export const choPhep = (tep, ten, h = he, n = nhom) => CHO.find((c) => c.tep === tep && ten.startsWith(c.bai) && (!c.he || c.he === h) && (!c.nhom || c.nhom === n));
export default async function* boQua(nguon) {
  const ds = []; let chay = 0;
  for await (const { type, data } of nguon) {
    if (type !== 'test:pass' && type !== 'test:fail') continue;
    if (data.skip === undefined || data.skip === false) { chay++; continue; }
    ds.push({ tep: path.basename(data.file ?? ''), ten: data.name, vi: typeof data.skip === 'string' ? data.skip : '' });
  }
  const la = ds.filter((x) => !choPhep(x.tep, x.ten));
  yield `\nBỎ QUA ${ds.length} bài, chạy ${chay} (${he}${nhom ? `, ${nhom}` : ''})\n`;
  for (const x of ds) yield `  ${la.includes(x) ? 'KHÔNG CHO PHÉP' : 'được phép'} | ${x.tep} | ${x.ten} | ${x.vi}\n`;
  if (la.length) { yield `TRƯỢT: ${la.length} bài bỏ qua ngoài danh sách bo_qua_cho_phep.json\n`; process.exitCode = 1; }
}
