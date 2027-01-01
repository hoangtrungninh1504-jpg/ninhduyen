"""Thú cạn và chim: nét riêng mà khung chung trong con_vat.py chưa có.

Mọi hàm ở đây chỉ thêm hình vào bộ gom B (con_vat.Than) hoặc vào đầu d (con_vat.Dau); con_vat.py gọi khi trường tương ứng khác mặc định:
    dac_diem (bon_chan)   buou_mot, buou_hai: bướu lạc đà; long_cuu: lông xoăn từng cụm
    duoi = chuot          đuôi chuột mảnh, trụi lông; rau = cam: chòm râu cằm dê
    hoa_van               ngua_van: vằn ngựa vằn; da_giac: mảng đa giác hươu cao cổ; than_sam: thân khác màu đầu và cổ (đại bàng, đà điểu)
    sung = trau           sừng trâu cong vành trăng
    mom                   mo_co: mỏ dài nhọn; mo_khoam: mỏ quặp
    bom = mao_cong        chùm lông trên đầu công
    duoi = cong           đuôi công xoè
    nga_truoc, co_dai     hai chân và chim: thân ngả về trước, cổ dài
    tui_bung (hai_chan)   túi bụng chuột túi, có con thò đầu"""
import numpy as np
from math import pi, sin, cos, sqrt, radians as rad
from scipy.spatial import cKDTree
from chung import vat_the, mesh, vat_lieu
from thu import A, ell, cap, smin, doi, buoc, nhieu, ong, nhom, noi
from tu_tao_nv import mau as ma_mau, cau, cham, he, bien, guong

HOA_VAN = ('ngua_van', 'da_giac', 'than_sam')
DUOI = {'chuot': ([(0, 0, 0), (0, .15, -.02), (0, .30, .03), (0, .41, .15), (0, .47, .30)], (.022, .0155, .0135, .0115, .0085))}
MO = {'mo_co': 'mo_nhon', 'mo_khoam': 'mo_nhon'}


def smax(k, a, b): return -smin(k, -a, -b)


# ───────────────────────── đầu ─────────────────────────
def mo(s, k):
    """Sửa mỏ nhọn có sẵn của s (DauTuTao) thành mỏ cò hoặc mỏ quặp."""
    M, L = s.g['mom_to'], s.g['mom_dai']
    if k == 'mo_co':      # dài, thẳng, thon
        yf = -2.75-1.15*L; s.mo_ds = [lambda p: cap(p, (0, -1.12, 2.20), (0, yf+.07, 2.050), .32*M, .062), lambda p: cap(p, (0, -1.10, 1.94), (0, yf+.16, 1.965), .27*M, .062)]; s.mieng.update(yt=yf, cong=.0, goc=.20, ho=.010)
    else:                 # sống mỏ gồ, chót quặp xuống che mỏ dưới
        yf = -2.10-.45*L; Q = [A(q) for q in ((0, -1.15, 2.30), (0, -1.62, 2.36), (0, yf+.16, 2.24), (0, yf+.02, 1.80))]; R = (.40*M, .31*M, .22*M, .050)
        s.mo_ds = [lambda p: smin(.05, *[cap(p, a, b, x, y) for a, b, x, y in zip(Q, Q[1:], R, R[1:])]), lambda p: cap(p, (0, -1.10, 1.92), (0, yf+.56, 1.91), .32*M, .13)]; s.mieng.update(yt=yf)
    s.yf = yf


def chua_moc(s, q):
    """0 ở chót mỏ quặp, 1 ở chỗ khác: khe miệng và hàm dưới không ăn vào chót mỏ."""
    return buoc(s.yf+.26, s.yf+.36, q[:, 1]) if s.mo_rieng == 'mo_khoam' else None


