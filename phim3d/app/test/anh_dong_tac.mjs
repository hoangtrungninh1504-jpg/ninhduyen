// Vẽ lại hình chuyển động nhỏ của mọi động tác có sẵn và ghi bảng app/dong_tac_san.json:
//   node app/test/anh_dong_tac.mjs <thư mục tạm> [số việc cùng lúc] [mã...]     (cần NTV_PYTHON có bpy, pillow; NTV_TRINH_DUYET; ffmpeg)
// Có mã thì chỉ vẽ lại các mã đó, các dòng khác của bảng giữ nguyên. Động tác không dựng được thì không vào bảng và in ra LOI.
import { execFile, execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { canhDongTac, hinhSan, khungChup, thamSoGhep } from '../dong_tac_kho.mjs';
import { veNhanh } from '../ve_nhanh.mjs';

const [tam, cung = '4', ...chi] = process.argv.slice(2), PY = process.env.NTV_PYTHON || 'python3', APP = path.resolve(import.meta.dirname, '..'), BANG = path.join(APP, 'dong_tac_san.json');
const chay = (l, t, o) => new Promise((ok, hong) => execFile(l, t, { maxBuffer: 1 << 27, ...o }, (e, ra, loi) => (e ? hong(new Error(`${ra}\n${loi}`.split('\n').filter((x) => /"loi"|Error/.test(x)).join(' ').slice(0, 300) || e.message)) : ok(ra))));
const K = JSON.parse(execFileSync(PY, ['-c', `import sys,json; sys.path.insert(0, sys.argv[1]); import dong_tac as D, nhay_mua as N, tuong_tac as T, cam_xuc_than as C
def kia(*b):
    r = {}
    for d in b:
        for k, v in d.items(): r.setdefault(v, []).append(k)
    return r
print(json.dumps(dict(ten=D.TEN, tay=D.CAC_CU_CHI, khac=kia(D._KHAC, D.CU_CHI_KHAC), dieu={k: v['ten'] for k, v in N.DIEU.items()}, tt={k: v[:2] for k, v in T.TUONG_TAC.items()}, cx={k: (v['ten'] if isinstance(v, dict) else v[0]) for k, v in C.CAM_XUC.items()})))`, path.join(APP, '..', 'nguon')], { maxBuffer: 1 << 24 }).toString().trim().split('\n').at(-1));
const gon = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd').toLowerCase().replace(/[^a-z0-9]+/g, '_'), hoa = (s) => s[0].toUpperCase() + s.slice(1), LAN = ['be_na', 'anh_tuan', 'chi_linh', 'cu_ti', 'chi_hoa_the_thao', 'ban_bin'];
const DOI = { dua_nhan: ['chi_linh', 'be_na'], cong: ['anh_tuan', 'be_na'], om: ['ba_ngoai', 'be_na'], khoac_vai: ['cu_ti', 'ban_bin'], dat_tay: ['chi_linh', 'be_bong'], dau_vo: ['cu_ti', 'ban_bin'], dap_tay: ['ban_mai', 'ban_bin'] };
const ds = []; const them = (ma, x) => ds.push({ ma: `ds_${gon(ma)}`, ...x });
for (const t of K.ten.nguoi) { const nhom = K.tay.includes(t) ? 'ban_tay' : /^(đi|chạy)( |$)|chân sáo/.test(t) ? 'di_lai' : 'hang_ngay', i = ds.length; them(t, { ten: hoa(t), nhom, goi: nhom === 'di_lai' ? 'di' : 'lam', goc: t, mau: [t === 'đi già' ? 'ong_noi' : t === 'nấu ăn' || t === 'nếm thử' ? 'dau_bep_tam' : LAN[i % LAN.length]], ...(K.khac[t] ? { tim: K.khac[t].join(' ') } : {}) }); }
for (const [k, t] of Object.entries(K.dieu)) if (!k.endsWith('_doi')) them(`nhay_${k}`, { ten: t, nhom: k === 'bon_chan' ? 'con_vat' : 'nhay_mua', goi: 'nhay', goc: k, mau: [k === 'bon_chan' ? 'cv_cho4' : k === 'robot' ? 'rb_ti_tach' : k === 'dan_gian' ? 'co_lan' : LAN[ds.length % LAN.length]], tim: 'nhay mua dieu' });
for (const [k, t] of Object.entries(K.cx)) if (k !== 'binh_thuong') them(`cx_${k}`, { ten: t, nhom: 'cam_xuc', goi: 'dien', goc: k, mau: [{ say: 'anh_tuan', yeu: 'chi_linh' }[k] ?? LAN[ds.length % 4]] });
for (const [k, [t, n]] of Object.entries(K.tt)) if (k !== 'cuoi') them(`tt_${k}`, { ten: t, nhom: n > 1 ? 'hai_nguoi' : 'do_vat', goi: 'tuong_tac', goc: k, mau: n > 1 ? DOI[k] ?? ['anh_tuan', 'chi_linh'] : [LAN[ds.length % LAN.length]] });
const CON = { bon_chan: ['bốn chân', ['cv_meo4', 'cv_cho4', 'cv_ho4', 'cv_ngua4']], chim: ['chim', ['cv_vet']], ca: ['cá', ['cv_ca_canh']], con_trung: ['ong, bướm', ['cv_buom']] };
for (const [l, [chu, ai]] of Object.entries(CON)) for (const t of K.ten[l]) them(t, { ten: `${hoa(t.replace(/^(4|chim|cá|côn trùng) /, ''))} (${chu})`, nhom: 'con_vat', goi: 'lam', goc: t, mau: [/phi|kiệu/.test(t) ? 'cv_ngua4' : ai[ds.length % ai.length]] });

const cu = existsSync(BANG) ? JSON.parse(readFileSync(BANG, 'utf8')) : [], xong = new Map(chi.length ? cu.map((x) => [x.ma, x]) : []), viec = ds.filter((x) => !chi.length || chi.includes(x.ma)); let loi = 0;
async function ve(x) {
  const d = path.resolve(tam, x.ma); rmSync(d, { recursive: true, force: true }); mkdirSync(d, { recursive: true }); writeFileSync(path.join(d, 'canh.py'), canhDongTac(x));
  const ra = await chay(PY, [path.join(APP, 'chay_canh.py'), 'nhanh', 'canh.py', '320', '320', '12', path.join(d, 'ra')], { cwd: d }), het = Number(/^HET ([\d.]+)/m.exec(ra)[1]), [k, giay] = khungChup(x, het);
  await veNhanh({ thuMucCanh: path.join(d, 'ra'), tepRa: path.join(d, 'k_%02d.png'), rong: 320, cao: 320, tong: 1, anhTai: k });
  await chay('ffmpeg', thamSoGhep(existsSync(path.join(d, 'k_00.png')) ? 0 : 1, 'anh.png'), { cwd: d });
  // khung đại diện: dáng khác với dáng đầu nhiều nhất
  const kh = Number((await chay(PY, ['-c', "import sys,numpy as np;from PIL import Image;I=Image.open(sys.argv[1]).convert('RGB');I.save(sys.argv[2],'WEBP',quality=68,method=6);a=np.asarray(I,float);n=a.shape[0]//4;o=[a[j//4*n:(j//4+1)*n,j%4*n:(j%4+1)*n] for j in range(16)];print(int(np.argmax([abs(q-o[0]).mean() for q in o])))", path.join(d, 'anh.png'), path.join(APP, 'web', hinhSan(x.ma))])).trim());
  xong.set(x.ma, { ...x, giay, khung: kh });
}
await Promise.all(Array.from({ length: Number(cung) }, async () => { for (let x; (x = viec.shift());) try { const t = Date.now(); await ve(x); console.log('OK', x.ma, `${Math.round((Date.now() - t) / 1000)}s`); } catch (e) { loi++; console.log('LOI', x.ma, e.message.slice(0, 300)); } }));
const bang = ds.filter((x) => xong.has(x.ma)).map((x) => xong.get(x.ma)); writeFileSync(BANG, `[\n${bang.map((x) => JSON.stringify(x)).join(',\n')}\n]\n`);
console.log(`${bang.length} động tác, ${Math.round(bang.reduce((n, x) => n + statSync(path.join(APP, 'web', hinhSan(x.ma))).size, 0) / 1024)} KB, ${loi} lỗi`);
