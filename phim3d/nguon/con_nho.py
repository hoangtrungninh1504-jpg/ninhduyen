"""Côn trùng và con nhỏ: khung nhện, ốc sên, chuồn chuồn và các phần thêm cho khung cũ trong con_vat.py (cánh dơi, đuôi sóc, gai nhím, chân nhảy, cánh cứng).

con_vat.py gọi vào đây, tệp này không gọi ngược lại. B là bộ gom Than, g là giá trị các trường, D(k, c, goc) tạo đầu.
Khoá thêm vào kết quả (B.kq_them), nv_ghep.py và dien_vien.py đọc:
    chan_them  {tên: [khớp háng, khớp gối, cổ chân, lệch pha 0..1]}   chân thừa (chân thứ 5 tới 8): tự bước, chạm đất thì đứng yên như chân chính
    uon        0..1      thân dài uốn mình ít hay nhiều lúc đi (ốc sên trượt êm nên nhỏ)
    sai_chan   số nhân   sải chân, độ nhún so với chiều dài chân (chân nhện, chân châu chấu rất dài)
    nhanh      số nhân   tốc độ đi mặc định
    vo_canh    {khớp: [độ, lần mỗi giây, lệch pha 0..1]}   cánh vỗ suốt phim
    he_so      {'duoi': 0..1}   đuôi vẫy nhẹ hơn"""
import numpy as np
from math import pi, sin, cos, sqrt, exp, radians as rad
from scipy.spatial import cKDTree
import thu as T_
from chung import vat_lieu, vat_the, mesh
from thu import A, ell, cap, smin, doi, buoc, nhom, ong
from tu_tao_nv import mau as ma_mau, cau, cham, he, bien

smax = lambda k, a, b: -smin(k, -a, -b)
DUOI = {'soc': ([(0, -.02, 0), (0, .20, .03), (0, .37, .27), (0, .36, .58), (0, .53, .74)], (.050, .105, .150, .150, .070))}      # xù to, cong lên sau lưng rồi vểnh chót ra


def _ben(ten, d): k = ten.rsplit('_', 1); return f'{k[0]}{d}_{k[1]}' if k[-1].isdigit() else ten+d


