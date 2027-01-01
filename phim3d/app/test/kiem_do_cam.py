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


p = Phim('rung', giay=15); mon = []
for i, (a, b) in enumerate((('be_na', 'Hổ Lửa'), ('dv_am_tra', 'anh_tuan'), ('cv_heo', 'cv_ech'))):
    s = 100+i*14; A = p.dien_vien(a, s=s, ngang=0, quay=0); B = p.dien_vien(b, s=s+5, ngang=0, quay=180)
    m = p.mon_do('dv_bongda', s+1.5, .3); t = m.da(A, .3, toi=B); t = m.nhat(B, t+.3); t = m.nem(t+.3, toi=A); m.dat(t+1.); mon.append((a, m))
q = p.mon_do('dv_hopqua', 145, 1.); C = p.dien_vien('be_na', s=146, ngang=2.); bay = p.mon_do('dv_bongby', cam=C); bay.tha(3.)
sai(lambda: q.nem(1, toi=C), 'nằm trên đất'); sai(lambda: q.da(C, 1, toi=(150, 0)), 'không phải quả bóng'); sai(lambda: bay.nhat(C, 4), 'bay lên trời'); sai(lambda: mon[0][1].nhat(C, 1), 'theo đúng thứ tự giờ'); sai(lambda: p.mon_do('dv_leutri', 150, 1), 'không cầm được'); sai(lambda: p.mon_do('dv_bongda'), 'cần một trong ba'); sai(lambda: p.mon_do('dv_bongby', cam=C).nem(1, toi=(150, 0)), 'tha(giây)')
# ô cầm tay, ba lô đeo lưng: cả khi nhảy lên; gọi bằng p.do_vat(theo=người) cũng thành cầm, đeo
theo = []
for i, a in enumerate(('be_na', 'Hổ Lửa', 'anh_tuan')):
    n = p.dien_vien(a, s=160+i*3, ngang=0, quay=-90); p.do_vat('dv_cayooo', .2, .3, cao=.5, theo=n); p.do_vat('dv_balooo', -.3, 0, cao=.5, theo=n); n.lam(1, 'nhảy lên'); n.di(5, s=161+i*3, ngang=1.5, den=7); theo.append((n, *p._mon_do[-2:]))
# trao tận tay, mở hộp quà, lấy món bên trong ra; thổi nến
U = p.dien_vien('anh_tuan', s=180, ngang=0, quay=0); N = p.dien_vien('be_na', s=182.5, ngang=0, quay=180); H = p.mon_do('dv_hopqua', cam=U, co=.8); t = H.trao(.5, N); t = H.mo(N, t+.2, trong='dv_bongda'); H.trong.nhat(N, t)
L = p.mon_do('dv_baolix', cam=p.dien_vien('Hổ Lửa', s=190, ngang=0)); L.trao(1, p.dien_vien('cv_heo', s=192, ngang=0, quay=180)); Bk = p.mon_do('dv_banhkm', 196, 1); tn = Bk.thoi_nen(p.dien_vien('cv_ech', s=198, ngang=1), 1); p.do_vat('dv_banhkm', 205, 5.6); p.tat_nen(4); fs = p.mon_do('dv_phaoho', cam=p.dien_vien('be_na', s=208, ngang=0))
sai(lambda: L.mo(N, 9), 'không mở được'); sai(lambda: H.mo(N, 14), 'đã mở rồi'); sai(lambda: p.mon_do('dv_bongda', 180, 0).nhat(N, 14), 'đang cầm')
sai(lambda: p.mon_do('dv_hopqua', deo=n), 'không đeo sau lưng'); sai(lambda: theo[-1][2].dat(2), 'đeo trên lưng')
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
import bpy
tg = lambda t: int(round(t*24))+1
for m, a, b in ((H, U, N), (L, L.viec[0]['nv'], L.viec[1]['nv'])):
    i = tg(m.viec[1]['t']); A_, B_ = m._trong_tay(a)[0][i], m._trong_tay(b)[0][i]; d = np.linalg.norm(A_-B_); g = np.abs(np.linalg.norm(np.diff(m.duong_, axis=0), axis=1)).max()*24
    if d > .15: loi.append(f'trao {m.ten}: hai đôi tay còn cách {d:.2f} m')
    if g > 5: loi.append(f'trao {m.ten}: món giật {g:.1f} m/s')
j = tg(H.mo_['tha']+.6); nap = H.nap_[j]
if np.linalg.norm(nap[:2]-H.duong_[j][:2]) < .35: loi.append('nắp hộp chưa nằm sang bên')
v = H.trong
if v.duong_[-1, 2] < H.duong_[-1, 2]+.15: loi.append('món trong hộp chưa được lấy ra')
co = [o for o in bpy.data.objects if 'banhkm' in o.name and o.name.endswith('_lua')]; sc = bpy.context.scene
if len(co) != 2: loi.append(f'{[o.name for o in co]}, cần 2 bánh')
for t_, chay_ in ((.5, True), (4.5, False)):
    sc.frame_set(tg(t_))
    for o in co:
        if (min(o.scale) > .5) != chay_: loi.append(f'giây {t_}: nến {"tắt" if chay_ else "còn cháy"}')
for m in p._mon_do: loi += [x for x in m.nhac if x not in loi]
if bay.duong_[-1, 2]-bay.duong_[1, 2] < 8: loi.append('bóng bay chưa bay lên')
if np.abs(q.duong_-q.duong_[0]).max() > 1e-6: loi.append('hộp quà không ai đụng mà vẫn dời')
print(json.dumps(dict(so=len(p._mon_do), loi=loi), ensure_ascii=False))
