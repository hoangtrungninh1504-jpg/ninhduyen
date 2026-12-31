// Thử mở, tắt, nâng cấp app trên Windows thật: node app/test/ci/thu_mo.mjs <bước> [thư mục giữ ảnh]
// Bộ chạy bo_chay được nối bằng junction để mỗi thư mục thử không phải chép cả GB.
import { execFileSync, spawn, spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PHIM3D = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..'), [buoc, dich] = process.argv.slice(2);
const TAM = process.env.RUNNER_TEMP || tmpdir(), BAT = 'NTVRenderVideoGame.bat', PS = path.join(process.env.SystemRoot, 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe');
const ngu = (ms) => new Promise((r) => { setTimeout(r, ms); });
const hong = (s) => { console.error(`\n===== HỎNG: ${buoc} =====\n${s}`); console.log(`::error title=NTV ${buoc}::${String(s).split('\n').join('%0A').slice(0, 3000)}`); if (dich) chup(`hong_${buoc}`); process.exit(1); };
const can = (x, s) => { if (!x) hong(s); };
const ps = (lenh, bien = {}, them = []) => { const r = spawnSync(PS, ['-NoProfile', '-NonInteractive', ...them, '-Command', `[Console]::OutputEncoding=[Text.Encoding]::UTF8\n${lenh}`], { encoding: 'utf8', env: { ...process.env, ...bien }, timeout: 90000 }); if (r.status !== 0) console.log('PowerShell:', r.stderr); return r.stdout.trim(); };
function chup(ten) { mkdirSync(dich, { recursive: true }); ps(`Add-Type -AssemblyName System.Windows.Forms, System.Drawing; $b=[Windows.Forms.SystemInformation]::VirtualScreen; $i=New-Object Drawing.Bitmap $b.Width,$b.Height; $g=[Drawing.Graphics]::FromImage($i); $g.CopyFromScreen($b.Location,[Drawing.Point]::Empty,$b.Size); $i.Save($env:F)`, { F: path.join(dich, `${ten}.png`) }); }
/** Mọi cửa sổ đang hiện: "tên tiến trình|pid|tiêu đề". */
const cuaSo = () => ps(`Add-Type @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public class W { delegate bool P(IntPtr h, IntPtr l); [DllImport("user32")] static extern bool EnumWindows(P p, IntPtr l); [DllImport("user32")] static extern bool IsWindowVisible(IntPtr h); [DllImport("user32")] static extern bool IsIconic(IntPtr h);
[DllImport("user32", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n); [DllImport("user32", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n); [DllImport("user32")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
public static List<string> L() { var r = new List<string>(); EnumWindows((h, l) => { if (IsWindowVisible(h)) { var t = new StringBuilder(300); GetWindowText(h, t, 300); var c = new StringBuilder(99); GetClassName(h, c, 99); uint p; GetWindowThreadProcessId(h, out p); if (t.Length > 0) r.Add(p + "|" + c + "|" + (IsIconic(h) ? "nho" : "thuong") + "|" + t); } return true; }, IntPtr.Zero); return r; } }
'@
[W]::L() | % { $q=$_.Split('|'); (Get-Process -Id $q[0] -EA 0).ProcessName + '|' + $_ }`).split(/\r?\n/).filter(Boolean);
const tienTrinh = (loc) => ps("Get-CimInstance Win32_Process | ? { $_.CommandLine -like $env:LOC -and $_.ProcessId -ne $PID } | % { $_.Name + '|' + $_.ProcessId + '|' + $_.CommandLine }", { LOC: loc }).split(/\r?\n/).filter(Boolean);

function banChep(d) {
  mkdirSync(d, { recursive: true });
  for (const t of ['app', 'nguon', 'anh', BAT]) cpSync(path.join(PHIM3D, t), path.join(d, t), { recursive: true });
  if (!existsSync(path.join(d, 'bo_chay'))) symlinkSync(path.join(PHIM3D, 'bo_chay'), path.join(d, 'bo_chay'), 'junction');
  return d;
}
let cong = 4300;
const envChay = (them = {}) => { const e = { ...process.env, NTV_CONG: String(++cong), ...them }; delete e.NTV_KHONG_MO; Object.assign(e, them); return e; };
const goi = async (c, d, than) => { const r = await fetch(`http://127.0.0.1:${c}${d}`, { signal: AbortSignal.timeout(120000), ...(than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(than) }) }); return { ma: r.status, j: await r.json() }; };
const song = (c) => fetch(`http://127.0.0.1:${c}/api/song`, { signal: AbortSignal.timeout(2000) }).then((r) => r.json(), () => null);
/** Mở như bấm đúp trong Explorer (ShellExecute). */
const bamDup = (tep, env) => spawnSync(PS, ['-NoProfile', '-Command', 'Start-Process -FilePath $env:L'], { env: { ...env, L: tep } });
/** Còn sống không, mà không hỏi /api/song: hỏi đường đó là app hoãn tự tắt. */
const songIm = (c) => fetch(`http://127.0.0.1:${c}/logo.png`, { signal: AbortSignal.timeout(2000) }).then(() => true, () => false);
const cho = async (f, giay, noi) => { for (const h = Date.now() + giay * 1000; Date.now() < h; await ngu(300)) { const x = await f(); if (x) return x; } hong(`Chờ quá ${giay} giây: ${noi}`); };
/** Chạy .bat trong cửa sổ đen ẩn, lấy nguyên chữ nó in ra. Lệnh dựng đúng như Explorer: cmd /c ""đường dẫn" " */
const chayBat = (bat, env, cwd = 'C:\\') => { const r = spawnSync('cmd.exe', ['/d', '/s', '/c', `""${bat}" "`], { cwd, env, windowsVerbatimArguments: true, timeout: 120000, input: '\r\n' }); return { ma: r.status, chu: Buffer.concat([r.stdout ?? Buffer.alloc(0), r.stderr ?? Buffer.alloc(0)]).toString('utf8'), loi: r.error?.message }; };
const tatHan = async (c) => { await goi(c, '/api/tat', { chac: true }); await cho(async () => !(await song(c)), 20, 'máy chủ tắt'); };
const dem = async (c) => (await goi(c, '/api/mo-app')).j.cua_so;

const VIEC = {
  async bat() {
    const dai = readdirSync(PHIM3D, { recursive: true }).filter((f) => !/__pycache__|^\.git/.test(f)).reduce((a, b) => (b.length > a.length ? b : a), ''); console.log(`Tệp có đường dẫn dài nhất: ${dai.length} ký tự, ${dai}`);
    console.log('LongPathsEnabled:', ps("(Get-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem').LongPathsEnabled"));
    const goc = path.join(TAM, 'thử bat'); rmSync(goc, { recursive: true, force: true });
    for (const ten of ['Phim hoạt hình của Thủy', '100% phim & (thử) ^ !a! 50% \'x\'', 'a;b=c,d @#$ [1]', path.basename(goc).padEnd(119 - goc.length, 'd')]) {
      const d = banChep(path.join(goc, ten)); console.log(`\n--- ${d} (${d.length} ký tự)`);
      const env = envChay({ NTV_KHONG_MO: '1' }), c = cong, r = chayBat(path.join(d, BAT), env); console.log(`mã ${r.ma} ${r.loi ?? ''}\n${r.chu.trim()}`);
      can(r.ma === 0 && /Đang mở NTV Render Video Game, chờ một chút/.test(r.chu), `.bat không mở được app từ ${d}\n${r.chu}`); can((await song(c))?.app === 'ntv-render-video-game', 'app không trả lời');
      can(existsSync(path.join(d, '.moi_truong', 'app.log')), 'app chạy nhầm thư mục'); await tatHan(c);
    }
    // Từ trong zip: Explorer chỉ lấy ra đúng một tệp .bat, đặt ở %TEMP%.
    const z = path.join(tmpdir(), 'abc_NTV.zip.123'); mkdirSync(z, { recursive: true }); cpSync(path.join(PHIM3D, BAT), path.join(z, BAT)); let r = chayBat(path.join(z, BAT), envChay()); console.log(r.chu); can(r.ma === 1 && /CHUA GIAI NEN/.test(r.chu) && /Extract All/.test(r.chu), `không báo giải nén: ${r.ma} ${r.chu}`); rmSync(z, { recursive: true });
    // WinRAR, 7-Zip bung cả gói vào thư mục tạm.
    const w = banChep(path.join(tmpdir(), 'Rar$DIa1.234', 'NTV')); r = chayBat(path.join(w, BAT), envChay()); console.log(r.chu); can(r.ma === 1 && /App đang nằm trong thư mục tạm/.test(r.chu) && !/App chưa mở được/.test(r.chu), `không nhận ra thư mục tạm: ${r.chu}`);
    const s = banChep(path.join(goc, 'x'.repeat(121 - goc.length))); r = chayBat(path.join(s, BAT), envChay()); console.log(r.chu); can(r.ma === 1 && /nằm quá sâu/.test(r.chu), `không báo đường dẫn dài: ${r.chu}`);
    // Thư mục mạng, và Node trên máy quá cũ hoặc hỏng.
    const m = `\\\\${process.env.COMPUTERNAME}\\${path.join(goc, 'Phim hoạt hình của Thủy').replace(':', '$')}`; const env = envChay({ NTV_KHONG_MO: '1' }), c = cong; r = chayBat(path.join(m, BAT), env); console.log('Thư mục mạng:', r.ma, r.chu.trim()); if (r.ma === 0) await tatHan(c); else hong('không mở được từ thư mục mạng');
    const k = path.join(goc, 'thiếu node'); banChep(k); rmSync(path.join(k, 'bo_chay')); mkdirSync(path.join(k, 'gia')); ps("Add-Type -TypeDefinition 'class P { static int Main() { return 3; } }' -OutputType ConsoleApplication -OutputAssembly $env:F", { F: path.join(k, 'gia', 'node.exe') }); r = chayBat(path.join(k, BAT), { ...envChay(), PATH: `${path.join(k, 'gia')};${process.env.PATH}` }); console.log(r.chu); can(r.ma === 1 && /Node\.js trên máy đã cũ/.test(r.chu), `không báo Node cũ: ${r.ma} ${r.chu}`);
    ps("Add-Type -TypeDefinition 'class P { static int Main() { return -1073741819; } }' -OutputType ConsoleApplication -OutputAssembly $env:F", { F: path.join(k, 'gia', 'node2.exe') }); cpSync(path.join(k, 'gia', 'node2.exe'), path.join(k, 'gia', 'node.exe')); r = chayBat(path.join(k, BAT), { ...envChay(), PATH: `${path.join(k, 'gia')};${process.env.PATH}` }); console.log(r.chu); can(r.ma === 1 && /App chưa mở được/.test(r.chu), `Node sập mà không báo: ${r.ma} ${r.chu}`);
  },
  async man_hinh() {   // chữ có dấu trên cửa sổ đen thật, nhìn bằng ảnh
    const d = banChep(path.join(TAM, 'Thử chữ', 'z'.repeat(130))); bamDup(path.join(d, BAT), envChay());
    await ngu(5000); console.log(cuaSo().join('\n')); chup('bat_co_dau');
    for (const t of tienTrinh(`*${'z'.repeat(130)}*`)) try { execFileSync('taskkill', ['/pid', t.split('|')[1], '/t', '/f']); } catch { /* đã đóng */ }
  },
  async cua_so() {
    const d = banChep(path.join(TAM, 'Phim hoạt hình của Thủy')), kho = path.join(TAM, 'cs'); rmSync(kho, { recursive: true, force: true });
    const pf = process.env['ProgramFiles(x86)'], tb = { edge: path.join(pf, 'Microsoft/Edge/Application/msedge.exe'), chrome: path.join(process.env.ProgramFiles, 'Google/Chrome/Application/chrome.exe') };
    for (const [ten, tep] of Object.entries(tb)) {
      can(existsSync(tep), `máy thử không có ${ten}`); const env = envChay({ NTV_TRINH_DUYET: tep, NTV_CUA_SO: kho }), c = cong, t0 = Date.now();
      bamDup(path.join(d, BAT), env); if (ten === 'chrome') bamDup(path.join(d, BAT), env); // bấm đúp hai lần liền
      await cho(async () => await song(c) && await dem(c) === 1, 60, `${ten} mở cửa sổ và nối về app`); console.log(`${ten}: ${Date.now() - t0} ms từ lúc bấm .bat tới lúc cửa sổ nối về app`);
      await ngu(ten === 'chrome' ? 9000 : 3000); const ds = cuaSo(); console.log(ds.join('\n')); chup(`cua_so_${ten}`);
      can(ds.filter((x) => /NTV Render Video Game/.test(x) && /Chrome_WidgetWin/.test(x)).length === 1, 'cần đúng một cửa sổ app'); can(!ds.some((x) => /Translate/.test(x)), 'trình duyệt hỏi dịch trang');
      can(!ds.some((x) => /ConsoleWindowClass|CASCADIA/.test(x) && /NTV Render/.test(x)), 'cửa sổ đen vẫn còn');
      if (ten === 'edge') {   // bấm dấu X: máy chủ tự tắt sau khoảng một phút
        const pid = tienTrinh('*--app=http*').find((x) => !/--type=/.test(x)).split('|')[1]; execFileSync('taskkill', ['/pid', pid]); await cho(async () => await dem(c).catch(() => 0) === 0, 15, 'luồng đứt khi đóng cửa sổ');
        const t1 = Date.now(); await ngu(20000); can(await songIm(c), 'tắt sớm quá'); await cho(async () => !(await songIm(c)), 70, 'tự tắt sau khi đóng cửa sổ'); console.log(`Tự tắt sau ${Math.round((Date.now() - t1) / 1000)} giây`);
      } else await tatHan(c);
      await ngu(3000); const sot = [...tienTrinh(`*${kho}*`), ...tienTrinh('*server.mjs*')]; can(!sot.length, `còn tiến trình sót lại:\n${sot.join('\n')}`);
    }
    // Không có Edge, Chrome: dùng trình duyệt mặc định như cũ.
    const env = envChay({ NTV_TRINH_DUYET: 'C:\\khong_co.exe' }), c = cong, con = spawn('cmd.exe', ['/d', '/s', '/c', `""${path.join(d, BAT)}" "`], { windowsVerbatimArguments: true, env, stdio: ['ignore', 'inherit', 'inherit'] });
    await Promise.race([new Promise((x) => { con.on('exit', x); }), ngu(60000)]); console.log('Trình duyệt mặc định, số cửa sổ:', await dem(c)); console.log(cuaSo().join('\n')); chup('trinh_duyet_mac_dinh'); await tatHan(c);
  },
  async loi_tat() {
    const nha = path.join(homedir(), 'Phim của Thủy ế ợ'), d = banChep(nha), env = envChay({ NTV_CUA_SO: path.join(TAM, 'cs2') }), c = cong; env.NTV_KHONG_MO = '1';
    let r = chayBat(path.join(d, BAT), env); can(r.ma === 0, r.chu); let l = (await goi(c, '/api/loi-tat')).j; console.log(l); can(l.duoc && l.nen === null && l.start === null, 'chưa hỏi mà đã có lối tắt');
    l = await goi(c, '/api/loi-tat', { nen: true, start: true }); console.log(l); can(l.j.nen === 'day' && l.j.start === 'day', 'không tạo được lối tắt');
    const [nen, start] = ['Desktop', 'Programs'].map((t) => path.join(ps(`[Environment]::GetFolderPath('${t}')`), 'NTV Render Video Game.lnk')); can(existsSync(nen) && existsSync(start), 'không thấy tệp .lnk');
    const xem = JSON.parse(ps("$o=New-Object -ComObject Shell.Application; $l=$o.NameSpace((Split-Path $env:L)).ParseName((Split-Path $env:L -Leaf)).GetLink; $i=''; [void]$l.GetIconLocation([ref]$i); @{dich=$l.Path;thuMuc=$l.WorkingDirectory;ts=$l.Arguments;nho=$l.ShowCommand;hinh=$i}|ConvertTo-Json", { L: nen })); console.log(xem);
    can(xem.dich === path.join(d, BAT) && xem.thuMuc === d && xem.ts === 'nho' && xem.nho === 7, 'lối tắt trỏ sai chỗ');
    if (dich) { mkdirSync(dich, { recursive: true }); ps("Add-Type -AssemblyName System.Drawing; [Drawing.Icon]::ExtractAssociatedIcon($env:L).ToBitmap().Save($env:F)", { L: nen, F: path.join(dich, 'bieu_tuong.png') }); }
    await tatHan(c); delete env.NTV_KHONG_MO; const t0 = Date.now(); bamDup(nen, env);
    await ngu(700); console.log('Lúc đang mở:', cuaSo().filter((x) => /Console|CASCADIA/.test(x)).join('\n')); await cho(async () => await song(c) && await dem(c) === 1, 60, 'mở app bằng lối tắt'); console.log(`Mở bằng lối tắt: ${Date.now() - t0} ms`); await ngu(2000); chup('mo_bang_loi_tat');
    // App hỏng thì lối tắt thu nhỏ phải mở lại cửa sổ thường để đọc được lỗi.
    l = (await goi(c, '/api/loi-tat/go', {})).j; can(l.nen === null && l.start === null && !existsSync(nen) && !existsSync(start), 'chưa gỡ được lối tắt'); await tatHan(c);
    writeFileSync(path.join(d, 'app', 'server.mjs'), 'throw new Error("thử hỏng")'); spawn('cmd.exe', ['/d', '/s', '/c', `start "" /min "${path.join(d, BAT)}" nho`], { windowsVerbatimArguments: true, env, stdio: 'ignore' }); await ngu(9000);
    const ds = cuaSo(); console.log(ds.join('\n')); chup('loi_tat_khi_hong'); can(ds.some((x) => /thuong\|.*NTV Render/.test(x)), 'lỗi mà không thấy cửa sổ nào'); for (const t of tienTrinh(`*${BAT}*`)) try { execFileSync('taskkill', ['/pid', t.split('|')[1], '/t', '/f']); } catch { /* đã đóng */ }
  },
  async ban_cu() {
    const cu = path.join('C:\\', 'Bản cũ 100% của Thủy', 'NTVRenderVideoGame'), id = '20260101000001abcdef', p = path.join(cu, 'du_an', id); mkdirSync(p, { recursive: true }); mkdirSync(path.join(cu, 'app'), { recursive: true }); writeFileSync(path.join(cu, 'app', 'server.mjs'), ''); writeFileSync(path.join(cu, BAT), '');
    writeFileSync(path.join(p, 'viec.json'), JSON.stringify({ id, tieu_de: 'Phim cũ', trang_thai: 'xong', chat_luong: 'nhap', dai: 2, tao_luc: 1, xong_luc: 1 })); writeFileSync(path.join(p, 'phim.mp4'), Buffer.alloc(30e6, 7)); execFileSync('attrib', ['+r', path.join(p, 'phim.mp4')]);
    const d = banChep(path.join(TAM, 'Bản mới của Thủy')), env = envChay({ NTV_KHONG_MO: '1' }), c = cong, r = chayBat(path.join(d, BAT), env); can(r.ma === 0, r.chu);
    const t = await goi(c, '/api/ban-cu/tim', {}); console.log('Tự tìm:', JSON.stringify(t)); can(t.j.ds.some((x) => x.thu_muc === cu), 'không tự tìm ra bản cũ');
    console.log(await goi(c, '/api/ban-cu/xem', { thu_muc: `"${cu}"` })); can((await goi(c, '/api/ban-cu/lay', { thu_muc: cu })).ma === 202, 'không bắt đầu chép');
    const x = await cho(async () => { const b = (await goi(c, '/api/mo-app')).j.ban_cu; return b.xong && b; }, 30, 'chép xong'); console.log(x); can(x.xong.phim === 1 && readFileSync(path.join(d, 'du_an', id, 'phim.mp4')).length === 30e6 && existsSync(path.join(p, 'phim.mp4')), 'chép thiếu');
    can((await goi(c, `/api/viec/${id}/xoa`, {})).ma === 200, 'phim chép từ tệp chỉ đọc không xóa được'); 
    // Hộp chọn thư mục của Windows: phải hiện ra trước mặt, bấm Hủy thì trả về null.
    const chon = goi(c, '/api/ban-cu/chon', {}); await ngu(6000); const ds = cuaSo(); console.log(ds.join('\n')); chup('hop_chon_thu_muc'); can(ds.some((q) => /^powershell\|/.test(q) && /#32770/.test(q)), 'không thấy hộp chọn thư mục');
    ps("Add-Type -AssemblyName System.Windows.Forms; [Windows.Forms.SendKeys]::SendWait('{ESC}')"); const k = await Promise.race([chon, ngu(15000)]); console.log('Bấm Hủy:', k); can(k?.j.thu_muc === null, 'bấm Hủy mà app không nhận'); await tatHan(c);
  },
  async claude() {   // Claude Code thật: cài, cập nhật ẩn, và cửa sổ đăng nhập có hiện không
    const { timClaude } = await import('../../claude.mjs'), { moCuaSoClaude } = await import('../../moi_truong.mjs'), { capNhatClaude } = await import('../../tro_app.mjs');
    if (!timClaude()) { await moCuaSoClaude('cai'); await ngu(4000); { const w = cuaSo(); console.log(w.join('\n')); chup('cai_claude'); can(w.some((x) => /Cài Claude Code|install|powershell/i.test(x)), 'bấm Cài Claude Code mà không có cửa sổ nào'); } await cho(() => timClaude(), 240, 'bộ cài chính thức của Claude Code'); await ngu(8000); for (const t of tienTrinh('*install.ps1*')) try { execFileSync('taskkill', ['/pid', t.split('|')[1], '/t', '/f']); } catch { /* đã đóng */ } }
    console.log('Claude ở', timClaude()); const kq = await capNhatClaude(); console.log(kq); can(kq.tot, `cập nhật không được: ${kq.chu}`);
    const truoc = new Set(cuaSo()); await moCuaSoClaude('dang-nhap'); await ngu(9000); const moi = cuaSo().filter((x) => !truoc.has(x)); console.log('Cửa sổ mới khi đăng nhập:\n' + moi.join('\n')); console.log(tienTrinh('*auth*login*').join('\n')); chup('dang_nhap_claude');
    for (const t of tienTrinh('*auth*login*')) try { execFileSync('taskkill', ['/pid', t.split('|')[1], '/t', '/f']); } catch { /* đã đóng */ } can(moi.length, 'bấm Đăng nhập Claude mà không có cửa sổ nào hiện ra');
  },
};
if (!VIEC[buoc]) hong(`Bước lạ. Chọn: ${Object.keys(VIEC).join(', ')}`);
try { await VIEC[buoc](); } catch (e) { hong(e.stack); }
console.log(`ĐẠT: ${buoc}`); process.exit(0);
