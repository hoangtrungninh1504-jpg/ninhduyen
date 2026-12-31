"""Con vật hoạt hình: thú đứng hai chân và thú bốn chân, cùng khuôn mặt biết diễn."""
from bon_chan import *


def long_ngan(dai, huong=(0, .55, -1), cat=None):
    """Lông ngắn mượt cho máy vẽ nhanh: chải xuống và ra sau."""
    def f(v): d = np.full(len(v), float(dai)); d = d*(cat(v) if cat else 1); return d, np.tile(chuan(A(huong, float)), (len(v), 1))+.25*np.stack([np.sign(v[:, 0])*.6, 0*v[:, 0], 0*v[:, 0]], 1)
    return f


def dau_thu(t, X, D, co, ct, mat_c, mat_r, H, mom, nhom_tai, mau, mau2, h=.05):
    """Mặt thú: hốc mắt, mõm, mũi, miệng, răng, tai mềm. H(p, mui): trường đầu. mom: (tâm mõm, bán kính) theo co."""
    g = ct.get; zm = X.mieng_z; m = Mieng(lambda p: H(p), zm, g('mieng_rong', .34)*co, co, .036*co, cong=.12, y0=D[1]-2.2*co, cam=.55*co, he=.55, nhech=.58); t.mieng = m; c, r = D+A(mom[0])*co, A(mom[1])*co; tai_h = g('tai_hong', (.95, .55, .55))
    def mau_(v):
        q = doi(v); w = np.tile(A(mau), (len(v), 1)); a = buoc(.05*co, -.05*co, np.minimum(ell(q, c+A((.12*co, 0, -.06*co)), r*1.22), ell(q, D+A((mat_c[0], mat_c[1], mat_c[2]+.30))*co, (.22*co, .4*co, .20*co)) if g('dom_may') else 9.)); w = w+(A(mau2)-w)*a[:, None]
        if g('dom_mat'): a = buoc(.03*co, -.03*co, ell(v, D+A(mat_c)*co, (mat_r*1.75*co, .8*co, mat_r*1.9*co))); w = w+(A(mau_hex(g('dom_mat')))-w)*a[:, None]
        a = np.exp(-(((q[:, 0]-.70*co)/(.15*co))**2+((v[:, 2]-D[2]+.30*co)/(.12*co))**2))*(v[:, 1] < D[1])*.45; return w+(A((.98, .48, .42))-w)*a[:, None]
    mc = D+A(mat_c)*co; long = None
    if g('long', 0): long = lambda v, mi: (lambda d, k: (d, k))(np.full(len(v), g('long')*1.)*buoc(mat_r*1.10*co, mat_r*1.45*co, np.linalg.norm(doi(v)-mc, axis=1))*buoc(.06*co, .16*co, abs(v[:, 2]-mi.vanh(v[:, 0], mi.goc)[0])*(abs(v[:, 0]) < mi.W*1.3)+(abs(v[:, 0]) >= mi.W*1.3)*9+np.maximum(mi.mat(v[:, 0], v[:, 2])+.3*co-v[:, 1], -9)*0)*(1-mi.trong_mieng(v)), long_ngan(1, (0, .7, -.5))(v)[1])
    lo, hi = D+A((-1.35, -1.75, -1.25))*co, D+A((1.35, 1.35, 1.35))*co; dau_mieng(t, X, H, m, mau_, tuple(A(mau2)*.35+A((.40, .10, .10))*.65), (lo, hi), h*co, moi_dam=.75, long=long)
    rang_luoi(t, m, H, rang_cua=g('rang_cua', 0), sac=g('nanh', False)); doi_mat(t, X, lambda p: H(p), dam(mau, .06) if not g('dom_mat') else dam(mau_hex(g('dom_mat')), .06), mau_hex(g('mat', '#5b3a1e')), mau_hex(g('may_mau', '#3a2418')), .17, trong=.74, con_nguoi=.54)
    mx = D+A(g('mui_cho', (mom[0][0]*0, mom[0][1]-mom[1][1]*.92, mom[0][2]+mom[1][2]*.62)))*co; k = g('mui_to', .15); fm = lambda p: smin(.03*co, ell(doi(p), mx, (k*co, k*.72*co, k*.70*co)), ell(doi(p), mx+A((k*.55*co, .02*co, -.02*co)), (k*.6*co, k*.6*co, k*.5*co))); t.phan('mui', fm, mx-2.2*k*co, mx+2.2*k*co, .018*co, mau_hex(g('mui_mau', '#3b2222')), 'nhua', 3, xuong='dau', nhom='dau')
    for ten, ds in X.chuoi.items():      # tai mềm
        if not ten.startswith('tai'): continue
        P = [X.D[ds[0]], *[X.C[i] for i in ds]]; R = g('tai_r', (.20, .25, .22, .08)); sg = 1 if ten[-1] == 'T' else -1; truoc = A(g('tai_mat', (0, -1, 0)), float)*(sg, 1, 1); d = chuan(A(P[-1])-P[0]); n = chuan(truoc-d*(truoc@d)); e = np.cross(d, n); M = np.stack([e, n*1.9, d], 1)
        f0 = lambda p: np.min([cap(p@M, P[j]@M, P[j+1]@M, R[j]*co, R[j+1]*co) for j in range(len(ds))], 0)/1.9*1.3; f = lambda p: smax(.02*co, f0(p), -np.min([cap((p-n*.10*co)@M, P[j]@M, P[j+1]@M, R[j]*co*.62, R[j+1]*co*.5) for j in range(len(ds))], 0)/1.6)
        lo, hi = A(P).min(0)-.42*co, A(P).max(0)+.42*co; v, tg = luoi(f, lo, hi, .042*co, 3); Dk = np.stack([cap(v, P[j], P[j+1], .1*co, .1*co) for j in range(len(ds))], 1); i, w = trong_so(Dk, .10*co); i = A(ds)[i]; W = np.zeros((len(v), X.n)); np.add.at(W, (np.arange(len(v))[:, None], i), w); a = buoc(.10*co, -.12*co, (v-P[0])@d); W *= (1-a)[:, None]; W[:, X.so('dau')] += a; i, w = t.bon(W); trg = buoc(.0, -.03*co, np.min([cap((v-n*.02*co)@M, P[j]@M, P[j+1]@M, R[j]*co*.70, R[j+1]*co*.60) for j in range(len(ds))], 0))*buoc(-.03*co, .06*co, (v-A(P[0]))@n+.0)
        t.luoi(ten, v, tg, lambda _: A(mau)+(A(tai_h)-A(mau))*trg[:, None] if not g('tai_mau') else np.tile(A(mau_hex(g('tai_mau'))), (len(v), 1)), 'long', i, w)