def mau_dau(s, c, p, q, pha):
    """Hoa văn trên đầu. s: DauTuTao, c: màu đang có, p: điểm, q: điểm gấp đôi."""
    e, r = s.mat['c'], s.mat['r']; xa = np.linalg.norm(q-A(e), axis=1); k = s.them_hv; yf = s.yf
    if k == 'ngua_van':
        v = np.sin(11.5*(q[:, 2]-.75*q[:, 0]*buoc(.15, .9, q[:, 0])+.35*np.maximum(0, q[:, 1]+1.0))+.9*nhieu(p, 1.4, 5)); giua = np.sin(21*q[:, 0]+.6); v = np.where((q[:, 2] > e[2]+.10) & (q[:, 1] < -.9), giua, v)
        c = pha(c, s.c3, buoc(-.10, .10, v-.12)*buoc(yf+.62, yf+.66, q[:, 1]-.25*(q[:, 2]-2.2))*(xa > r*1.34))
    if k == 'da_giac':
        if not hasattr(s, '_dg'): s._dg = _tam_giu(np.random.RandomState(8).uniform((0, -1.8, 1.4), (1.6, 1.2, 4.), (2600, 3)), .46)
        d = s._dg.query(q, 2)[0]; c = pha(c, s.c3, buoc(.05, .09, d[:, 1]-d[:, 0])*buoc(-.95, -.90, q[:, 1]+.5*np.maximum(0, 2.3-q[:, 2])-.45*np.maximum(0, q[:, 2]-3.0))*(xa > r*1.5)*(s.so(q) < .12))
    return c


def rau_cam(s, c, ham, kh, V, T):
    """Chòm râu dê dưới cằm, đi theo hàm dưới."""
    q = cham(s.H, (0, s.yf+.34, .2), (0, 0, 1))
    if q is None: return
    ds = [ong([q+A((x*.5, y*.5, .10)), q+A((x, y, -.16)), q+A((x*.7, y-.04, -.30-.20*h)), q+A((x*.2, y+.03, -.42-.30*h))], np.interp(np.arange(25), [0, 9, 24], [.095, .085, .010]), 10) for x, y, h in ((0, -.03, 1.), (.10, .03, .6), (-.10, .03, .6), (.05, .12, .75), (-.05, .12, .75))]
    nhom(T('rau_cam'), ds, [V('RauCam', s.c2, .7)], c, ham, vi_tri=-A(kh))


def _tam_giu(C, cach):
    giu = []
    for q in C:
        if all(np.linalg.norm(q-k) > cach for k in giu): giu.append(q)
    return cKDTree(A(giu))


def ba_sung(s, c, than, V, T):
    """Ba sừng của khủng long: hai sừng dài mọc trên mắt chĩa ra trước rồi vểnh lên, một sừng mũi ngắn trên sống mõm. Cả ba gắn vào nửa đầu trên nên há miệng không động tới."""
    g = s.g; t = g['sung_to']; e, r = A(s.mat['c'], float), s.mat['r']; doi_mu = g['mu'] not in ('khong', 'no', 'hoa'); ds = []
    def ong_(P, r0): n = (len(P)-1)*8+1; u = np.linspace(0, 1, n); return ong(P, r0*(1-u**1.5)**.85*(1+.05*np.sin(u*40)*buoc(.6, .3, u))+.010, 18)
    a = .46+.12*doi_mu; d = A((sin(a), 0, cos(a))); q = cham(s.G, A((0, e[1]+r*.95, s.so_tam[2]))+4*d, -d)
    if q is not None: o = ong_(q-d*.10+A([(0, 0, 0), (.07, -.12, .22), (.13, -.38, .48), (.15, -.66, .80)])*t, .150*sqrt(t)); ds += [o, guong(o)]
    y = min(s.yf+.49*(e[1]-s.yf), e[1]-r-.08); q = cham(s.G, (0, y, 5), (0, 0, -1))
    if q is not None: ds.append(ong_(q+A([(0, .02, -.07), (0, -.01, .10), (0, -.03, .27)])*A((1, 1, sqrt(t)*(1.7 if s.mui else 1))), .115*sqrt(t)))      # thú có mũi tròn nhô cao thì sừng dài hơn cho khỏi khuất
    if ds: nhom(T('sung'), ds, [V('Sung', ma_mau(g['mau_sung']), .38, phu_bong=.35)], c, than)


