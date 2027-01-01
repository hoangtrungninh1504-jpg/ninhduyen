// Cảnh nhiều đoạn dựng cùng lúc, mỗi đoạn một tiến trình: tệp ra giống từng byte so với dựng lần lượt, cảnh lỗi vẫn báo cho Claude, tiến trình phụ bị giết thì dựng lại.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv doan ')), { hoi } = await import('../tien_trinh.mjs'), { pythonMoiTruong } = await import('../moi_truong.mjs');
let py = null; for (const p of [process.env.NTV_PY_THAT, pythonMoiTruong(), 'python3', 'python'].filter(Boolean)) if (!p.endsWith('.mjs') && (await hoi(p, ['-c', 'import bpy, scipy'], { hanGiay: 90 })).ma === 0) { py = p; break; }
const can = py ? {} : { skip: 'không có bpy' }; after(() => rmSync(GOC, { recursive: true, force: true, maxRetries: 20, retryDelay: 250 }));
const CANH = `from phim import Phim, Doan
def tao(): return [Doan('rung', 2.5, a), Doan('rung', 2.5, b, vao='hoa')]
def a(p):
    x = p.them('ho', s=50, lan=-1.6, toc_do=14); x.noi(.2, 'Chào bạn!'); p.cham_lai(1, .5, .5); p.nhac('nhac_vui'); p.quay('bam_ngang', x, tu=0, den=2.5)
def b(p):
    x = p.them('dom_dom', s=90, lan=-1.6, toc_do=10); x.cam_xuc(1, 'cuoi'); p.nhac('nhac_vui'); p.quay('day_vao', x, tu=0, den=2.5)
`;
/** Chạy như app: { ma, log, tep: { tên: mã băm } }. khi(pid): gọi khi tiến trình chính vừa mở. */
async function dung(ten, ma, env = {}, khi) {
  const d = path.join(GOC, ten), ra = path.join(d, 'ra'); mkdirSync(ra, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), ma); writeFileSync(path.join(d, 'am_thanh.json'), '{"giong":true,"tu_dong":true,"mon":{}}');
  const c = spawn(py, [path.join(T, '..', 'chay_canh.py'), 'nhanh', path.join(d, 'canh.py'), '1920', '1080', '5', ra], { cwd: d, env: { ...process.env, PYTHONHASHSEED: '0', PYTHONUTF8: '1', PYTHONDONTWRITEBYTECODE: '1', ...env } }); let log = ''; for (const l of [c.stdout, c.stderr]) l.on('data', (b) => { log += b; }); khi?.(c.pid);
  const m = await new Promise((r) => c.on('close', r)), tep = {}; for (const f of readdirSync(ra, { recursive: true }).map(String).sort()) { const p = path.join(ra, f); let b; try { b = readFileSync(p); } catch { continue; } tep[f.replaceAll('\\', '/')] = createHash('sha256').update(f.endsWith('them.json') ? b.toString().replaceAll(JSON.stringify(d).slice(1, -1), 'D') : b).digest('hex'); }
  const w = path.join(d, 'tieng_phim.wav'); if (existsSync(w)) tep.tieng = createHash('sha256').update(readFileSync(w)).digest('hex'); return { ma: m, log, tep };
}

test('hai đoạn cùng bối cảnh, đoạn đầu có quay chậm: giống từng byte; tiến trình phụ bị giết thì dựng lại ngay', can, async () => {
  const lan = await dung('lan_luot', CANH, { NTV_DUNG_LAN_LUOT: '1' }); assert.equal(lan.ma, 0, lan.log.slice(-800)); assert.ok(lan.tep['canh.bin'] && lan.tep['doan_1/canh.bin'] && lan.tep.tieng);
  const song = await dung('song', CANH, { NTV_DUNG_LAN_LUOT: '0' }); assert.equal(song.ma, 0, song.log.slice(-800)); assert.deepEqual(song.tep, lan.tep);
  if (process.platform !== 'linux') return;
  let giet = 0; const chet = await dung('chet', CANH, { NTV_DUNG_LAN_LUOT: '0' }, (pid) => { const k = setInterval(() => { for (const p of readdirSync('/proc')) if (/^\d+$/.test(p)) try { if (readFileSync(`/proc/${p}/stat`, 'utf8').split(') ')[1].split(' ')[1] === String(pid) && readFileSync(`/proc/${p}/cmdline`, 'utf8').includes('\0doan\0')) { giet++; clearInterval(k); setTimeout(() => process.kill(+p, 'SIGKILL'), 1500); return; } } catch { /* vừa thoát */ } }, 50); setTimeout(() => clearInterval(k), 60000).unref(); });
  if (giet) { assert.equal(chet.ma, 0, chet.log.slice(-800)); assert.match(chet.log, /dựng riêng không xong, dựng lại lần lượt/); assert.deepEqual(chet.tep, lan.tep, 'dựng lại vẫn đúng'); }
});

test('đoạn đầu hoặc đoạn cuối có lỗi thì báo đúng dòng cho Claude sửa, không để sót tiến trình', can, async () => {
  for (const [ten, tu, den, dong] of [['dau', "'dom_dom'", "'dom_dom'", 4], ['cuoi', "'dom_dom', s=90", "'khong_co', s=90", 6]]) {
    const ma = ten === 'dau' ? CANH.replace("p.them('ho'", "p.them('khong_co'") : CANH.replace(tu, den), r = await dung(`loi_${ten}`, ma); assert.equal(r.ma, 3, r.log.slice(-500));
    const loi = r.log.split('\n').filter((l) => l.startsWith('@@NTV ')).map((l) => JSON.parse(l.slice(6))).filter((x) => x.loi); assert.ok(loi.length >= 1 && loi.every((x) => x.tai_canh && new RegExp(`Dòng ${dong} của canh\\.py`).test(x.loi)), JSON.stringify(loi)); assert.ok(!existsSync(path.join(GOC, `loi_${ten}`, 'ra', '.cho')));
  }
});
