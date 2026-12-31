"""Khung hai chân dùng chung: người, thú đứng, robot, quái vật. Số đo vào, bộ xương (và khối thịt) ra."""
from tao_hinh import *


def xuong_mat(X, mat, r, huong, nghieng, mo, may_cao=1.25, dau='dau'):
    """Xương mắt, mí, lông mày. mat: tâm mắt trái."""
    X.goc_mi, X.mat = {}, dict(c=A(mat, float), r=r, huong=huong, nghieng=nghieng, mo=mo)
    for t, sg in BEN.items():
        c = A(mat, float)*(sg, 1, 1); f = quanh(LEN, sg*huong)@A((0, -r, 0.))
        for k in ('mat_', 'mi_tren_', 'mi_duoi_'): X.them(k+t, dau, c, c+f, r)
        X.goc_mi['mi_tren_'+t], X.goc_mi['mi_duoi_'+t] = -mo, .80; b = c+f*.9+A((0, 0, r*may_cao)); X.them('may_'+t, dau, b, b+f*.5, r*.2)


def xuong_hai_chan(d):
    """d: chan (hông tới cổ chân), co_chan (cao cổ chân), hong_x, than (hông tới vai), vai_x, tay (vai tới cổ tay), ban_tay, co (dài cổ), dau_z (tâm đầu trên khớp cổ),
    ban_chan (gót tới mũi), goc_tay (độ chúc xuống lúc dựng), so_ngon, day (bề dày tay chân)."""
    X = Xuong(); X.kieu = 'hai_chan'; X.do = d; g = d.get; hz = d['co_chan']+d['chan']; vz = hz+d['than']; T = d['than']; r = g('day', .05); yc = g('lung_y', .0)
    X.them('hong', None, (0, yc, hz+.02*T), (0, yc, hz+.26*T), g('r_hong', .11)); X.them('lung1', 'hong', (0, yc, hz+.26*T), (0, yc, hz+.50*T), g('r_bung', .11)); X.them('lung2', 'lung1', (0, yc, hz+.50*T), (0, yc, hz+.72*T), g('r_bung', .11)); X.them('nguc', 'lung2', (0, yc, hz+.72*T), (0, yc, vz+.04*T), g('r_nguc', .12))
    cz = vz+g('co_z', .06*T); X.them('co', 'nguc', (0, yc, cz), (0, yc-.1*d['co'], cz+d['co']), g('r_co', .05)); X.them('dau', 'co', (0, yc-.1*d['co'], cz+d['co']), (0, yc-.1*d['co'], cz+d['co']+2*d['dau_z']), g('r_dau', .18))
    X.vai_tro = dict(hong=0, lung=[1, 2], nguc=3, co=[4], dau=5); X.he_nguc = np.stack([TRAI, TRUOC, LEN], 1); X.long0 = {}
    a = math.radians(g('goc_tay', 42)); so = g('so_ngon', 5); bt = d['ban_tay']
    for t, sg in BEN.items():
        u = A((sg*math.cos(a), 0, -math.sin(a))); n = A((-sg*math.sin(a), 0, -math.cos(a))); X.long0[t] = n; V = A((sg*d['vai_x'], yc, vz)); K = V+u*d['tay']*.51+A((0, .012*d['tay'], 0)); C = V+u*d['tay']
        vai = X.them('vai_'+t, 'nguc', (sg*d['vai_x']*.30, yc, vz-.02*T), V, r); tr = X.them('tay_tren_'+t, 'vai_'+t, V, K, r); du = X.them('tay_duoi_'+t, 'tay_tren_'+t, K, C, r*.85); xo = X.them('tay_xoan_'+t, 'tay_duoi_'+t, (K+C)/2, C, r*.85); ba = X.them('ban_tay_'+t, 'tay_duoi_'+t, C, C+u*bt*.5, bt*.27)
        c = X.chi['tay_'+t] = Chi('tay_'+t, 'tay', sg, X.so('nguc'), tr, du, ba, xo, vai); f = A((0, -1., 0)); c.so_ngon = {5: [0, 1, 2, 3, 4], 4: [0, 1, 2, 4], 3: [0, 1, 4]}[so]; c.lech_ngon = [sg*x for x in {5: [.35, .17, .05, -.06, -.18], 4: [.35, .20, 0, -.20], 3: [.35, .2, -.2]}[so]]
        dn, rn = g('ngon_dai', .50)*bt, g('ngon_r', .088)*bt; ds = [[(C+u*bt*.12+f*bt*.20+n*bt*.03), chuan(u*.62+f*.78+n*.18), dn*.86]]; k = so-1
        for j in range(k): y = (.5-(j+.5)/k)*2*.205*bt; ds.append([C+u*bt*(.50-.35*abs(y)/bt*(1.2 if y < 0 else .5))+f*y, chuan(u+f*y/bt*.30), dn*(1.-.22*(j == k-1)-.06*(j == 0))])
        for j, (p, h, l) in enumerate(ds):
            ten = f'ngon{j}_'; b1 = X.them(ten+'1_'+t, 'ban_tay_'+t, p, p+h*l*.48, rn); b2 = X.them(ten+'2_'+t, ten+'1_'+t, p+h*l*.48, p+h*l, rn*.92); c.ngon.append([b1, b2])
    for t, sg in BEN.items():
        x, bc = sg*d['hong_x'], d['ban_chan']; yb = g('chan_y', 0.); H = A((x, yc, hz)); C = A((x*g('chan_be', 1.), yb+.02*d['chan'], d['co_chan'])); G = (H+C)/2+A((0, -.012*d['chan'], 0)); B = A((C[0]+sg*.02*bc, C[1]-.42*bc, d['co_chan']*.38))
        tr = X.them('dui_'+t, 'hong', H, G, g('r_dui', r*1.5)); du = X.them('cang_'+t, 'dui_'+t, G, C, g('r_cang', r*1.15)); ba = X.them('ban_'+t, 'cang_'+t, C, B, r); mu = X.them('mui_'+t, 'ban_'+t, B, B+A((sg*.02*bc, -.30*bc, 0)), r)
        c = X.chi['chan_'+t] = Chi('chan_'+t, 'chan', sg, 0, tr, du, ba, mui=mu); c.mui_diem, c.got_diem = (B[0], B[1], 0.), (C[0], C[1]+.24*bc, 0.)
    X.L = d['chan']; return X


