"""Bốn lỗi dáng người từng gặp, đo trên nhân vật thật:
  hat   hát khi tay cầm đồ khác micro: đồ không được che mặt nhìn từ trước, chếch hai bên
  o     cầm ô: ô đứng che đầu từ đầu tới cuối, tán không quét qua mặt
  o_thu thú, robot hai chân cầm ô, cầm hoa...: có đồ trong tay, tán ô ở trên đầu
  toc   mọi kiểu tóc dài khi ngồi, cúi, nhảy: không văng ra trước mặt, quấn cằm
  dua   dựa tường: lòng bàn tay đặt đúng trên hông, không lơ lửng
  hai_mu  hai người đều đội mũ ôm nhau: tay vẫn vòng ra sau lưng
  mu    ôm khi đội mũ rộng vành: mũ không cấn vào đầu người kia, mà vẫn là ôm chứ không đổi thành nắm tay
  toi   tới chỗ làm chung: đặt ở giây 0 thì đứng sẵn, không giật, tóc không văng; người kia quay lưng thì đi vòng; làm hai việc liền vẫn đúng chỗ; ô cụp, bung từ từ
  nhac  nhắc người viết cảnh: app dời chỗ đứng, chỗ ôm đã có người hay đồ vật, không kịp đứng dậy; cảnh bình thường thì im
  om_be người lớn đội mũ ôm trẻ em: ôm thật chứ không nắm tay
  tranh tới ôm, bắt tay, cõng: tự vòng qua người thứ ba, con vật, đồ vật; đang ngồi, ngã thì đứng thẳng dậy rồi mới bước, mới ôm
  cong  cõng: người trên lưng áp sát lưng kể cả khi cả hai đội nón, chân không đạp như đi bộ, thả xuống thì đứng riêng ra
    python kiem_dang_nguoi.py hat|o|o_thu|toc|dua|mu|hai_mu|om_be|cong|toi|nhac|tranh        in số đo từng trường hợp, thoát 1 nếu có lỗi"""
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


def toc_giat(x, a, b):
    """Ngọn tóc dài văng nhanh nhất so với đầu: bao nhiêu lần chiều cao người trong một giây."""
    k = x._dung_san(); R, T, X = k['R'], k['T'], x.X; g = (T >= a) & (T <= b); e = X.vai_tro['dau']; Gt = np.swapaxes(R.G[:, e], 1, 2); ds = [v for t, v in X.chuoi.items() if t.startswith(('toc', 'phu_toc'))]; assert ds, 'nhân vật thử không có tóc dài'
    return max(float(np.linalg.norm(np.diff(nhan(Gt, R.P[:, v[-1]]-R.P[:, e])[g], axis=0), axis=1).max()) for v in ds)*24/x._cao


def da_that(x, t, khop):
    """Đỉnh da thật (ngoài đời) của các phần thân lúc t."""
    from xuong import bien_da
    k = x._dung_san(); i = int(np.argmin(abs(k['T']-t))); M = k['R'].ma_tran()[i]; X = x.X; ra = []
    for (o, w), V in zip(x.t.da, x.t.V):
        ten = [q for q in w if q in X.ten]; Q = np.stack([np.asarray(w[q], float) for q in ten], 1); j = np.argsort(-Q, 1)[:, :4]; q = np.take_along_axis(Q, j, 1); q = q/np.maximum(q.sum(1, keepdims=True), 1e-9); P = bien_da(V, np.array([X.so(u) for u in ten])[j], q, M)
        ra.append(P[sum((Q[:, c] for c, u in enumerate(ten) if u.startswith(khop)), np.zeros(len(V))) > .6])
    return np.concatenate(ra)@quanh(LEN, k['h'][i]).T*x.co+k['pos'][i]


