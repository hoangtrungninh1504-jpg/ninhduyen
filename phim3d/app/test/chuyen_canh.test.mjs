// Chuyển cảnh và phim nhiều đoạn: kế hoạch từng khung, hai cách tô ra cùng một hình, lời nhắc, hàng đợi, kho cảnh, tiếng đúng giây.
import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { chmodSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const T = path.dirname(fileURLToPath(import.meta.url)), GOC = mkdtempSync(path.join(tmpdir(), 'ntv chuyen ')), NGUON = path.join(T, '..', '..', 'nguon');
/* Python thật có numpy (và bpy nếu có), trình duyệt thật: thiếu thì bỏ qua đúng bài cần nó. Đọc trước khi thay bằng bản giả. */
const PY = [process.env.NTV_PY_THAT, process.env.NTV_PYTHON, 'python3', 'python'].filter(Boolean), TRINH_DUYET = process.env.NTV_TRINH_DUYET;
Object.assign(process.env, { NTV_DU_AN: path.join(GOC, 'du_an'), NTV_TU_TAO: path.join(GOC, 'tu_tao'), NTV_KHO_AM: path.join(GOC, 'kho_am'), NTV_KHO_TN: path.join(GOC, 'kho_tn'), NTV_MOI_TRUONG: path.join(GOC, 'mt'), NTV_CLAUDE: path.join(T, 'claude_gia.mjs'), NTV_PYTHON: path.join(T, 've_gia.mjs'), PHIM_MAY_VE: 'CYCLES', NTV_TRINH_DUYET: path.join(T, 'trinh_duyet_gia.mjs'), NTV_DO_PHAN_GIAI: '32x18x1' });
delete process.env.NTV_KIEU_VE; chmodSync(process.env.NTV_PYTHON, 0o755);
const V = await import('../ve_nhanh.mjs'), { hoi } = await import('../tien_trinh.mjs'), { docYeuCau, loiNhac, CHUYEN_CANH } = await import('../kho.mjs'), { chuanBiCanh } = await import('../canh_nhanh.mjs'), { HangDoi } = await import('../viec.mjs');
let py = null, coBpy = false;
for (const p of PY) if (!p.endsWith('.mjs') && (await hoi(p, ['-c', 'import numpy'])).ma === 0) { py = p; coBpy = (await hoi(p, ['-c', 'import bpy'], { hanGiay: 60 })).ma === 0; break; }
const trinhDuyet = V.dsTrinhDuyet({ env: { ...process.env, NTV_TRINH_DUYET: TRINH_DUYET ?? '' } })[0], coFf = (await hoi('ffmpeg', ['-version'])).ma === 0;
const canPy = py ? {} : { skip: 'không có Python kèm numpy' };
after(() => { try { rmSync(GOC, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* Windows còn giữ tệp tạm */ } });
/** Chạy một đoạn Python với chuyen_canh đã nhập sẵn, trả về JSON nó in ở dòng cuối. */
async function python(ma, ts = []) {
  const f = path.join(GOC, `t${Math.random().toString(36).slice(2)}.py`);
  writeFileSync(f, `import sys, json\nsys.path.insert(0, ${JSON.stringify(NGUON)})\nimport numpy as np, chuyen_canh as C\n${ma}\n`);
  const r = await hoi(py, [f, ...ts], { hanGiay: 110 }); assert.equal(r.ma, 0, r.duoi.join('\n')); return JSON.parse(r.ra.trim().split('\n').at(-1));
}

test('kế hoạch: đủ khung, kín ở giữa, hai hình cùng lúc đúng máy, đoạn sau mượn đuôi đoạn trước', canPy, async () => {
  const r = await python(`
tam = lambda fs, c, ct, phu: [(.4, .6, .2)]*len(fs)
ra = {}
for k in C.KIEU: ra[k] = C.lap_ke_hoach(72, [0, 36], {36: C.Chuyen(k)}, 'rung', tam)
v = C.Chuyen('hoa'); n = C.so_duoi(v, 3)
ra['noi'] = C.lap_ke_hoach(72, [0], {72: C.Chuyen('den')}, 'pho', tam, 1, v, None, 48)
ra['duoi'] = C.lap_ke_hoach(48, [0], {0: C.Chuyen('hoa')}, 'rung', tam, 0, None, v, 0, n, 'pho')
ra['ngan'] = C.lap_ke_hoach(30, [0, 10, 20], {10: C.Chuyen('son'), 20: C.Chuyen('son')}, 'rung', tam)
ra['n'] = n
print(json.dumps(ra))`);
  const kin = (h) => (h.k === 'pha' ? h.v[0] === 1 : h.k === 'hinh' ? h.v[4] === 0 : h.k === 'dai' ? (h.v[5] ? h.v[4] >= 1 : h.v[4] <= -.03) : null);
  for (const [k, x] of Object.entries(r)) {
    if (['noi', 'duoi', 'ngan', 'n'].includes(k)) continue;
    const [ke, them] = x;
    assert.equal(ke.length, 72, k); const co = ke.map((x, i) => (x.length === 3 ? i : -1)).filter((i) => i >= 0);
    assert.equal(co[0] + co.at(-1), 71, `${k} cân hai bên chỗ cắt`); assert.equal(co.length, co.at(-1) - co[0] + 1);
    if (['hoa', 'quet'].includes(k)) {
      assert.equal(them.length, co.length);
      for (const i of co) { const [, moi, h] = ke[i], cu = h.a[1], that = (w) => (w < 72 ? [w, w < 36 ? 0 : 1] : [them[w - 72][0], them[w - 72][1]]); assert.deepEqual([that(moi), that(cu)], [[i, 1], [i, 0]], `${k} khung ${i}: hai máy cùng một giây`); }
      const u = co.map((i) => ke[i][2].v[0]); assert.ok(u.every((x, i) => !i || x > u[i - 1]) && u[0] < .2 && u.at(-1) > .8);
    } else { assert.equal(them.length, 0); assert.ok(ke.every((x, i) => x[1] === i)); if (k !== 'lia') assert.ok(kin(ke[35][2]) && kin(ke[36][2]), `${k} phải kín ở chỗ cắt`); else assert.ok(Math.abs(ke[35][2].v[0]) > 1 && ke[35][2].v[0] * ke[36][2].v[0] < 0); }
  }
  const [noi] = r.noi, [duoi, them] = r.duoi;
  assert.equal(them.length, r.n); assert.deepEqual(them.map((x) => x[0]), Array.from({ length: r.n }, (_, i) => 48 + i));
  assert.deepEqual(noi.slice(0, r.n).map((x) => x[2].a), Array.from({ length: r.n }, (_, i) => [0, 48 + i])); assert.equal(noi[r.n].length, 2);
  assert.deepEqual([noi.at(-1)[2].k, noi.at(-1)[2].v[0], duoi[0][2].k, duoi[0][2].v[0]], ['pha', 1, 'pha', 1]); // hòa ở đầu phim không có hình trước nên mở từ đen
  assert.equal(r.ngan[0].length, 30); assert.ok(r.ngan[2].length >= 1, 'chỗ hẹp thì rút ngắn và nói ra');
});

test('đoạn đầu ghi vao thì thành mở phim; hiệu ứng vào đoạn dài thì hiệu ứng kế tiếp không nhảy cóc và có báo', canPy, async () => {
  const r = await python(`
tam = lambda fs, c, ct, phu: [(.5, .5, .2, .1)]*len(fs); ch = lambda *a: C.Chuyen(*a); L = C.lap_ke_hoach; ra = {}
ra['dau'] = {k: L(48, [0], {}, 'rung', tam, 0, ch(k)) for k in C.KIEU}
ra['mo'] = {k: L(48, [0], {0: ch(k)}, 'rung', tam, 0) for k in C.KIEU}
ra['a'] = L(96, [0, 24], {24: ch('den')}, 'rung', tam, 1, ch('hoa', 1), None, 96)
ra['b'] = L(96, [0, 30], {30: ch('den')}, 'rung', tam, 1, ch('hoa', 1), None, 96)
ra['c'] = L(36, [0], {36: ch('den', 1.5)}, 'rung', tam, 1, ch('hoa', 1), None, 96)
ra['ngam'] = L(144, [0, 36, 72, 108], {0: ch('den'), 36: ch('tron'), 72: ch('soc'), 144: ch('tron')}, 'pho', tam)
ra['ghi'] = L(144, [0, 36], {36: ch('den', 1.9)}, 'pho', tam); ra['hep'] = L(144, [0, 4], {4: ch('den')}, 'pho', tam)
print(json.dumps(ra))`);
  for (const k of Object.keys(r.dau)) { assert.deepEqual(r.dau[k], r.mo[k], k); assert.ok(r.dau[k][0].every((x) => x[0] === 0 && !(x[2]?.a?.[0] < 0)), k); }
  assert.ok(r.a[0].every((x, i) => i < 24 || x.length === 2) && /den ở giây 1\.0 bị bỏ/.test(r.a[2].join()), r.a[2].join());
  const pha = (ke) => ke.map((x) => (x[2]?.k === 'pha' ? x[2].v[0] : 0)), deu = (v) => v.every((x, i) => !i || x === 1 || v[i - 1] === 1 || Math.abs(x - v[i - 1]) < .5);
  assert.ok(deu(pha(r.b[0])) && Math.max(...pha(r.b[0])) === 1, pha(r.b[0]).join(' ')); assert.ok(pha(r.c[0])[24] < .1 && pha(r.c[0])[35] === 1 && /rút còn/.test(r.c[2].join()));
  assert.deepEqual(r.ngam[2], [], 'độ dài mặc định co lại chút ít thì không nhắc'); assert.equal(r.hep[2].length, 1); assert.deepEqual(r.ghi[2], []);
  assert.deepEqual(await python('print(json.dumps([C.khung_bia([2,2,3,3,3,2]), C.khung_bia([3,3])]))'), [1, 1], 'bìa tránh khung bị hiệu ứng che');
});

test('tham số sai thì báo rõ bằng tiếng Việt', canPy, async () => {
  const r = await python(`
ra = []
for a in (dict(kieu='xoay'), dict(kieu='den', trong=9), dict(kieu='den', mau='do'), dict(kieu='lia', huong='cheo')):
    try: C.Chuyen(**a); ra.append('')
    except ValueError as e: ra.append(str(e))
ra.append(C.Chuyen('cat').k); ra.append(C.Chuyen(None).k); print(json.dumps(ra))`);
  assert.match(r[0], /không có kiểu/); assert.match(r[1], /0\.2 đến 2/); assert.match(r[2], /#ffcc00/); assert.match(r[3], /huong/); assert.deepEqual(r.slice(4), [null, null]);
});

test('card đồ họa và numpy tô ra cùng một hình', py && trinhDuyet ? {} : { skip: 'thiếu numpy hoặc trình duyệt' }, async () => {
  const W = 160, H = 90, viec = path.join(GOC, 'viec.json');
  const ds = await python(`
W, H = ${W}, ${H}; r = np.random.default_rng(3); y, x = np.mgrid[0:H, 0:W]
moi = np.stack([(x*255//W), (y*255//H), ((x//10+y//10) % 2*200)], -1).astype(np.uint8); cu = moi[::-1, ::-1, [2, 0, 1]].copy(); viec = []
for k in C.KIEU:
    for h in (('trai', 'len') if k in ('quet', 'lia', 'soc', 'son') else ('trai',)):
        ke, *_ = C.lap_ke_hoach(72, [0, 36], {36: C.Chuyen(k, huong=h)}, 'pho', lambda fs, c, ct, phu: [(.4, .6, .2)]*len(fs))
        for i in (28, 31, 34, 36, 38, 41):
            if len(ke[i]) == 3: viec.append([f'{k} {h} {i}', ke[i][2]])
np.stack([moi, cu]).tofile(sys.argv[1]); np.stack([C.ghep_hinh(moi, e, cu) for _, e in viec]).tofile(sys.argv[2]); print(json.dumps(viec))`, [path.join(GOC, 'vao.bin'), path.join(GOC, 'ra.bin')]);
  assert.ok(ds.length > 50);
  const vao = readFileSync(path.join(GOC, 'vao.bin')), chuan = readFileSync(path.join(GOC, 'ra.bin'));
  const lat = (b, n) => { const o = Buffer.alloc(W * H * 4, 255); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 3; c++) o[((H - 1 - y) * W + x) * 4 + c] = b[n * W * H * 3 + (y * W + x) * 3 + c]; return o; };
  writeFileSync(viec, JSON.stringify(ds)); const kq = []; let het, hong; const xong = new Promise((r, h) => { het = r; hong = h; });
  // Chromium không có card thường đổi sang vẽ bằng bộ xử lý ngay sau khi mở, làm mất ngữ cảnh WebGL đầu tiên: mở lại trang, như app vẫn làm.
  const TRANG = `<!doctype html><meta charset="utf-8"><canvas id="ve"></canvas><div id="tin"></div><script src="ve.js"></script><script>(async()=>{try{const [d,m,c]=await Promise.all([fetch('viec').then(r=>r.json()),...['moi','cu'].map(t=>fetch(t).then(r=>r.arrayBuffer()).then(b=>new Uint8Array(b)))]);for(let i=0;i<d.length;i++)await fetch('kq/'+i,{method:'POST',body:NTV.thuHieu(d[i][1],${W},${H},m,c)});await fetch('xong',{method:'POST'})}catch(e){const n=+location.search.slice(1);if(/37442|ngắt giữa chừng/.test(e.message)&&n<4)location.search='?'+(n+1);else fetch('loi',{method:'POST',body:String(e.stack||e)})}})()</script>`;
  const srv = http.createServer(async (q, s) => {
    const p = q.url.split('?')[0], cho = []; for await (const c of q) cho.push(c); const b = Buffer.concat(cho);
    if (p.startsWith('/kq/')) kq[+p.slice(4)] = b; else if (p === '/xong') het(); else if (p === '/loi') hong(new Error(b.toString()));
    s.end(p === '/' ? TRANG : p === '/ve.js' ? readFileSync(path.join(T, '..', 'web3d', 've.js')) : p === '/viec' ? readFileSync(viec) : p === '/moi' ? lat(vao, 0) : p === '/cu' ? lat(vao, 1) : '');
  });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const hoSo = mkdtempSync(path.join(GOC, 'hs')), con = spawn(trinhDuyet, V.thamSoTrinhDuyet({ tep: trinhDuyet, hoSo, url: `http://127.0.0.1:${srv.address().port}/` }), { stdio: 'ignore' }), hen = setTimeout(() => hong(new Error('trình duyệt không trả lời')), 240000);
  try { await xong; } finally { clearTimeout(hen); con.kill('SIGKILL'); srv.close(); srv.closeAllConnections(); }
  ds.forEach(([ten], n) => {
    let tong = 0, lon = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 3; c++) { const l = Math.abs(kq[n][((H - 1 - y) * W + x) * 4 + c] - chuan[n * W * H * 3 + (y * W + x) * 3 + c]); tong += l; if (l > 24) lon++; }
    assert.ok(tong / (W * H * 3) < .6 && lon / (W * H * 3) < .004, `${ten}: lệch trung bình ${(tong / (W * H * 3)).toFixed(2)}, ${lon} điểm lệch hẳn`);
  });
});

/* Bpy thật: cảnh nhỏ nhất, chỉ kiểm phần dựng, không vẽ. */
const coKho = coBpy && existsSync(path.join(NGUON, '..', '.kho_dem')) ? {} : { skip: 'không có bpy hoặc kho dựng sẵn' };
const CANH = (m) => `from phim import Phim, Doan\n${m}`;
async function chayCanh(ten, ma, dai, ts = ['nhanh']) {
  const d = path.join(GOC, ten), ra = path.join(d, 'ra'); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), ma);
  const r = await hoi(py, [path.join(T, '..', 'chay_canh.py'), ts[0], path.join(d, 'canh.py'), '640', '360', String(dai), ra], { hanGiay: 300 }); const doc = (f) => JSON.parse(readFileSync(path.join(ra, f), 'utf8'));
  return { r, ra, d, doc, nhac: r.ra.split('\n').filter((l) => l.startsWith('CẢNH BÁO')).join('\n'), loi: /"loi": "([^\n]*)", "tai_canh": (true|false)/.exec(r.ra) };
}