def dung_thu2(ct):
    """Thú đứng hai chân."""
    g = ct.get; k = g('co', 1.); d = {a: b*k for a, b in dict(chan=.30, co_chan=.075, hong_x=.080, than=.34, vai_x=.125, tay=.33, ban_tay=.15, co=.02, dau_z=.165, ban_chan=.23, day=.046, co_mat=.185).items()}; d.update(ct.get('do', {})); T = d['than']; v_ = g('vong', .3)
    d.update(r_hong=(.44+.10*v_)*T, r_bung=(.44+.14*v_)*T, r_nguc=(.36+.05*v_)*T, r_co=.06*k, r_dau=d['co_mat'], r_dui=d['day']*1.75, r_cang=d['day']*1.35, so_ngon=4, ngon_dai=.40, ngon_r=.115); X = xuong_hai_chan(d); co = X.co_mat = d['co_mat']; c0 = X.dau[X.so('dau')]; D = X.tam_dau = A((0, c0[1]-.04*co, c0[2]+d['dau_z'])); mom = g('mom', ((0, -.78, -.36), (.44, .40, .32))); X.mieng_z = D[2]+(mom[0][2]-.16)*co
    mau, mau2 = mau_hex(g('mau', '#f2f0ee')), mau_hex(g('mau2', '#ffffff')); mat_c, mat_r = g('mat_cho', (.42, -.60, .16)), g('mat_to', .33)
    def H(p):
        q = doi(p); s = smin(.16*co, ell(q, D+A((0, .04, .08))*co, (1.02*co, .98*co, .95*co)), ell(q, D+A((.42, -.22, -.36))*co, (.55*co, .58*co, .46*co))); mm = ell(q, D+A((.14, mom[0][1], mom[0][2]))*co, (mom[1][0]*co*.80, mom[1][1]*co, mom[1][2]*co)); cam = ell(q, D+A((0, mom[0][1]+.06, mom[0][2]-.30))*co, (mom[1][0]*.72*co, mom[1][1]*.85*co, mom[1][2]*.72*co)); return smin(.10*co, s, mm, cam)
    xuong_mat(X, D+A(mat_c)*co, mat_r*co, .16, -.05, .70, 1.45)
    for s, sg in BEN.items():
        P = [D+A(q)*(sg, 1, 1)*co for q in g('tai', ((.42, .05, .88), (.50, .06, 1.35), (.54, .08, 1.85), (.52, .10, 2.30)))]
        for j in range(len(P)-1): X.them(f'tai{j}_{s}', 'dau' if j == 0 else f'tai{j-1}_{s}', P[j], P[j+1], .15*co)
        X.chuoi['tai_'+s] = [X.so(f'tai{j}_{s}') for j in range(len(P)-1)]
    hz = d['co_chan']+d['chan']; q = [A((0, d['r_hong']*.75, hz+.12*T))+A((0, y, z))*co for y, z in g('duoi', ((0, 0), (.35, .12)))]
    for j in range(len(q)-1): X.them(f'duoi{j}', 'hong' if j == 0 else f'duoi{j-1}', q[j], q[j+1], .15*co)
    X.chuoi['duoi'] = [X.so(f'duoi{j}') for j in range(len(q)-1)]
    X.xong(); t = Than(X, .30*d['day']); vz = X.D[X.so('tay_tren_T')][2]; rh, rb, rn = d['r_hong'], d['r_bung'], d['r_nguc']
    t.thit('hong', ell, (0, .01, hz+.06*T), (rh, rh*.92, .30*T)); t.thit('lung1', ell, (0, -.03*T, hz+.34*T), (rb, rb*.95, .27*T)); t.thit('lung2', ell, (0, -.01, hz+.60*T), ((rb+rn)/2, (rb+rn)/2*.90, .24*T)); t.thit('nguc', ell, (0, 0, vz-.18*T), (rn, rn*.85, .26*T)); t.thit('co', cap, X.D[4]-A((0, 0, .08*T)), X.C[4]+A((0, 0, .3*co)), d['r_co']*1.2, d['r_co']); t.thit('dau', H)
    for s in 'TP': b = X.so('vai_'+s); t.thit(b, cap, X.D[b], X.C[b], X.r[b]*1.05, X.r[b]*1.12)
    thit_chi(t, X); F = [f for b, f in t.khoi if X.ten[b] != 'dau' and not X.ten[b].startswith(('ban', 'mui'))]; mn = [f for b, f in t.khoi if X.ten[b] in ('hong', 'lung1', 'lung2', 'nguc')]; ph = [f for f in F if f not in mn]; than = lambda p: smin(.030*k, smin(.09*k, *[f(p) for f in mn]), *[f(p) for f in ph]); u = X.D[X.so('ban_tay_T')]; bien = u[0]+.03; h = .0125*k; bt = X.C[X.so('ban_tay_T')]-u; bung = lambda v: ell(v, (0, -.12*T-rb*.45, hz+.36*T), (rb*.74, rb*.75, .40*T)); lg = g('long', 0)
    than2 = lambda p: np.maximum(np.maximum(than(p), np.minimum((doi(p)-u)@chuan(bt)-.004, .10*k-np.linalg.norm(doi(p)-u, axis=1))), d['co_chan']-.01-p[:, 2])
    t.phan('than', than2, (-bien-.05, -.24*k, d['co_chan']-.02), (bien+.05, .24*k, X.C[4][2]+.36*co), h, mau, 'long', em_nang=4, vung=[(bung, mau2)], long=long_ngan(lg) if lg else None)
    ban_tay(t, X, mau2 if g('tat') else mau, long_mau=mau_hex(g('dem', '#f3a6a0'))); ban_chan_thu(t, X, mau2 if g('tat') else mau, .0095*k, to=1.05)
    fd = g('duoi_r', (.36, .30)); f = lambda p: np.min([cap(p, q[j], q[j+1], fd[j]*co, fd[j+1]*co) for j in range(len(q)-1)], 0); lo, hi = A(q).min(0)-.45*co, A(q).max(0)+.45*co; v, tg = luoi(f, lo, hi, .05*co, 3); Dk = np.stack([cap(v, q[j], q[j+1], .1*co, .1*co) for j in range(len(q)-1)], 1); i, w = trong_so(Dk, .12*co); t.luoi('duoi', v, tg, lambda z: A(mau)+(A(mau2)-A(mau))*buoc(.55, .75, ((z-q[0])@(q[-1]-q[0]))/((q[-1]-q[0])@(q[-1]-q[0])))[:, None], 'long', A(X.chuoi['duoi'])[i], w, long=long_ngan(lg*1.6)(v) if lg else None)
    if g('khan'):      # khăn quàng
        kz = vz+.045*T; ds = [ong([(a*math.cos(x), b*math.sin(x), kz+.012*math.sin(2*x)) for x in np.linspace(0, 2*pi, 17)], .034*k, 12) for a, b in ((.092*k, .085*k),)]; v, f_, _ = noi(ds); t.luoi('khan', v, f_, mau_hex(g('khan')), 'vai', *t.nang(v, ['nguc', 'co'])); fk = lambda p: np.minimum(hop_tron(p, (.05*k, -.105*k-.01, kz-.085*k), (.030*k, .011*k, .075*k), .010*k), hop_tron(p, (.045*k, -.10*k, kz-.005), (.032*k, .024*k, .028*k), .018*k)); t.phan('khan2', fk, (-.02, -.18*k, kz-.2*k), (.12*k, -.06*k, kz+.06*k), .008*k, mau_hex(g('khan')), 'vai', 2, xuong='nguc', vung=[(lambda v: v[:, 2]-kz+.135*k, (1, 1, 1))])
    dau_thu(t, X, D, co, ct, mat_c, mat_r, H, mom, None, mau, mau2); moc_nguoi(X, lambda p: np.minimum(than(p), H(p))); return t


