"""Bốn lỗi dáng người từng gặp, đo trên nhân vật thật:
  hat   hát khi tay cầm đồ khác micro: đồ không được che mặt nhìn từ trước, chếch hai bên
  toc   mọi kiểu tóc dài khi ngồi, cúi, nhảy: không văng ra trước mặt, quấn cằm
  dua   dựa tường: lòng bàn tay đặt đúng trên hông, không lơ lửng
  mu    ôm khi đội mũ rộng vành: mũ không cấn vào đầu người kia, mà vẫn là ôm chứ không đổi thành nắm tay
  cong  cõng: người trên lưng áp sát lưng kể cả khi cả hai đội nón, chân không đạp như đi bộ, thả xuống thì đứng riêng ra
    python kiem_dang_nguoi.py hat|toc|dua|mu|cong        in số đo từng trường hợp, thoát 1 nếu có lỗi"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import numpy as np
import xuat_nhanh; xuat_nhanh.che_do_nhe()
from phim import *
import nguoi, nv_ghep, tuong_tac as TT, hat as H
from xuong import nhan, quanh, LEN
H.tu_hat = lambda *a, **k: {'nut': {'ham': [(0, 0), (.5, 0), (.7, .6), (1.4, .1), (5.5, .6), (6, 0)], 'tron': []}}      # không cần bộ giọng đọc
loi = []; muc = sys.argv[1] if len(sys.argv) > 1 else ''


def mau(ma, goc, **k): nguoi.MAU[ma] = {**nguoi.MAU[goc], 'ten': ma, **k}; return ma
def bao(ten, v, nguong, dv=''): print(f'{ten}: {v:.3f}{dv}', flush=True); v <= nguong or loi.append(f'{ten}: {v:.3f} quá {nguong}{dv}')


def che_mat(x, a, b):
    """Phần khuôn mặt (0..1) bị đồ cầm tay che nhiều nhất trong quãng a..b, nhìn từ trước và chếch 30 độ hai bên."""
    k = x._dung_san(); R, T, X = k['R'], k['T'], x.X; g = np.flatnonzero((T >= a) & (T <= b)); e = X.vai_tro['dau']; r = X.co_mat*.8; c = X.tam_dau+np.array((0, -.9*X.co_mat, -.1*X.co_mat)); F = R.diem(e, c)[g]; ra = 0.
    o = np.stack(np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 15)), -1).reshape(-1, 2); o = o[(o**2).sum(1) <= 1]*r
    for d, t, loai in x.cam_do:
        w = x._co_do(T, loai)[g]; V = nv_ghep._dinh(d); V = V[::max(1, len(V)//500)]; W = np.stack([R.diem(X.chi['tay_'+t].ban, v)[g] for v in V], 1)-F[:, None]
        for y in (-30, 0, 30):
            Q = W@quanh(LEN, math.radians(y)).T; truoc = Q[..., 1] < 0
            for i in np.flatnonzero(w > .3): p = Q[i][truoc[i]][:, [0, 2]]; ra = max(ra, float((np.linalg.norm(o[:, None]-p[None], axis=2).min(1) < r*.16).mean()) if len(p) else 0)
    return ra


def toc_truoc(x, a, b):
    """Ngọn, khúc tóc lấn ra trước mặt, cằm, cổ bao nhiêu (theo cỡ mặt). Âm hoặc 0 là tóc vẫn ở sau, ở hai bên."""
    k = x._dung_san(); R, T, X = k['R'], k['T'], x.X; g = (T >= a) & (T <= b); e = X.vai_tro['dau']; G = R.G[:, e]; ra = -9.
    for ten, ds in X.chuoi.items():
        if not ten.startswith(('toc', 'phu_toc')): continue
        for i in ds:
            for u in (.5, 1.):
                P = R.diem(i, X.D[i]+(X.C[i]-X.D[i])*u); q = nhan(np.swapaxes(G, 1, 2), P-R.P[:, e])-(X.tam_dau-X.D[e]); ben = np.abs(q[:, 0])/X.co_mat; ra = max(ra, float((-q[:, 1]/X.co_mat-.15-1.2*np.maximum(ben-.75, 0))[g].max()))
    return ra


def toc_venh(x, a, b):
    """Bím, chùm hai bên vểnh cao nhất: -1 rủ thẳng xuống, 0 đâm ngang, 1 dựng ngược (theo trục đầu)."""
    k = x._dung_san(); R, T, X = k['R'], k['T'], x.X; g = (T >= a) & (T <= b); G = R.G[:, X.vai_tro['dau']]
    return max((float(nhan(np.swapaxes(G, 1, 2), (R.diem(i, X.C[i])-R.diem(i, X.D[i]))/np.linalg.norm(X.C[i]-X.D[i]))[g, 2].max()) for ten, ds in X.chuoi.items() if ten in ('phu_toc_T', 'phu_toc_P') for i in ds), default=-1.)


def phim(giay): return Phim('phong', giay=giay)


if muc == 'hat':
    for i in range(0, len(nguoi.CAM), 4):
        p = phim(8)
        for j, d in enumerate(nguoi.CAM[i:i+4]):
            if d == 'mic': continue
            tay = ('phai', 'trai')[(i+j) % 2]; goc = ('anh_tuan', 'be_na', 'rong')[j % 2]; x = p.dien_vien(mau(f'hat_{d}', goc, **{'cam_phai': 'khong', 'cam_trai': 'khong', f'cam_{tay}': d}), s=95, ngang=3*j-5); p.hat(x, 1); bao(f'hát cầm {d} tay {tay}, che mặt', che_mat(x, 1, 7), .06)
    p = phim(8)
    for j, m in enumerate(('be_na', 'dau_bep_tam', 'ong_noi', 'nhac_cong_duy')): x = p.dien_vien(m, s=95, ngang=3*j-5); p.hat(x, 1); bao(f'{m} hát, che mặt', che_mat(x, 1, 7), .06)
if muc == 'toc':
    KIEU = ('dai_thang', 'dai_xoan', 'dai_re_giua', 'duoi_ngua', 'duoi_ngua_thap', 'mot_bim', 'hai_chum', 'hai_bim')
    VIEC = {'ngồi ghế': lambda p, x: p.tuong_tac('ngoi_ghe', .5, x), 'cúi': lambda p, x: x.lam(.5, 'cúi'), 'ngồi': lambda p, x: x.lam(.5, 'ngồi'), 'nhảy lên': lambda p, x: x.lam(.5, 'nhảy lên'), 'lắc': lambda p, x: x.lam(.5, 'lắc'), 'hip hop': lambda p, x: p.nhay('hip_hop', [x], t=.5, den=5), 'nhào lộn': lambda p, x: x.lam(.5, 'nhào lộn')}
    for n, kt in enumerate(KIEU):
        if len(sys.argv) > 2 and n % int(sys.argv[3]) != int(sys.argv[2]): continue
        for goc in ('co_lan', 'ban_mai')[:1 if n % 2 else 2]:
            p = phim(6); mau('toc_'+kt+goc, goc, toc=kt)
            for j, (v, f) in enumerate(VIEC.items()): x = p.dien_vien('toc_'+kt+goc, s=95, ngang=2.2*j-7); f(p, x); bao(f'{goc} tóc {kt} {v}, lấn ra trước', toc_truoc(x, .2, 5.5), .12); bao(f'{goc} tóc {kt} {v}, vểnh', toc_venh(x, .2, 5.5), -.15)
if muc == 'dua':
    for m in ('anh_tuan', 'be_na', 'co_lan', 'dau_bep_tam', 'cu_ti', 'cong_nhan_hung', 'ba_ngoai', 'rb_ti_tach', 'cv_gau', 'cv_meo', 'cv_heo', 'cv_ho', 'qv_bong_xu'):
        p = phim(8); x = p.dien_vien(m, s=95); th = __import__('dien_vien')._than(x); k = TT.tao('dua', th); q = k.kiem(); t = k.dai*.6; st = k.tinh(t)
        for b in 'TP':
            pt, Rt = st['the'][0]['co_tay_'+b]; P = pt+Rt@(th.bam['long_'+b]-0*th.P['co_tay_'+b]); d = min(abs(float(TT.sdf_khoi(q_, ((P-st['the'][0][q_[0]][0])@st['the'][0][q_[0]][1])[None])[0])) for q_ in th.khoi if q_[0] in ('hong', 'lung', 'nguc', 'hang_'+b)); bao(f'{m} dựa, lòng tay {b} cách hông', d/th.cao, .012)
        nguoi_ = m in nguoi.MAU; bao(f'{m} dựa, lún', q['lun']/th.cao, .016 if nguoi_ else .05); q['dat'] or not nguoi_ or loi.append(f"{m} dựa: {q['loi']}")      # thú bụng to, tay ngắn: khuỷu còn chìm vào lông, chỉ đòi bàn tay đặt đúng chỗ
if muc == 'cong':
    def noi(x, i): k = x._dung_san(); return k['pos']+nhan(quanh(LEN, k['h']), k['R'].P[:, i])*x.co
    mau('cong_non', 'anh_tuan', mu='non_la'); mau('be_non', 'be_na', mu='non_la', cam_phai='khong'); mau('be_ao', 'be_na', cam_phai='khong')
    for a, b in (('anh_tuan', 'be_ao'), ('cong_non', 'be_non'), ('cong_non', 'be_ao'), ('anh_tuan', 'be_non'), ('dau_bep_tam', 'cu_ti'), ('chi_linh', 'be_bong'), ('chu_nam_nong_dan', 'be_non')):
        p = phim(8); x = p.dien_vien(a, s=95); y = p.dien_vien(b, s=93.4); het = p.tuong_tac('cong', 1, x, y); T = x._dung_san()['T']; g = (T > 1.6) & (T < het-.5); X, Y = x.X, y.X
        d = np.linalg.norm(noi(x, X.vai_tro['nguc'])-noi(y, Y.vai_tro['nguc']), axis=1)[g]/x._cao; bao(f'{a} cõng {b}, ngực cách lưng', float(d.max()), .20)
        R = y._dung_san()['R']; q = [(R.P[:, c.ban]-R.P[:, Y.vai_tro['hong']])[g] for c in Y.chi.values() if c.loai == 'chan']; bao(f'{a} cõng {b}, chân người được cõng đạp', max(float(np.ptp(v, axis=0).max()) for v in q)/Y.L, .25)
        xa = np.linalg.norm((noi(x, X.vai_tro['hong'])-noi(y, Y.vai_tro['hong']))[T > het+1.2][:, :2], axis=1).min(); bao(f'{a} cõng {b}, xong còn đứng lọt vào nhau', .30-float(xa), 0., ' m')
if muc == 'mu':
    MU = ('non_la', 'rom', 'phot', 'tai_beo', 'bao_ho', 'dau_bep', 'luoi_trai', 'sinh_nhat', 'len', 'mu_coi', 'mu_kepi', 'vong_hoa')
    for n, mu in enumerate(MU):
        if len(sys.argv) > 2 and n % int(sys.argv[3]) != int(sys.argv[2]): continue
        for a, b in (('chu_nam_nong_dan', 'chi_linh'), ('dau_bep_tam', 'chi_linh'), ('anh_tuan', 'be_na'), ('be_na', 'anh_tuan'), ('ba_ngoai', 'co_lan')):
            p = phim(8); x = p.dien_vien(mau(f'mu_{mu}_{a}', a, mu=mu, **{'cam_phai': 'khong'}), s=95); y = p.dien_vien(b, s=95, ngang=2); D = __import__('dien_vien'); A, B = D._than(x), D._than(y); k = TT.tao('om', A, B); V = A.mu-A.P['dau']; lun = 0.
            for t in np.linspace(k.dai*.3, k.dai*.65, 6):
                the = k.tinh(t)['the']; W = the[0]['dau'][0]+V@the[0]['dau'][1].T; q = (W-the[1]['dau'][0])@the[1]['dau'][1]-B.dau_c; lun = max(lun, float((1-np.linalg.norm(q/B.dau_r, axis=1)).max()*B.dau_r.min()))
            bao(f'{mu}: {a} ôm {b}, mũ cấn đầu', lun/min(A.cao, B.cao), .015); 'thay' in k.ghi_chu and 'thay' not in TT.tao('om', A.tran, B).ghi_chu and loi.append(f'{mu}: {a} ôm {b}: có mũ thì không còn ôm, {k.ghi_chu}')
print('LỖI:\n'+'\n'.join(loi) if loi else 'đạt'); sys.stdout.flush(); os._exit(1 if loi else 0)