test('hai đoạn rừng và phố: đủ khung, tiếng cộng giờ của đoạn, có cảnh báo cắt máy', coKho, async () => {
  const wav = Buffer.alloc(44 + 24000); wav.write('RIFF', 0); wav.writeUInt32LE(24036, 4); wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22); wav.writeUInt32LE(24000, 24); wav.writeUInt32LE(48000, 28); wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34); wav.write('data', 36); wav.writeUInt32LE(24000, 40); for (let i = 0; i < 12000; i++) wav.writeInt16LE(Math.sin(i / 9) * 9000, 44 + i * 2);
  mkdirSync(path.join(GOC, 'hai'), { recursive: true }); writeFileSync(path.join(GOC, 'hai', 'giong_1.wav'), wav);
  const { r, ra, doc, nhac } = await chayCanh('hai', CANH(`def a(p):
    x = p.them('dom_dom', s=50, lan=-1.6, toc_do=12)
    p.may_theo(x, lech=(2.6, -5, 1.3), nhin=(0, 0, .8), tu=0, den=.5)
    p.may_theo(x, lech=(2.7, -5, 1.3), nhin=(0, 0, .8), tu=.5)
def b(p):
    x = p.them('dom_dom', s=30, lan=-1.6, toc_do=12); x.noi(1.2, 'Tới phố rồi các bạn ơi!')
    ${coFf ? "x.noi_theo_tieng(.25, 'giong_1.wav')" : 'pass'}
    p.may_theo(x, lech=(5, -3, 1.3), nhin=(0, 0, .8), tu=0, den=1.5)
    p.may_theo(x, lech=(-5, -3, 1.3), nhin=(0, 0, .8), tu=1.5)
def tao(): return [Doan('rung', 1, a), Doan('pho', 2.5, b, vao='hoa', trong=.5)]
`), 3.5);
  assert.equal(r.ma, 0, r.duoi.join('\n')); const p = doc('phim.json'), t = doc('them.json');
  assert.deepEqual([p.khung, p.doan.length, p.hinh.length, doc('canh.json').khung, doc('canh.json').khung_that, doc('doan_1/canh.json').khung], [84, 2, 84, 36, 24, 60]);
  assert.deepEqual(p.hinh[24].slice(0, 2), [1, 0]); assert.deepEqual(p.hinh[24][2].a, [0, 24]); assert.equal(p.hinh[36].length, 2);
  if (coFf) { assert.equal(t.tieng.length, 1); assert.ok(Math.abs(t.tieng[0][0] - 1.25) < 1e-6); }
  assert.match(nhac, /Đoạn 1: .*quá ngắn/); assert.match(nhac, /Đoạn 1: .*quá giống/); assert.match(nhac, /Đoạn 2: .*bỗng chạy sang/); assert.match(nhac, /Đoạn 2: .*nói dở/); assert.ok(existsSync(path.join(ra, 'doan_1', 'canh.bin')));
});

