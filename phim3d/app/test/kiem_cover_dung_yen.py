"""Diễn viên nhảy, đi lại, xoay người theo động tác bắt từ video: máy của phim cover vẫn phải đứng yên hay lia đúng như mẫu, không trôi theo người. Cần bpy.

    python kiem_cover_dung_yen.py [ngang|doc]
"""
import os, sys
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(GOC), 'nguon'))
import numpy as np, phim, may_quay as Q
phim.TI_LE = phim.chuyen_canh.TI_LE = 9/16 if 'doc' in sys.argv else 16/9
TEP = lambda t: os.path.join(GOC, 'test', 'cover_dong_tac', 'mau_that', t+'.dongtac.json')
hong = []


def do(c, nvs, may, ten, giu_mat=True):
    r = c.r; t = np.flatnonzero(c.trong); th, tv = Q.tan_khung(r['lens']); di = float(np.linalg.norm(np.ptp(r['C'][t], 0)))
    lia = [float((np.diff(r[k][t])/v[t][1:]).sum()/2)*d for k, v, d in (('yaw', th, -1), ('pitch', tv, 1))]; quang = [float(np.ptp(c._cho(n, False)[0][t], 0).max()) if hasattr(c, '_cho') else float(np.ptp(Q.vet(c.p, n)[c.F][0][t], 0).max()) for n in nvs]; quay = [round(float(np.degrees(np.ptp(Q.vet(c.p, n)[c.F][1][t])))) for n in nvs]
    ngoai = max(float(np.maximum(np.abs(x[t]).max(1), np.abs(y[t]).max(1)).max()) for x, y, _ in (c.chieu(r, c._khoi(n, 'nhin')) for n in nvs)); lan = float(np.degrees(np.ptp(r['lan'][t])))
    tot = di < .06 and abs(lia[0]-may[0]) < .03 and abs(lia[1]-may[1]) < .03 and lan < .5 and (not giu_mat or ngoai < 1.05)
    print('ĐẠT ' if tot else 'HỎNG', ten, f'| người dời {max(quang):.2f} m, xoay {max(quay)} độ | máy dời {di:.2f} m, lia {lia[0]:.3f} {lia[1]:.3f} cần {may[:2]}, xoay {lan:.1f} | mắt xa tâm nhất {ngoai:.2f}', flush=True); hong.extend([] if tot else [ten])


for ten, tep, kieu, them, may in (('nhảy dang, toàn', 'nhay_dang_1', 'ngang_mat', dict(co='toan', than=.6), (0, 0, 1)), ('nhảy dang, nghiêng', 'nhay_dang_1', 'nghieng', dict(co='toan', than=.55, goc=-35), (0, 0, 1)), ('nhảy dang, lia', 'nhay_dang_1', 'ngang_mat', dict(co='toan', than=.5), (.2, .05, 1)),
                                  ('quỳ, hít đất', 'quy_va_hit_dat_1', 'ngang_mat', dict(co='toan', than=.5, goc=40), (0, 0, 1)), ('đi và xoay người', None, 'ngang_mat', dict(co='toan', than=.5), (0, 0, 1)), ('chạy ngang, máy đứng', 'chay_ngang_1', 'ngang_mat', dict(co='dai_canh', than=.25, goc=0), (0, 0, 1))):
    p = phim.Phim('pho', giay=3); n = p.dien_vien('anh_tuan', s=196, ngang=2)
    if tep: n.lam(0, TEP(tep))
    else: n.di(.2, s=197.5, ngang=.5, den=2.2); n.quay(1., 70, trong=.6)
    p.quay(kieu, n, tu=0, den=3, may=may, **them); p.hoan_tat(); c = p._cu_may[0]; c.giai(); do(c, [n], may, ten, tep != 'quy_va_hit_dat_1')
p = phim.Phim('pho', giay=3); a, b = p.dien_vien('anh_tuan', s=196, ngang=1), p.dien_vien('chi_linh', s=196, ngang=3); a.lam(0, TEP('hai_nguoi_chay_cat_1')); b.lam(0, TEP('hai_nguoi_chay_cat_2'))
p.quay('hai_nguoi', [a, b], tu=0, den=3, co='toan', may=(0, 0, 1)); p.hoan_tat(); c = p._cu_may[0]; c.giai(); do(c, [a, b], (0, 0, 1), 'hai người chạy')
print('HỎNG: '+', '.join(hong) if hong else 'TẤT CẢ ĐẠT'); sys.exit(bool(hong))