# ───────────────────────── nhện ─────────────────────────
def nhen(B, g, D):
    """Tám chân cong vồng, bụng tròn to phía sau, đầu to mắt to. Chân trước nhất là chân trước, chân sau nhất là chân sau, hai cặp giữa là chân thừa."""
    bt, to, cd = g['bung_to'], g['chan_to'], g['chan_dai']; k = .225*g['dau_to']; z = .30+.06*(cd-1); F = {}; rb = .25*bt; cb = A((0, .17+rb*.92, z+.06+rb*.42)); Rb = A((rb, rb*1.06, rb*.98)); cao = max(cb[2]+Rb[2], z+.33*g['dau_to']); B.S = g['cao']/cao
    for n, c, p in (('hong', None, (0, .07, z)), ('lung', 'hong', (0, .03, z+.005)), ('nguc', 'lung', (0, -.03, z+.01)), ('co', 'nguc', (0, -.09, z+.03)), ('dau', 'co', (0, -.13, z+.05)), ('duoi_1', 'hong', (0, .15, z+.05))): B.noi(n, c, p)
    f_bung = lambda p: ell(p, cb, Rb, rx=.18)
    F['than'] = lambda p: smin(.05, ell(p, (0, .0, z), (.135, .165, .105)), cap(p, (0, -.02, z+.01), (0, -.14, z+.05), .10, .10), cap(p, (0, .08, z+.02), (0, .20, z+.06), .075, .09)); F['bung'] = f_bung
    Q = []; r1, r2, r3 = .037*to, .031*to, .024*to
    for ten, cha, y, goc, xa, lech in (('vai', 'nguc', -.085, 43, 1.0, 0), ('phu_chana', 'nguc', -.025, 12, 1.10, .85), ('phu_chanb', 'hong', .040, -14, 1.10, .40), ('hang', 'hong', .095, -45, 1.08, 0)):
        u = A((cos(rad(goc)), -sin(rad(goc)), 0)); h = A((.085, y, z)); q = [h, h+u*.285*xa*cd+A((0, 0, .185*cd)), h+u*.455*xa*cd, h+u*.495*xa*cd]; q[2][2] = .085; q[3][2] = .030*to; Q.append(q)
        kh = {'vai': ('vai', 'khuyu', 'co_tay', 'ban_tay'), 'hang': ('hang', 'goi', 'co_chan', 'mui_chan')}.get(ten) or tuple(f'{ten}_{i}' for i in (1, 2, 3))
        for i, n in enumerate(kh): B.hai(n, kh[i-1] if i else cha, q[i])
        for i in range(2): B.moc(kh[i], q[i], q[i+1], (r1, r2)[i], True)
        B.moc(kh[2], q[2], q[3] if len(kh) == 4 else q[3]+A((0, -.02, 0)), r3, True)
        if len(kh) == 4: B.moc(kh[3], q[3], q[3]+A((0, -.02, -.005)), r3, True)
        else:
            for d, l in (('_T', lech), ('_P', (lech+.5) % 1)): B.chan_them[ten+d] = [*(_ben(n, d) for n in kh), l]
    def ban(q): return lambda p: ell(p, q[3]+A((0, -.006, .004)), (.040*to, .050*to, .036*to))
    def mot(q): b = ban(q); return lambda p: smin(.012, smin(.016, cap(p, q[0], q[1], r1*1.10, r1), cap(p, q[1], q[2], r1*1.02, r3)), cap(p, q[2], q[3], r3, r3), b(p))
    ds = [mot(q) for q in Q]; F['chan'] = lambda p: smax(.004, np.minimum.reduce([f(p) for f in ds]), -p[:, 2]+.001); B.mem = .028
    B.moc('hong', (0, .10, z), (0, .05, z), .11); B.moc('lung', (0, .04, z), (0, .0, z), .11); B.moc('nguc', (0, -.01, z), (0, -.07, z+.01), .11); B.moc('co', (0, -.09, z+.03), (0, -.12, z+.045), .10); B.moc('duoi_1', (0, .20, z+.08), cb+A((0, rb*.5, 0)), rb*.8)
    d = D(k, (0, -.135, z+.045), (0, -.10, 2.16)); d.khop = B.khop['dau']; B.than_ = F; B.noi_dau = .05
    # màu: bụng khác màu có hình, chân khoang, tất ở bàn chân
    c3, mb, mh, mt = (ma_mau(g[x]) for x in ('mau_hoa_van', 'mau_bung', 'mau_hinh_bung', 'mau_tat')); tren_bung = lambda p: buoc(.006, -.004, f_bung(p)-.008)*buoc(.0, .01, p[:, 1]-.145); B.lop.append((tren_bung, mb)); hb = g['hinh_bung']; hinh = None
    def he_bung(p): q = (p-cb)/Rb; return q/np.maximum(np.linalg.norm(q, axis=1), 1e-6)[:, None]
    if hb == 'dom':
        n = 26; i = np.arange(n)+.5; fi = np.arccos(1-2*i/n); a = pi*(1+5**.5)*i; P = np.stack([np.cos(a)*np.sin(fi), np.sin(a)*np.sin(fi), np.cos(fi)], 1); cay = cKDTree(P); rr = .15+.07*((np.arange(n)*7) % 5)/4; hinh = lambda q: (lambda k_: k_[0]-rr[k_[1]])(cay.query(q))
    elif hb == 'soc': hinh = lambda q: .30-abs(((q[:, 1]*.9+.35*q[:, 2]+1.)*2.1) % 1-.5)*1.6
    elif hb == 'tim':      # ba trái tim: hai bên hông và sau lưng
        def hinh(q):
            tim = lambda u, h: (((u/.46)**2+((h-.02)/.46*1.05-.72*np.sqrt(abs(u/.46)+1e-4))**2)-.62)*.25; return np.minimum(np.where(abs(q[:, 0]) > .45, tim(q[:, 1]-.05, q[:, 2]-.12), 9), np.where(q[:, 1] > .55, tim(q[:, 0], q[:, 2]-.12), 9))
    elif hb == 'sao':
        def hinh(q):
            t = (rad(105)-np.arctan2(q[:, 2], q[:, 1]))/.8; x = q[:, 0]/.72; a = np.arctan2(x, -t); return np.hypot(x, t)-.62*(1+.34*np.cos(5*a))
    if hinh: B.lop.append((lambda p: tren_bung(p)*buoc(.012, -.012, hinh(he_bung(p))), mh))
    if g['chan_khoang']:
        def khoang(p):
            q = doi(p); x = np.full(len(p), 9.); s = np.zeros(len(p))
            for w in Q:
                for i in range(2):
                    a, b = w[i], w[i+1]; t = np.clip((q-a)@(b-a)/((b-a)@(b-a)), 0, 1); e = np.linalg.norm(q-a-t[:, None]*(b-a), axis=1); v = e < x; x[v] = e[v]; s[v] = i+t[v]
            return buoc(.05, .04, x)*np.maximum(buoc(.13, .115, abs(s-.97)), buoc(.10, .085, abs(s-1.50)))
        B.lop.append((khoang, c3))
    B.lop.append((lambda p: buoc(.003, -.003, np.minimum.reduce([ban(q)(doi(p)) for q in Q])-.005)*buoc(.003, -.003, p[:, 2]-.072*max(to, .8)), mt)); B.khong_long = [lambda p: p[:, 2]-.06]
    B.co_day = (A((0, -.09, z+.02)), (0, -.86, .5), .13); B.kq_them.update(chan_them=B.chan_them, he_so={'duoi': .22}, sai_chan=.46); B.mat_phu = g['mat_phu']; return d


