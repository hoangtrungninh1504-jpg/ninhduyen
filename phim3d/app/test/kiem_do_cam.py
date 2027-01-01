"""Cầm, nhặt, ném, đá, đặt, thả đồ vật trong kho: tay ôm khít, chân chạm bóng, món không giật, không chìm; gọi sai thì báo rõ."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
from phim import Phim
loi = []


def sai(ham, chu):
    try: ham()
    except ValueError as e:
        if chu not in str(e): loi.append(f'báo lỗi lạ: {e}')
    else: loi.append(f'không báo lỗi: {chu}')


p = Phim('rung', giay=13); mon = []
for i, (a, b) in enumerate((('be_na', 'Hổ Lửa'), ('dv_am_tra', 'anh_tuan'), ('cv_heo', 'cv_ech'))):
    s = 100+i*14; A = p.dien_vien(a, s=s, ngang=0, quay=0); B = p.dien_vien(b, s=s+5, ngang=0, quay=180)
    m = p.mon_do('dv_bongda', s+1.5, .3); t = m.da(A, .3, toi=B); t = m.nhat(B, t+.3); t = m.nem(t+.3, toi=A); m.dat(t+1.); mon.append((a, m))
q = p.mon_do('dv_hopqua', 145, 1.); C = p.dien_vien('be_na', s=146, ngang=2.); bay = p.mon_do('dv_bongby', cam=C); bay.tha(3.)
sai(lambda: q.nem(1, toi=C), 'nằm trên đất'); sai(lambda: q.da(C, 1, toi=(150, 0)), 'không phải quả bóng'); sai(lambda: bay.nhat(C, 4), 'bay lên trời'); sai(lambda: mon[0][1].nhat(C, 1), 'theo đúng thứ tự giờ'); sai(lambda: p.mon_do('dv_leutri', 150, 1), 'không cầm được'); sai(lambda: p.mon_do('dv_bongda'), 'cần chỗ nằm'); sai(lambda: p.mon_do('dv_bongby', cam=C).nem(1, toi=(150, 0)), 'tha(giây)')
p.may_dung(p.ven_duong(100, -7, 2), p.ven_duong(100, 0, 1), 30); p.hoan_tat()
for a, m in mon:
    T = (np.arange(len(m.duong_))-1)/24; k_ = lambda t: int(np.searchsorted(T, t)); da = next(v for v in m.viec if v.get('da')); k = k_(da['t']); ho = np.linalg.norm(m._chan(da['tu'])[k]-m.duong_[k])-m.r
    if not -.10 < ho < .20: loi.append(f'{a}: chân cách bóng {ho:.2f} m lúc sút')
    for v in m.viec:
        if v['k'] != 'cam': continue
        M, _, r = m._trong_tay(v['nv']); i = k_(v['t']+.9); d = np.linalg.norm(m.duong_[i]-M[i])
        if d > .02 or abs(r[i]-2*m.ro) > .06: loi.append(f"{v['nv'].ten}: hai tay cách {r[i]:.2f} m, món rộng {2*m.ro:.2f} m, lệch {d:.2f} m")
    v = np.linalg.norm(np.diff(m.duong_, axis=0), axis=1)*24
    if v.max() > 16: loi.append(f'{a}: bóng nhảy {v.max():.0f} m/s')
    z = min(m.duong_[i, 2]-p.ven_duong(100, 0, 0)[2] for i in (1, -1)); dat = p.kho_tn.mat_dat(*m.duong_[-1]); h = m.duong_[-1, 2]-m.r-dat
    if abs(h) > .05: loi.append(f'{a}: bóng đặt xuống cách đất {h:.2f} m')
    loi += m.nhac
if bay.duong_[-1, 2]-bay.duong_[1, 2] < 8: loi.append('bóng bay chưa bay lên')
if np.abs(q.duong_-q.duong_[0]).max() > 1e-6: loi.append('hộp quà không ai đụng mà vẫn dời')
print(json.dumps(dict(so=len(p._mon_do), loi=loi), ensure_ascii=False))