def dau_that(x, t):
    """Tóc, mặt, mũ gắn cứng trên đầu lúc t."""
    k = x._dung_san(); i = int(np.argmin(abs(k['T']-t))); e = x.X.vai_tro['dau']; V = np.concatenate([nv_ghep._dinh(o) for o, q in x.t.r['cung'] if q == 'dau' and hasattr(getattr(o, 'data', None), 'vertices')])
    return ((V-x.X.D[e])@k['R'].G[i, e].T+k['R'].P[i, e])@quanh(LEN, k['h'][i]).T*x.co+k['pos'][i]


def phim(giay): return Phim('phong', giay=giay)


if muc == 'hat':
    for i in range(0, len(nguoi.CAM), 4):
        p = phim(8)
        for j, d in enumerate(nguoi.CAM[i:i+4]):
            if d == 'mic': continue
            tay = ('phai', 'trai')[(i+j) % 2]; goc = ('anh_tuan', 'be_na', 'rong')[j % 2]; x = p.dien_vien(mau(f'hat_{d}', goc, **{'cam_phai': 'khong', 'cam_trai': 'khong', f'cam_{tay}': d}), s=95, ngang=3*j-5); p.hat(x, 1); bao(f'hát cầm {d} tay {tay}, che mặt', che_mat(x, 1, 7), .06)
    p = phim(8)
    for j, m in enumerate(('be_na', 'dau_bep_tam', 'ong_noi', 'nhac_cong_duy')): x = p.dien_vien(m, s=95, ngang=3*j-5); p.hat(x, 1); bao(f'{m} hát, che mặt', che_mat(x, 1, 7), .06)
if muc == 'o':      # ô: mọi khung từ lúc chưa hát, bắt đầu hát, tới hát xong; bắt tay xong mở lại
    for j, (goc, tay, viec) in enumerate((('anh_tuan', 'phai', 'hat'), ('be_na', 'trai', 'hat'), ('ba_ngoai', 'phai', 'hat'), ('chi_linh', 'phai', 'di'), ('anh_tuan', 'phai', 'bat_tay'), ('anh_tuan', 'trai', 'lam'))):
        p = phim(10); x = p.dien_vien(mau(f'o_{goc}_{tay}', goc, mu='luoi_trai', **{'cam_phai': 'khong', 'cam_trai': 'khong', f'cam_{tay}': 'o'}), s=95)
        if viec == 'hat': p.hat(x, 1)
        elif viec == 'di': x.di(1, s=99)
        elif viec == 'bat_tay': p.tuong_tac('bat_tay', 2, x, p.dien_vien('co_lan', s=95, ngang=2))
        else: x.lam(2, 'vẫy')
        bao(f'{goc} cầm ô, {viec}, che mặt', che_mat(x, .1, 9.5), .06); k = x._dung_san(); R = k['R']; t = x.cam_do[0][1]; V = nv_ghep._dinh(x.cam_do[0][0]); c = x.X.chi['tay_'+t].ban; g = (k['T'] > .1) & (k['T'] < 9.5) & (x._co_do(k['T'], 'o') > .5)
        truc = V[V[:, 1].argmin()]-V[V[:, 1].argmax()]; d = (R.diem(c, V[V[:, 1].argmin()])-R.diem(c, V[V[:, 1].argmax()]))[g]; bao(f'{goc} cầm ô, {viec}, ô nghiêng nhất', float(np.degrees(np.arccos(np.clip(d[:, 2]/np.linalg.norm(d, axis=1), -1, 1))).max()), 32., ' độ')
    for tay in ('phai', 'trai'):      # tay cầm ô không bận thì ô còn nguyên; cần cả hai tay, lăn lộn thì cất
        for viec, giu in (('vẫy', 1), ('chỉ', 1), ('ok', 1), ('nhảy lên', 1), ('ngồi', 1), ('cúi chào', 1), ('reo mừng', 1), ('gật', 1), ('dien', 1), ('vỗ tay', 0), ('chắp tay', 0), ('nhào lộn', 0), ('lăn', 0)):
            p = phim(7); x = p.dien_vien(mau(f'giu_o_{tay}', 'anh_tuan', **{'cam_phai': 'khong', 'cam_trai': 'khong', f'cam_{tay}': 'o'}), s=95); x.dien(2, [*__import__('cam_xuc_than').CAM_XUC][0]) if viec == 'dien' else x.lam(2, viec); T = x._dung_san()['T']; g = (T > 0) & (T < 6.5); mo = float(x._ga_o(T)[0][g].min())
            bao(f'cầm ô tay {tay}, {viec}: {"ô bị cụp" if giu else "ô không cất"}', 1-mo if giu else mo, .01)
            if giu:
                k = x._dung_san(); R = k['R']; X = x.X; o = x.cam_do[0]; x._chay(7); H = np.array([[fc.evaluate(f) for f in range(len(T))] for fc in sorted((q for l in o[0].animation_data.action.layers for s_ in l.strips for cb in s_.channelbags for q in cb.fcurves if q.data_path == 'rotation_quaternion'), key=lambda q: q.array_index)]).T
                V = nv_ghep._dinh(o[0], np.eye(4)); v = V[V[:, 1].argmin()]-V[V[:, 1].argmax()]; w, u = H[:, :1], H[:, 1:]; v = np.broadcast_to(v, u.shape); v = v+2*np.cross(u, np.cross(u, v)+w*v); d = nhan(R.G[:, X.chi['tay_'+o[1]].ban], v)[g]; bao(f'cầm ô tay {tay}, {viec}: ô nghiêng nhất', float(np.degrees(np.arccos(np.clip(d[:, 2]/np.linalg.norm(d, axis=1), -1, 1))).max()), 20., ' độ')
                if viec in ('vẫy', 'chỉ', 'ok'): kia = X.chi['tay_'+('T' if o[1] == 'P' else 'P')].ban; cao_ = float(R.P[:, kia, 2][g].max()-R.P[1, kia, 2])/x._cao; bao(f'cầm ô tay {tay}, {viec}: tay kia không đưa lên', .2-cao_, 0)