def mat_phu(B, c, T, d):
    """Bốn mắt phụ bé xíu trên trán nhện: hột đen bóng có chấm sáng."""
    den, sang = vat_lieu('MatPhu_'+B.ma, (.02, .018, .03), .12, phu_bong=1.), vat_lieu('MatPhuSang_'+B.ma, (1., 1., 1.), .3); r = d.e['r']; cz = d.e['c'][2]+r*1.18; ds = []
    for x, dz, t in ((.17, .17, .088), (.47, .09, .066)):
        q = cham(d.s.H, (x, -4, cz+dz), (0, 1, 0))
        if q is not None: ds += [(*cau(t, A((sg*q[0], q[1]+t*.35, q[2])), 16), 0) for sg in (-1, 1)]+[(*cau(t*.30, A((sg*q[0]-t*.28, q[1]-t*.50, q[2]+t*.38)), 8), 1) for sg in (-1, 1)]
    if ds: o = nhom(T('mat_phu'), [(d.ra(v), f, m) for v, f, m in ds], [den, sang], c, None); B.gan.append((o, 'dau'))


# ───────────────────────── ốc sên ─────────────────────────
def oc_sen(B, g, D):
    """Thân mềm bò sát đất, cổ ngóc lên, vỏ xoắn trên lưng."""
    bo, dai = g['than_beo'], g['than_dai']; vo = .36*g['vo_to']; k = .150*g['dau_to']; h = .10*g['ngoc']; cv = A((0, .15, .085+vo*.90)); F = {}; B.S = g['cao']/max(cv[2]+vo, .30+h+2.3*k)
    P = A([(0, -.325, .20+h), (0, -.325, .14+h*.6), (0, -.25, .090), (0, -.08, .075), (0, .16, .066), (0, .16+.20*dai, .052), (0, .16+.40*dai, .032), (0, .16+.60*dai, .010)]); r = A((.098, .108, .112, .110, .102, .080, .050, .008))*bo; q = np.linspace(0, 7, 36); m = np.stack([np.interp(q, range(8), P[:, i]) for i in range(3)], 1); R = np.interp(q, range(8), r)
    for _ in range(4): m[1:-1] = (m[:-2]+2*m[1:-1]+m[2:])/4; R[1:-1] = (R[:-2]+2*R[1:-1]+R[2:])/4
    K = A((1, 1, 2.4)); s0 = [(m[i]*(1, 1, 0)+A((0, 0, .020)), R[i]*1.42) for i in range(10, 36)]      # rìa chân bẹt sát đất, gợn sóng nhẹ
    def ria(p): w = 1+.05*np.sin(p[:, 1]*46); return smin(.01, *[cap(p*K, a*K, b*K, x, y) for (a, x), (b, y) in zip(s0[::3], s0[3::3])])/1.7-.006*(w-1)*20*.05
    F['than'] = lambda p: smax(.006, smin(.035, smin(.014, *[cap(p, m[i], m[i+1], R[i], R[i+1]) for i in range(35)]), ria(p)), -p[:, 2]+.001); B.mem = .02; I = lambda t: m[int(round(t*5))]
    B.noi('hong', None, (0, .13, .09)); B.noi('lung', 'hong', (0, .0, .09)); B.noi('nguc', 'lung', (0, -.14, .09)); B.noi('co', 'nguc', I(1.6)); B.noi('dau', 'co', I(0)); y = .16+A((.10, .24, .36, .48, .60))*dai
    for i in range(4): zi = float(np.interp(y[i], m[14:, 1], m[14:, 2])); B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else 'hong', (0, y[i], zi)); B.moc(f'duoi_{i+1}', (0, y[i], zi), (0, y[i+1]-.01, max(.012, zi-.015)), .05)
    B.moc('hong', (0, y[0]-.01, .07), (0, .04, .07), .08); B.moc('lung', (0, .02, .07), (0, -.10, .07), .08); B.moc('nguc', (0, -.13, .07), I(1.9), .08); B.moc('co', I(1.55), I(.15), .07)
    d = D(k, I(0)+A((0, 0, .02)), (0, -.34, 1.96)); d.khop = B.khop['dau']; B.tam.append((d.ra(d.e['c']), d.e['r']*k*2.1, 1.9)); B.than_ = F; B.noi_dau = .05; B.co_day = (I(.7), I(.1)-I(1.2), .085)
    B.bung_f = lambda p: p[:, 2]-.030-.012*np.sin(p[:, 1]*60)*.5; B.vo = (cv, vo, g); B.kq_them.update(uon=.16, nhanh=.45, he_so={'duoi': .4}); return d


