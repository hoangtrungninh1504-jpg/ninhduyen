import { readFile, readdir, writeFile } from 'node:fs/promises';
import { openTiktokStore, scanTiktok, searchInBrowser } from './sources/tiktok.js';
import { lockScan, openStore } from './store.js';

/** Quét TikTok. useBrowser: mở cửa sổ để người dùng đăng nhập rồi tìm kênh theo từ khóa. */
export async function runTiktok({ keywords, channels, limit = 100, country = 'VN', useBrowser = false, signal, onProgress, log = console.log }) {
  const unlock = await lockScan('data', 'tiktok');
  try {
    const store = await openTiktokStore();
    const ads = Object.values((await openStore(country)).ads);
    let search = null;
    if (useBrowser) {
      const { chromium } = await import('playwright');
      search = (o) => searchInBrowser(chromium, o);
    }
    const result = await scanTiktok({ keywords, channels, ads, limit, store, search, signal, onProgress, log });
    // Lượt không đọc được gì thì giữ báo cáo cũ và nói rõ lý do.
    if (!result.read) throw new Error(result.stopped ?? result.channels.find((c) => c.error)?.error ?? result.searchError ?? 'chưa có kênh nào để quét, hãy nhập thêm kênh hoặc bật tìm kênh mới');
    const id = new Date().toISOString().replace(/\D/g, '').slice(0, 17);
    await writeFile(`data/tiktok-${id}.json`, JSON.stringify({ id, ...result }));
    return { id, ...result };
  } finally {
    await unlock();
  }
}

export async function latestTiktok() {
  const f = (await readdir('data').catch(() => [])).filter((x) => /^tiktok-\d{17}\.json$/.test(x)).sort().at(-1);
  return f ? JSON.parse(await readFile(`data/${f}`, 'utf8')) : null;
}