def sung_trau(s, c, than, V, T):
    """Sừng trâu: to gốc, vươn ngang ra sau rồi cong lên, chụm vào thành vành trăng, có ngấn."""
    g = s.g; t = g['sung_to']; a = .74; d = A((sin(a), 0, cos(a))); q = cham(s.G, A((0, -.52, s.so_tam[2]))+4*d, -d)-d*.14
    P = q+A([(0, 0, 0), (.34, .06, .06), (.74, .13, .18), (1.04, .17, .52), (1.08, .14, .92), (.86, .05, 1.26)])*t; n = (len(P)-1)*8+1; u = np.linspace(0, 1, n); R = .205*sqrt(t)*(1-u**1.6)**.8+.018; R = R*(1+.055*np.sin(u*46)*buoc(.72, .45, u))
    v, f = ong(P, R, 18); ds = [(v, f), guong((v, f))]; nhom(T('sung'), ds, [V('Sung', ma_mau(g['mau_sung']), .38, phu_bong=.35)], c, than)


def mao_cong(s, c, than, V, T):
    """Năm cọng lông mảnh, chót tròn, trên đỉnh đầu công."""
    L, K = [], []
    for i in range(5):
        a = (i-2)*.30; q = cham(s.H, (.16*(i-2)*.5, -.62, 5), (0, 0, -1))
        if q is None: continue
        b = q+A((sin(a)*.62, .10, cos(a)*.62)); L.append(ong([q-A((0, 0, .06)), (q+b)/2+A((0, -.03, 0)), b], np.full(17, .026), 8)); K.append(cau((.115, .07, .135), b, 14))
    nhom(T('mao_cong'), L, [V('MaoCong', s.cb, .5)], c, than); nhom(T('chot_mao'), K, [V('ChotMao', s.c3, .4)], c, than)