def moc_nguoi(X, da):
    """Các mốc để tay chạm vào, dò trên bề mặt thật. da(p): trường của cả thân lẫn đầu, kể cả áo."""
    v, d = X.vai_tro, X.D; mat = X.mat; co = X.co_mat; R = {}
    def do(ten, xuong, tu, huong, doi_=True):
        h = chuan(A(huong, float)); k = np.linspace(1.2, 0, 900); P = A(tu, float)+h*k[:, None]; i = np.nonzero(da(P) < 0)[0]; p = P[i[0]] if len(i) else A(tu, float)
        for t, sg in (BEN.items() if doi_ else (('', 1),)): R[ten+('_'+t if t else '')] = (X.so(xuong), p*(sg, 1, 1) if t else p, h*(sg, 1, 1) if t else h)
    D, zm = X.tam_dau, X.mieng_z; bon = X.kieu == 'bon_chan'
    if not bon: hz, vz = d[v['hong']][2], d[X.chi['tay_T'].tren][2]; T = vz-hz
    do('ma', 'dau', (.30*co, D[1], zm+.12*co), (.80, -.62, -.05)); do('tai', 'dau', (0, D[1], mat['c'][2]-.1*co), (1, .02, 0)); do('thai_duong', 'dau', (0, D[1], mat['c'][2]+.35*co), (1, -.35, .15)); do('sau_dau', 'dau', (.2*co, D[1], mat['c'][2]), (.35, 1, .1)); do('dinh_dau', 'dau', (.25*co, D[1], D[2]), (.25, 0, 1)); do('cam', 'dau', (0, D[1], zm-.45*co), (.12, -1, -.45)); do('mieng', 'dau', (.10*co, D[1], zm), (.1, -1, 0)); do('mat', 'dau', (mat['c'][0], D[1], mat['c'][2]), (.12, -1, 0)); do('tran', 'dau', (.15*co, D[1], mat['c'][2]+.55*co), (.1, -1, .2))
    if bon:      # thân nằm ngang: bụng ở dưới, lưng ở trên
        a, b = d[v['hong']], d[v['nguc']]; g = (a+b)/2; k = X.r[v['nguc']]
        do('hong', 'hong', a, (1, 0, -.1)); do('bung', 'lung1', g, (.1, 0, -1)); do('nguc', 'nguc', b, (.2, -.3, -1)); do('tim', 'nguc', b, (.35, -.3, -1)); do('vai', 'nguc', b, (.8, -.3, .3)); do('mong', 'hong', a, (.2, 1, .2)); do('lung', 'nguc', g, (.1, 0, 1))
    else: do('hong', 'hong', (0, 0, hz+.24*T), (1, -.12, 0)); do('bung', 'lung1', (.10*T, 0, hz+.38*T), (.05, -1, 0)); do('nguc', 'nguc', (.12*T, 0, vz-.18*T), (-.0, -1, 0)); do('tim', 'nguc', (.22*T, 0, vz-.20*T), (0, -1, 0)); do('vai', 'nguc', (X.do['vai_x']*.85, 0, vz-.03*T), (.35, -.1, 1)); do('mong', 'hong', (.12*T, 0, hz+.10*T), (.25, 1, 0)); do('lung', 'nguc', (.08*T, 0, vz-.3*T), (0, 1, 0))
    for t, sg in BEN.items():
        c = X.chi['chan_'+t]; R['goi_'+t] = (c.duoi, d[c.duoi]+A((0, -X.r[c.duoi]*1.25, 0)), TRUOC); R['dui_'+t] = (c.tren, (d[c.tren]+d[c.duoi])/2+A((0, -X.r[c.tren]*1.15, 0)), TRUOC)
        q = X.chi[('truoc_' if bon else 'tay_')+t]; R['khuyu_tay_'+t] = (q.duoi, d[q.duoi]+A((0, -X.r[q.duoi]*1.2, 0)), TRUOC)
    X.moc = R; return R