/** Bản chép của cảnh hai đoạn, đổi danh sách hình để có bao nhiêu khung tùy ý mà không phải dựng lại. */
function canhDai(ten, n) { const a = path.join(GOC, 'hai', 'ra'), b = path.join(GOC, ten); cpSync(a, b, { recursive: true }); const p = JSON.parse(readFileSync(path.join(b, 'phim.json'), 'utf8')); p.hinh = Array.from({ length: n }, (_, i) => p.hinh[i < 24 ? 12 + i : 36 + i % 40]); p.khung = n; writeFileSync(path.join(b, 'phim.json'), JSON.stringify(p)); return b; }
test('dọn khung đã gửi: phim giống từng byte; phim nhiều đoạn dài thêm thì bộ nhớ trang vẽ không phình theo', coKho.skip || !trinhDuyet || !coFf || process.platform !== 'linux' ? { skip: 'cần Linux, bpy, trình duyệt và ffmpeg' } : {}, async (tt) => {
  const ve = async (ten, n, rong, cao, them, baoKhung) => { process.env.NTV_VE_THEM = `ao=0&kv=0&mt=0&nhe=1${them}`; const ra = path.join(GOC, `${ten}.mp4`); try { await V.veNhanh({ thuMucCanh: canhDai(ten, n), tepRa: ra, rong, cao, tong: n, trinhDuyet, tietKiem: null, baoKhung }); } finally { delete process.env.NTV_VE_THEM; } return readFileSync(ra); };
  const [a, b] = await Promise.all([ve('khong_don', 36, 320, 180, '&don=0'), ve('don_luon', 36, 320, 180, '&don=1')]); assert.ok(a.length > 10000 && a.equals(b), 'hai phim phải giống từng byte');
  /** Bộ nhớ riêng của tiến trình vẽ trang nặng nhất do bài này mở, MB. */
  const nho = () => { let m = 0; const cha = new Map(readdirSync('/proc').filter((x) => /^\d+$/.test(x)).map((p) => { try { return [+p, +readFileSync(`/proc/${p}/stat`, 'utf8').split(') ').at(-1).split(' ')[1]]; } catch { return [+p, 0]; } })), cua = (p) => { for (; p > 1; p = cha.get(p) ?? 0) if (p === process.pid) return true; return false; }; for (const p of cha.keys()) try { if (cua(p) && readFileSync(`/proc/${p}/cmdline`, 'utf8').includes('type=renderer')) m = Math.max(m, +/^Pss:\s+(\d+)/m.exec(readFileSync(`/proc/${p}/smaps_rollup`, 'utf8'))[1] / 1024); } catch { /* vừa tắt */ } return m; };
  const do_ = []; await ve('dai', 130, 1280, 720, '', (n) => { if (n > 24 && n % 3 === 0) do_.push(Math.round(nho())); }); const phinh = Math.max(...do_) - Math.min(...do_); tt.diagnostic(`bộ nhớ trang vẽ ${Math.min(...do_)} đến ${Math.max(...do_)} MB; không dọn thì thêm ${Math.round(106 * 1280 * 720 * 4 / 2 ** 20)} MB`);
  assert.ok(do_.length > 20 && phinh < 220, `phình ${phinh} MB: ${do_.join(' ')}`);
});

