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
sai(lambda: q.nem(1, toi=C), 'nằm trên đất'); sai(lambda: q.da(C, 1, toi=(150, 0)), 'không phải quả bóng'); sai(lambda: bay.nhat(C, 4), 'bay lên trời'); sai(lambda: mon[0][1].nhat(C, 1), 'theo đúng thứ tự giờ'); sai(lambda: p.mon_do('dv_leutri', 150, 1), 'không cầm được'); sai(lambda: p.mon_do('dv_bongda'), 'cần một trong ba'); sai(lambda: p.mon_do('dv_bongby', cam=C).nem(1, toi=(150, 0)), 'tha(giây)')
# ô cầm tay, ba lô đeo lưng: cả khi nhảy lên; gọi bằng p.do_vat(theo=người) cũng thành cầm, đeo
theo = []
for i, a in enumerate(('be_na', 'Hổ Lửa', 'anh_tuan')):
    n = p.dien_vien(a, s=160+i*3, ngang=0, quay=-90); p.do_vat('dv_cayooo', .2, .3, cao=.5, theo=n); p.do_vat('dv_balooo', -.3, 0, cao=.5, theo=n); n.lam(1, 'nhảy lên'); n.di(5, s=161+i*3, ngang=1.5, den=7); theo.append((n, *p._mon_do[-2:]))
sai(lambda: p.mon_do('dv_hopqua', deo=n), 'không đeo sau lưng'); sai(lambda: p._mon_do[-1].dat(2), 'đeo trên lưng')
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
from xuong import A, nhan, quanh, LEN
for n, o, b in theo:
    k = n._dung_san(); M, _, _ = o._trong_tay(n); d = np.linalg.norm(o.duong_-M, axis=1).max(); Z = quanh(LEN, k['h']); dau = k['pos']+nhan(Z, k['R'].P[:, n.X.vai_tro['dau']])*n.co; nguc = k['pos']+nhan(Z, k['R'].P[:, n.X.vai_tro['nguc']])*n.co
    if np.ptp(k['pos'][:, 2]+k['R'].P[:, n.X.vai_tro['hong'], 2]) < .1: loi.append(f'{n.ten}: cầm ô thì không nhảy lên được')
    if d > .02: loi.append(f'{n.ten}: ô rời tay {d:.2f} m')
    r = np.linalg.norm((o.duong_-dau)[:, :2], axis=1); tan = o.duong_[:, 2]+(.96-.30*(r/.56)**2.1-o.zn)*o.co-(n._cao+k['pos'][:, 2]+(k['R'].P[:, n.X.vai_tro['dau'], 2]-n.X.D[n.X.vai_tro['dau']][2])*n.co)
    if tan.min() < -.02: loi.append(f'{n.ten}: đầu chui vào tán ô {-tan.min():.2f} m')
    d = np.linalg.norm(b.duong_-nguc, axis=1)
    if d.max() > .75 or np.ptp(d) > .05: loi.append(f'{n.ten}: ba lô rời lưng, {d.min():.2f} tới {d.max():.2f} m')
if bay.duong_[-1, 2]-bay.duong_[1, 2] < 8: loi.append('bóng bay chưa bay lên')
if np.abs(q.duong_-q.duong_[0]).max() > 1e-6: loi.append('hộp quà không ai đụng mà vẫn dời')
print(json.dumps(dict(so=len(p._mon_do), loi=loi), ensure_ascii=False))
