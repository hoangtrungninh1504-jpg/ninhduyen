// Bài kiểm nguon/cover_tieng.py. Phần chạy thật cần bộ nghe đã tải (NTV_COVER_TIENG) và giọng đọc (NTV_GIONG); thiếu thì chỉ kiểm phần không cần tải.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), NGUON = path.join(T, '..', '..', 'nguon'), CT = path.join(NGUON, 'cover_tieng.py'), THU = path.join(T, 'cover_tieng_thu.py');
const GOC = mkdtempSync(path.join(tmpdir(), 'ntv cover tiếng ')), PY = process.env.NTV_PYTHON || 'python', d = (...p) => path.join(GOC, ...p);
after(() => rmSync(GOC, { recursive: true, force: true }));
const TRONG = { ...process.env, NTV_COVER_TIENG: d('kho_trong'), PYTHONUTF8: '1' };
const py = (ts, env = TRONG) => { const r = spawnSync(PY, ts, { encoding: 'utf8', env, maxBuffer: 1e8 }), tin = (r.stdout ?? '').split('\n').filter((s) => s.startsWith('@@NTV ')).map((s) => JSON.parse(s.slice(6))); return { ...r, tin, loi: tin.find((t) => t.loi)?.loi }; };
const ma = (s) => py(['-c', `import sys,json;sys.path.insert(0,${JSON.stringify(NGUON)});import cover_tieng as C,numpy as np\n${s}`]);
const doc = (...p) => JSON.parse(readFileSync(d(...p), 'utf8'));
const coPy = spawnSync(PY, ['-c', 'import numpy,scipy']).status === 0, coFf = coPy && ma('C._ffmpeg()').status === 0;
const ff = (...ts) => assert.equal(spawnSync(ma('print(C._ffmpeg())').stdout.trim(), ['-y', '-loglevel', 'error', ...ts]).status, 0);

test('chưa tải gì: báo rõ còn thiếu gì, nặng bao nhiêu', { skip: !coPy && 'thiếu numpy, scipy' }, () => {
  const r = py([CT, '--kiem']), k = JSON.parse(r.stdout); assert.equal(r.status, 0, r.stderr);
  for (const m of ['nhe', 'vua', 'ky']) { assert.equal(k.muc[m].du, false); assert.equal(k.muc[m].thieu.length, 6); assert.ok(k.muc[m].tai_mb > 200); }
  assert.ok(k.giong.en.tai_mb > 60 && !k.giong.en.co); assert.match(k.giong.en.giay_phep, /CC0/); assert.ok(Object.values(k.giong).every((g) => !/NC|Unknown/i.test(g.giay_phep)));
});

test('thiếu bộ nghe: vẫn ra tieng.json với độ to, ghi phần còn thiếu, không sập', { skip: !coFf && 'thiếu ffmpeg' }, () => {
  ff('-f', 'lavfi', '-i', 'testsrc2=s=64x64:r=5:d=3', '-f', 'lavfi', '-i', 'sine=440:d=1.5,adelay=1500', d('v é.mp4')); writeFileSync(d('nhac.wav'), 'tệp cũ');
  const r = py([CT, d('v é.mp4'), GOC]); assert.equal(r.status, 0, r.stderr + r.stdout); const j = doc('tieng.json');
  assert.deepEqual(Object.keys(j.tep), ['giong', 'nhac', 'khac']); assert.ok(j.thieu.includes('nghe lời')); assert.deepEqual([j.loi, j.nhac, j.tieng_dong], [[], [], []]);
  assert.ok(Math.abs(j.am_luong.length - 30) <= 1, String(j.am_luong.length)); assert.ok(j.am_luong[5] < .05 && j.am_luong[22] > .4); assert.ok(!existsSync(d('nhac.wav')), 'tệp tiếng của lần trước phải bị dọn');
  assert.equal(r.tin.at(-1).phan, 1); assert.ok(r.tin.every((t, i) => !i || t.phan >= r.tin[i - 1].phan), 'phần trăm chỉ tăng');
});