test('chỉ vẽ vài khung quanh chỗ hòa hai đoạn: đúng hình, và xem thử cả phim ra ảnh', coKho.skip || !trinhDuyet || !coFf ? { skip: 'thiếu bpy, trình duyệt hoặc ffmpeg' } : {}, async () => {
  const id = 'thunoidoan', d = path.join(process.env.NTV_DU_AN, id), canh = path.join(d, 'canh.py'), env = { ...process.env, NTV_PYTHON: py, NTV_TRINH_DUYET: trinhDuyet }; mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'viec.json'), JSON.stringify({ dai: 3, ti_le: 'ngang' }));
  for (const k of ['hoa', 'quet']) {
    writeFileSync(canh, CANH(`def a(p): x = p.them('gio', s=50, lan=-1.6, toc_do=8); p.quay('ngang_mat', x, tu=0, den=1.5)\ndef tao(): return [Doan('pho', 1.5, a), Doan('rung', 1.5, a, vao='${k}')]`)); rmSync(path.join(d, 'xem_dai.png'), { force: true });
    const x = await hoi(process.execPath, [path.join(T, '..', 'xem_thu.mjs'), id, 'dai'], { hanGiay: 200, env }); assert.equal(x.ma, 0, x.duoi.join('\n')); assert.match(x.ra, /Đã dựng xong ảnh ghép/); assert.ok(existsSync(path.join(d, 'xem_dai.png')));
    const c = await chuanBiCanh({ canh, dai: 3, rong: 640, cao: 360 }), ve = (ten, anhTai) => V.veNhanh({ thuMucCanh: c.thuMuc, tepRa: path.join(d, ten), rong: 160, cao: 90, anhTai, trinhDuyet }); assert.equal(c.coSan, true);
    await ve('k_%02d.png', [30, 38, 40]); await ve('rieng.png', 38); assert.ok(readFileSync(path.join(d, 'k_02.png')).equals(readFileSync(path.join(d, 'rieng.png'))), `${k}: vẽ chung hay vẽ riêng phải ra một hình`);
  }
});

