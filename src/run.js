import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright';
import { metaAds } from './sources/metaAds.js';
import { openStore } from './store.js';
import { analyze } from './analyze.js';
import { renderReport } from './report.js';

export async function run({ keywords, country = 'VN', minPrice = 0, max, minutes, log = console.log }) {
  const browser = await chromium.launch({ headless: process.env.HIEN_TRINH_DUYET !== '1' });
  try {
    const store = await openStore(country);
    const meta = await metaAds(browser, { keywords, country, max, minutes, store, log });
    const report = analyze({ keywords, country, minPrice, meta });
    const id = new Date().toISOString().replace(/\D/g, '').slice(0, 17);
    await mkdir('data', { recursive: true });
    await writeFile(`data/${id}.json`, JSON.stringify(report, null, 2));
    await writeFile(`data/${id}.html`, renderReport(report));
    return { id, report };
  } finally {
    await browser.close();
  }
}