if muc == 'o_thu':      # thú, robot hai chân khai cam_phai, cam_trai: có đồ trong tay, ô ở trên đầu; không cầm được thì nói rõ
    import phim as PH, bpy
    for ma, tay in (('Gấu Nâu Bự', 'phai'), ('Sóc Nâu Đuôi Xù', 'trai'), ('Thỏ Bông', 'phai'), ('Rồng Nhí', 'trai'), ('Cáo Lém', 'phai'), ('rb_ti_tach', 'phai')):
        p = phim(5); x = p.dien_vien({'mau': ma, 'gia_tri': {f'cam_{tay}': 'o'}}, s=95); [(_, t, loai)] = x.cam_do; loai == 'o' and t == tay[0].upper() or loi.append(f'{ma}: sai tay, sai món'); x.lam(1, 'vẫy', den=3); x._chay(5); k = x._dung_san(); bao(f'{ma} cầm ô tay {tay}, vẫy: ô bị cụp', 1-float(x._ga_o(k['T'])[0].min()), .01)
        o = x.cam_do[0][0]; e = x.X.vai_tro['dau']
        for f in (10, 50, 100):
            bpy.context.scene.frame_set(f); V = nv_ghep._dinh(o); D = np.concatenate([nv_ghep._dinh(q) for g, c in x.t.cung if c == 'dau' for q in (g, *g.children_recursive) if q.type == 'MESH'] or [V[:1]*0]); tan = V[V[:, 2] > V[:, 2].max()-.22*o['o_h']]; trong = D[(np.linalg.norm(D[:, :2]-tan[:, :2].mean(0), axis=1) < .45*o['o_h'])]
            bao(f'{ma} cầm ô tay {tay}, khung {f}: đầu cao hơn mép tán', max(0., float(trong[:, 2].max()-tan[:, 2].min())) if len(trong) else 0., .04)
    for ma, mon, cau in (('Ngựa Nâu', 'o', 'không có bàn tay'), ('Gấu Nâu Bự', 'mon_la', 'không có món'), ('Gấu Nâu Bự', 'dan_ghita', 'chỉ người')): PH.DA_NHAC.clear(); x = phim(3).dien_vien({'mau': ma, 'gia_tri': {'cam_phai': mon}}, s=95); any(cau in q for q in PH.DA_NHAC) and not x.cam_do or loi.append(f'{ma} cầm {mon}: không nói rõ')
