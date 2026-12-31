// Thử bộ công cụ Cover thật trên máy CI: tải đủ, đọc một câu, tách tiếng, nghe lại, bắt chuyển động. node app/test/ci/thu_cover.mjs
// Có sẵn bộ công cụ thì đặt NTV_COVER_CONG_CU để khỏi tải.
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync, copyFileSync, readdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CI = path.dirname(fileURLToPath(import.meta.url)), APP = path.resolve(CI, '../..'), PHIM3D = path.dirname(APP), TAM = mkdtempSync(path.join(tmpdir(), 'ntv thử cover ')); process.env.NTV_COVER_CONG_CU ??= path.join(TAM, 'công cụ');
const { BoCongCu } = await import('../../cover_tai.mjs'), { envDung, pythonMoiTruong, timFfmpeg } = await import('../../moi_truong.mjs'), cc = new BoCongCu(), t = (f) => path.join(TAM, f), CAU = 'Hôm nay trời đẹp, chúng mình cùng đi chơi nhé.';
const buoc = async (ten, lam) => { const l = Date.now(), ra = await lam(); console.log(`ĐẠT ${ten}, ${((Date.now() - l) / 1000).toFixed(1)} giây${ra ? `: ${ra}` : ''}`); };
const chay = (l, ts, env = {}) => { const r = spawnSync(l, ts, { encoding: 'utf8', env: { ...envDung(), ...env }, windowsHide: true, timeout: 600000 }); if (r.status !== 0) throw new Error(`${path.basename(ts[0] ?? l)} hỏng, mã ${r.status}: ${r.error ?? ''}${(r.stdout + r.stderr).slice(-3000)}`); return r; };
const ai = (...ts) => chay(pythonMoiTruong(), [path.join(APP, 'cover_ai.py'), cc.goc, ...ts]);

await buoc('tải bộ công cụ', async () => { await cc.tai(Object.keys(cc.phan)); const c = cc.tinh(); if (cc.loi || !c.phan.every((p) => p.xong)) throw new Error(cc.loi ?? JSON.stringify(c)); return `${Math.round(c.phan.reduce((n, p) => n + p.byte, 0) / 1e6)} MB`; });
await buoc('đọc một câu', () => { writeFileSync(t('viec.json'), JSON.stringify([{ chu: CAU, tieng: 'vi', giong: 0, dai: 8, ra: t('câu.wav') }])); ai('doc', t('viec.json')); chay(timFfmpeg(), ['-y', '-loglevel', 'error', '-i', t('câu.wav'), '-f', 'lavfi', '-i', 'sine=f=330:d=5', '-filter_complex', '[1]volume=.15[n];[0][n]amix=2:duration=longest:normalize=0,aresample=44100,aformat=channel_layouts=stereo', '-c:a', 'pcm_s16le', t('tiếng.wav')]); });
await buoc('tách giọng và nhạc', () => { ai('tach', t('tiếng.wav'), t('giọng.wav'), t('nhạc.wav')); });
await buoc('nghe lời', () => {
  ai('nghe', t('giọng.wav'), t('lời.json'), '-', t('tiếng.wav')); const x = JSON.parse(readFileSync(t('lời.json'), 'utf8')), chu = x.cau.map((c) => c.chu).join(' '), tu = (s) => new Set(s.toLowerCase().normalize('NFC').match(/\p{L}+/gu)), co = tu(chu), goc = [...tu(CAU)], dung = goc.filter((w) => co.has(w)).length;
  if (x.tieng !== 'vi' || dung < goc.length * .7) throw new Error(`nghe sai: ${JSON.stringify(x)}`); return chu;
});
await buoc('bắt chuyển động', () => {
  mkdirSync(t('động tác')); copyFileSync(path.join(APP, 'test/cover_dong_tac/di_ngang.mp4'), t('động tác/xem.mp4'));
  chay(pythonMoiTruong(), [path.join(PHIM3D, 'nguon/cover_dong_tac.py'), t('động tác/xem.mp4'), t('động tác'), '--mo_hinh', path.join(cc.goc, 'mo_hinh')], { PYTHONPATH: path.join(cc.goc, 'goi') });
  const f = readdirSync(t('động tác/dong_tac')).filter((x) => x.endsWith('.dongtac.json')); if (!f.length) throw new Error('không ra tệp động tác'); return f.join(', ');
});