# ───────────────────────── thân bốn chân ─────────────────────────
def bon_chan(B, g, zb, rb, L, co, u, Lc, rc, ch):
    """Bướu, lông cừu và hoa văn riêng cho thân bốn chân. Gọi sau khi khung đã có than, co, chân."""
    k = g.get('dac_diem', 'khong'); F = B.than_; hv = g['hoa_van']
    if k in ('buou_mot', 'buou_hai'):
        C = [(.005, .165, .28)] if k == 'buou_mot' else [(-.130, .104, .255), (.130, .104, .255)]; z0 = zb+rb*.55
        F['buou'] = lambda p: smin(.035, *[smin(.06, ell(p, (0, y, z0), (rb*.80, r*1.15, h*.62)), ell(p, (0, y, z0+h*.38), (rb*.56, r*.82, h*.62))) for y, r, h in C])
    if k == 'long_cuu':
        # từng búi lông phồng lên ngay trên mặt thân, cổ và bắp chân
        goc = dict(F); tr = lambda p: np.minimum(smin(.05, goc['than'](p), goc['co'](p)), np.minimum(goc['truoc'](p), goc['sau'](p))); z0 = ch*.80; C = np.random.RandomState(3).uniform((0, -.62, z0-.02), (.34, .55, zb+.42), (60000, 3)); C = C[abs(tr(C)) < .006]; cay = _tam_giu(C, .058)
        phong = lambda p: .034*np.sqrt(np.clip(1.02-(cay.query(p)[0]/.050)**2, 0, 1))*buoc(z0-.02, z0+.03, p[:, 2])
        for ten in ('than', 'co', 'truoc', 'sau'): F[ten] = (lambda f: lambda p: f(p)-phong(p))(goc[ten])
        B.lop.append((lambda p: buoc(.005, -.005, p[:, 2]-z0-.006*np.sin(60*p[:, 1]+40*p[:, 0])), ma_mau(g['mau_phu'])))
    if g['bom'] == 'bom_tron':      # bờm sư tử phủ cả gáy và cổ
        m = co+u*Lc*.55+A((0, .035, .0)); tb = np.arange(11)*2*pi/11+.2; Q = [(m+A((.105*sin(t), .045*(i % 2)-.01, .125*cos(t)-.01)), m+A((.150*sin(t), .125+.03*(i % 2), .165*cos(t)-.035))) for i, t in enumerate(tb) for _ in (0,)]; Q = [q for q in Q if q[0][0] > -.03]
        F['bom'] = lambda p: smin(.022, ell(p, m, (.135, .105, .160)), *[cap(p, x, y, .060, .014) for x, y in Q]); B.lop.append((lambda p: buoc(.022, .016, F['bom'](doi(p))), ma_mau(g['mau_mao'])))
    if g['duoi'] == 'chuot' and B.duoi: fd = B.f_duoi; B.lop.append((lambda p: buoc(.008, .002, fd(p)), ma_mau(g['mau_tai']))); B.khong_long = getattr(B, 'khong_long', [])+[fd]
    if hv == 'ngua_van': B.hv_rieng = lambda p: _van(p, zb, ch, co, u, Lc, L)
    if hv == 'da_giac':
        r = np.random.RandomState(6); C = r.uniform((-.30, -.85, 0), (.30, .55, zb+.95), (26000, 3)); cay = _tam_giu(C[:5200], .088)
        B.hv_rieng = lambda p: (lambda d: buoc(-.0025, .0025, d[:, 1]-d[:, 0]-.0135-.03*buoc(ch*.62, ch*.25, p[:, 2])))(cay.query(p+.012*np.stack([nhieu(p, 14, 2), nhieu(p, 14, 3), nhieu(p, 14, 4)], 1), 2)[0])*(p[:, 2] > ch*.30)


def _van(p, zb, ch, co, u, Lc, L):
    """Vằn ngựa vằn: thân vằn dọc, mông vằn xiên, cổ vằn ngang cổ, chân từng khoanh."""
    w = nhieu(p, 4.5, 3); t = (p-co)@u; tc = buoc(-.02, .05, t)*(p[:, 1] < co[1]+.14); chan = buoc(ch*1.02, ch*.86, p[:, 2])
    a = 60*p[:, 1]+1.3*w+10*abs(p[:, 2]-zb); a = a-52*buoc(.02, .40, p[:, 1])*(p[:, 2]-zb)*buoc(.0, .05, abs(p[:, 2]-zb)+.05)-10*abs(p[:, 2]-zb)*buoc(.05, .25, p[:, 1]); b = 66*t+1.0*w; c = 74*p[:, 2]+1.1*w
    v = np.where(tc > .5, np.sin(b), np.where(chan > .5, np.sin(c), np.sin(a))); return buoc(-.10, .10, v-.05)*(p[:, 2] > .05)


