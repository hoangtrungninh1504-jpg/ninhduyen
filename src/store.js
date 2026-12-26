import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';

/** Kho cộng dồn theo quốc gia: quảng cáo đã thấy và các lát tìm kiếm đã quét, để lần sau chạy tiếp. */
export async function openStore(country, dir = 'data') {
  const file = `${dir}/kho-${country}.json`;
  let data = { ads: {}, slices: {} };
  try { data = JSON.parse(await readFile(file, 'utf8')); } catch (e) { if (e.code !== 'ENOENT') throw e; }
  return {
    ...data,
    add(ads, now = new Date().toISOString()) {
      let fresh = 0;
      for (const a of ads) {
        if (!data.ads[a.id]) fresh++;
        data.ads[a.id] = { ...a, firstSeen: data.ads[a.id]?.firstSeen ?? now, lastSeen: now };
      }
      return fresh;
    },
    async save() {
      await mkdir(dir, { recursive: true });
      await writeFile(`${file}.tmp`, JSON.stringify(data));
      await rename(`${file}.tmp`, file); // tránh hỏng kho khi tắt app giữa chừng
    },
  };
}
