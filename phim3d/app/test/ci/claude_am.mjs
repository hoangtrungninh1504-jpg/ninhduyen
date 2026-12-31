// Claude giả cho bước thử tiếng: đọc mã âm từ chính lời nhắc của app rồi viết canh_am.py, như Claude thật phải làm.
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ts = process.argv.slice(2), ra = (x) => process.stdout.write(`${JSON.stringify(x)}\n`);
if (ts.includes('--version')) { console.log('2.1.358 (Claude Code)'); process.exit(0); }
if (ts.includes('--help')) { console.log('  --allowedTools, --allowed-tools <tools...>\n  --output-format <format>\n  --permission-mode <mode> "dontAsk"\n  --restricted  x\n  --strict-mcp-config\n  --tools <tools...>\n  --model <model>\n'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c;
const viec = /Mã việc: (\S+)/.exec(p)[1], ma = /- "Kèn của bé" \([^\n]*?mã '(am_[a-z0-9]{6})'/.exec(p)?.[1], bat = /Giọng đọc: BẬT/.test(p) && /Tiếng tự động: BẬT/.test(p);
const loi = p.includes('<loi>') ? /<loi>([\s\S]*?)<\/loi>/.exec(p)[1] : !ma ? 'lời nhắc không ghi mã của "Kèn của bé"' : !bat ? 'lời nhắc không ghi giọng đọc và tiếng tự động đang bật' : null;
if (!loi) writeFileSync(path.join(process.env.NTV_DU_AN, viec, 'canh.py'), readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'canh_am.py'), 'utf8').replace("'AM_KHO'", `'${ma}'`));
ra({ type: 'result', subtype: 'success', is_error: !!loi, result: loi ?? 'Hổ và Lam Lam chào nhau.', session_id: '11111111-2222-4333-8444-555555555555' });