if muc == 'toc':
    KIEU = ('dai_thang', 'dai_xoan', 'dai_re_giua', 'duoi_ngua', 'duoi_ngua_thap', 'mot_bim', 'hai_chum', 'hai_bim')
    VIEC = {'ngồi ghế': lambda p, x: p.tuong_tac('ngoi_ghe', .5, x), 'cúi': lambda p, x: x.lam(.5, 'cúi'), 'ngồi': lambda p, x: x.lam(.5, 'ngồi'), 'nhảy lên': lambda p, x: x.lam(.5, 'nhảy lên'), 'lắc': lambda p, x: x.lam(.5, 'lắc'), 'hip hop': lambda p, x: p.nhay('hip_hop', [x], t=.5, den=5), 'nhào lộn': lambda p, x: x.lam(.5, 'nhào lộn')}
    for n, kt in enumerate(KIEU):
        if len(sys.argv) > 2 and n % int(sys.argv[3]) != int(sys.argv[2]): continue
        for goc in ('co_lan', 'ban_mai')[:1 if n % 2 else 2]:
            p = phim(6); mau('toc_'+kt+goc, goc, toc=kt)
            for j, (v, f) in enumerate(VIEC.items()): x = p.dien_vien('toc_'+kt+goc, s=95, ngang=2.2*j-7); f(p, x); bao(f'{goc} tóc {kt} {v}, lấn ra trước', toc_truoc(x, .2, 5.5), .12); bao(f'{goc} tóc {kt} {v}, vểnh', toc_venh(x, .2, 5.5), -.15)
if muc == 'dua':
    for m in ('anh_tuan', 'be_na', 'co_lan', 'dau_bep_tam', 'cu_ti', 'cong_nhan_hung', 'ba_ngoai', 'ca_si_vy', 'cong_chua_sen', 'chi_linh', 'rb_ti_tach', 'cv_gau', 'cv_meo', 'cv_heo', 'cv_ho', 'qv_bong_xu'):
        p = phim(8); x = p.dien_vien(m, s=95); th = __import__('dien_vien')._than(x); k = TT.tao('dua', th); q = k.kiem(); t = k.dai*.6; st = k.tinh(t)
        for b in 'TP':
            pt, Rt = st['the'][0]['co_tay_'+b]; P = pt+Rt@(th.bam['long_'+b]-0*th.P['co_tay_'+b]); d = min(abs(float(TT.sdf_khoi(q_, ((P-st['the'][0][q_[0]][0])@st['the'][0][q_[0]][1])[None])[0])) for q_ in th.khoi if q_[0] in ('hong', 'lung', 'nguc', 'hang_'+b)); bao(f'{m} dựa, lòng tay {b} cách hông', d/th.cao, .012)
        nguoi_ = m in nguoi.MAU; het = p.tuong_tac('dua', .5, x); P0, n = x.tuong_[0]
        for t_ in (4., 5.5) if nguoi_ else ():
            kc = {u: float(((da_that(x, t_, v)-P0)@n).min())/x._cao for u, v in (('hông', ('hong',)), ('lưng', ('nguc', 'lung')))}; co_toc = 'phu_toc' in x.X.chuoi; bao(f'{m} dựa giây {t_}, hông cách tường', abs(kc['hông']), .015); bao(f'{m} dựa giây {t_}, lưng cách tường', abs(kc['lưng']), .045 if co_toc else .015)
            bao(f'{m} dựa giây {t_}, đầu, búi tóc chui vào tường', -min(float(((dau_that(x, t_)-P0)@n).min()), 0)/x._cao, .006)
            if co_toc: bao(f'{m} dựa giây {t_}, tóc chui vào tường', -float(((da_that(x, t_, ('phu_toc',))-P0)@n).min())/x._cao, .006)
        bao(f'{m} dựa, lún', q['lun']/th.cao, .02 if nguoi_ else .05); q['dat'] or not nguoi_ or loi.append(f"{m} dựa: {q['loi']}")      # thú bụng to, tay ngắn: khuỷu còn chìm vào lông, chỉ đòi bàn tay đặt đúng chỗ