# ───────────────────────── hai chân, chim ─────────────────────────
def nga(B, g, d, chim):
    """Ngả thân về trước quanh hông và vươn cổ: chim đứng kiểu chim thật, khủng long, chuột túi. Tay, đuôi, cổ, đầu đi theo; chân giữ nguyên chỗ."""
    K = B.kt; F = B.than_; zh, dt, zn, bo, rl = (K[x] for x in ('zh', 'dt', 'zn', 'bo', 'rl')); n = g.get('nga_truoc', 0.); a = rad(66)*n; co_ = g.get('co_dai', 0.); g['trang_phuc'] = g['deo_lung'] = 'khong'; B.nga = True
    c, s = cos(a), sin(a); R = A([(1, 0, 0), (0, c, -s), (0, s, c)]); P0 = A((0, 0, zh+.02)); dich = A((0, (.36 if chim else .26)*dt*s, .03*s)); X = lambda p: (A(p, float)-P0)@R.T+P0+dich; Xn = lambda p: (p-dich-P0)@R+P0
    v = A((K['xv'], 0, K['zv'])); dv = X(v)-v; at = a*(.55 if chim else .22); ct, st = cos(at), sin(at); Rt = A([(1, 0, 0), (0, ct, -st), (0, st, ct)])
    if B.duoi: g0 = A(B.p_duoi[0]); g1 = X(g0); Td = lambda p: (A(p, float)-g0)@Rt.T+g1; fd = B.f_duoi; B.f_duoi = lambda p: fd((p-g1)@Rt+g0); B.duoi[-1] = B.f_duoi; B.p_duoi = Td(B.p_duoi)
    C0 = X((0, 0, zn-.03)); Lc = .065+.34*co_; E = C0+A((0, -.012-.02*n, Lc)); ro = .085*(1-.42*min(1, co_*1.5)); Q = [X((0, 0, zn-.10)), C0+A((0, -.045*min(1, co_), .30*Lc)), C0+A((0, -.028*min(1, co_), .68*Lc)), E+A((0, 0, .02))]; Rc = (.092*(.7+.3*bo), (ro+.085)/2*(1 if co_ else 1.1), ro, ro)
    t0, t1, bf = F['than'], F['tay'], B.bung_f; F['than'] = than = lambda p: t0(Xn(p)); F['tay'] = lambda p: t1(p-dv); F['co'] = lambda p: smin(.05, *[cap(p, x, y, r0, r1) for x, y, r0, r1 in zip(Q, Q[1:], Rc, Rc[1:])]); B.bung_f = lambda p: bf(Xn(p)); tay = ('vai', 'khuyu', 'co_tay', 'ban_tay', 'ngon')
    def T(ten): return X if ten in ('hong', 'lung', 'nguc') else (lambda p: A(p, float)+dv) if ten.startswith(tay) else Td if ten.startswith('duoi') else lambda p: A(p, float)
    B.khop = {k: tuple(float(x) for x in T(k)(p)) for k, p in B.khop.items()}; B.khop['co'] = tuple(C0); B.khop['dau'] = tuple(E); B.xuong = [(k, T(k)(x), T(k)(y), r) if k != 'co' else (k, C0+A((0, 0, .01)), E-A((0, 0, .01)), ro) for k, x, y, r in B.xuong]
    B.dau_ngon = [(k, b+dv, u, r) for k, b, u, r in B.dau_ngon]; B.tam = [(q+dv, r, m) for q, r, m in B.tam]; B.lung_diem = [(k, tuple(T(k)(o)), tuple((R if not k.startswith('duoi') else Rt)@A(u, float)), h) for k, o, u, h in B.lung_diem]
    gc = B.goc_canh; B.goc_canh = (gc[0], X(gc[1]), gc[2]); d.c = E-A((0, .004, .039)); d.khop = B.khop['dau']; B.co_day = (C0+(E-C0)*(.62 if co_ else .45), (0, -.12, 1.), ro*1.1); B.lung_f = lambda p: Xn(p)[:, 1]-.02; B.co_f = F['co']
    if chim: B.min_dau = 1.9/max(.8, g['dau_to']); d.ho *= 1.35; cc = B.khop['co_chan_T']; B.tam.append((A((cc[0], cc[1]-.05, .03)), .17*K['to'], 1.4))      # bàn chân chim mỏng, cũng cần ô mịn
    if chim and g['mom'] == 'mo_co': B.tam.append((d.ra((0, -2.45, 2.02)), 1.*d.k, 1.25))
    elif chim and g['dau_to'] < .88: B.tam.append((d.ra((0, d.s.yf+.35, 2.04)), .8*d.k, 1.2))      # đầu nhỏ: mỏ cần ô lưới mịn hơn kẻo khe miệng bị dính
    if chim: B.lop = [(lambda p: buoc(.006, .012, np.minimum(than(p), F['tay'](doi(p))))*(p[:, 2] < zh+.04)*(B.f_duoi(p) > .015 if B.duoi else 1), m) for _, m in B.lop]; cu = B.khong_long[0]; B.khong_long = [lambda p: np.maximum(cu(p), .013-than(p))]