def vo_xoan(B, c, T):
    """Vỏ: ống to dần cuộn theo đường xoắn ốc, khoang màu đều theo vòng."""
    cv, R, g = B.vo; w = .40; b = -np.log(w)/(2*pi); a = (1-w)/(1+w)*1.10; r0 = R/(1+a); vong_, mot = 2.9, 40; n = int(vong_*mot)+1; th = np.linspace(-.05, vong_*2*pi-.05, n); ph = r0*np.exp(-b*(th+.05)); rt = a*ph; P = np.stack([0*th, ph*np.cos(th-pi/2-.25), ph*np.sin(th-pi/2-.25)], 1)+cv      # bắt đầu ở đáy trước, chạy ra sau, lên trên rồi cuộn vào
    m = 22; u = np.arange(m)*2*pi/m; rad_ = (P-cv)/ph[:, None]; loe = 1+.10*np.clip(1-np.arange(n)/4, 0, 1); V = P[:, None]+(np.cos(u)[None, :, None]*rad_[:, None]+np.sin(u)[None, :, None]*A((1.22, 0, 0)))*(rt*loe)[:, None, None]; V = V.reshape(-1, 3)
    F, M = [], []; kieu = g['vo_hoa']
    for i in range(n-1):
        q = i/(n-1)*vong_; mau = {'khoang': int(i*.25) % 2, 'tron': 0, 'cau_vong': int(q*mot/8) % 5}[kieu]
        for j in range(m): x, y = i*m+j, i*m+(j+1) % m; F.append((x, y, y+m, x+m)); M.append(mau)
    F.append(tuple(range(m))[::-1]); M.append(0); F.append(tuple(range((n-1)*m, n*m))); M.append(0); f0 = F[3]; nn = np.cross(V[f0[1]]-V[f0[0]], V[f0[2]]-V[f0[1]])
    if nn@(V[f0[0]]-P[0]) < 0: F = [f[::-1] for f in F]
    v1, v2 = ma_mau(g['mau_vo']), ma_mau(g['mau_vo2']); L = [v1, v2] if kieu != 'cau_vong' else [ma_mau(x) for x in ('#ff6b6b', '#ffb13d', '#ffe34d', '#5fd07a', '#58b4ff')]; vl = [vat_lieu(f'Vo{i}_{B.ma}', x, .30, phu_bong=.6) for i, x in enumerate(L)]
    V = V+A((0, 0, 0)); o = vat_the(T('vo'), mesh(T('vo'), V, F, vl, M), c); B.gan.append((o, 'hong')); B.gan.append((nhom(T('vo_tam'), [(*cau(A((1.22*rt[-mot], ph[-1]*1.25, ph[-1]*1.25)), cv, 18), 0)], [vl[0]], c, None), 'hong'))


def mat_cuong(s):
    """Mắt trên hai cuống dài (ốc sên): dời mắt đã đặt kiểu mắt lồi lên cao, thêm cuống. s: DauTuTao, gọi trong _mat."""
    x, y, z = s.mat['c']; r = s.mat['r']; h = .95*s.g.get('cuong_dai', 1.); xa = x+.16; goc = A((x*.72, y+.25, z-r*.9)); c = (xa, y-.06, z+h); s.mat['c'] = c; u = A((c[0], c[1]+r*.22, c[2]-r*.16)); s.khoi.pop()
    s.khoi.append(lambda p: smin(.14, ell(p, u, (r*1.36, r*1.32, r*1.32)), cap(p, goc, u-A((0, 0, r*.6)), .17, .125))); s.cao.append((xa+r*1.3, 0, c[2]+r*1.5))