def ban_tay(t, X, mau, vl='da', h=None, mong=None, long_mau=None, gang=0.):
    """Hai bàn tay tròn trịa, ngón thật. mong: màu móng (thú). gang: dày thêm (găng)."""
    bt = X.do['ban_tay']; h = h or bt/26; c = X.chi['tay_T']; C, u, n, f = X.D[c.ban], chuan(X.C[c.ban]-X.D[c.ban]), X.long0['T'], TRUOC; R = np.stack([u, f, n], 1); dc = X.r[c.duoi]*.74
    lk = [(X.ten[b], X.D[b], X.C[b], X.r[b]+gang) for ds in c.ngon for b in ds]
    def long_(p): q = (p-(C+u*bt*.30))@R; return smin(.07*bt, ell(q, (0, 0, 0), (.33*bt+gang, .275*bt+gang, .155*bt+gang)), cap(p, C-u*bt*.1, C+u*bt*.18, dc*1.004+gang, .19*bt+gang))
    ngon = [(b, (lambda p, a=a, e=e, r=r, k=k: cap(p, a-(e-a)*(.35 if k % 2 == 0 else 0), e-chuan(e-a)*r*.6*(k % 2), r*1.02, r*.95))) for k, (b, a, e, r) in enumerate(lk)]
    def F(p):
        d = long_(p)
        for i in range(0, len(ngon), 2): d = smin(.045*bt, d, smin(.02*bt, ngon[i][1](p), ngon[i+1][1](p)))
        return d
    q = np.concatenate([A([a for _, a, *_ in lk]), A([e for *_, e, _ in lk]), [C-u*bt*.25]]); lo, hi = q.min(0)-.2*bt, q.max(0)+.2*bt; v, tg = luoi(lambda p: np.maximum(F(p), -((p-(C-u*bt*.12))@u)), lo, hi, h, 3)
    k = t.k; t.k = .035*bt; kh = t.khoi; t.khoi = [(X.so('ban_tay_T'), long_), *((X.so(b), g) for b, g in ngon)]; i, w = t.nang(v); i, w = t.em_nang(v, tg, i, w, 1); t.khoi, t.k = kh, k
    m = np.tile(A(mau, float)[:3], (len(v), 1)) if not callable(mau) else mau(v)
    if long_mau is not None: m = m+(A(long_mau)-m)*buoc(.02*bt, .10*bt, (v-C-u*bt*.3)@n)[:, None]
    if mong is not None:
        for ds in c.ngon: e = X.C[ds[1]]; r = X.r[ds[1]]; m = np.where((np.linalg.norm(v-(e-chuan(e-X.D[ds[1]])*r*.1), axis=1) < r*.95)[:, None], A(mong), m)
    doi_t = A([X.ten.index(x[:-1]+('P' if x[-1] == 'T' else 'T')) if x[-2:] in ('_T', '_P') else k for k, x in enumerate(X.ten)])
    t.luoi('tay_T', v, tg, lambda _: m, vl, i, w); t.luoi('tay_P', v*(-1, 1, 1), tg[:, ::-1], lambda _: m, vl, doi_t[i], w)