def than_sam(B, d):
    """Lớp màu: cả thân, cánh, đuôi mang màu hoa văn; cổ và đầu giữ màu chính."""
    z = B.khop['co'][2]
    if getattr(B, 'nga', False): c0, e = A(B.khop['co']), A(B.khop['dau']); Lc = np.linalg.norm(e-c0); u = (e-c0)/Lc; cao = .015 if Lc > .1 else Lc+.02; return lambda p: np.maximum(buoc(.010, .016, B.co_f(doi(p))-.006*np.sin(70*p[:, 0])), buoc(.004, -.004, (p-c0)@u-cao-.010*np.sin(70*p[:, 0])))
    return lambda p: buoc(.004, -.004, p[:, 2]-z+.02-.010*np.sin(70*p[:, 0]))


def duoi_cong(B, g, c, T):
    """Đuôi công xoè: ba hàng lông dẹt, mỗi lông một mắt công."""
    g0 = A(B.p_duoi[0])+A((0, .05, .0)); t = g['duoi_to']; V_, F_, M_ = [], [], []; n = 0; xanh, dam, mat = ma_mau(g['mau_duoi']), ma_mau(g['mau_hoa_van']), ma_mau(g['mau_vuot'])
    def them(v, f, m):
        nonlocal n; V_.append(A(v)); F_.extend([tuple(i+n for i in q) for q in f]); M_.append(np.tile(A((*m, 1.)), (len(v), 1))); n += len(v)
    nga_ = rad(20); nz, ny = A((0, sin(nga_), cos(nga_))), A((0, -cos(nga_), sin(nga_)))
    for hang, (so, dai, goc, lui) in enumerate(((15, .84, 1.62, .030), (14, .66, 1.50, .0), (11, .47, 1.36, -.030))):
        for i, a in enumerate(np.linspace(-goc, goc, so)):
            r = A((sin(a), 0, 0))+nz*cos(a); w = A((cos(a), 0, 0))-nz*sin(a); L = dai*t*(1-.10*abs(a)/goc); o = g0-ny*(lui*t+.006*(i % 2)); S = A((0, .2, .45, .7, .82, .92, 1.)); W = t*(.018+.060*S**1.3)*np.sqrt(np.clip(1-((S-.80)/.2001)**2*(S > .80), 0, 1))+.002
            P = [o+r*L*s_+w*x*w_-ny*(.05*t*s_**2)+ny*(.010*(1-abs(x)) if m else -.004) for m in (0, 1) for s_, w_ in zip(S, W) for x in (-1, -.4, .4, 1)]; f = []
            for m in (0, 1):
                for j in range(6):
                    for k in range(3): q = [m*28+j*4+k, m*28+j*4+k+1, m*28+(j+1)*4+k+1, m*28+(j+1)*4+k]; f.append(q if m else q[::-1])
            for k in (0, 3):
                for j in range(6): q = [j*4+k, (j+1)*4+k, 28+(j+1)*4+k, 28+j*4+k]; f.append(q if k else q[::-1])
            f += [[24, 25, 26, 27, 55, 54, 53, 52]]; sm = .80+.20*(hang % 2)-.10*(i % 2); them(P, f, tuple(x*sm for x in xanh))
            for (e, rw, rl, m) in ((.0, .050, .062, mat), (.006, .037, .046, (.02, .42, .50)), (.012, .023, .029, dam)):      # mắt công: ba đĩa chồng
                tm = o+r*L*.80-ny*(.05*t*.64)+ny*(.014+e); k_ = np.arange(14)*2*pi/14; them([tm+ny*.003]+[tm+w*rw*t*sin(x)+r*rl*t*cos(x) for x in k_], [(0, 1+j, 1+(j+1) % 14) for j in range(14)], m)
    o = vat_the(T('duoi_cong'), mesh(T('duoi_cong'), np.concatenate(V_), F_, [vat_lieu('DuoiCong_'+B.ma, nham=.9, thuoc_tinh='Mau')], mau=np.concatenate(M_), muot=False), c)
    from bpy import context; import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); B.noi('phu_duoi_cong', 'hong', g0); B.da_them.append((o, {'phu_duoi_cong': np.ones(len(o.data.vertices))}))


