import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { metaAds } from './sources/metaAds.js';
import { tiki } from './sources/tiki.js';
import { analyze } from './analyze.js';
import { renderReport } from './report.js';

export async function run({ keywords, country = 'VN', minPrice = 0, max, log = console.log }) {
  const browser = await chromium.launch({ headless: process.env.HIEN_TRINH_DUYET !== '1' });
  try {
    const safe = (p, empty) => p.catch((e) => { log(`Lỗi: ${e.message.split('\n')[0]}`); return { status: 'error', ...empty }; });
    // Hai trang khác nhau nên chạy song song được; trong mỗi trang vẫn gọi tuần tự, có nghỉ.
    const [m, t] = await Promise.all([
      safe(metaAds(browser, { keywords, country, max, log }), { searches: [], ads: [] }),
      safe(tiki(browser, { keywords, country, log }), { products: [] }),
    ]);
    const report = analyze({ keywords, country, minPrice, meta: m, tiki: t });
    const id = new Date().toISOString().replace(/\D/g, '').slice(0, 17);
    await mkdir('data', { recursive: true });
    await writeFile(`data/${id}.json`, JSON.stringify(report, null, 2));
    await writeFile(`data/${id}.html`, renderReport(report));
    return { id, report };
  } finally {
    await browser.close();
  }
}
