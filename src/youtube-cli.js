import { runYoutube } from './run-youtube.js';
import { REGIONS } from './sources/youtube.js';
// npm run youtube -- "từ khóa 1, từ khóa 2" VN 7     (từ khóa để "" thì quét xu hướng, nước để ALL là toàn thế giới)
const [kw = '', place = 'ALL', days = '7'] = process.argv.slice(2), region = place.toUpperCase();
if (region !== 'ALL' && !REGIONS.includes(region)) { console.error('Cách dùng: npm run youtube -- "từ khóa 1, từ khóa 2" [mã nước hoặc ALL] [số ngày]'); process.exit(1); }
const signal = { stop: false };
process.on('SIGINT', () => { if (signal.stop) process.exit(130); signal.stop = true; });
const r = await runYoutube({ keywords: kw.split(',').map((s) => s.trim()).filter(Boolean).slice(0, 10), region, days: Math.max(1, Math.min(365, Number(days) || 7)), signal }).catch((e) => { console.error(`Không quét được: ${e.message}`); process.exit(1); });
console.log(`${r.read} video, ${r.channelsRead} kênh. Chủ đề mới nổi: ${r.topics.slice(0, 10).map((t) => t.phrase).join(', ') || 'chưa thấy'}.${r.stopped ? ` Dừng vì: ${r.stopped}.` : ''}`);
