"""Xe chạy ngược, lùi, quay đầu, rẽ, tấp lề, drift, húc nhau: số liệu chuyển động. python kiem_xe_re.py pho|rung"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import bpy, lai_xe, cho_re
from phim import Phim

LOI = []; BC = sys.argv[1]; d = lambda x: math.degrees(x)
def dung(dk, loi):
    if not dk: LOI.append(f'{BC}: {loi}')
def gan(a, b, e, loi): dung(abs(a-b) <= e, f'{loi}: {a:.2f}, cần {b:.2f}')
def lien(n, giay):
    """Không giật: mỗi khung đi dưới 1 m, xoay dưới 16 độ, cao thấp dưới 0,2 m."""
    X = np.array([[*n._vi_tri(t)[0], n._vi_tri(t)[1]] for t in np.arange(0, giay, 1/24)]); D = np.abs(np.diff(X, axis=0)); dung(np.hypot(D[:, 0], D[:, 1]).max() < 1 and D[:, 2].max() < .2 and d(D[:, 3].max()) < 16, f'{n.ten} bị giật ở giây {np.hypot(D[:, 0], D[:, 1]).argmax()/24:.2f}: {np.hypot(D[:, 0], D[:, 1]).max():.2f} m, cao {D[:, 2].max():.2f} m, xoay {d(D[:, 3].max()):.0f} độ mỗi khung')
def chay(p, kieu='bam_ngang'): p.quay(kieu, p.nv[0], tu=0, den=p.giay); p.hoan_tat(); [lien(n, p.giay) for n in p.nv]; return p
ngang = lambda p, n, t: (lambda P, Q, h: (P.x-Q.x)*math.cos(h)+(P.y-Q.y)*math.sin(h))(n._vi_tri(t)[0], *p.duong(n.s0+n._s(t)))

# 1. chạy ngược, quay đầu, lùi, tấp lề, drift
p = Phim(BC, giay=8); p.tu_dong(True)
a = p.them('ho', s=60, lan=-1.6, toc_do=10); b = p.them('bac_buyt', s=150, lan=1.8, toc_do=9, nguoc=True); c = p.them('gio', s=230, lan=-1.7, toc_do=10); e = p.them('lam_lam', s=300, lan=-1.7, toc_do=8)
xq = a.quay_dau(3); xl = b.lui(1.5); b.toc(xl+1, 8); xt = b.tap_le(6); c.drift(1, 'trai', dai=3.2); c.drift(5, 'trai', vong=1, dai=2); xe = e.lui(2, met=6, trong=2)
chay(p)
gan(d(a._vi_tri(7)[1]-p.duong(a.s0+a._s(7))[1]), 180, 1, 'quay đầu xong mũi xe'); dung(a._lan(7) > 1.5 and a._chieu(7) == -1 and a._s(7.5) < a._s(6.5), 'quay đầu xong phải chạy ngược ở làn dương'); gan(ngang(p, a, 7), a._lan(7), .1, 'làn sau khi quay đầu')
dung(b._chieu(0) == -1 and b._s(1) < -5 and b._lan(.5) > 1.5, 'chạy ngược chiều thì s giảm'); gan(b._q(xl)-max(b._q(t) for t in np.arange(1.5, xl, .05)), -5, .2, 'quãng lùi của xe ngược chiều'); dung(b.vet[int((xl-1)*24)+1]['v'] < -1, 'đang lùi thì tốc độ âm')
dung(abs(b._q(7.99)-b._q(xt)) < .05 and b._lan(7.9) > 3, 'tấp lề phải dừng sát mép đường'); gan(e._s(xe)-e._s(2.9), -6, .3, 'lùi 6 mét'); gan(e._s(7.5), e._s(xe), .01, 'lùi xong đứng yên')
gan(d(c._vi_tri(7.4)[1]-p.duong(c.s0+c._s(7.4))[1]), 360, 1, 'quay vòng đủ một vòng'); dung(any(w['loai'] == 'truot' for w in c.viec_hd), 'drift phải có khói, vệt bánh')
q = [o for o in p.ke_hoach_am(True)['lop'] if o['kieu'] == 'am']; dung({'bip_lui', 'lop_rit'} <= {l['ten'] for l in q}, f'tiếng tự động: {[l["ten"] for l in q]}')
H = p.lam_hu(); dung(np.isfinite(H['hat']).all(), 'hạt khói bị hỏng')
f = next(k for k in bpy.data.actions) if bpy.data.actions else None; dung(f is not None, 'chưa ghi chuyển động')

# 2. rẽ vào từng bên, hai chiều chạy; đúng đường nhánh
ds = cho_re.ds(BC); dung(len(ds) >= 6, 'quá ít chỗ rẽ'); thu = [(next(x for x in ds if x['phia'] == ph and (80 if ph > 0 else 160) < x['s'] < 500), ph, ch) for ph, ch in ((1, 1), (-1, -1))]
p = Phim(BC, giay=6); xe = []
for (cho, ph, ch), ten in zip(thu, ('ho', 'gio')):
    n = p.them(ten, s=cho['s']-ch*30, lan=-1.6*ch, toc_do=9, nguoc=ch < 0); xe.append((n, n.re(2.6, 'trai' if ph*ch > 0 else 'phai', drift=ph < 0), cho))
chay(p)
for n, t, cho in xe:
    dung(n._chieu(5.5) == 0, f'{n.ten} chưa vào đường nhánh: {p.nhac_hu}'); P, h, _, _ = n._vi_tri(5.5); gan(d(math.remainder(h-cho['h'], 2*math.pi)), 0, 1, 'hướng ở đường nhánh'); C = cho_re.diem(p, cho, 0.); dv = (math.sin(cho['h']), -math.cos(cho['h'])); dung((P.x-C.x)*dv[0]+(P.y-C.y)*dv[1] > 12, 'phải đi sâu vào nhánh'); dung(abs((P.x-C.x)*math.cos(cho['h'])+(P.y-C.y)*math.sin(cho['h'])) < cho['nua'], 'ra ngoài lòng nhánh')
dung(not p.nhac_hu, f'rẽ đúng chỗ thì không nhắc gì: {p.nhac_hu}')

# 3. húc nhau: cùng chiều, đối đầu; chạm đúng giây, không báo đâm nhầm, đồ rơi nằm trên đường
p = Phim(BC, giay=6); p.tu_dong(True); a = p.them('ho', s=100, lan=-1.6, toc_do=10); b = p.them('bac_buyt', s=136, lan=-1.6, toc_do=0); a.va(b, 3, roi='trai_cay')
x = p.them('gio', s=230, lan=-1.7, toc_do=6); y = p.them('lam_lam', s=272, lan=1.7, toc_do=6, nguoc=True); x.va(y, 3, roi=None); chay(p)
for m, n in ((a, b), (x, y)): k = m._cach_cham(n, 3); dung(k is not None and abs(k) < .12, f'{m.ten}, {n.ten} phải chạm nhau đúng giây 3: {k}'); k = m._cach_cham(n, 4); dung(k is None or k > .3, f'{m.ten}, {n.ten} phải bật ra: {k}')
dung(not any('đâm vào nhau' in l for l in p.nhac_hu), f'{p.nhac_hu}'); dung(min(a.xe.matrix_world.to_scale()) > 0, 'co giãn'); bep = [np.linalg.norm(v['M'][:3, 1]) for v in a.vet]; dung(min(bep) < .85 and max(bep) > 1.02, 'xe phải bẹp rồi bật phồng'); gan(bep[-2], 1, .01, 'xong phải về dáng cũ')
roi = [o for o in bpy.context.scene.objects if o.name.startswith('DoRoi_')]; dung(len(roi) >= 4, 'thiếu đồ rơi'); dung('va_cham' in {l['ten'] for l in p.ke_hoach_am(True)['lop']}, 'thiếu tiếng va')
a_, b_ = Phim(BC, giay=4), None; h = a_.them('ho', s=60, toc_do=12, lan=-1.6); k = a_.them('gio', s=45, toc_do=10, lan=1.8); h.re(2, 'trai', o=500); h.va(k, .5, roi=None); a_.quay('bay', h, tu=0, den=4); a_.hoan_tat(); dung(any('bỏ qua' in l for l in a_.nhac_hu) and h._chieu(3.9) == 1, 'rẽ khi ở xa chỗ rẽ: bỏ lệnh, nhắc, xe vẫn trên đường'); lien(h, 4)

# 4. cảnh cũ không đi qua lai_xe
p = Phim(BC, giay=3); n = p.them('gio', s=60, lan=-1.7, toc_do=12); n.doi_lan(1, 1.5, trong=1); goc = lai_xe.CuaXe._cho_dung; lai_xe.CuaXe._cho_dung = None
try: chay(p)
except TypeError: LOI.append(f'{BC}: cảnh thường lại gọi tới lai_xe')
finally: lai_xe.CuaXe._cho_dung = goc
dung(not n.viec_lai and n._q(2) == n._s(2), 'xe thường phải y như trước')
print(json.dumps(dict(loi=LOI), ensure_ascii=False))