if muc == 'toi':
    def hong(x): k = x._dung_san(); return k['pos']+nhan(quanh(LEN, k['h']), k['R'].P[:, x.X.vai_tro['hong']])*x.co
    mau('toi_non', 'co_lan', mu='non_la')
    for ten in ('om', 'bat_tay', 'khoac_vai', 'khieu_vu', 'dap_tay', 'cong'):
        for t, ngang, quay in ((0, 2.5, 90), (.5, 2.5, 90), (4, 2.2, 270), (4, 0, 180)):
            p = phim(8); x = p.dien_vien('anh_tuan', s=95, quay=quay); y = p.dien_vien('toi_non', s=95 if ngang else 97.4, ngang=ngang); p.tuong_tac(ten, t, x, y); A_, B_ = hong(x), hong(y); T = x._dung_san()['T']; ten_ = f'{ten} giây {t}, người kia quay {quay} độ'
            g = (T >= 0) & (T < t+.6); v = np.linalg.norm(np.diff(B_[:, :2][g], axis=0), axis=1).max()*24; bao(f'{ten_}, tốc độ đi tới', v, 2.6, ' m/giây'); bao(f'{ten_}, tóc lấn ra trước', toc_truoc(y, .05, t+1), .12)
            if t < 1: bao(f'{ten_}, tóc giật', toc_giat(y, 0, 2), .8)
            if t == 0 and ten != 'cong': bao(f'{ten_}, người tụt xuống', float(np.ptp(B_[g][:, 2])), .09)
            if t == 4: d = np.linalg.norm((A_-B_)[:, :2], axis=1); g = T < t-(.9 if ten == 'cong' else .5); bao(f'{ten_}, lấn vào người kia', .44-float(d[g].min()), 0)      # cõng thì gần cuối phải áp vào lưng
    for ten in ('om', 'bat_tay'):      # đứng sát sau lưng nhau, thời gian từ không có tới thừa
        for t in (0, .7, 1.2, 1.6, 2, 3):
            p = phim(6); x = p.dien_vien('anh_tuan', s=100, ngang=3.9, quay=90); y = p.dien_vien('toi_non', s=100, ngang=2.9, quay=-90); p.tuong_tac(ten, t, x, y); A_, B_ = hong(x), hong(y); T = x._dung_san()['T']; g = (T >= 0) & (T < t+.3)
            bao(f'{ten} giây {t}, đứng sau lưng, hông tụt', float(np.ptp(B_[g][:, 2])), .1); bao(f'{ten} giây {t}, đứng sau lưng, lấn vào người kia', .44-float(np.linalg.norm((A_-B_)[:, :2], axis=1)[g].min()), 0)
    p = phim(14); x = p.dien_vien('anh_tuan', s=95, quay=90); y = p.dien_vien('co_lan', s=95, ngang=2); h1 = p.tuong_tac('om', 2, x, y); h2 = p.tuong_tac('om', h1+1.5, x, y); d = np.linalg.norm((hong(x)-hong(y))[:, :2], axis=1); T = x._dung_san()['T']; d1, d2 = (float(np.interp(h-1.5, T, d)) for h in (h1, h2)); bao('ôm hai lần liền, lần sau đứng lệch', abs(d1-d2), .02)
    p = phim(14); x = p.dien_vien(mau('toi_o', 'anh_tuan', cam_phai='o'), s=95); x.lam(3, 'vỗ tay', den=5); x.lam(7, 'vỗ tay', den=8.5); p.hoan_tat(); T = x._dung_san()['T']; mo, can = x._ga_o(T); bao('ô cụp, bung nhanh nhất', float(np.abs(np.diff(mo)).max()), .12); bao('cán ô thu nhanh nhất', float(np.abs(np.diff(can)).max()), .17); bao('ô mở ra giữa hai việc sát nhau', float(mo[(T > 3) & (T < 8.4)].max()), .01); bao('ô chưa mở lại khi xong', 1-float(mo[T > 11].min()), .01)
    kh = x.cam_do[0][0].data.shape_keys; bao('ô thiếu hình cụp', 0 if kh and kh.animation_data else 1, 0)
