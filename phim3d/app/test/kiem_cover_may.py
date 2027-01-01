"""p.quay(mat=, may=): mặt phải đúng cỡ, cả hình phải lia, ngẩng, phóng, xoay đúng số đo từ video mẫu, mắt không ra khỏi hình. Cần bpy.

    python kiem_cover_may.py [ngang|doc]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon'))
import numpy as np, phim, may_quay as Q
DOC = 'doc' in sys.argv
phim.TI_LE = phim.chuyen_canh.TI_LE = 9/16 if DOC else 16/9
BAI = [   # loại, mã, cỡ cảnh, cỡ mặt, máy đi, kiểu
    ('dv', 'be_na', 'can', .5, (0, 0, 1), 'ngang_mat'), ('dv', 'anh_tuan', 'trung', .25, (.22, 0, 1), 'ngang_mat'), ('dv', 'be_na', 'dac_ta', .9, (0, 0, 1.12), 'ngang_mat'), ('dv', 'anh_tuan', 'toan', .7, (-.2, .1, .83, 8), 'ngang_mat'),
    ('xe', 'ho', 'can', .68, (0, 0, 1), 'day_vao'), ('xe', 'mau_vit', 'can', .68, (0, 0, 1.15), 'ngang_mat'), ('xe', 'te', 'toan', .6, (-.25, 0, 1), 'keo_ra'), ('xe', 'soi', 'dac_ta', .95, (0, 0, 1), 'zoom_nhanh')]
if DOC: BAI = [('dv', 'chi_linh', 'can', .4, (-.12, 0, 1), 'ngang_mat'), ('dv', 'be_na', 'trung', .2, (0, .12, 1), 'ngang_mat'), ('xe', 'ho', 'can', .36, (0, 0, 1.1), 'ngang_mat')]
hong = []
for loai, ma, co, mat, may, kieu in BAI:
    p = phim.Phim('pho', giay=2); n = p.dien_vien(ma, s=196, ngang=2) if loai == 'dv' else p.them(ma, s=196, lan=-1.9, toc_do=0)
    ten = 'than' if co == 'toan' else 'mat'; p.quay(kieu, n, tu=0, den=2, co=co, may=may, **{ten: mat}); p.hoan_tat(); c = p._cu_may[0]; c.giai(); r = c.r; i = np.flatnonzero(c.trong)[[0, 24, -1]]
    x, y, _ = c.chieu(r, c._khoi(n, ten)); m = ((y.max(1)-y.min(1))/2)[i]; x, y, _ = c.chieu(r, c._khoi(n, 'nhin')); g = float(max(np.abs(x[i].mean(1)).max(), np.abs(y[i].mean(1)).max()))
    f, R, _ = Q.truc_nhin(r); A = r['C'][i[1]]+40*f[i[1]]; B = A+4*R[i[1]]; u, v = [c.chieu(r, np.repeat(k[None, None], len(c.F), 0)) for k in (A, B)]      # hai điểm xa ở nền
    d = lambda k: complex(v[0][k, 0]-u[0][k, 0], (v[1][k, 0]-u[1][k, 0])/Q.ti_le()); q = d(i[2])/d(i[0]); do = (-(u[0][i[2], 0]-u[0][i[0], 0])/2, -(u[1][i[2], 0]-u[1][i[0], 0])/2, abs(q), -np.degrees(np.angle(q))); muon = (*may, *(0, 0, 1, 0)[len(may):])
    lech = [abs(a-b) for a, b in zip(do, muon)]; tot = abs(m[1]/mat-1) < .1 and lech[0] < .03 and lech[1] < .03 and lech[2] < .06 and lech[3] < 3 and g < 1
    print('ĐẠT ' if tot else 'HỎNG', ma, co, kieu, ten, m.round(3), 'cần', mat, '| máy', [round(float(k), 3) for k in do], 'cần', muon, flush=True); hong += [] if tot else [ma]
# vừa lia vừa phóng nhiều lần: nhân vật không được trôi ra ngoài ở đầu đang phóng to, độ lia cộng dồn từng khung vẫn theo mẫu
for ma, may in (('anh_tuan', (-.46, .56, 4.)), ('anh_tuan', (.4, -.3, .25)), ('be_na', (.3, 0, 1.8))):
    p = phim.Phim('pho', giay=4); n = p.dien_vien(ma, s=196, ngang=2); p.quay('ngang_mat', n, tu=0, den=4, co='toan', than=.5, may=may, rung='khong'); p.hoan_tat(); c = p._cu_may[0]; c.giai(); r = c.r; t = np.flatnonzero(c.trong)
    x, y, _ = c.chieu(r, c._khoi(n, 'mat')); g = float(max(np.abs(x[t]).max(), np.abs(y[t]).max())); th, tv = Q.tan_khung(r['lens']); do = (float((np.diff(r['yaw'][t])/th[t][1:]).sum()/2), float((np.diff(r['pitch'][t])/tv[t][1:]).sum()/2), float(r['lens'][t[-1]]/r['lens'][t[0]]))
    tot = g < 1.02 and abs(do[2]/may[2]-1) < .06 and all(abs(abs(q)-abs(m)) < .1*abs(m)+.03 for q, m in zip(do[:2], may[:2]))
    print('ĐẠT ' if tot else 'HỎNG', ma, 'lia và phóng, mép đầu xa tâm nhất', round(g, 2), '| máy', [round(k, 3) for k in do], 'cần', may, flush=True); hong += [] if tot else [f'{ma} {may}']
# không ghi mat, may thì máy quay y như trước
p = phim.Phim('pho', giay=2); n = p.them('ho', s=196, lan=-1.9, toc_do=5); p.quay('day_vao', n, tu=0, den=2); p.hoan_tat(); assert p._cu_may[0].khop is None
for sai in (dict(may=(1, 2, 3, 4, 5)), dict(mat='to')):
    try: p.quay('ngang_mat', n, **sai); hong.append(str(sai))
    except ValueError: pass
print('HỎNG: '+', '.join(hong) if hong else 'TẤT CẢ ĐẠT'); sys.exit(bool(hong))
