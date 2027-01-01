// Claude giả cho bản đầu: viết cảnh, gọi lệnh xem thử thật, rồi để yên (GIU), sửa sau khi bản đầu xem được (DOI), sửa ngay (DOI_NGAY) hoặc hỏng giữa chừng (HONG).
import { existsSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ts = process.argv.slice(2), T = path.dirname(fileURLToPath(import.meta.url)), ra = (x) => process.stdout.write(`${JSON.stringify(x)}\n`);
if (ts.includes('--version')) { console.log('2.1.358 (Claude Code)'); process.exit(0); }
if (ts.includes('--help')) { console.log('  --allowedTools <x>\n  --output-format <x>\n  --permission-mode <mode> "dontAsk"\n  --model <m>\n  --resume <x>\n  --tools <x>\n'); process.exit(0); }
let p = ''; for await (const c of process.stdin) p += c;
const id = /Mã việc: (\S+)/.exec(p)[1], d = path.join(process.env.NTV_DU_AN, id), canh = path.join(d, 'canh.py'), ke = p.split('<cau_chuyen>')[1], co = (t) => new RegExp(`\\b${t}\\b`).test(ke);
const VO = process.platform === 'win32' || process.env.NTV_THU_VO ? ['--import', new URL('./ci/vo_mjs.mjs', import.meta.url).href] : []; // Windows không chạy thẳng python giả, trình duyệt giả (.mjs)
const xem = () => spawnSync(process.execPath, [...VO, path.join(T, '..', 'xem_thu.mjs'), id, '0.5'], { stdio: 'ignore', env: process.env });
ra({ type: 'system', subtype: 'init', session_id: '11111111-2222-4333-8444-555555555555', model: 'claude-gia' });
const du = co('THIEU') ? '# ĐỦ: hổ = ho; 3 chiếc xe = gio, ben_ut' : '# ĐỦ: hổ = ho', than = (x) => `# ${id} ${x}\n${du}\nx = 'ho', 'gio', 'ben_ut', 'mau_pho_tet'\n`;
writeFileSync(canh, than('')); xem();
if (co('DOI')) { for (let i = 0; i < 400 && !existsSync(path.join(d, 'ban_dau.mp4')); i++) await new Promise((r) => setTimeout(r, 50)); await new Promise((r) => setTimeout(r, 300)); }
if (co('DOI') || co('DOI_NGAY')) { writeFileSync(canh, than('bản chỉnh')); xem(); }
if (co('LAU')) await new Promise((r) => setTimeout(r, 30000));
if (co('CANH_HU')) { for (let i = 0; i < 400 && !existsSync(path.join(d, 'ban_dau.mp4')); i++) await new Promise((r) => setTimeout(r, 50)); writeFileSync(canh, `# LOI ${Math.random()}\n`); }
if (co('GIU')) await new Promise((r) => setTimeout(r, 900));
if (co('HONG')) { for (let i = 0; i < 400 && !existsSync(path.join(d, 'ban_dau.mp4')); i++) await new Promise((r) => setTimeout(r, 50)); await new Promise((r) => setTimeout(r, 300)); ra({ type: 'result', subtype: 'success', is_error: true, result: "You've hit your usage limit" }); process.exit(1); }
ra({ type: 'result', subtype: 'success', is_error: false, result: 'Hổ chạy qua phố.', session_id: '11111111-2222-4333-8444-555555555555' });