def dung_thu4(ct):
    """Thú bốn chân."""
    g = ct.get; k = g('co', 1.); d = dict(cao=.40, dai=.42, rong=.095, day=.044, co=(.10, .13), dau_z=.13, ban=.14, r_hong=.135, r_bung=.13, r_nguc=.145, r_co=.085, co_mat=.175, duoi=((0, .06), (.07, .14), (.10, .24), (.07, .34))); d.update(g('do', {})); d = {a: (b*k if not isinstance(b, tuple) else tuple(A(b)*k)) for a, b in d.items()}
    X = xuong_bon_chan(d); co = X.co_mat = d['co_mat']; c0 = X.dau[X.so('dau')]; D = X.tam_dau = A((0, c0[1]-.25*co, c0[2]+d['dau_z'])); mom = g('mom', ((0, -.95, -.32), (.42, .52, .34))); X.mieng_z = D[2]+(mom[0][2]-.14)*co; X.r[X.so('dau')] = co
    mau, mau2 = mau_hex(g('mau', '#e8a95b')), mau_hex(g('mau2', '#fff3de')); mat_c, mat_r = g('mat_cho', (.41, -.58, .20)), g('mat_to', .33)
    def H(p):
        q = doi(p); s = smin(.16*co, ell(q, D+A((0, .04, .06))*co, (.98*co, .95*co, .92*co)), ell(q, D+A((.40, -.20, -.34))*co, (.52*co, .58*co, .46*co))); mm = ell(q, D+A((.13, mom[0][1], mom[0][2]))*co, (mom[1][0]*co*.80, mom[1][1]*co, mom[1][2]*co)); cam = ell(q, D+A((0, mom[0][1]+.10, mom[0][2]-.28))*co, (mom[1][0]*.74*co, mom[1][1]*.85*co, mom[1][2]*.70*co)); return smin(.12*co, s, mm, cam)
    xuong_mat(X, D+A(mat_c)*co, mat_r*co, .16, -.05, .70, 1.45)
    for s, sg in BEN.items():
        P = [D+A(q)*(sg, 1, 1)*co for q in g('tai', ((.62, .10, .70), (.98, .06, .66), (1.18, .0, .28), (1.20, -.04, -.16)))]
        for j in range(len(P)-1): X.them(f'tai{j}_{s}', 'dau' if j == 0 else f'tai{j-1}_{s}', P[j], P[j+1], .15*co)
        X.chuoi['tai_'+s] = [X.so(f'tai{j}_{s}') for j in range(len(P)-1)]
    X.xong(); t = Than(X, .34*d['day']); Dx, Cx = X.D, X.C
    for b, a, e, r0, r1 in ((0, (0, .02, -.02), (0, -.04, -.015), 1., 1.), (1, (0, 0, -.02), (0, 0, -.025), .98, 1.), (2, (0, 0, -.025), (0, 0, -.025), 1., 1.02), (3, (0, 0, -.025), (0, .02, -.02), 1., .92)): t.thit(b, cap, Dx[b]+A(a)*k, Cx[b]+A(e)*k, X.r[b]*r0, X.r[b]*r1)
    t.thit('co1', cap, Dx[4], Cx[4], d['r_co']*1.12, d['r_co']); t.thit('co2', cap, Dx[5], Cx[5]+A((0, 0, .02*k)), d['r_co'], d['r_co']*.95); t.thit('dau', H)
    for s in 'TP':
        for a, b in (('dui_', 1.55), ('cang_', 1.), ('tay_tren_', 1.30), ('tay_duoi_', 1.)): i = X.so(a+s); t.thit(i, cap, Dx[i], Cx[i], X.r[i]*b, X.r[i]*(.98 if b > 1.2 else .84))
    ds = X.chuoi['duoi']; rd = g('duoi_r', (.036, .042, .046, .022)); 
    for j, i in enumerate(ds): t.thit(i, cap, Dx[i], Cx[i], rd[j]*k, rd[j+1]*k)
    F = [f for b, f in t.khoi if X.ten[b] != 'dau']; than = lambda p: smin(.032*k, *[f(p) for f in F]); cc = X.D[X.so('ban_T')][2]; lg = g('long', 0); lo = (-.30*k, Dx[6][1]-.10*k, cc-.03); hi = (.30*k, Cx[ds[-1]][1]+.13*k, max(Cx[5][2]+.06*k, Cx[ds[-1]][2]+.07*k)); bung = lambda v: np.minimum(np.maximum(v[:, 2]-(d['cao']-.105*k-.45*abs(v[:, 0])), np.maximum(abs(v[:, 0])-.085*k, v[:, 1]-d['dai']*.5)), ell(v, Dx[4]+A((0, -.09*k, .0)), (.075*k, .11*k, .13*k))); vung = [(bung, mau2)]
    if g('tat'): vung.append((lambda v: v[:, 2]-cc-.075*k, mau2))
    vung.append((lambda v: np.minimum(Cx[ds[-2]][2]+.02*k-v[:, 2], v[:, 1]*0+9)*0+np.where(v[:, 1] > Dx[ds[0]][1]+.02*k, Cx[ds[-2]][2]+.03*k-v[:, 2], 9), mau2))
    if g('dom'):
        for x, y, z, r in g('dom_cho', ((.10, .10, .44, .085), (-.11, -.03, .43, .075), (.02, .24, .50, .07))): vung.append((lambda v, c=A((x, y, z))*k, r=r*k: np.linalg.norm(v-c, axis=1)-r*(1+.12*np.sin(5*np.arctan2(v[:, 1]-c[1], v[:, 0]-c[0]))), mau_hex(g('dom'))))
    t.phan('than', lambda p: np.maximum(than(p), cc-.012*k-p[:, 2]), lo, hi, .0125*k, mau, 'long', em_nang=4, vung=vung, long=long_ngan(lg, (0, 1, -.35)) if lg else None)
    ban_chan_thu(t, X, mau2 if g('tat') else mau, .0085*k, chan=(('ban_', 'mui_', 'cang_'), ('ban_tay_', 'mui_truoc_', 'tay_duoi_')), to=1.05)
    if g('vong'):      # vòng cổ có chuông
        a, b = Dx[5]*.55+Cx[5]*.45, chuan(Cx[5]-Dx[5]); q = khung(b, TRAI); v, f_ = ong([a+(np.cos(x)*q[:, 1]+np.sin(x)*q[:, 2])*d['r_co']*1.07 for x in np.linspace(0, 2*pi, 17)], .0135*k, 10); t.luoi('vong_co', v, f_, mau_hex(g('vong')), 'nhua', *t.nang(v, ['co1', 'co2'])); c = a+A((0, -.095*k, -.075*k))*1.; g_ = tien([(max(math.sin(x), 1e-6)*.026*k, math.cos(x)*.026*k) for x in np.linspace(0, pi, 13)], 18, 'z'); t.mon('chuong', [(g_[0]+c, [z[::-1] for z in g_[1]])], (1., .72, .12), 'kim_loai', 'co1')
    dau_thu(t, X, D, co, ct, mat_c, mat_r, H, mom, None, mau, mau2); moc_nguoi(X, lambda p: np.minimum(than(p), H(p))); return t


MAU = {'tho': dict(loai=2, ten='Thỏ Mây', mau='#c9c4d6', mau2='#ffffff', rang_cua=.26, mui_mau='#f0829a', mui_to=.10, khan='#ff6b5e', mat='#6a3fa0', may_mau='#8d86a3', duoi_r=(.26, .30), duoi=((0, 0), (.22, .10)), tai_hong=(.97, .62, .66), mom=((0, -.80, -.34), (.40, .34, .26))),
       'cun': dict(loai=4, ten='Cún Bơ', mau='#e9a552', mau2='#fff2dc', dom='#b9692a', tat=True, vong='#2f8fe0', tai_mau='#a85c24', dom_mat=None, mat='#5a341a', may_mau='#8a4f22', mui_to=.17)}


def dung_mau(ct): return (dung_thu4 if ct['loai'] == 4 else dung_thu2)(ct)
