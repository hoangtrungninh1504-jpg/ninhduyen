"""Kiểm micro của ca sĩ: hát thì micro ở trước miệng và luôn thấy được; nhảy vẫn giữ, chỉ cất khi ôm, bắt tay, rồi lấy lại.
    python kiem_micro.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from phim import *
import nguoi, nv_ghep
from xuong import nhan
import hat as H
H.tu_hat = lambda *a, **k: {'nut': {'ham': [(0, 0), (.5, 0), (.7, .6), (1.4, .1), (5.5, .6), (6, 0)], 'tron': []}}      # không cần bộ giọng đọc

nguoi.MAU['be_mic_trai'] = {**{k: v for k, v in nguoi.MAU['cu_ti'].items() if k != 'cam_phai'}, 'cam_trai': 'mic', 'ten': 'Bé Mic'}; loi = []


def do(x):
    """(khoảng cách đầu micro tới miệng, độ hiện của micro) từng khung, từ giây 0."""
    k = x._dung_san(); R, T = k['R'], k['T']; o, t, _ = next(q for q in x.cam_do if q[2] == 'mic'); c = x.X.chi['tay_'+t]; V = nv_ghep._dinh(o); dau = V[V[:, 1] <= V[:, 1].min()+1e-4].mean(0); i, p, _h = x.X.moc['mieng_'+t]
    i0 = int(np.argmin(abs(T))); d = np.linalg.norm(R.diem(c.ban, dau)-R.diem(i, p*(0, 1, 1)), axis=1)/x._cao; co = R.P[:, c.ban]; giat = np.r_[0, np.linalg.norm(np.diff(co, 2, axis=0), axis=1), 0]/x._cao; return d[i0:], x._co_do(T, 'mic')[i0:], giat[i0:]


def kiem(ten, x, mieng=(), cat=(), gan=.035, muc=.03):
    d, w, g = do(x); k = lambda a, b: slice(int(a*24), int(b*24))
    for a, b in mieng:
        if d[k(a, b)].max() > gan: loi.append(f'{ten}: giây {a}-{b} micro xa miệng {d[k(a, b)].max()*100:.0f}% bề cao')
        if w[k(a, b)].min() < .99: loi.append(f'{ten}: giây {a}-{b} micro biến mất khi đang hát')
    for a, b in cat:
        if w[k(a, b)].max() > .02: loi.append(f'{ten}: giây {a}-{b} phải cất micro')
    if g.max() > muc: loi.append(f'{ten}: tay giật {g.max():.3f} ở giây {g.argmax()/24:.2f}')
    print(ten, 'xa miệng nhất', [round(float(d[k(a, b)].max()), 3) for a, b in mieng], 'giật', round(float(g.max()), 3), flush=True)


p = Phim('phong', giay=10); N = lambda ma, ngang, **k: p.dien_vien(ma, s=95, ngang=ngang, **k)
a = N('ca_si_vy', 3); p.hat(a, 1); kiem('hát đơn', a, [(1.1, 6.9)]); d, w, _ = do(a); d[0] > .15 or loi.append('chưa hát thì tay phải buông')
b = N('ca_si_vy', 1); p.hat(b, 1); b.dien(3, 'buon', den=5.5); kiem('vừa hát vừa diễn buồn', b, [(1.1, 6.9)])
c = N('be_mic_trai', -1); p.hat(c, 1); kiem('mẫu riêng, tay trái', c, [(1.1, 6.9)])
e = N('ca_si_vy', -3); p.hat(e, 1); p.nhay('thieu_nhi', e, 3, 5); kiem('vừa hát vừa nhảy', e, [(1.1, 6.9)], muc=.06)
f, g = N('ca_si_vy', -5), N('chi_linh', -7); p.hat(f, 1); het = p.tuong_tac('bat_tay', 3, f, g); kiem('hát rồi bắt tay', f, [(1.1, 2.3)], [(3.1, min(het, 6)-.1)], muc=.04)
u, v = N('ca_si_vy', 9), N('chi_linh', 11); p.nhay('thieu_nhi', u, .5, 8); p.tuong_tac('bat_tay', 3, u, v); kiem('đang múa chuyển sang bắt tay', u, (), [(3.1, 5.)], muc=.06)
h = N('ca_si_vy', 5); h.di(0, s=95, ngang=6.2, toc=.35); p.hat(h, 1); kiem('vừa đi vừa hát', h, [(1.1, 6.9)])
m = N('anh_tuan', 7); p.hat(m, 1); m._dung_san()      # không có micro thì vẫn hát như trước
print('LỖI:\n'+'\n'.join(loi) if loi else 'đạt'); sys.stdout.flush(); os._exit(1 if loi else 0)