test('lỗi trong cách nối đoạn quay về cho Claude sửa', coKho, async () => {
  const than = "    x = p.them('dom_dom', s=50); p.may_theo(x, tu=0)\n";
  for (const [ten, ma, re] of [
    ['l1', `def a(p):\n${than}def tao(): return [Doan('rung', 1, a), Doan('rung', 1, a)]`, /cộng lại phải đúng 3 giây/],
    ['l2', `def tao():\n    p = Phim('rung', giay=3)\n${than}    p.chuyen(1.5, 'den'); return p`, /không có chỗ cắt máy nào ở giây 1\.5/],
    ['l3', `def tao():\n    p = Phim('rung', giay=3)\n${than}    p.chuyen(1.5, 'xoay'); return p`, /Dòng 5 của canh\.py: ValueError: không có kiểu chuyển cảnh/],
    ['l4', `def tao(): return [1, 2]`, /danh sách Doan/],
    ['l5', `def a(p):\n${than}def tao(): return [Doan('bien', 3, a)]`, /Dòng \d+ của canh\.py: .*không có bối cảnh 'bien'/],
    ['l6', `def a(): pass\ndef tao(): return [Doan('rung', 3, a)]`, /Dòng \d+ của canh\.py: .*hàm a phải nhận đúng một tham số/],
    ['l7', `def a(p):\n    x = p.them('dom_dom', s=50); p.may_theo(x, tu=4)\ndef tao(): return [Doan('rung', 3, a)]`, /Đoạn .*3 giây|đoạn này chỉ dài 3 giây/],
    ['l8', `def a(p):\n${than}def b(p):\n    p.them('khong_co')\ndef tao(): return [Doan('rung', 1, a), Doan('rung', 2, b)]`, /Đoạn 2: Dòng \d+ của canh\.py: .*không có nhân vật/],
  ]) { const { r, loi } = await chayCanh(ten, CANH(ma), 3); assert.equal(r.ma, 3, ten); assert.match(loi[1], re); assert.equal(loi[2], 'true'); }
});

