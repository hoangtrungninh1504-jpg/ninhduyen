// Lối tắt trên màn hình nền và trong menu Start, chỉ tạo khi người dùng đồng ý. Không đụng registry.
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { APP, MOI_TRUONG, PHIM3D } from './moi_truong.mjs';
import { SaiYeuCau } from './kho.mjs';
import { powershell } from './powershell.mjs';

export const TEN_LNK = 'NTV Render Video Game.lnk';
const BAT = path.join(PHIM3D, 'NTVRenderVideoGame.bat');
/** Tệp .lnk rỗng đúng chuẩn (chỉ phần đầu 76 byte); Windows điền phần còn lại. */
export function lnkRong() { const b = Buffer.alloc(76); b.writeUInt32LE(0x4c, 0); Buffer.from('0114020000000000c000000000000046', 'hex').copy(b, 4); b.writeUInt32LE(1, 60); return b; }

// Shell.Application giữ đúng chữ có dấu trong đường dẫn; WScript.Shell thì đổi thành dấu hỏi.
const TAO = `$sh = New-Object -ComObject Shell.Application
$l = $sh.NameSpace([IO.Path]::GetDirectoryName($env:NTV_LNK)).ParseName([IO.Path]::GetFileName($env:NTV_LNK)).GetLink
$l.Path = $env:NTV_DICH
$l.Arguments = 'nho'
$l.WorkingDirectory = $env:NTV_THU_MUC
$l.Description = 'NTV Render Video Game'
$l.SetIconLocation($env:NTV_ICO, 0)
$l.ShowCommand = 7
$l.Save()`;

let noi = null;
/** Màn hình nền có thể nằm trong OneDrive nên phải hỏi Windows. */
async function choDat() {
  if (process.platform !== 'win32') return null;
  if (!noi) {
    const [nen, start] = (await powershell("[Environment]::GetFolderPath('Desktop'); [Environment]::GetFolderPath('Programs')")).split('\n').map((d) => d.trim());
    if (!nen || !start) throw new Error('Không hỏi được chỗ của màn hình nền và Start');
    noi = { nen: path.join(nen, TEN_LNK), start: path.join(start, TEN_LNK) };
  }
  return noi;
}

/** Lối tắt đang trỏ tới đâu: 'day' là bản này, 'khac' là bản khác hay chương trình khác. */
export function xemLnk(tep, thuMuc = PHIM3D) {
  if (!existsSync(tep)) return null;
  const b = readFileSync(tep), co = (s) => b.includes(Buffer.from(s, 'utf16le'));
  return co(path.join(thuMuc, 'app', 'web', 'logo.ico')) ? 'day' : co('NTVRenderVideoGame') || co(path.join('app', 'web', 'logo.ico')) ? 'ban_khac' : 'la';
}

export async function xemLoiTat() {
  const c = await choDat(); if (!c) return { duoc: false };
  return { duoc: true, nen: xemLnk(c.nen), start: xemLnk(c.start) };
}

export async function taoLoiTat({ nen, start } = {}) {
  if (!nen && !start) throw new SaiYeuCau('Chọn ít nhất một chỗ để đặt lối tắt: màn hình nền hoặc menu Start.');
  const c = await choDat(); if (!c) throw new SaiYeuCau('Chỉ tạo được lối tắt trên Windows.');
  const dat = [nen === true && c.nen, start === true && c.start].filter(Boolean);
  if (dat.some((f) => xemLnk(f) === 'la')) throw new SaiYeuCau('Đã có một lối tắt trùng tên nhưng không phải của app. Đổi tên lối tắt đó rồi bấm lại.');
  mkdirSync(MOI_TRUONG, { recursive: true });
  const tam = path.join(MOI_TRUONG, 'loi_tat.lnk');
  try {
    writeFileSync(tam, lnkRong());
    await powershell(TAO, { NTV_LNK: tam, NTV_DICH: BAT, NTV_THU_MUC: PHIM3D, NTV_ICO: path.join(APP, 'web', 'logo.ico') });
    if (xemLnk(tam) !== 'day') throw new Error('lối tắt vừa tạo không trỏ về app');
    for (const f of dat) { mkdirSync(path.dirname(f), { recursive: true }); copyFileSync(tam, f); }
  } catch (e) {
    console.error('Tạo lối tắt lỗi:', e.message);
    throw new SaiYeuCau('Windows không cho tạo lối tắt. Bạn tự tạo được: bấm chuột phải vào tệp NTVRenderVideoGame, chọn Show more options, Send to, Desktop (create shortcut).');
  } finally { rmSync(tam, { force: true }); }
  return xemLoiTat();
}

/** Chỉ gỡ lối tắt trỏ về bản này. */
export async function goLoiTat() {
  const c = await choDat(); if (!c) return { duoc: false };
  for (const f of [c.nen, c.start]) if (xemLnk(f) === 'day') rmSync(f, { force: true });
  return xemLoiTat();
}