if muc == 'nhac':
    import phim as PH
    def nghe(ten, viec, co=(), may=True, khong=('mở phim đứng', 'xuyên vào', 'đang ngồi'), giay=8):
        PH.DA_NHAC.clear(); p = phim(giay); viec(p); may and p.may_theo(p.nv[0], lech=(0, -6, 1.2), nhin=(0, 0, 1), tieu_cu=35, rung=0); p.hoan_tat(); ra = ' / '.join(PH.DA_NHAC); print(ten, '->', ra or '(im)', flush=True)
        for c in co: c in ra or loi.append(f'{ten}: thiếu lời nhắc "{c}"')
        for c in khong: c in ra and not any(c in x or x in c for x in co) and loi.append(f'{ten}: nhắc oan "{c}"')
        return p
    def hai(t=4, s=95, ngang=2.5, quay=90, truoc=None, viec='om'):
        def f(p):
            a = p.dien_vien('anh_tuan', s=95, quay=quay); b = p.dien_vien('co_lan', s=s, ngang=ngang)
            if truoc: truoc(p, a, b)
            p.tuong_tac(viec, t, a, b)
        return f
    for v in ('om', 'bat_tay', 'khoac_vai', 'cong'): nghe(f'{v} đủ giờ', hai(viec=v))
    nghe('cõng, máy quay tự đặt', hai(viec='cong'), may=False)      # từng dừng hẳn vì KeyError trong may_quay
    nghe('người thứ ba đứng xa', hai(truoc=lambda p, a, b: p.dien_vien('ban_mai', s=97, ngang=1)))
    p = nghe('ôm ở giây 0', hai(t=0), ['mở phim đứng ở s=95.0']); b = p.nv[1]; P = np.array(b._vi_tri(0)[0]); q = next(float(x.split('ngang=')[2].split(' ')[0]) for x in PH.DA_NHAC if 'mở phim đứng' in x); bao('chỗ nhắc lệch chỗ đứng thật', float(np.linalg.norm(P[:2]-np.array(b._toa(95., q)[0])[:2])), .12)
    nghe('ôm ở giây 0, đã đứng gần', hai(t=0, ngang=1))
    nghe('người thứ ba đứng đúng chỗ ôm', hai(t=0, truoc=lambda p, a, b: p.dien_vien('ban_mai', s=95, ngang=.6)), ['mở phim đứng', 'xuyên vào'])
    nghe('con vật đứng ngay chỗ ôm', hai(t=5, ngang=4, truoc=lambda p, a, b: p.dien_vien('Ngựa Nâu', s=95, ngang=1)), ['xuyên vào'])
    nghe('đồ vật đặt ngay chỗ ôm', hai(t=5, ngang=4, truoc=lambda p, a, b: p.do_vat('dv_ruongk', s=95, ngang=.8)), ['xuyên vào'])
    nghe('đồ vật ở xa', hai(t=5, ngang=4, truoc=lambda p, a, b: p.do_vat('dv_ruongk', s=98, ngang=2)))
    p = nghe('ít giờ, chỗ dời tới có người', hai(t=1.3, ngang=5, truoc=lambda p, a, b: p.dien_vien('ban_mai', s=95, ngang=1.4)), ['mở phim đứng']); b, c = p.nv[1], p.nv[2]; bao('chỗ trống khác, gần người thứ ba', .44-min(float(np.linalg.norm(np.array(b._vi_tri(t)[0])[:2]-np.array(c._vi_tri(t)[0])[:2])) for t in np.arange(0, 1.3, .1)), 0)
    nghe('đang ngủ thì được ôm', hai(truoc=lambda p, a, b: a.lam(.5, 'ngủ', den=3.9)), ['Anh Tuấn đang ngồi hoặc nằm'])
    nghe('ngồi xong đã đứng dậy', hai(t=5, truoc=lambda p, a, b: a.lam(.5, 'ngồi', den=2)))