test('video câm, tệp hỏng, tuỳ chọn sai', { skip: !coFf && 'thiếu ffmpeg' }, () => {
  ff('-f', 'lavfi', '-i', 'testsrc2=s=64x64:r=5:d=1', d('cam.mp4')); assert.equal(py([CT, d('cam.mp4'), d('cam')]).status, 0); assert.deepEqual(doc('cam', 'tieng.json').ghi_chu, ['Video không có tiếng']);
  writeFileSync(d('hong.mp4'), 'không phải video'); const r = py([CT, d('hong.mp4'), d('hong')]); assert.equal(r.status, 1); assert.match(r.loi, /không phải video/);
  assert.match(py([CT, d('khong_co.mp4'), d('x')]).loi, /Không thấy/); assert.match(py([CT, d('cam.mp4'), d('x'), '--muc', 'lạ']).loi, /Tuỳ chọn/);
  assert.match(py([CT, '--doc', 'th', 'สวัสดี', d('x.wav')]).loi, /Chưa có giọng/); assert.match(py([CT, '--doc', 'en', 'Hello', d('x.wav')]).loi, /Chưa tải/);
});

test('tải về phải đúng mã, gói không được ghi ra ngoài thư mục', { skip: !coPy && 'thiếu numpy' }, () => {
  const r = ma(`import http.server,threading,hashlib,os
B=b'x'*300000
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        a=int((s.headers.get('Range') or 'bytes=0-')[6:-1]); s.send_response(206 if a else 200); s.end_headers(); s.wfile.write(B[a:])
    def log_message(s,*a): pass
h=http.server.HTTPServer(('127.0.0.1',0),H); threading.Thread(target=h.serve_forever,daemon=True).start(); os.environ['NO_PROXY']='127.0.0.1'
u=f'http://127.0.0.1:{h.server_port}/a'; t=${JSON.stringify(d('tai', 'a.bin'))}; m=hashlib.sha256(B).hexdigest(); os.makedirs(os.path.dirname(t))
open(t+'.dang_tai','wb').write(B[:1000]); C._tai(u,t,m,len(B)); assert open(t,'rb').read()==B, 'tải nối tiếp'
C.time.sleep=lambda s:0
try: C._tai(u,t+'2','0'*64,len(B)); raise SystemExit('nhận tệp sai mã')
except C.LoiTieng: pass
assert not os.path.exists(t+'2')
try: C._giai(os.path.dirname(t),[('../../thoat.txt',lambda:b'x')]); raise SystemExit('ghi ra ngoài')
except C.LoiTieng: pass`); assert.equal(r.status, 0, r.stderr);
});

test('gộp từ thành câu: dấu câu, chỗ nghỉ, đổi người, kéo mép về chỗ có tiếng', { skip: !coPy && 'thiếu numpy' }, () => {
  const r = ma(`W=lambda a,b,s:dict(tu=a,den=b,chu=s,tin=.9,nn='vi')
c=C.thanh_cau([W(1.2,1.5,' Chào'),W(1.5,1.9,' em.'),W(2.,2.4,' Đi'),W(2.4,2.8,' chơi'),W(4.,4.5,' Ừ'),W(4.5,5.,' đi')],[(1.,3.,0),(3.9,5.2,1)],[(1.05,2.9),(3.95,5.1)])
print(json.dumps(c))
t=[W(i*.5,i*.5+.4,f' t{i}') for i in range(12)]; print(json.dumps(C.thanh_cau(t,[(0,2.95,0),(2.95,6,1)],[(0,6)])))`); assert.equal(r.status, 0, r.stderr); const [a, b] = r.stdout.trim().split('\n').map((s) => JSON.parse(s));
  assert.deepEqual(a.map((c) => c.chu), ['Chào em.', 'Đi chơi', 'Ừ đi']); assert.deepEqual([a[0].tu, a[1].den, a[2].tu, a[2].den], [1.05, 2.9, 3.95, 5.1]); assert.ok(a[1].tu >= a[0].den);
  assert.deepEqual(b.map((c) => c.nguoi), [0, 1]);
});

test('bắt nhịp nhạc tự soạn, sai dưới 1% và dưới 30 ms', { skip: !coPy && 'thiếu numpy' }, () => {
  const r = ma(`import am_thanh as A
from scipy.signal import resample_poly
for k,n in (('vui',124),('ruot_duoi',150),('diu_dang',90)):
    ct={'loai':'nhac','gia_tri':{'khong_khi':k,'nhip':n,'dai':20}}; s=A.soan(ct); x=resample_poly(A.tao(ct).mean(1),1,3).astype(np.float32); b,ro,nh=C._bat_nhip(C._khoi(x),0.); t=np.arange(0,s['o']*s['so_o'],60/s['nhip']); l=np.array([np.abs(np.array(nh)-y).min() for y in t]); print(json.dumps([float(b),s['nhip'],float(np.median(l)),float((l<.07).mean())]))`); assert.equal(r.status, 0, r.stderr);
  for (const [b, that, lech, dung] of r.stdout.trim().split('\n').map((s) => JSON.parse(s))) { assert.ok(Math.abs(b / that - 1) < .01, `${b} ${that}`); assert.ok(lech < .03, `lệch ${lech}`); assert.ok(dung > .9, `trúng ${dung}`); }
});