def tui_bung(B, g):
    """Túi bụng chuột túi: khối phồng ở bụng dưới, miệng túi hở phía trên."""
    K = B.kt; bo, zh, dt, bung = K['bo'], K['zh'], K['dt'], K['bung']; y = -.085*bo-.075*bung; z = zh+dt*.16; c = A((0, y, z)); r = A((.132*bo, .115, .115)); f0 = lambda p: ell(p, c, r); mieng = z+.045
    def f(p): hoc = ell(p, c+A((0, -.012, .080)), r*A((.82, .76, .82))); return smax(.008, smax(.010, f0(p), p[:, 2]-mieng-.35*abs(p[:, 0])*abs(p[:, 0])*10), -hoc)
    B.than_['tui'] = f; B.tui = c, r, mieng; B.lop.append((lambda p: buoc(.004, -.004, f0(p)-.006)*(p[:, 1] < y+.03)*(f(doi(p)) < .012), ma_mau(g['mau_phu']))); B.lop.append((lambda p: buoc(.004, -.004, ell(p, c+A((0, -.012, .080)), r*A((.86, .80, .86))))*(p[:, 2] < mieng+.02), tuple(.35*x for x in ma_mau(g['mau_phu']))))


def con_trong_tui(B, g, c, T, V):
    """Chuột túi con thò đầu và hai tay khỏi túi."""
    q, r, mieng = B.tui; o = q+A((0, -.050, .118)); m1, m2 = ma_mau(g['mau_chinh']), ma_mau(g['mau_phu']); k = 1.2; S = lambda x, y, z: o+A((x, y, z))*k; ds = [(*cau((.058*k, .056*k, .054*k), o, 24), 0), (*cau((.030*k, .034*k, .025*k), S(0, -.046, -.014), 18), 1), (*cau((.011*k, .008*k, .008*k), S(0, -.080, -.004), 12), 2), (*cau((.045*k, .045*k, .06*k), S(0, .01, -.06), 16), 0)]
    for sg in (-1, 1):
        R = he((sg*.34, .10, 1)); ds += [(*bien(cau((.018*k, .010*k, .050*k), (0, 0, .040*k), 16), R, S(sg*.030, .005, .036)), 0), (*bien(cau((.011*k, .006*k, .036*k), (0, -.006*k, .040*k), 14), R, S(sg*.030, .005, .036)), 3), (*cau((.0135*k, .010*k, .0165*k), S(sg*.025, -.044, .012), 14), 2), (*cau((.0045*k, .004*k, .0055*k), S(sg*.022, -.0535, .018), 8), 4), (*cau((.016*k, .016*k, .013*k), S(sg*.050, -.050, -.050), 12), 0)]
    B.gan.append((nhom(T('con_trong_tui'), ds, [V('ConTui', m1, .6), V('ConTuiMom', m2, .6), V('ConTuiMat', (.02, .015, .015), .2, phu_bong=.8), V('ConTuiTai', ma_mau(g['mau_tai']), .6), V('ConTuiSang', (.95, .95, .95), .3)], c, None), 'hong'))