if muc == 'tranh':
    import phim as PH, dien_vien as DV
    def canh(ten, viec, t, ngang, truoc, quay=90, giay=8):
        PH.DA_NHAC.clear(); p = phim(giay); a = p.dien_vien('anh_tuan', s=95, quay=quay); b = p.dien_vien('co_lan', s=95, ngang=ngang); truoc(p, a, b); p.tuong_tac(viec, t, a, b); p.may_theo(a, lech=(0, -6, 1.2), nhin=(0, 0, 1), tieu_cu=35, rung=0); p.hoan_tat()
        for x in PH.DA_NHAC: loi.append(f'{ten}: còn bị nhắc "{x}"')
        return p, a, b
    DI = {'một người đứng giữa': (4, 2.5, lambda p, a, b: p.dien_vien('ban_mai', s=95, ngang=1.5)), 'hai người đứng giữa': (4, 2.5, lambda p, a, b: (p.dien_vien('ban_mai', s=95.1, ngang=1.5), p.dien_vien('be_na', s=94.5, ngang=1.7))), 'người đi ngang qua lối': (4, 2.5, lambda p, a, b: p.dien_vien('ban_mai', s=93, ngang=1.5).di(1.5, s=97)),
          'ngựa đứng giữa': (6, 4.5, lambda p, a, b: p.dien_vien('Ngựa Nâu', s=95, ngang=2)), 'rương đặt giữa': (5, 4, lambda p, a, b: p.do_vat('dv_ruongk', s=95, ngang=2)), 'hàng rào người và rương': (7, 5, lambda p, a, b: (p.do_vat('dv_ruongk', s=95, ngang=3), p.dien_vien('ban_mai', s=95.9, ngang=2), p.dien_vien('be_na', s=94.3, ngang=1.6)))}
    for ten, (t, ngang, f) in DI.items():
        for viec in ('om', 'bat_tay', 'cong'):
            p, a, b = canh(f'{viec}, {ten}', viec, t, ngang, f); k = b._dung_san(); T = k['T']; g = (T >= 0) & (T < t); P = k['pos'][g]
            v = np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1)*24; bao(f'{viec}, {ten}, tốc độ', float(v.max()), 2.3, ' m/giây')
            for m in p.nv[2:]:
                if m.X.kieu == 'hai_chan': Q = m._dung_san()['pos'][:len(T)][g]; bao(f'{viec}, {ten}, lấn vào {m.ten}', DV._vai(b)+DV._vai(m)-float(np.linalg.norm((P-Q)[:, :2], axis=1).min()), 0)
            for w in p.kho_tn.vat: V = p.kho_tn.diem(w); bao(f'{viec}, {ten}, lấn vào {w["ten"]}', DV._vai(b)-min(float(np.linalg.norm(V[:, :2]-q[:2], axis=1).min()) for q in P[::3]), 0)
    for ten, f in {'người đứng yên đang ngồi': lambda p, a, b: a.lam(.5, 'ngồi', den=3.8), 'người đi tới đang ngồi': lambda p, a, b: b.lam(.3, 'ngồi', den=3.8), 'cả hai ngồi quá giờ ôm': lambda p, a, b: (a.lam(.5, 'ngồi', den=7), b.lam(.3, 'ngồi', den=7)), 'đang ngã': lambda p, a, b: a.lam(.5, 'nga')}.items():
        for viec in ('om', 'bat_tay'):
            p, a, b = canh(f'{viec}, {ten}', viec, 5, 2.5, f, giay=9)
            for x in (a, b):
                k = x._dung_san(); T = k['T']; z = k['R'].P[:, x.X.vai_tro['hong'], 2]; z = z/z[T < .1].mean(); v = np.r_[0, np.linalg.norm(np.diff(k['pos'][:, :2], axis=0), axis=1)*24]; bao(f'{viec}, {ten}, {x.ten} chưa đứng thẳng lúc bắt đầu', 1-float(np.interp(4.95, T, z)), .06); g = (T > 0) & (T < 5) & (z < .82); bao(f'{viec}, {ten}, {x.ten} vừa ngồi vừa trượt', float(v[g].max()) if g.any() else 0., .1, ' m/giây')
            bao(f'{viec}, {ten}, không thấy ngồi lúc đầu', min(float((lambda k, x: k['R'].P[:, x.X.vai_tro['hong'], 2][k['T'] < 3].min()/k['R'].P[1, x.X.vai_tro['hong'], 2])(x._dung_san(), x)) for x in (a, b)), .75)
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
if muc == 'om_be':      # người lớn đội mũ ôm trẻ em: ôm thật, không đổi thành nắm tay, không chỉ đứng dang tay
    D = __import__('dien_vien'); i, n = (int(v) for v in (sys.argv[2:4] or (0, 1))); p = phim(6)
    for a, b in [(a, b) for a in ('chi_canh_sat_ha', 'dau_bep_tam', 'cong_nhan_hung', 'chu_nam_nong_dan', 'co_thom_ve_sinh') for b in ('be_na', 'cu_ti')][i::n]:
        A_, B_ = (D._than(p.dien_vien(m, s=95)) for m in (a, b)); k = TT.tao('om', A_, B_); q = k.kiem(); bao(f'{a} ôm {b}, không còn là ôm', float(k.gon or 'thay' in k.ghi_chu), 0); bao(f'{a} ôm {b}, tay không vòng ra lưng', TT._vong_lung(k), .005); bao(f'{a} ôm {b}, lún', q['lun'], .066)
if muc == 'hai_mu':
    D = __import__('dien_vien'); MU = ('non_la', 'rom', 'phot', 'tai_beo', 'bao_ho', 'dau_bep', 'mu_coi'); i, n = (int(v) for v in (sys.argv[2:4] or (0, 1)))
    def than(m, mu): p = phim(2); return D._than(p.dien_vien(mau(f'hm_{mu}_{m}', m, mu=mu, cam_phai='khong'), s=95))
    for j, (a, b, mu) in enumerate([(a, b, mu) for a, b in (('anh_tuan', 'chi_linh'), ('chu_nam_nong_dan', 'ba_ngoai'), ('anh_tuan', 'be_na')) for mu in MU]):
        if j % n != i: continue
        A, B = than(a, mu), than(b, mu); k = TT.tao('om', A, B); bao(f'{a}, {b} cùng đội {mu}, tay chưa vòng ra lưng', TT._vong_lung(k)/.0006, 0., ' độ'); k.kiem()['dat'] or loi.append(f'{a}, {b} {mu}: {k.kiem()["loi"]}')
print('LỖI:\n'+'\n'.join(loi) if loi else 'đạt'); sys.stdout.flush(); os._exit(1 if loi else 0)
