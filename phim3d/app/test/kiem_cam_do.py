"""Đồ cầm sẵn không được tự hiện, tự mất giữa cảnh: hoặc ở trong tay suốt cảnh, hoặc cất suốt cảnh. Gậy chống thì luôn ở trong tay khi đi, vẫy, vỗ tay, nhảy, ôm.

    python app/test/kiem_cam_do.py"""
import sys, os
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(G, 'nguon'))
from phim import *
import nguoi
loi, so = [], 0; T = (np.arange(8*24)-1)/24; CAM = [k for k, v in nguoi.MAU.items() if {v.get('cam_phai'), v.get('cam_trai')}-{None, 'khong'}]
p = Phim('phong', giay=8); ban = p.dien_vien('anh_tuan', s=94, ngang=1.5)
GIU = {'vẫy', 'chỉ', 'nhảy lên', 'gật', 'đi', 'vui'}      # một tay làm được: không được cất
for m in CAM:
    x = p.dien_vien(m, s=94)
    if not x.cam_do: continue      # đàn đeo trước ngực, không phải đồ trong tay
    for v in ('vẫy', 'chỉ', 'vỗ tay', 'nhảy lên', 'gật', 'lăn', 'đi', 'vui', 'nhảy múa', 'ôm', 'bắt tay'):
        for n in (x, ban): n.lenh, n.di_, n.ke, n.cat, n.lui, n.hat_, n.quay_, n.giu_o, n.chuyen_xe, n._kq = [], [], [], [], [], [], [], [], [], None
        if v == 'nhảy múa': p.nhay('nhay_vui', x, 2, 5)
        elif v == 'vui': x.dien(2, 'vui', den=5)
        elif v == 'đi': x.di(2, s=97)
        elif v in ('ôm', 'bắt tay'): p.tuong_tac({'ôm': 'om', 'bắt tay': 'bat_tay'}[v], 3, x, ban)
        else: x.lam(2, v, den=5)
        for o, b, loai in x.cam_do:
            w = x._co_do(T, loai); so += 1
            if np.ptp(w) > .01: loi.append(f'{m}, {v}: {loai} hiện rồi mất giữa cảnh')
            if w.min() < .99 and (v in GIU or loai == 'gay' and v in ('vỗ tay', 'nhảy múa', 'ôm')): loi.append(f'{m}, {v}: {loai} bị cất')
if so < 100: loi.append(f'chỉ kiểm được {so} ca')
for z in loi: print('LỖI', z)
print(f'XONG {so} ca, {len(loi)} lỗi', flush=True); os._exit(bool(loi))
