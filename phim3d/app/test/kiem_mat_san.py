"""Người và đồ vật cùng đứng đúng mặt đất: trên cầu, vỉa hè cầu, cạnh cọc và rào, bờ suối dốc. python kiem_mat_san.py <mã bối cảnh>"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import *
import may_quay, mat_san
bc = sys.argv[1]; p = Phim(bc, giay=2); pho = 'pho' in bc; c = may_quay.Can(p); K = p.kho_tn; loi = []
def can(dung, ten):
    if not dung: loi.append(ten)
def san(s, n): P = p.ven_duong(s, n, 0); return c.cao_dat(P.x, P.y, P.z + 1.2) - P.z
ten = {o.name.split('.')[0] for o in bpy.data.collections['BOI_CANH'].all_objects}
for t in (mat_san.CAU[1:] + ('PHO_Dat', 'PHO_VachKe', 'PHO_QuangTruong') if pho else mat_san.CAU[:1] + mat_san.RAO + ('DiaHinh', 'MatDuong', 'VeDuong')): can(t in ten, f'bối cảnh không còn vật tên {t}: sửa mat_san.py')

cau = [(s, n, .2 if abs(n) > 6.5 else 0) for s in range(414, 499, 7) for n in (-8.5, -7, -5.5, -3, 3, 5.5, 7, 8.5)] if pho else [(s, n, 0) for s in np.arange(378, 389, 1.5) for n in (-4.4, -3.2, -2.7, 2.7, 3.2, 4.4)]
for s, n, z in cau:
    can(abs(san(s, n) - z) < .03, f'trên cầu mét {s} ngang {n}: chân người lệch {san(s, n) - z:.2f} m'); P = p.ven_duong(s, n, 0); d = K.mat_dat(P.x, P.y, P.z) - P.z; can(abs(d - z) < .03, f'trên cầu mét {s} ngang {n}: đồ vật lệch {d - z:.2f} m')
if not pho:
    for s in range(18, 570, 9):      # cọc tiêu cách 18 mét ở lề 5,3 m, rào quanh 7,4 m
        for n in (-7.4, -5.3, 5.3, 7.4): can(san(s, n) < .5 or abs(san(s, n) - san(s, n + .4)) < .5, f'mét {s} ngang {n}: đứng trên nóc cọc hoặc rào {san(s, n):.2f}')

# người đi thật từ đường qua cầu: chân không tụt khỏi mặt cầu
s0, s1, n = (404, 424, 7.2) if pho else (372, 395, 3.3); a = p.dien_vien('be_na', s=s0, ngang=n); a.di(0, s=s1, ngang=n, den=1.9); p.may_dung(p.ven_duong(s0 - 3, 0, 2), a, 30); p.hoan_tat()
lech = [v['P'].z - p.ven_duong(s0 + (s1 - s0) * min(1, max(0, i - 1) / 24 / 1.9), n, 0).z for i, v in enumerate(a.vet)]; can(-.15 < min(lech) and max(lech) < .35, f'đi qua cầu mà chân từ {min(lech):.2f} tới {max(lech):.2f} m so với mặt đường')

# đồ đặt ra ngoài thành cầu thì vào lại trong; bờ suối dốc thì nhích ra chỗ bằng
for ma, s, n in (('dv_ghecvn', 448, 6.2), ('dv_ghecvn', 455, 11.5), ('dv_ghecvn', 430, -8)) if pho else (('dv_hopqua', 384, 5.3), ('dv_ghecvn', 391.5, 7), ('dv_ghecvn', 375, -7), ('dv_leutri', 250, 9)):
    K.do_vat(ma, s, n, 0., 1., 0., None); o = K.vat[-1]['o']; bpy.context.view_layer.update(); V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); d = V[V[:, 2] < V[:, 2].min() + .03][::5]
    h = [max(c.cao_dat(x, y, p.ven_duong(s, 0, 0).z + 1.2), -50) - z for x, y, z in d]; can(-.25 < min(h) and max(h) < .55, f'{ma} mét {s} ngang {n}: chân đồ so với đất từ {-max(h):.2f} tới {-min(h):.2f} m')

# lời nhắc: trùng rào, ngoài thành cầu, nửa dưới đường nửa trên vỉa hè; đứng đúng, chạy lướt qua thì không nhắc
p = Phim(bc, giay=2); K = p.kho_tn
if pho: p.dien_vien('anh_tuan', s=490, ngang=11.2); p.dien_vien('be_na', s=450, ngang=7.5); p.dien_vien('co_lan', s=240, ngang=7.2); K.do_vat('dv_ghecvn', 240, 5.85, 0., 1., 0., None); K.do_vat('dv_ghecvn', 232, 7.6, 0., 1., 0., None)
else: a = p.dien_vien('anh_tuan', s=27, ngang=0); p.dien_vien('be_na', s=384, ngang=3.4); b = p.dien_vien('co_lan', s=205, ngang=-5); R = K
if not pho:      # tìm chỗ đúng hàng rào
    V = np.array([(bpy.data.objects['HangRao'].matrix_world @ v.co)[:] for v in bpy.data.objects['HangRao'].data.vertices]); q = next((float(s), float(n)) for s in np.arange(20, 300, .5) for n in np.arange(6.5, 9, .1) if (np.hypot(*(V[:, :2] - np.array(p.ven_duong(float(s), float(n), 0))[:2]).T) < .05).sum() > 2); p.dien_vien('ban_bin', s=q[0], ngang=q[1]); b.di(0, s=205, ngang=-12, den=1.9)
p.may_dung(p.ven_duong(200, 0, 2), p.ven_duong(206, 0, 1), 30); p.hoan_tat(); N = [x for x in K.canh_bao() if 'chắn lối' not in x]
can(len(N) == (2 if pho else 1) and ((any('ngoài thành cầu' in x and 'Tuấn' in x for x in N) and any('nửa trên vỉa hè' in x for x in N)) if pho else 'trùng hàng rào' in N[0]), f'lời nhắc sai: {N}')
print(json.dumps(dict(loi=loi), ensure_ascii=False))