test('ghép bằng Blender: màu ghi và gắn nhãn BT.709 như máy vẽ nhanh, có tiếng hay không', coKho.skip || !coFf ? { skip: 'thiếu bpy hoặc ffmpeg' } : {}, async () => {
  const r = await python(`
import os, subprocess, tempfile, phim, wave
d = tempfile.mkdtemp(); ra = []
for i in range(1, 25): C.ghi_anh(os.path.join(d, f'f_{i:04d}.png'), np.full((90, 160, 3), (18, 60, 47), np.uint8))
with wave.open(os.path.join(d, 'a.wav'), 'wb') as w: w.setparams((1, 2, 8000, 0, 'NONE', '')); w.writeframes(bytes(8000))
for tieng in ((), [(.2, os.path.join(d, 'a.wav'))]):
    m = os.path.join(d, 'x.mp4'); phim.ghep(d, m, tieng, 1.); q = subprocess.run([phim.tim_ffmpeg(), '-i', m, '-vf', 'scale=in_color_matrix=bt709:in_range=tv,format=rgb24', '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True); ra.append([list(q.stdout[:3]), 'bt709' in q.stderr.decode(), 'Audio' in q.stderr.decode()])
print(json.dumps(ra))`);
  for (const [i, [mau, nhan, am]] of r.entries()) { assert.ok(mau.every((x, k) => Math.abs(x - [18, 60, 47][k]) <= 3), mau.join()); assert.ok(nhan); assert.equal(am, i === 1); }
});