# ───────────────────────── chuồn chuồn ─────────────────────────
def chuon_chuon(B, g, D):
    """Lơ lửng giữa không, thân nằm ngang, bốn cánh dài vỗ nhanh, đuôi que dài có khoang."""
    bo, dai = g['than_beo'], g['duoi_dai']; k = .165*g['dau_to']; z = .62; F = {}; B.S = g['dai']/(.55+.62*dai); r = .105*bo; yd = A((.14, .29, .44, .59, .76))*dai+.02; rd = A((.050, .040, .037, .040, .030))*(.5+.5*bo)
    B.noi('hong', None, (0, .09, z)); B.noi('lung', 'hong', (0, .03, z)); B.noi('nguc', 'lung', (0, -.05, z)); B.noi('co', 'nguc', (0, -.13, z)); B.noi('dau', 'co', (0, -.17, z+.005)); zd = z+.015+.05*(yd-.14)
    F['than'] = lambda p: smin(.05, ell(p, (0, -.03, z), (r, .155, r*1.06)), cap(p, (0, .05, z+.01), (0, yd[0]+.02, z+.012), r*.72, rd[0]), cap(p, (0, -.1, z), (0, -.17, z), r*.6, r*.6))
    F['duoi'] = lambda p: smin(.008, *[cap(p, (0, yd[i], zd[i]), (0, yd[i+1], zd[i+1]), rd[i], rd[i+1]) for i in range(4)], ell(p, (0, yd[4], zd[4]), (.040, .05, .036))); B.mem = .02
    for i in range(4): B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else 'hong', (0, yd[i], zd[i])); B.moc(f'duoi_{i+1}', (0, yd[i], zd[i]), (0, yd[i+1], zd[i+1]), rd[i])
    ch = [(A((.05, y, z-.06)), A((.11, y+dy, z-.15)), A((.085, y+dy*1.6, z-.245))) for y, dy in ((-.11, -.05), (-.05, .0), (.01, .05))]; F['chan'] = lambda p: np.minimum.reduce([smin(.008, cap(p, a, b, .017, .014), cap(p, b, c, .014, .012), ell(p, c, (.018, .022, .014))) for a, b, c in ch])
    B.moc('hong', (0, .12, z), (0, .07, z), r*.8); B.moc('lung', (0, .05, z), (0, .0, z), r); B.moc('nguc', (0, -.03, z), (0, -.10, z), r); B.moc('co', (0, -.13, z), (0, -.16, z), .06); d = D(k, (0, -.16, z+.005), (0, -.10, 2.36)); d.khop = B.khop['dau']; B.than_ = F; B.noi_dau = .03; B.tam = [(A((0, .4*dai, z)), .3, 1.15)]
    c3 = ma_mau(g['mau_hoa_van']); B.bung_f = None
    if g['duoi_khoang']: B.lop.append((lambda p: buoc(.004, -.004, F['duoi'](doi(p))-.006)*buoc(.0, .006, p[:, 1]-yd[0]-.01)*buoc(-.05, .05, np.sin((p[:, 1]-yd[0])/dai*2*pi/.105)-.25), c3))
    B.canh4 = z+r*.80; B.co_day = (A((0, -.13, z)), (0, -1, 0), .07); B.kq_them.update(uon=.25, nhanh=1.6, vo_canh={f'{t}canh_{b}_{i}': [(-1 if b == 'T' else 1)*a, 4.6, p] for t, p in (('', 0.), ('phu_', .38)) for b in 'TP' for i, a in ((1, 15.), (2, 8.))}); return d


