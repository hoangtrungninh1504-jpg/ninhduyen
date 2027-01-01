// Claude giả cho bước thử gói nhẹ: viết canh_goi.py vào phim rồi tự xem thử một khung bằng lệnh của app, như Claude thật vẫn làm.
import { spawnSync } from 'node:child_process';
import { copyFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ts = process.argv.slice(2), ra = (x) => process.stdout.write(`${JSON.stringify(x)}\n`);
if (ts.includes('--version')) { console.log('2.1.358 (Claude Code)'); process.exit(0); }
if (ts.includes('--help')) { console.log('  --allowedTools, --allowed-tools <tools...>\n  --output-format <format>\n  --permission-mode <mode> "dontAsk"\n  --restricted  x\n  --strict-mcp-config\n  --tools <tools...>\n  --model <model>\n'); process.exit(0); }
if (ts[0] === 'auth') { console.log('{"loggedIn": true}'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c;
const viec = /Mã việc: (\S+)/.exec(p)[1];
copyFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'canh_goi.py'), path.join(process.cwd(), 'du_an', viec, 'canh.py'));
const r = spawnSync('node', ['app/xem_thu.mjs', viec, '2'], { encoding: 'utf8', timeout: 600000 }), loi = p.includes('<loi>') ? /<loi>([\s\S]*?)<\/loi>/.exec(p)[1] : r.status === 0 ? null : `xem_thu hỏng: ${r.error?.message ?? ''} ${r.stdout} ${r.stderr}`.slice(0, 1500);
ra({ type: 'result', subtype: 'success', is_error: !!loi, result: loi ?? 'Bé Na gặp Lam Lam trên phố Tết.', session_id: '11111111-2222-4333-8444-555555555555' });