test('vòng tròn, sao khép vào cả hai mắt của mười nhân vật; tâm không nhảy sang người khác giữa chừng', coKho, async () => {
  const r = await hoi(py, [path.join(T, 'mat_trong_lo.py')], { hanGiay: 200 }); assert.equal(r.ma, 0, r.duoi.join('\n')); const ds = JSON.parse(r.ra.trim().split('\n').at(-1));
  assert.equal(ds.length, 56); assert.deepEqual(ds.filter((x) => x[4] < 0), []);
  // hai xe đổi thứ hạng gần giữa hình đúng lúc vòng tròn đang khép
  const { doc, r: k } = await chayCanh('nhay', CANH(`def tao():
    p = Phim('pho', giay=3)
    a = p.them('ho', s=25.5, lan=-2.1, toc_do=16); b = p.them('te', s=52, lan=2.1, toc_do=5)
    p.may_dung(p.ven_duong(92, 0, 2.4), p.ven_duong(60, 0, 2), tieu_cu=32)
    p.chuyen(3, 'tron'); return p`), 3);
  assert.equal(k.ma, 0, k.duoi.join('\n')); const v = doc('phim.json').hinh.filter((x) => x.length === 3).map((x) => x[2].v);
  assert.ok(v.length === 24 && v.every((x, i) => !i || Math.abs(x[0] - v[i - 1][0]) < .02), v.map((x) => x[0]).join(' '));
});

test('lời nói bị hiệu ứng vào đoạn che thì được nhắc', coKho, async () => {
  const { nhac, r } = await chayCanh('che', CANH(`def a(p):
    x = p.them('dom_dom', s=50); p.may_theo(x, lech=(2.6, -5, 1.3), nhin=(0, 0, .8), tu=0); x.noi(CHO, 'Xin chào')
def tao(): return [Doan('rung', 2, a), Doan('rung', 2, a, vao='den', trong=2)]`.replace('CHO', '.05')), 4);
  assert.equal(r.ma, 0, r.duoi.join('\n')); assert.match(nhac, /Đoạn 2: hiệu ứng ở giây 0 che mất lúc dom_dom/); assert.doesNotMatch(nhac, /Đoạn 1: hiệu ứng/);
});

test('phim cũ một đoạn, cắt thẳng: không sinh phim.json, không đổi gì trong canh.json', coKho, async () => {
  const { r, ra, doc } = await chayCanh('cu', CANH("def tao():\n    p = Phim('rung', giay=1); x = p.them('dom_dom', s=50)\n    p.may_theo(x, tu=0); return p"), 1);
  assert.equal(r.ma, 0, r.duoi.join('\n')); assert.ok(!existsSync(path.join(ra, 'phim.json'))); const c = doc('canh.json'); assert.deepEqual([c.khung, c.gio, c.theo, c.khung_that], [24, undefined, undefined, undefined]); assert.equal(doc('them.json').doan, undefined);
});