def bon_canh(B, g, c, T):
    """Bốn cánh dài mỏng, gân cánh và chấm màu gần chót, mỗi cánh hai khớp."""
    s = g['canh_to']; ma, mv = ma_mau(g['mau_canh']), ma_mau(g['mau_gan_canh']); m = vat_lieu('Canh_'+B.ma, nham=.30, thuoc_tinh='Mau')
    for ten, y0, goc, L, W in (('canh', -.085, .20, .70, .086), ('phu_canh', .020, -.16, .66, .104)):
        L, W = L*s, W*s; nx, ny = 30, 9; x = np.linspace(0, 1, nx); w = W*np.interp(x, [0, .08, .3, .7, .9, .97, 1], [.22, .42, .80, 1., .85, .52, .05]); V, F, C = [], [], []
        for mat, dz in ((0, .0045), (1, -.0045)):
            for i in range(nx):
                for j in range(ny): v = j/(ny-1)*2-1; V.append((x[i]*L, v*w[i]+.012*sin(x[i]*pi)*(v > 0), dz*(1-.7*abs(v))+.035*L*sin(x[i]*pi)))
        n = nx*ny; V = A(V)
        for i in range(nx-1):
            for j in range(ny-1):
                q = (i*ny+j, (i+1)*ny+j, (i+1)*ny+j+1, i*ny+j+1); gan = j in (0, ny-2) or (i % 5 == 4 and 2 < i) or j == 3 and i < 24; cham_ = 22 <= i <= 25 and j <= 2; mau = mv if cham_ or gan and i > 0 else ma
                F += [q, tuple(a+n for a in q[::-1])]; C += [mau, mau]
        vien = [i*ny for i in range(nx)]+[(nx-1)*ny+j for j in range(1, ny)]+[i*ny+ny-1 for i in range(nx-2, -1, -1)]+list(range(ny-2, 0, -1)); F += [(a, a+n, b+n, b) for a, b in zip(vien, vien[1:]+vien[:1])]; C += [mv]*len(vien); ca, sa = cos(goc), sin(goc); V = np.stack([V[:, 0]*ca+V[:, 1]*sa, -V[:, 0]*sa+V[:, 1]*ca, V[:, 2]], 1); X = buoc(.30*L, .62*L, V[:, 0]/ca)
        for d_, sg in (('_T', 1), ('_P', -1)):
            o = A((.030, y0, B.canh4)); P = (V+o)*(sg, 1, 1); Fk = F if sg > 0 else [f[::-1] for f in F]; me = mesh(T(ten+d_), P, Fk, [m]); a = me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.concatenate([np.tile((*k_, 1.), (len(f), 1)) for f, k_ in zip(Fk, C)]).astype('f').ravel()); k1, k2 = f'{ten}{d_}_1', f'{ten}{d_}_2'
            B.noi(k1, 'nguc', o*(sg, 1, 1)); B.noi(k2, k1, (o+A((.46*L*ca, -.46*L*sa, .03*L)))*(sg, 1, 1)); B.da_them.append((vat_the(T(ten+d_), me, c), {k1: 1-X, k2: X}))


