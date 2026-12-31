// Thu một khung hình thô thành ảnh PNG nhỏ cho màn Đang vẽ. Nén ở luồng phụ của Node nên không chặn việc rót khung vào ffmpeg.
import { promisify } from 'node:util';
import zlib from 'node:zlib';

const nen = promisify(zlib.deflate);
const BANG = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
const crc = (b) => { let c = ~0; for (const x of b) c = BANG[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };
const doan = (loai, than) => { const b = Buffer.alloc(than.length + 12); b.writeUInt32BE(than.length); b.write(loai, 4, 'latin1'); than.copy(b, 8); b.writeUInt32BE(crc(b.subarray(4, than.length + 8)), than.length + 8); return b; };

/** khuc: các khúc RGBA nối nhau thành đủ một khung; lat: dòng dưới cùng nằm trước; canh: cạnh dài của ảnh ra. */
export async function pngNho(khuc, rong, cao, lat, canh = 640) {
  const b = khuc.length === 1 ? khuc[0] : Buffer.concat(khuc), k = Math.max(1, Math.max(rong, cao) / canh), w = Math.round(rong / k), h = Math.round(cao / k);
  // Mỗi điểm ảnh ra lấy trung bình bốn điểm trong ô của nó: đủ mịn mà rẻ hơn nhiều so với cộng cả ô.
  const diem = (i, n, het) => Math.min(het - 1, Math.floor((i + n) * k)), cot = Array.from({ length: w }, (_, x) => [diem(x, .25, rong) * 4, diem(x, .75, rong) * 4]);
  const ra = Buffer.alloc(h * (w * 3 + 1)); let o = 0;
  for (let y = 0; y < h; y++) {
    const [d1, d2] = [.25, .75].map((n) => { const r = diem(y, n, cao); return (lat ? cao - 1 - r : r) * rong * 4; }); o++;
    for (let x = 0; x < w; x++) { const x1 = cot[x][0], x2 = cot[x][1]; for (let c = 0; c < 3; c++) ra[o++] = (b[d1 + x1 + c] + b[d1 + x2 + c] + b[d2 + x1 + c] + b[d2 + x2 + c] + 2) >> 2; }
  }
  const dau = Buffer.alloc(13); dau.writeUInt32BE(w); dau.writeUInt32BE(h, 4); dau[8] = 8; dau[9] = 2;
  return Buffer.concat([Buffer.from('\x89PNG\r\n\x1a\n', 'latin1'), doan('IHDR', dau), doan('IDAT', await nen(ra, { level: 1 })), doan('IEND', Buffer.alloc(0))]);
}
