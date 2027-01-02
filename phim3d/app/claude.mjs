// Gọi Claude Code đã cài trên máy: tìm chương trình, dựng tham số, đọc luồng stream-json.
import { existsSync, readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import path from 'node:path';
import { hoi } from './tien_trinh.mjs';
import { SaiYeuCau } from './kho.mjs';
import { duongViec } from './ma_viec.mjs';

const docDuoc = (f) => { try { return readFileSync(f, 'utf8'); } catch { return ''; } };

/** npm trên Windows cài claude.cmd. Chạy .cmd phải qua cmd.exe, nơi ký tự lạ bị hiểu thành lệnh,
 *  nên app đọc tệp .cmd để lấy chương trình thật bên trong rồi chạy thẳng chương trình đó. */
export function giaiCmd(tepCmd, noiDung, node = process.execPath, co = existsSync) {
  const P = path.win32, goc = P.dirname(tepCmd), ung = [];
  for (const m of noiDung.matchAll(/%(?:~dp0|dp0%)\\?([^"%\r\n]+?\.(?:exe|c?js|mjs))(?=["\s]|$)/gi)) {
    if (!/(^|\\)node\.exe$/i.test(m[1])) ung.push(P.join(goc, m[1]));
  }
  const goi = P.join(goc, 'node_modules', '@anthropic-ai', 'claude-code');
  ung.push(P.join(goi, 'bin', 'claude.exe'), P.join(goi, 'cli.js'));
  const that = ung.find((f) => co(f));
  if (!that) return null;
  return /\.exe$/i.test(that) ? { lenh: that, truoc: [] } : { lenh: node, truoc: [that] };
}

/** Trả về { lenh, truoc } để spawn không cần shell, hoặc null nếu chưa cài. */
export function timClaude({ env = process.env, nen = process.platform, co = existsSync, doc = docDuoc, nha = homedir(), node = process.execPath } = {}) {
  if (env.NTV_CLAUDE) return /\.m?js$/.test(env.NTV_CLAUDE) ? { lenh: node, truoc: [env.NTV_CLAUDE] } : { lenh: env.NTV_CLAUDE, truoc: [] };
  const win = nen === 'win32', P = win ? path.win32 : path.posix;
  const bienPath = env.PATH ?? env.Path ?? '';
  const thuMuc = bienPath.split(P.delimiter).map((d) => d.replace(/^"|"$/g, '')).filter((d) => d && P.isAbsolute(d));
  thuMuc.push(P.join(nha, '.local', 'bin'), P.join(nha, '.claude', 'local'));
  if (win) { if (env.APPDATA) thuMuc.push(P.join(env.APPDATA, 'npm')); } else thuMuc.push('/usr/local/bin');
  for (const d of thuMuc) {
    if (!win) { const f = P.join(d, 'claude'); if (co(f)) return { lenh: f, truoc: [] }; continue; }
    const exe = P.join(d, 'claude.exe'), cmd = P.join(d, 'claude.cmd');
    if (co(exe)) return { lenh: exe, truoc: [] };
    if (co(cmd)) { const r = giaiCmd(cmd, doc(cmd), node, co); if (r) return r; }
  }
  return null;
}

/** Các cờ bản đang cài có. Không trả lời được thì báo lỗi để lần sau hỏi lại, không coi như bản cũ. */
export async function docHelp(c, { env, tinHieu } = {}) {
  const r = await hoi(c.lenh, [...c.truoc, '--help'], { env, tinHieu, hanGiay: 60 });
  if (r.ma !== 0 || !r.ra.trim()) { console.error('claude --help lỗi:', r.loi ?? r.duoi.slice(-3).join(' ')); throw new SaiYeuCau('Claude Code trên máy chưa trả lời. Chờ một lát rồi thử lại.'); }
  return r.ra;
}

const DOC = ['Read', 'Glob', 'Grep'];

/** Cấm đọc các phim khác trong du_an: Claude từng mở canh.py của phim cũ rồi chép sang phim mới.
 *  Lệnh cấm thắng lệnh cho phép, nên phải kê "mọi tên khác mã này" theo từng chữ; [^x] và dấu ! Claude Code không hiểu. */
const CHU = '0123456789abcdefghijklmnopqrstuvwxyz';
export function camPhimKhac(viec) {
  const goc = duongViec(viec).split('/')[0];
  return [...[...goc].map((c, i) => `Read(./du_an/${goc.slice(0, i)}[${CHU.replace(c, '')}]*/**)`),
    // Lệnh dò cả du_an hoặc cả thư mục app thì luật Read không lọc được kết quả, nên cấm hẳn. Nêu rõ thư mục của phim này thì vẫn chạy.
    ...['* du_an', '* du_an *', '* du_an/', '* du_an/ *', '* du_an/\\**', '* ./du_an', '* ./du_an/\\**', '* -r* .', '* -r* . *'].map((m) => `Bash(${m})`),
    ...['* du_an', '* du_an *', '* du_an\\\\**', '* du_an/\\**'].map((m) => `PowerShell(${m})`)];
}

/** help = kết quả `claude --help`: chỉ dùng cờ mà bản đang cài có. */
export function thamSoClaude(viec, { phien, help, model }) {
  if (!/^[a-z0-9]{6,40}$/.test(viec)) throw new Error('Mã việc không hợp lệ');
  if (phien && !/^[0-9a-f-]{36}$/i.test(phien)) phien = null;
  const co = (c) => new RegExp(`(^|\\s)${c}(?![\\w-])`, 'm').test(help);
  for (const c of ['--output-format', '--allowedTools', '--permission-mode']) if (!co(c)) throw new Error(`Bản Claude Code trên máy đã cũ (thiếu ${c}). Mở mục Cài đặt, bấm Cập nhật Claude Code (hoặc ở cửa sổ lệnh, gõ: claude update)`);
  const chon = /^claude-[a-z0-9-]{3,40}$/.test(model ?? '') ? model : null;
  if (chon && !co('--model')) throw new Error('Bản Claude Code trên máy đã cũ, chưa cho chọn model. Mở mục Cài đặt, bấm Cập nhật Claude Code (hoặc ở cửa sổ lệnh, gõ: claude update)');
  const xem = `node app/xem_thu.mjs ${viec} *`;
  return [
    '-p', '--output-format', 'stream-json', '--verbose',
    // dontAsk: việc nào không có trong danh sách cho phép thì tự từ chối, không treo chờ hỏi.
    '--permission-mode', /dontAsk/.test(help) ? 'dontAsk' : 'default',
    ...(co('--restricted') ? ['--restricted'] : []),
    ...(co('--strict-mcp-config') ? ['--strict-mcp-config'] : []),
    ...(co('--tools') ? ['--tools', [...DOC, 'Write', 'Edit', 'Bash', 'PowerShell'].join(',')] : []),
    '--allowedTools', 'Read(./**)', `Edit(./du_an/${duongViec(viec)}/canh.py)`, `Bash(${xem})`, `PowerShell(${xem})`,
    ...(co('--disallowedTools') ? ['--disallowedTools', ...camPhimKhac(viec)] : []),
    ...(chon ? ['--model', chon] : []),
    ...(phien ? ['--resume', phien] : []),
  ];
}

/** Chỉ hỏi và nhận chữ: không cho công cụ nào. */
export function thamSoGoiY({ help, model }) {
  const co = (c) => new RegExp(`(^|\\s)${c}(?![\\w-])`, 'm').test(help);
  if (!co('--output-format')) throw new SaiYeuCau('Bản Claude Code trên máy đã cũ. Mở mục Cài đặt, bấm Cập nhật Claude Code (hoặc ở cửa sổ lệnh, gõ: claude update)');
  const chon = /^claude-[a-z0-9-]{3,40}$/.test(model ?? '') && co('--model') ? model : null;
  return ['-p', '--output-format', 'stream-json', '--verbose', ...(co('--permission-mode') ? ['--permission-mode', /dontAsk/.test(help) ? 'dontAsk' : 'default'] : []),
    ...(co('--restricted') ? ['--restricted'] : []), ...(co('--strict-mcp-config') ? ['--strict-mcp-config'] : []), ...(co('--tools') ? ['--tools', ''] : []), ...(chon ? ['--model', chon] : [])];
}

/** Xem ảnh rồi trả lời bằng chữ: chỉ đọc được ảnh trong thư mục con anh/ của nơi đang chạy, không ghi, không chạy lệnh. */
export function thamSoXemAnh({ help, model }) {
  const ts = thamSoGoiY({ help, model }), co = (c) => new RegExp(`(^|\\s)${c}(?![\\w-])`, 'm').test(help);
  for (const c of ['--allowedTools', '--permission-mode', '--tools']) if (!co(c)) throw new SaiYeuCau(`Bản Claude Code trên máy đã cũ (thiếu ${c}). Mở mục Cài đặt, bấm Cập nhật Claude Code (hoặc ở cửa sổ lệnh, gõ: claude update)`);
  ts.splice(ts.indexOf('--tools'), 2, '--tools', 'Read', '--allowedTools', 'Read(./anh/**)'); return ts;
}

const ten = (p) => String(p ?? '').split(/[\\/]/).pop();

/** Đổi một sự kiện stream-json thành { phien, buoc, ketQua } dễ hiểu; bỏ qua thứ không cần. */
export function docSuKien(dong) {
  let e;
  try { e = JSON.parse(dong); } catch { return null; }
  if (!e || typeof e !== 'object') return null;
  if (e.type === 'system' && e.subtype === 'init') return { phien: e.session_id, model: typeof e.model === 'string' ? e.model.slice(0, 80) : undefined, buoc: 'Claude đã nhận yêu cầu' };
  // Claude Code tự thử lại tới mười lần, có khi mất vài phút: nói ra để người dùng không tưởng app treo.
  if (e.type === 'system' && e.subtype === 'api_retry') { const m = Number(e.error_status), lan = Number.isInteger(e.attempt) ? ` (lần ${e.attempt})` : ''; return { buoc: (m === 429 ? 'Claude đang giới hạn lượt gọi, chờ rồi gọi lại' : m >= 500 ? 'Máy chủ Claude đang bận, đang gọi lại' : m ? 'Chưa gọi được Claude, đang thử lại' : 'Chưa nối được tới Claude, đang thử lại. Kiểm tra mạng giúp app nhé') + lan, goiLai: true }; }
  if (e.type === 'result') return { phien: e.session_id, ketQua: { loi: !!e.is_error || e.subtype !== 'success', chu: String(e.result ?? e.errors?.join?.('; ') ?? e.subtype ?? '') } };
  if (e.type !== 'assistant' || e.parent_tool_use_id) return null;
  let buoc = null;
  for (const c of Array.isArray(e.message?.content) ? e.message.content : []) {
    if (c.type === 'thinking') buoc = 'Claude đang suy nghĩ về cảnh';
    if (c.type !== 'tool_use') continue;
    const f = ten(c.input?.file_path);
    if (c.name === 'Write') buoc = 'Claude đang viết cảnh';
    else if (c.name === 'Edit') buoc = 'Claude đang chỉnh cảnh';
    else if (/(^|[;&|]\s*)(timeout\s+\d+\s+)?node\s+\S*app[\\/]xem_thu\.mjs\s+[a-z0-9]{1,40}\s/.test(c.input?.command ?? '')) buoc = /\sdai\b/.test(c.input.command) ? 'Đang dựng ảnh xem thử của mọi cú máy' : 'Đang dựng một ảnh xem thử';
    else if (f === 'xem_thu.png' || f === 'xem_dai.png' || f === 'cuoi.jpg') buoc = 'Claude đang soi ảnh xem thử';
    else if (['HUONG_DAN_CLAUDE.md', 'DAO_DIEN.md', 'TRA_CUU.md', 'DIEN_VIEN.md'].includes(f)) buoc = 'Claude đang đọc hướng dẫn làm phim';
    else if (f === 'canh.py') buoc = 'Claude đang đọc lại cảnh';
    else if (/^(am_thanh\.py|tuy_chon_am\.json)$/.test(f)) buoc = 'Claude đang chọn âm thanh';
    else buoc = 'Claude đang xem kho nhân vật và bối cảnh';
  }
  return buoc ? { buoc } : null;
}

/** Những thứ trong lời kể mà app không có: Claude ghi ở cuối câu trả lời, mỗi thứ một dòng `THAY: thứ trong lời kể => thứ đã dùng` (hoặc `=> bỏ`).
 *  Thứ app có mà phim phải bớt: `BOT: thứ trong lời kể => phim đang có gì | lý do`.
 *  Trả về { chu: câu trả lời đã bỏ các dòng đó, thay: [{ goc, dung, bot, vi }] }; dung trống là đã bỏ. */
export function docThay(chu) {
  const thay = [], con = [], sach = (x) => x.replace(/[`*_"“”]/g, '').replace(/\s+/g, ' ').replace(/^[\s:.-]+|[\s.;]+$/g, '').slice(0, 80);
  for (const d of String(chu ?? '').split('\n')) {
    const m = /^[\s>*`_-]*(THAY|B[OỚ]T)[*`_]*\s*:\s*(.+?)\s*(?:=>|=&gt;|->|→)\s*(.*)$/u.exec(d);
    if (!m) { con.push(d); continue; }
    const bot = m[1] !== 'THAY', [lam, ...vi] = m[3].split('|'), goc = sach(m[2]), dung = sach(bot ? lam : m[3]), lyDo = bot ? sach(vi.join(' ')) : ''; if (!goc || thay.length >= 12 || thay.some((t) => t.goc.toLowerCase() === goc.toLowerCase())) continue;
    thay.push({ goc, dung: /^(bỏ|bỏ qua|không có|khong|bo)?$/iu.test(dung) ? '' : dung, ...(bot ? { bot: true } : {}), ...(lyDo ? { vi: lyDo } : {}) });
  }
  return { chu: con.join('\n').trim(), thay };
}

/* Việc hay bị kể quá trong câu trả lời, và dấu vết phải có trong canh.py nếu việc đó diễn thật. Hộp quà của app không mở nắp được nên không có dấu vết nào. */
const KE_QUA = [
  ['trao, tặng đồ', /(?:^|[^\p{L}])(?:trao|tặng)(?![\p{L}])(?!\s+đổi)/iu, /dua_nhan|do_vat\([^\n]*theo=/], ['mở quà', /(?:^|[^\p{L}])mở\s+(?:\p{L}+\s+){0,2}(?:quà|hộp(?!\s+số))(?![\p{L}])/iu, null],
  ['bắt tay', /bắt tay(?!\s+(?:vào|làm|ngay))/iu, /bat_tay|bắt tay/], ['khiêu vũ', /khiêu vũ/iu, /khieu_vu/], ['khoác vai', /khoác vai/iu, /khoac_vai/], ['đập tay', /đập tay/iu, /dap_tay/],
  ['pháo hoa', /pháo hoa/iu, /phao_hoa|pho_dem/],
];
/** Việc Claude kể trong câu trả lời mà canh.py không có lệnh nào làm. Chỉ xét những việc đối chiếu chắc được; câu có "không", "chưa", "muốn" là đang nói điều thiếu nên bỏ qua. */
export function keQua(chu, ma) {
  const lenh = String(ma ?? '').replace(/"""[\s\S]*?"""/g, '').replace(/^\s*#.*$/gm, '').replace(/\.noi\([^\n]*/g, ''), cau = String(chu ?? '').split(/[.!?;\n]+/).filter((c) => !/(?:^|[^\p{L}])(?:không|chưa|muốn|thay|bỏ)(?![\p{L}])/iu.test(c));
  return KE_QUA.filter(([, noi, co]) => cau.some((c) => noi.test(c)) && !(co && co.test(lenh))).map(([ten]) => ten);
}

export const khongCoModel = (chu) => /model/i.test(chu) && /not (exist|found|available|have access)|may not exist|unavailable|invalid model|no access/i.test(chu);

/** Loại lỗi khi gọi Claude, để trang chọn đúng nút giúp người dùng: dang_nhap | het_luot | model | mang | dung. */
export function maLoi(chu) {
  if (/not logged in|\/login|authenticat|invalid api key|401|oauth/i.test(chu)) return 'dang_nhap';
  if (/usage limit|limit reached|rate.?limit|hit your .*limit|429|quota/i.test(chu)) return 'het_luot';
  if (khongCoModel(chu)) return 'model';
  return /overloaded|529|50[023]|ENOTFOUND|ECONN|network|fetch failed|connection/i.test(chu) ? 'mang' : 'dung';
}

/** Lần gọi Claude này đứt ngang, gọi lại thì được: mất mạng, dừng nửa chừng. Dùng với quaNgu(). */
export const dutNgang = ({ kq, r }) => (!kq || kq.loi || r.ma !== 0) && !r.hetGio && ['mang', 'dung'].includes(maLoi(kq?.chu || r.loi || r.duoi.slice(-3).join(' ')));

/** Lời giải thích dễ hiểu cho lỗi hay gặp khi gọi Claude. lai = nút để thử lại ở màn hình đang dùng. */
export function giaiThichLoi(chu, lai = 'Làm lại') {
  return {
    dang_nhap: () => `Claude Code chưa đăng nhập hoặc phiên đăng nhập đã hết hạn. Mở mục Cài đặt, bấm Kiểm tra lại rồi bấm Đăng nhập Claude. Không thấy nút đó thì mở cửa sổ lệnh, gõ: claude auth login. Xong quay lại bấm ${lai}.`,
    het_luot: () => `Tài khoản Claude đã chạm giới hạn sử dụng. Chờ tới lúc được dùng lại rồi bấm ${lai}. (${chu.slice(0, 160)})`,
    model: () => (lai === 'Làm lại' ? 'Tài khoản Claude của bạn chưa dùng được model đã chọn. Chọn model khác hoặc Tự động rồi làm lại phim.' : `Tài khoản Claude của bạn chưa dùng được model đang chọn. Mở mục Cài đặt, đổi ô “Claude nào viết cảnh” thành Tự động, rồi quay lại bấm ${lai}.`),
    mang: () => (/overloaded|529|50[023]/i.test(chu) ? `Máy chủ Claude đang quá tải. Chờ vài phút rồi bấm ${lai}.` : `Không kết nối được tới Claude. Kiểm tra mạng rồi bấm ${lai}.`),
    dung: () => `Claude dừng giữa chừng: ${chu.slice(0, 300) || 'không rõ lý do'}`,
  }[maLoi(chu)]();
}