/* Hàng đợi với bộ dựng giả: ve_gia ghi phim.json khi canh.py có chữ DOAN. */
test('hàng đợi vẽ phim nhiều đoạn, kho cảnh kiểm đủ từng đoạn, xem thử đúng khung của cả phim', coFf ? {} : { skip: 'máy không có ffmpeg' }, async () => {
  const h = new HangDoi(), id = 'nhieudoan1', d = h.d(id), v = { id, dai: 2, chat_luong: 'nhap', trang_thai: 'cho', canh_xong: true, xep_luc: 1, tao_luc: 1, nhan_vat: [], loi_thoai: [], prompt: 'x', boi_canh: 'rung', tieu_de: 'x' };
  mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), '# DOAN\n'); h.ds.set(id, v); h.luu(v); const buoc = new Set(); h.keTiep();
  for (let i = 0; i < 1500 && !['xong', 'loi'].includes(v.trang_thai); i++) { buoc.add(v.buoc); await new Promise((r) => setTimeout(r, 10)); }
  assert.equal(v.trang_thai, 'xong', v.loi); assert.equal(v.khung, 48); assert.equal(v.may, 'NHANH', v.nhac_ve); assert.ok(buoc.has('Đang dựng đoạn 2 trên 2'), [...buoc].join('; '));
  const g = { canh: path.join(d, 'canh.py'), dai: 2, rong: 640, cao: 360 }, a = await chuanBiCanh(g); assert.equal(a.coSan, true);
  writeFileSync(path.join(a.thuMuc, 'doan_1', 'canh.bin'), ''); assert.equal((await chuanBiCanh(g)).coSan, false, 'đoạn sau bị cụt thì dựng lại'); assert.equal((await chuanBiCanh(g)).coSan, true);
});

test('ô Chuyển cảnh và nhiều bối cảnh trong yêu cầu, lời nhắc hiểu lời tả chuyển cảnh', () => {
  const YC = { prompt: 'Hổ từ rừng sang phố, chuyển cảnh mờ dần', boi_canh: 'rung', chat_luong: 'nhap', dai: 8, nhan_vat: [{ ten: 'ho' }], loi_thoai: [] };
  const nhac = (d) => loiNhac({ id: 'abc123', ...docYeuCau({ ...YC, ...d }).yc }), cc = (d) => /\nChuyển cảnh: (.*)/.exec(nhac(d))[1];
  assert.equal(docYeuCau(YC).yc.chuyen_canh, 'tu_chon'); for (const [k, x] of Object.entries(CHUYEN_CANH)) assert.ok(cc({ chuyen_canh: k }).startsWith(x.nhac));
  assert.match(cc({}), /"mờ dần".*'hoa'.*"sang phố".*Doan.*"một lúc sau"/);
  const n = nhac({ boi_canh_them: ['pho', 'rung'] }); assert.match(n, /Bối cảnh: phim đi qua đúng các nơi sau theo thứ tự.*'rung' \(đường rừng\), rồi 'pho' \(thành phố\), rồi 'rung'/);
  assert.match(nhac({}), /Bối cảnh: 'rung' \(đường rừng\); chỉ thêm nơi khác/); assert.match(nhac({ boi_canh: 'tu_chon' }), /nhiều đoạn/);
  for (const [d, re] of [[{ chuyen_canh: '__proto__' }, /chuyển cảnh/], [{ boi_canh_them: ['constructor'] }, /Bối cảnh/], [{ boi_canh_them: ['pho', 'rung', 'pho'] }, /tối đa 3/], [{ boi_canh: 'tu_chon', boi_canh_them: ['pho'] }, /nơi mở phim/]]) assert.throws(() => docYeuCau({ ...YC, ...d }), re);
  const { chuyen_canh, ...cu } = docYeuCau(YC).yc; assert.ok(loiNhac({ id: 'abc123', ...cu }).includes(CHUYEN_CANH.tu_chon.nhac), 'phim làm từ bản app trước vẫn sửa được');
  const hd = readFileSync(path.join(T, '..', 'HUONG_DAN_CLAUDE.md'), 'utf8'); for (const k of ['hoa', 'quet', 'den', 'trang', 'tron', 'lia', 'sao', 'soc', 'son']) assert.ok(hd.includes(`'${k}'`), k); assert.ok(!/Mỗi cảnh một bối cảnh/.test(hd));
});

test('hỏi chỗ đứng của diễn viên lúc đang viết đoạn có hòa: số khung vẫn khớp', { skip: coBpy ? false : 'máy này chưa có bpy', timeout: 300e3 }, async () => {
  const r = await hoi(py, [path.join(T, 'kiem_hoa_dien_vien.py')], { hanGiay: 280 }); assert.equal(r.ma, 0, r.duoi.join('\n'));
  const [, duoi, co, can] = r.ra.match(/KQ (\d+) (\d+) (\d+)/).map(Number); assert.ok(duoi > 0, 'phải có khung hòa thì bài này mới có ích'); assert.equal(co, can);
});
