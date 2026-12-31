import { readFile, writeFile } from 'node:fs/promises';
import { demoPage } from './app.js';
import { latestTiktok } from './run-tiktok.js';
import { youtubeState } from './run-youtube.js';
import { listReports, trimReport } from './reports.js';
// npm run dung-thu: đóng gói giao diện và báo cáo mới nhất thành một file mở được ngay.
const [item] = await listReports();
if (!item) { console.error('Chưa có báo cáo nào.'); process.exit(1); }
const report = trimReport(item.id, JSON.parse(await readFile(`data/${item.id}.json`, 'utf8')));
await writeFile('data/dung-thu-app.html', demoPage({ item, report, tiktok: await latestTiktok(), youtube: (await youtubeState()).result, html: await readFile(`data/${item.id}.html`, 'utf8') }));
console.log(`data/dung-thu-app.html, từ báo cáo ${item.id}`);
