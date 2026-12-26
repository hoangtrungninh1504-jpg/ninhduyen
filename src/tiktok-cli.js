import { parseHandle } from './sources/tiktok.js';
import { runTiktok } from './run-tiktok.js';
// npm run tiktok -- "từ khóa 1, từ khóa 2" "@kenh1, @kenh2" 100
const [kw, ch = '', limit = '100'] = process.argv.slice(2);
if (!kw) { console.error('Cách dùng: npm run tiktok -- "từ khóa 1, từ khóa 2" "@kenh1, @kenh2" [số video mỗi kênh]'); process.exit(1); }
const signal = { stop: false };
process.on('SIGINT', () => { if (signal.stop) process.exit(130); signal.stop = true; });
const split = (s) => s.split(',').map((x) => x.trim()).filter(Boolean);
const r = await runTiktok({ keywords: split(kw), channels: split(ch).map(parseHandle).filter(Boolean), limit: Math.max(1, Math.min(1000, Number(limit) || 100)), signal }).catch((e) => { console.error(`Không quét được: ${e.message}`); process.exit(1); });
console.log(`${r.videos.length}/${r.read} video đúng sản phẩm từ ${r.channels.filter((c) => c.relevant).length} kênh.${r.stopped ? ` Dừng vì: ${r.stopped}.` : ''}`);
