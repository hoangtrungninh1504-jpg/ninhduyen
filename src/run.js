import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { metaAds } from './sources/metaAds.js';
import { lockScan, openStore } from './store.js';
import { analyze } from './analyze.js';
import { renderReport, summary } from './report.js';

/** minutes = 0: không quét, chỉ tạo báo cáo từ dữ liệu đã lưu. */
export async function run({ keywords, country = 'VN', minPrice = 0, max, minutes = 20, signal, onProgress, log = console.log }) {
  const unlock = minutes > 0 ? await lockScan() : null;
  let browser = null;
  try {
    const store = await openStore(country);
    if (unlock) browser = await chromium.launchPersistentContext('data/facebook-trinh-duyet', { headless: process.env.HIEN_TRINH_DUYET !== '1', handleSIGINT: false, locale: 'vi-VN', viewport: { width: 1300, height: 1000 } });
    const meta = await metaAds(browser, { keywords, country, max, minutes, store, signal, onProgress, log });
    const report = analyze({ keywords, country, minPrice, meta });
    const id = new Date().toISOString().replace(/\D/g, '').slice(0, 17);
    await mkdir('data', { recursive: true });
    await writeFile(`data/${id}.json`, JSON.stringify(report, null, 2));
    await writeFile(`data/${id}.html`, renderReport(report));
    log(summary(report));
    return { id, report };
  } finally {
    await browser?.close();
    await unlock?.();
  }
}
