import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';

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

/** Chỉ cho một lượt quét chạy cùng lúc: hai lượt sẽ ghi đè kho của nhau và gọi Facebook gấp đôi. Trả về hàm mở khóa. */
export async function lockScan(dir = 'data', name = 'dang-quet') {
  const file = `${dir}/${name}.lock`;
  await mkdir(dir, { recursive: true });
  for (let i = 0; i < 2; i++) {
    try {
      await writeFile(file, String(process.pid), { flag: 'wx' });
      return () => rm(file, { force: true });
    } catch (e) {
      if (e.code !== 'EEXIST') throw e;
      const pid = Number(await readFile(file, 'utf8').catch(() => 0));
      let alive = pid > 0;
      if (alive) try { process.kill(pid, 0); } catch (err) { alive = err.code === 'EPERM'; }
      if (alive) throw new Error('Đang có một lượt quét khác chạy. Hãy chờ nó xong hoặc dừng nó trước');
      await rm(file, { force: true }); // khóa còn sót từ lần tắt đột ngột
    }
  }
  throw new Error('Không khóa được lượt quét');
}