const kho = process.env.NTV_COVER_TIENG, du = coFf && kho && JSON.parse(py([CT, '--kiem'], process.env).stdout), chay = du && du.muc.vua.du && du.giong.vi.co;
const docDuoc = coFf && Object.entries(JSON.parse(py([CT, '--kiem'], process.env).stdout).giong).filter(([n, g]) => g.co && ['vi', 'en', 'ja'].includes(n)).map(([n]) => n); // đọc câu chỉ cần giọng đọc, không cần bộ nghe
test('chạy thật: hai người nói tiếng Việt trên nền nhạc', { skip: !chay && 'chưa có bộ nghe hoặc giọng đọc' }, () => {
  let r = py([THU, 'tao', GOC, 'viet'], process.env); assert.equal(r.status, 0, r.stderr);
  r = py([CT, d('viet.mp4'), d('viet'), '--quyen', 'cua_toi'], process.env); assert.equal(r.status, 0, r.stderr); const j = doc('viet', 'tieng.json'); assert.deepEqual(j.thieu, []);
  for (const t of Object.values(j.tep)) assert.ok(existsSync(d('viet', t)));
  const k = JSON.parse(py([THU, 'cham', d('viet.dap_an.json'), d('viet', 'tieng.json')], process.env).stdout); console.log(JSON.stringify(k));
  assert.equal(k.ngon_ngu, 'vi>vi'); assert.ok(k['sai_chu_%'] < 25); assert.ok(k.lech_dau_s < .15); assert.equal(k.so_nguoi, '2>2'); assert.ok(k['dung_nguoi_%'] > 90); assert.ok(k['nhip_dung_%'] > 90);
  r = py([CT, d('viet.mp4'), d('viet'), '--muc', 'vua'], process.env); assert.equal(r.status, 0); const n = doc('viet', 'tieng.json');
  assert.deepEqual(n.tep, { giong: null, nhac: null, khac: null }); for (const t of ['giong', 'nhac', 'khac']) assert.ok(!existsSync(d('viet', `${t}.wav`)), 'video của người khác không được để lại tiếng gốc');
});

test('tách giọng: không có tiếng nổ ở mép cuối, giọng cộng phần còn lại đúng bằng bản gốc', { skip: !chay && 'chưa có bộ nghe' }, () => {
  const r = py(['-c', `import sys;sys.path.insert(0,${JSON.stringify(NGUON)});import cover_tieng as C,am_thanh as A,numpy as np
from scipy.signal import resample_poly
x=resample_poly(A.tao({'loai':'nhac','gia_tri':{'khong_khi':'vui','dai':12}}),147,160).astype(np.float32)
for d in (3,5,10,11.6):
    z=x[:int(d*C.HZ)]; g,c=C.tach(z); assert g.shape==z.shape and np.abs(g).max()<1.05 and np.abs(g+c-z).max()<1e-3,(d,float(np.abs(g).max()))`], process.env); assert.equal(r.status, 0, r.stderr);
});

test('đọc câu khớp thời lượng', { skip: !docDuoc?.includes('vi') && 'chưa có giọng đọc' }, () => {
  for (const n of docDuoc) for (const dai of [2.6, 3.4]) {
    const chu = { vi: 'Hôm nay chúng ta cùng đi thăm khu rừng nhé!', en: 'Today we are going to visit the forest.', ja: '今日は一緒に森へ行きましょう。' }[n], r = py([CT, '--doc', n, chu, d('c.wav'), String(dai)], process.env); assert.equal(r.status, 0, r.stdout + r.stderr);
    const k = JSON.parse(r.stdout.trim().split('\n').at(-1)), w = readFileSync(d('c.wav')).length / 96000; assert.ok(k.vua, JSON.stringify(k)); assert.ok(Math.abs(w - dai) < .06, `${n} ${dai} ${w}`);
  }
});