# ───────────────────────── phần thêm cho khung cũ ─────────────────────────
def canh_doi(B, g, v, kh, ct, to, ra):
    """Cánh dơi thay tay: xương cánh tay và ba ngón dài căng màng mỏng, mép sau lượn hình vỏ sò."""
    ng = [('ngon_tro', (.42, .04)), ('ngon_giua', (.31, .30)), ('ngon_ut', (.07, .39))]; N = []
    for ten, (dx, dy) in ng:
        a = ct+A((.03*to, dy*.12*to, 0)); b = ct+A((dx*to, dy*to, -.004)); m = (a+b)/2; B.hai(ten+'_1', 'ban_tay', a); B.hai(ten+'_2', ten+'_1', m); B.moc(ten+'_1', a, m, .02, True); B.moc(ten+'_2', m, b, .02, True); N.append((a, b))
    gan = A((v[0]-.05, .29*to, v[2]-.004)); da = [A((v[0]-.06, 0, 0)), A(kh), A(ct), N[0][1], N[1][1], N[2][1], gan]; W = A([q[:2] for q in da]); B.tam.append((ct+A((.07, .15, 0)), .38*to, 1.3))
    def mang(p):
        q = p[:, :2]; x = np.full(len(q), 1e9); trong = np.zeros(len(q), bool)
        for a, b in zip(W, np.roll(W, -1, 0)):
            u = b-a; w = q-a; t = np.clip(w@u/(u@u), 0, 1); x = np.minimum(x, np.linalg.norm(w-t[:, None]*u, axis=1)); c_ = (a[1] > q[:, 1]) != (b[1] > q[:, 1]); trong ^= c_ & (q[:, 0] < (b[0]-a[0])*(q[:, 1]-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
        d = np.where(trong, -x, x)
        for a, b in ((W[3], W[4]), (W[4], W[5]), (W[5], W[6])):      # khoét mép sau
            e = b-a; l = np.linalg.norm(e); n = A((-e[1], e[0]))/l; n = n if n@((a+b)/2-A(ct)[:2]) > 0 else -n; d = smax(.006, d, l*.62-np.linalg.norm(q-((a+b)/2+n*l*.43), axis=1))
        return smax(.006, d, abs(p[:, 2]-v[2]+.003)-.0115)
    B.mang_doi = mang; B.lop.append((lambda p: buoc(.0, -.006, mang(doi(p))-.004)*buoc(.0, .006, np.minimum.reduce([cap(doi(p)*(1, 1, 0)+A((0, 0, v[2])), a, b, .019, .013) for a, b in [(v, kh), (kh, ct), *N]])), ma_mau(g['mau_mang'])))
    return lambda p: smin(.010, mang(p), smin(.012, cap(p, v-A((.03, 0, 0)), kh, .046*to, .030*to), cap(p, kh, ct, .030*to, .025*to), *[cap(p, a, b, .021*to, .012*to) for a, b in N]))


def chan_nhay(g, x0, yh, zb):
    """Chân sau của châu chấu, dế: đùi chĩa lên cao quá lưng rồi cẳng chân chống xuống phía sau. (háng, gối, cổ chân, mũi)."""
    n = g['chan_nhay']; return [A(q, float) for q in ((x0+.045, yh-.20, zb), (x0+.105, yh+.01+.06*n, zb+.10+.24*n), (x0+.125, yh+.10+.09*n, .065), (x0+.130, yh+.03+.09*n, .035))]


def dui_nhay(g, s_, to):
    """Đùi to hình giọt nước."""
    n = g['chan_nhay']; a, b = s_[0], s_[1]; return lambda p: smin(.03, cap(p, a, a+(b-a)*.45, .050*to*(.9+.5*n), .062*to*(.8+.45*n)), cap(p, a+(b-a)*.45, b, .062*to*(.8+.45*n), .034*to))


def mai(B, g, zb, rb, L):
    """Cánh gập: 'canh_dai' ôm dọc lưng tới quá đuôi (châu chấu, dế), 'canh_cung' hai mảnh cứng bóng có rãnh giữa (bọ cánh cứng)."""
    m = ma_mau(g['mau_mai']); m3 = ma_mau(g['mau_hoa_van']); k = g['mai']; B.mem = .012
    if k == 'canh_dai':
        y0, y1 = -L*.20, L*.50+.17; c = A((0, (y0+y1)/2, zb+rb*.28)); H = (y1-y0)/2; R = lambda y: np.interp(y, [y0, y0+.10, c[1], y1-.05, y1], [.72, 1.02, 1.0, .55, .20])*rb*1.10
        def f(p): w = R(p[:, 1]); q = np.sqrt((p[:, 0]/w)**2+((p[:, 2]-c[2])/(w*.98))**2+1e-9); return np.maximum.reduce([(q-1)*w, abs(p[:, 1]-c[1])-H, c[2]-.05-p[:, 2]])*.9
        g1 = lambda p: np.minimum(abs(p[:, 0])-.010, abs(abs(p[:, 0])-.52*R(p[:, 1]))-.008)
    else:
        c = A((0, .045, zb-.01)); R_ = (rb*1.40, L*.60+.07, rb*1.50); f = lambda p: smax(.022, ell(p, c, R_), np.maximum(c[2]+.004-p[:, 2], -.16*L-p[:, 1])); g1 = lambda p: np.minimum(abs(p[:, 0])-.010, abs(p[:, 1]+.16*L-.035)-.010)
    B.than_['mai'] = f; tren = lambda p: buoc(.010, .004, f(p)); B.lop += [(tren, m), (lambda p: tren(p)*buoc(.003, -.003, g1(p)), m3)]; B.khong_long = getattr(B, 'khong_long', [])+[f]


def rau_dai(q0, M):
    """Râu dài vút cong ra sau (dế, châu chấu)."""
    b = q0+A((0, 0, -.06)); return [b*M, (b+A((.12, -.34, .62)))*M, (b+A((.40, -.30, 1.25)))*M, (b+A((.85, .25, 1.62)))*M]


def vung_gai(B, d, da_f, p):
    """Dương ở lưng và gáy, chỗ mọc gai; chừa mặt, tai, bụng, chân."""
    q = d.vao(p); x = np.minimum(q[:, 1]+.95*(q[:, 2]-2.55)-.16, q[:, 2]-2.25)*d.k
    if hasattr(d.s, 'f_tai'): x = np.minimum(x, (d.s.f_tai(doi(q))-.05)*d.k)
    return np.where(d(p) < da_f(p)+.004, x, np.minimum(p[:, 2]-B.k4['zb']+.035, p[:, 1]-B.khop['nguc'][1]+.045+.6*(p[:, 2]-B.k4['zb'])))


def sung_bo(B, g, T, c, d):
    """Sừng bọ hung: cong lên từ trán, chót chẻ đôi."""
    t = g['sung_to']; q = cham(d.s.H, (0, -4, 2.98), (0, 1, 0)); q = A((0, -1.35, 2.98)) if q is None else q; a = q+A((0, .16, -.04)); b, e = q+A((0, -.42, .38))*t, q+A((0, -.56, .98))*t; ds = [ong([a, b, e], np.interp(np.arange(17), [0, 16], [.20, .11]), 14)]+[ong([e-A((0, 0, .03)), e+A((sg*.15, -.06, .14))*t, e+A((sg*.20, -.18, .34))*t], np.interp(np.arange(17), [0, 16], [.105, .03]), 12) for sg in (-1, 1)]
    B.gan.append((nhom(T('sung_bo'), [(d.ra(v), f) for v, f in ds], [vat_lieu('SungBo_'+B.ma, ma_mau(g['mau_sung']), .25, phu_bong=.7)], c, None), 'dau'))


def gai_nhim(B, g, c, T, v, t, w, J, d, da_f):
    """Áo gai nhím: mấy trăm gai phủ lưng và gáy, mỗi gai đi theo da chỗ nó mọc."""
    n_ = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); S = np.linalg.norm(n_, axis=1); G = v[t].mean(1); N = n_/np.maximum(S, 1e-12)[:, None]; dau = d(G) < da_f(G)+.004
    duoc = (vung_gai(B, d, da_f, G) > .006) & (N[:, 2] > -.5) & ((B.f_duoi(G) > .012) if B.duoi else True); i = np.flatnonzero(duoc); r = np.random.RandomState(3); i = r.choice(i, 16000, p=S[i]/S[i].sum()); giu = []; cach = .0225; o = {}
    for a, p in zip(i, G[i]):      # rải đều, không chen nhau
        k = tuple(np.floor(p/cach).astype(int)); gan = [x for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for x in o.get((k[0]+dx, k[1]+dy, k[2]+dz), ())]
        if all(np.linalg.norm(p-x) > cach for x in gan): o.setdefault(k, []).append(p); giu.append(a)
    V, F, M, W = [], [], [], []; h0 = .092; m = 5; u = np.arange(m)*2*pi/m
    for a in giu:
        p, n = G[a], N[a]; h = h0*r.uniform(.85, 1.15)*(.80 if dau[a] else 1.); e = n+A((0, .85, .10))+r.normal(0, .10, 3); e /= np.linalg.norm(e); e = e+n*max(0, .30-e@n); e /= np.linalg.norm(e); Q = he(e); b = p-n*.012; s = len(V)
        for x, l in ((.0125, 0), (.0085, .68)): V += [b+e*l*h+(Q[:, 0]*cos(z)+Q[:, 1]*sin(z))*x for z in u]
        V.append(b+e*h*1.05); F += [(s+j, s+(j+1) % m, s+m+(j+1) % m, s+m+j) for j in range(m)]+[(s+m+j, s+m+(j+1) % m, s+2*m) for j in range(m)]; M += [0]*m+[1]*m; x = w[t[a]].mean(0); x = np.where(x < np.sort(x)[-4], 0, x); W += [x/x.sum()]*(2*m+1)
    W = A(W); ob = vat_the(T('gai_nhim'), mesh(T('gai_nhim'), A(V), F, [vat_lieu('GaiNhim_'+B.ma, ma_mau(g['mau_mao']), .55), vat_lieu('GaiNhimChop_'+B.ma, ma_mau(g['mau_sung']), .5)], M), c); B.da_them.append((ob, {k: W[:, j] for j, k in enumerate(J) if W[:, j].max() > 1e-4}))


KHUNG = {'nhen': (nhen, 'bon_chan'), 'oc_sen': (oc_sen, 'ran'), 'chuon_chuon': (chuon_chuon, 'ca')}
