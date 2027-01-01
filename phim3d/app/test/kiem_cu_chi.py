"""Cử chỉ bàn tay đi qua đường thật của app (nv.lam): ngón và cổ tay của nhân vật thật trùng với dong_tac.py, soi gương đúng, không làm được thì báo rõ."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import *
import dong_tac as D

loi = []
CC = ['ok', 'ngón cái xuống', 'trái tim hai tay', 'suỵt']
p = Phim('phong', giay=3*len(CC)+.2); ds = [p.dien_vien(m, s=92, ngang=x) for m, x in (('be_na', 2), ('Cáo Lém', 0), ('rb_ti_tach', -2))]
g = p.dien_vien('be_na', s=90, ngang=-3)
for i, c in enumerate(CC):
    for n in ds: n.lam(i*3, c, den=i*3+2.9)
    g.lam(i*3, c, den=i*3+2.9, guong=True)
for n, c, chu in ((p.dien_vien('Vịt Vàng', s=88), 'ok', 'cái'), (p.dien_vien('Chó Đốm', s=86), 'chữ V', 'hai tay')):
    try: n.lam(0, c); loi.append(f'{n.ten}: {c} mà không báo')
    except ValueError as e: chu in str(e) or loi.append(f'câu báo khó hiểu: {e}')
p.hoan_tat()
for n in ds:
    k = n._dung_san()['R']; X = n.X; sd = n.so_do(None)
    for i, c in enumerate(CC):
        x = D.lay(c, so_do=sd); K = D._nhap(x, sd); _, Xp = D._fk(K, sd); f = int(round((i*3+1.9)*24)); m = int(np.argmin(abs(K.t-1.9*x['bpm']/60)))
        for j in ('co_tay_P', 'co_tay_T', 'ngon_tro_P_2', 'ngon_tro_T_2', 'ngon_cai_P_2', 'ngon_ut_P_2'):
            e = float(np.linalg.norm(k.P[f, X.ten.index(j)]-Xp[j][m])); e > .02*sd.cao and loi.append(f'{n.ten}, {c}: {j} lệch {e*100:.1f} cm')
a, b = ds[0]._dung_san()['R'], g._dung_san()['R']; X = ds[0].X
for i in range(len(CC)):
    f = int(round((i*3+1.9)*24)); e = float(np.linalg.norm(a.P[f, X.ten.index('ngon_tro_P_2')]*[-1, 1, 1]-b.P[f, X.ten.index('ngon_tro_T_2')])); e > .02 and loi.append(f'soi gương {CC[i]} lệch {e*100:.1f} cm')
print('\n'.join(loi) or 'đạt'); sys.stdout.flush(); os._exit(bool(loi))