def doi_xung(X): return A([X.ten.index(x[:-1]+('P' if x[-1] == 'T' else 'T')) if x[-2:] in ('_T', '_P') else k for k, x in enumerate(X.ten)])
def thit_chi(t, X, k_tay=1., k_chan=1.):
    """Khối thịt chuẩn cho tay chân, dùng cả để tính trọng số."""
    for ten, r0, r1 in (('tay_tren', 1., .92), ('tay_duoi', .92, .74)):
        for s in 'TP': b = X.so(f'{ten}_{s}'); t.thit(b, cap, X.D[b], X.C[b], X.r[b]*r0*k_tay, X.r[b]*r1*k_tay)
    for s in 'TP':
        a, b, c = (X.so(f'{q}_{s}') for q in ('dui', 'cang', 'ban')); t.thit(a, cap, X.D[a], X.C[a], X.r[a]*k_chan, X.r[b]*1.05*k_chan); t.thit(b, cap, X.D[b], X.C[b], X.r[b]*k_chan, X.r[b]*.78*k_chan); t.thit(c, cap, X.D[c], X.C[c], X.r[b]*.75*k_chan, X.r[b]*.75*k_chan); m = X.so('mui_'+s); t.thit(m, cap, X.D[m], X.C[m], X.r[b]*.75, X.r[b]*.7)
        b = X.so('ban_tay_'+s); t.thit(b, cap, X.D[b], X.C[b], X.r[b]*.7, X.r[b]*.7)


def giay(t, X, mau, de=(.95, .95, .95), kieu='the_thao', mau2=None, h=None):
    """Giày tròn trịa, đế liền, mũi gập được."""
    bc = X.do['ban_chan']; cc = X.do['co_chan']; h = h or bc/24; k = X.r[X.so('cang_T')]
    C, B = X.D[X.so('ban_T')], X.D[X.so('mui_T')]; x0, y0 = C[0], C[1]; yg, ym = y0+.26*bc, y0-.74*bc; rg = .20*bc
    than = lambda p: smin(.07*bc, ell(p, (x0+.02*bc, y0-.46*bc, .125*bc), (.245*bc, .31*bc, .185*bc)), ell(p, (x0, y0+.06*bc, .15*bc), (.195*bc, .23*bc, .20*bc)), cap(p, (x0, y0+.01*bc, .16*bc), (C[0], C[1], cc+.10*bc*(kieu == 'cao_co')), .16*bc, max(k*.92, .13*bc)))
    day = lambda p: smax(.02*bc, np.maximum(than(p*(1, 1, .0)+A((0, 0, .11*bc)))-.022*bc, -p[:, 2]), p[:, 2]-.085*bc)
    f1 = lambda p: np.maximum(smax(.012*bc, than(p), -(p[:, 2]-.07*bc)), p[:, 2]-(cc+(.12*bc if kieu == 'cao_co' else .02*bc))); lo, hi = (x0-.4*bc, ym-.12*bc, -.01), (x0+.4*bc, yg+.12*bc, cc+.3*bc); I = doi_xung(X)
    vung = [] if mau2 is None else [(lambda v: v[:, 1]-y0+.60*bc-.6*(v[:, 2]-.08*bc), mau2), (lambda v: np.maximum(abs(v[:, 1]-y0+.17*bc+.5*v[:, 2])-.035*bc, v[:, 2]-.27*bc), mau2)]
    for ten, f, m, vl in (('giay', f1, mau, 'nhua'), ('de', day, de, 'cao_su')):
        v, tg = luoi(f, lo, hi, h, 3); v, tg, mm = cat_vung(v, tg, vung if ten == 'giay' else ()); s = buoc(B[1]+.05*bc, B[1]-.09*bc, v[:, 1]); W = np.zeros((len(v), X.n)); W[:, X.so('mui_T')] = s; W[:, X.so('ban_T')] = 1-s; i, w = t.bon(W); t.luoi(ten+'_T', v, tg, m, vl, i, w, mau_mat=mm); t.luoi(ten+'_P', v*(-1, 1, 1), tg[:, ::-1], m, vl, I[i], w, mau_mat=mm)


def doi_mat(t, X, H, mi_mau, iris, may_mau=None, may_day=.17, may_dai=1., **kw):
    """Hai mắt cùng lông mày nằm sát trán."""
    m = X.mat; r = m['r']
    for s, sg in BEN.items(): mat_cau(t, s, m['c']*(sg, 1, 1), r, iris, sg*m['huong'], nghieng=m['nghieng'], mi_mau=mi_mau, **kw)
    if may_mau is None: return
    P = []
    for a in np.linspace(-.80*may_dai, .85*may_dai, 9):
        x, z = m['c'][0]+r*1.30*math.sin(a), m['c'][2]+r*(.52+.98*math.cos(a)); y = np.linspace(m['c'][1]-2*r, m['c'][1]+2*r, 500); q = np.nonzero(H(np.stack([0*y+x, y, 0*y+z], 1)) < 0)[0]; P.append((x, (y[q[0]] if len(q) else m['c'][1])-r*may_day*.25, z))
    P = A(P); P[:, 1] = np.convolve(np.pad(P[:, 1], 1, 'edge'), (.25, .5, .25), 'valid'); q = P-m['c']; l = np.linalg.norm(q, axis=1); P = m['c']+q*(np.maximum(l, r*1.12)/l)[:, None]
    v, f = ong(P, r*may_day*np.interp(np.linspace(0, 1, 25), [0, .25, 1], [.7, 1, .35]), 10, chia=3); t.luoi('may_T', v, f, may_mau, 'toc', *t.cung(v, 'may_T'), 'dau'); t.luoi('may_P', v*(-1, 1, 1), [q[::-1] for q in f], may_mau, 'toc', *t.cung(v, 'may_P'), 'dau')


def ho_mat(X, H):
    """Đầu có hốc mắt."""
    m = X.mat; return lambda p: np.maximum(H(p), m['r']*.955-np.linalg.norm(doi(p)-m['c'], axis=1))


def dau_mieng(t, X, H, mieng, mau, moi, hop, h, vl='da', nang=None, long=None, ten='mat_da', moi_dam=1., vung=()):
    """Da đầu có hốc mắt, miệng, cùng mọi khẩu hình. mau: hàm màu da; moi: màu môi."""
    G = ho_mat(X, H); v, tg = luoi(lambda p: mieng.khoet(p, G(p)), *hop, h, 3); v, tg, mm = cat_vung(v, tg, vung) if vung else (v, tg, None); m = mau(v) if callable(mau) else np.tile(A(mau, float), (len(v), 1)); a = mieng.la_moi(v)[:, None]*moi_dam; m = m+(A(moi)-m)*a; a = mieng.trong_mieng(v)[:, None]; m = m+(A((.20, .018, .03))-m)*a
    v0, khoa = mieng.khoa(v); i, w = nang(v) if nang else t.cung(v, 'dau'); L = long(v, mieng) if long else None; d = t.luoi(ten, v0, tg, lambda _: m, vl, i, w, 'dau', khoa, L); d['mau_mat'] = mm; d['sang_min'] = .62*(1-a[:, 0]); return d
