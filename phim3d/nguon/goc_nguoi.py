"""Người hoạt hình tùy biến."""
from hai_chan import *

DA = {'sang': '#f6c9a6', 'vang': '#f3bf95', 'ngam': '#d1905f', 'nau': '#9a6040', 'dam': '#6b412c'}


def do_nguoi(tuoi='be', vong=0., cao=1.):
    """Số đo theo tuổi. vong: -1 gầy .. 1 tròn."""
    b = dict(be=dict(chan=.40, co_chan=.075, hong_x=.068, than=.30, vai_x=.125, tay=.325, ban_tay=.155, co=.022, dau_z=.175, ban_chan=.19, day=.044, co_mat=.168),
             thieu_nien=dict(chan=.60, co_chan=.08, hong_x=.080, than=.40, vai_x=.155, tay=.45, ban_tay=.155, co=.06, dau_z=.172, ban_chan=.22, day=.043, co_mat=.166),
             lon=dict(chan=.74, co_chan=.085, hong_x=.092, than=.50, vai_x=.185, tay=.55, ban_tay=.175, co=.07, dau_z=.180, ban_chan=.255, day=.050, co_mat=.172),
             gia=dict(chan=.64, co_chan=.085, hong_x=.095, than=.46, vai_x=.170, tay=.52, ban_tay=.17, co=.045, dau_z=.178, ban_chan=.245, day=.047, co_mat=.172))[tuoi]
    d = {k: v*cao for k, v in b.items()}; T = d['than']; d.update(r_hong=(.40+.10*vong)*T+.006, r_bung=(.36+.17*vong)*T+.008, r_nguc=(.38+.08*vong)*T+.006, r_co=.050*cao, r_dau=d['co_mat']*1.05, r_dui=d['day']*(1.62+.28*vong), r_cang=d['day']*(1.24+.12*vong), vong=vong); d['day'] *= 1+.12*vong
    if tuoi in ('lon', 'gia'): d['r_hong'] *= .82; d['r_bung'] *= .78; d['r_nguc'] *= .82
    return d


def dung_nguoi(ct):
    """ct: tuoi, vong, da, mat, toc {kieu, mau}, ao {kieu, mau, mau2}, quan {kieu, mau}, giay {mau, mau2}, may. Trả về Than."""
    g = ct.get; nu = g('gioi', 'nu') == 'nu'; d = do_nguoi(g('tuoi', 'be'), g('vong', 0.), g('cao', 1.)); X = xuong_hai_chan(d); co = X.co_mat = d['co_mat']; T = d['than']
    c0 = X.dau[X.so('dau')]; D = X.tam_dau = A((0, c0[1]-.02*co, c0[2]+d['dau_z'])); zm = X.mieng_z = D[2]-.52*co
    da = mau_hex(DA.get(g('da', 'vang'), g('da', '#eeb488'))); ma = tuple(A(da)*.55+A((.95, .28, .22))*.45); moi = tuple(A(da)*.42+A((.78, .16, .17))*.58) if nu else tuple(A(da)*.72+A((.62, .16, .14))*.28); toc_mau = mau_hex(g('toc', {}).get('mau', '#2a1a14'))
    # đầu: sọ tròn, má phính, cằm nhỏ, mũi hếch, tai
    tai = lambda q: np.maximum(ell(q, D+A((.985*co, .10*co, -.12*co)), (.11*co, .20*co, .27*co), rz=-.35), -ell(q, D+A((1.05*co, .00*co, -.12*co)), (.06*co, .11*co, .17*co), rz=-.35))
    def H(p, mui=True):
        q = doi(p); s = smin(.16*co, ell(q, D+A((0, .06*co, .16*co)), (1.0*co, 1.03*co, .98*co)), ell(q, D+A((.30*co, -.34*co, -.42*co)), (.56*co, .56*co, .44*co)), ell(q, D+A((0, -.40*co, -.76*co)), (.36*co, .40*co, .25*co)))
        return smin(.05*co, smin(.07*co, s, ell(q, D+A((0, -1.00*co, -.20*co)), (.105*co, .12*co, .085*co))), tai(q)) if mui else s
    xuong_mat(X, D+A((.405*co, -.665*co, .10*co)), g('mat_to', 1.)*.335*co, .13, -.06, .66, 1.42)
    for s, sg in BEN.items():
        if g('toc', {}).get('kieu') in ('hai_bim', 'duoi_ngua', 'dai'):      # tóc mềm có xương riêng
            if g('toc')['kieu'] == 'hai_bim': a = D+A((sg*.92*co, .42*co, .28*co)); q = [a, a+A((sg*.34*co, .10*co, -.30*co)), a+A((sg*.42*co, .12*co, -.80*co)), a+A((sg*.36*co, .06*co, -1.25*co))]
            else: continue
            for j in range(3): X.them(f'toc{j}_{s}', 'dau' if j == 0 else f'toc{j-1}_{s}', q[j], q[j+1], .2*co)
            X.chuoi['toc_'+s] = [X.so(f'toc{j}_{s}') for j in range(3)]
    if g('toc', {}).get('kieu') == 'duoi_ngua':
        a = D+A((0, .95*co, .62*co)); q = [a, a+A((0, .42*co, .02*co)), a+A((0, .62*co, -.50*co)), a+A((0, .60*co, -1.05*co))]
        for j in range(3): X.them(f'toc{j}', 'dau' if j == 0 else f'toc{j-1}', q[j], q[j+1], .2*co)
        X.chuoi['toc'] = [X.so(f'toc{j}') for j in range(3)]
    X.xong(); t = Than(X, .28*d['day']); hz, vz = X.hong0[2], X.D[X.so('tay_tren_T')][2]; rh, rb, rn = d['r_hong'], d['r_bung'], d['r_nguc']; det = .84
    # khối thịt
    t.thit('hong', ell, (0, .006, hz+.02*T), (rh*1.0, rh*det, .26*T)); t.thit('lung1', ell, (0, -.02*T*(1+d['vong']), hz+.34*T), (rb, rb*(det+.10*max(0, d['vong'])), .24*T)); t.thit('lung2', ell, (0, -.004, hz+.58*T), ((rb+rn)/2, (rb+rn)/2*det, .22*T)); t.thit('nguc', ell, (0, 0, vz-.20*T), (rn, rn*det, .27*T)); t.thit('co', cap, X.D[4]-A((0, 0, .08*T)), X.C[4]+A((0, 0, .4*co)), d['r_co']*1.1, d['r_co']); t.thit('dau', H)
    for s in 'TP': b = X.so('vai_'+s); t.thit(b, cap, X.D[b]*(1.4, 1, 1), X.C[b], X.r[b]*1.02, X.r[b]*1.10)
    thit_chi(t, X); K = {X.ten[b]: [] for b, _ in t.khoi}
    for b, f in t.khoi: K[X.ten[b]].append(f)
    F = lambda *ten: (lambda p: smin(.022, *[f(p) for x in ten for f in K[x]]))
    than = F('hong', 'lung1', 'lung2', 'nguc'); nua = lambda p: smin(.03, than(p), *[f(p) for x in ('vai_T', 'vai_P', 'tay_tren_T', 'tay_tren_P') for f in K[x]]); bien = d['vai_x']+d['tay']+.05
    # da: tay, cổ, chân lộ ra
    ao, quan = g('ao', {}), g('quan', {}); ka, kq = ao.get('kieu', 'coc'), quan.get('kieu', 'dai'); m1, m2 = mau_hex(ao.get('mau', '#f4b52c')), mau_hex(ao.get('mau2', '#ffffff')); mq = mau_hex(quan.get('mau', '#3567b4')); h = .0105*(1 if g('tuoi', 'be') == 'be' else 1.18)
    u = chuan(X.C[X.so('tay_duoi_T')]-X.D[X.so('tay_tren_T')]); V0 = X.D[X.so('tay_tren_T')]; doc = lambda p: (doi(p)-V0)@u      # dọc tay tính từ vai
    def xa_tay(p): q = doi(p)-V0; return np.linalg.norm(q-(q@u)[:, None]*u, axis=1)      # cách trục tay
    het = {'coc': .30, 'dai': .985, 'ba_lo': -.06, 'vay': .22}[ka if ka in ('coc', 'dai', 'ba_lo', 'vay') else 'coc']*d['tay']; tay_ = F('tay_tren_T', 'tay_tren_P', 'tay_duoi_T', 'tay_duoi_P')
    if het < .9*d['tay']: t.phan('tay_da', lambda p: np.maximum(np.maximum(tay_(p), het-.03-doc(p)), doc(p)-.985*d['tay']), (-bien, -.12, X.D[X.so('ban_tay_T')][2]-.05), (bien, .12, vz+.09), h, da, 'da', chi=['tay_tren_T', 'tay_tren_P', 'tay_duoi_T', 'tay_duoi_P', 'nguc'])
    t.phan('co_da', lambda p: np.maximum(smin(.03, *[f(p) for f in K['co']], than(p)+.012), np.maximum(vz-.10*T-p[:, 2], p[:, 2]-X.C[4][2]-.35*co)), (-.16, -.14, vz-.12*T), (.16, .14, X.C[4][2]+.42*co), h, da, 'da', chi=['co', 'nguc', 'dau'])
    ban_tay(t, X, da)
    # áo: thân nở nhẹ, tay áo có gấu, cổ tròn, vạt áo
    no = .013; vat = hz-(.02 if ka != 'vay' else .0)*T; vat = {'vay': hz-.40*d['chan'], 'dai': hz-.12*T, 'coc': hz-.12*T, 'ba_lo': hz-.12*T}.get(ka, hz-.12*T); co_ao = vz+.055*T
    def ao_(p, them=0.):
        z = p[:, 2]; q = doc(p); tay_r = d['day']*(1.38 if ka != 'dai' else 1.12); vai = V0-A((.03, 0, -.004)); ong_ = [cap(doi(p), vai, V0+u*het, d['day']*1.22, tay_r)] if ka != 'ba_lo' else []
        s = smin(.045, nua(p)-no if ka != 'ba_lo' else than(p)-no, *ong_)
        r = np.interp(z, [vat, hz+.32*T, hz+.6*T], [max(rh, d['hong_x']+d['r_dui']*1.12)+.016, rb+.014, rb]); s = smin(.03, s, np.maximum(np.maximum((np.sqrt(p[:, 0]**2+(p[:, 1]/.86)**2)-r)*.9, z-hz-.6*T), vat-z))
        if ka == 'vay': r = np.interp(z, [vat, hz+.32*T, hz+.6*T], [rh*2.02, rb*1.10, rb*.9]); s = smin(.05, s, np.maximum(np.maximum((np.sqrt((p[:, 0])**2+(p[:, 1]/.88)**2)-r*(1+.035*np.sin(9*np.arctan2(p[:, 0], p[:, 1]))*buoc(hz+.3*T, vat, z)))*.86, z-hz-.62*T), vat-z))
        co_ = np.sqrt((p[:, 0]/(1.45))**2+((p[:, 1]+.012)/1.12)**2)-d['r_co']*1.02; s = smax(.012, s, z-co_ao-1.0*np.maximum(co_, 0)); s = smax(.010, s, -np.maximum(co_, vz-.02*T-z)); s = smax(.010, s, np.minimum(q-het, 1.35*tay_r-xa_tay(p))) if ka != 'ba_lo' else s; s = smax(.012, s, vat-z)
        if ka == 'vay': s = smax(.012, s, -(np.maximum(np.sqrt((p[:, 0])**2+(p[:, 1]/.88)**2)-np.interp(z, [vat, hz], [rh*2.02, rb*1.0])+.022, z-hz+.02)))
        return s+them
    vien = .028*d['tay']/.335; hoa = ao.get('hoa'); cb = lambda v: np.sqrt((v[:, 0]/1.45)**2+((v[:, 1]+.012)/1.12)**2)-d['r_co']*1.02; vung = []
    if hoa == 'soc': vung.append((lambda v: np.maximum(-np.sin((v[:, 2]-hz)*2*pi/(.19*T)), xa_tay(v)*0+np.where((doc(v) > .01) & (xa_tay(v) < .3*T), 1, -1)), m2))
    vung.append((lambda v: v[:, 2]-vat-vien*.8, m2)); vung.append((lambda v: np.maximum(cb(v)-.021, vz-.03*T-v[:, 2]), m2))
    if ka != 'ba_lo': vung.append((lambda v: np.maximum(het-vien-doc(v), np.maximum(xa_tay(v)-d['day']*1.62, .030-than(v))), m2))
    r_ = max(rh*2.2 if ka == 'vay' else 0, V0[0]+het+.08); t.phan('ao', ao_, (-r_, -max(.2, rh*2.1), vat-.03), (r_, max(.2, rh*2.1), vz+.13), h, m1, 'vai', vung=vung, em_nang=6, chi=['hong', 'lung1', 'lung2', 'nguc', 'vai_T', 'vai_P', 'tay_tren_T', 'tay_tren_P', *(['tay_duoi_T', 'tay_duoi_P'] if ka == 'dai' else []), *(['dui_T', 'dui_P'] if ka == 'vay' else [])])
    # quần, chân
    kc = X.D[X.so('cang_T')][2]; ong_z = {'dai': d['co_chan']+.035, 'ngan': kc+.05, 'lung': kc-.40*(kc-d['co_chan'])}[kq]; chan_ = lambda p: smin(.018, F('dui_T', 'cang_T')(p), 9+0*p[:, 0]) if False else np.minimum(F('dui_T', 'cang_T')(doi(p)), 9)
    if ong_z > d['co_chan']+.05: t.phan('chan_da', lambda p: np.maximum(chan_(p), np.maximum(p[:, 2]-ong_z-.03, d['co_chan']-.01-p[:, 2])), (-.25, -.14, d['co_chan']-.02), (.25, .14, ong_z+.05), h, da, 'da', chi=['dui_T', 'dui_P', 'cang_T', 'cang_P'])
    def quan_(p):
        q = doi(p); r = d['r_cang']*(1.22 if kq == 'dai' else 1.5); a, b, c = (X.D[X.so(k)] for k in ('dui_T', 'cang_T', 'ban_T')); ong2 = smin(.02, cap(q, a, b, d['r_dui']*1.10, d['r_dui']*1.0 if kq != 'dai' else r*1.06), cap(q, b, c, d['r_dui']*1.02 if kq != 'dai' else r*1.06, r)); s = smin(.03, ong2, F('hong')(p)-.007, F('lung1')(p)-.004)
        s = smax(.004, s, -(q[:, 0]-.006+.5*np.maximum(p[:, 2]-(hz-.16*T), 0)*9)) if False else s; return smax(.010, smax(.010, s, p[:, 2]-hz-.30*T), ong_z-p[:, 2])
    t.phan('quan', quan_, (-.30, -.24, ong_z-.02), (.30, .24, hz+.34*T), h, mq, 'vai', vung=[(lambda v: v[:, 2]-ong_z-.018, dam(mq, .25))], em_nang=5, chi=['hong', 'lung1', 'dui_T', 'dui_P', 'cang_T', 'cang_P'])
    gi = g('giay', {}); giay(t, X, mau_hex(gi.get('mau', '#e8484f')), mau_hex(gi.get('de', '#ffffff')), gi.get('kieu', 'the_thao'), mau_hex(gi['mau2']) if 'mau2' in gi else (.95, .95, .95))
    # mặt
    m = Mieng(lambda p: H(p, False), zm, .40*co, co, .050*co if nu else .043*co, cong=.10, y0=D[1]-1.6*co)
    def mau_da(v):
        q = doi(v); c = np.tile(A(da), (len(v), 1)); a = np.exp(-(((q[:, 0]-.60*co)/(.20*co))**2+((v[:, 2]-D[2]+.36*co)/(.15*co))**2))*(v[:, 1] < D[1])*.55; c = c+(A(ma)-c)*a[:, None]; a = buoc(.0, -.10*co, ell(q, D+A((1.03*co, .0, -.12*co)), (.09*co, .14*co, .2*co)))*.4; return c+(A(ma)-c)*a[:, None]
    lo, hi = D+A((-1.3, -1.45, -1.25))*co, D+A((1.3, 1.3, 1.25))*co; dau_mieng(t, X, H, m, mau_da, moi, (lo, hi), .042*co, moi_dam=.8)
    rang_luoi(t, m, H); doi_mat(t, X, H, dam(da, .10), mau_hex(g('mat', '#7a4a21')), toc_mau, .15 if nu else .21, vien_mi=tuple(A(toc_mau)*.7), long_mi=dict(so=4, dai=.40) if nu else None, trong=.72, con_nguoi=.50)
    toc_nguoi(t, X, H, D, co, g('toc', {}), toc_mau); t.mieng = m
    moc_nguoi(X, lambda p: np.minimum(ao_(p), np.minimum(quan_(p), H(p)))); return t


def toc_nguoi(t, X, H, D, co, ct, mau):
    """Tóc nặn thành khối lớn, bóng nhẹ, có mái và chân tóc rõ."""
    k = ct.get('kieu', 'ngan'); q_ = lambda p: (p-D)/co
    if k == 'troc': return
    def mu(p, day=.10): return ell(doi(p), D+A((0, .07*co, .17*co)), (1.0*co+day*co, 1.03*co+day*co, .98*co+day*co))
    def vien(p, z0=.62, xuong=-.30):      # đường chân tóc: trán cao, vòng xuống trước tai, ra sau gáy
        q = q_(p); a = np.arctan2(abs(q[:, 0]), -(q[:, 1]-.05)); return np.interp(a, [0, .6, 1.05, 1.30, 1.62, 2.0, 3.2], [z0, z0-.02, .28, -.02, .10, xuong, xuong-.28])*co+D[2]
    th = lambda p, xuong=-.30: smax(.05*co, mu(p), -(H(p)+.05*co), vien(p, xuong=xuong)-p[:, 2])
    bui = []      # búi, lọn: [(điểm..), r0, r1]
    loi = lambda P, r: (P, r)
    if k in ('hai_bim', 'duoi_ngua', 'bob', 'dai'):      # mái ngang chia lọn
        for x, dx in ((-.62, -.10), (-.36, -.06), (-.10, .0), (.17, .05), (.43, .08), (.66, .12)): bui.append(loi([(x*.60, -.42, .98), (x*.92, -.97+.30*abs(x)**2, .74), (x*1.05+dx*.4, -1.06+.42*abs(x)**2, .42+.06*abs(x))], [.13, .165, .05]))
        for s in (-1, 1): bui.append(loi([(s*.78, -.55, .72), (s*1.02, -.44, .22), (s*1.0, -.42, -.28)], [.18, .14, .04]))
    if k == 'ngan':
        for x, y, dx, dz in ((-.5, -.55, .28, .10), (-.18, -.68, .34, .16), (.16, -.68, .34, .14), (.46, -.52, .30, .04)): bui.append(loi([(x, y, 1.02), (x+dx*.5, y-.36, 1.02+dz), (x+dx, y-.46, .72+dz*.6)], [.26, .22, .05]))
        for s in (-1, 1): bui.append(loi([(s*.92, -.18, .45), (s*1.05, -.20, .08), (s*1.0, -.22, -.20)], [.15, .11, .04]))
        bui += [loi([(.1, .3, 1.10), (.18, .42, 1.30), (.05, .60, 1.38)], [.20, .12, .03]), loi([(-.2, .15, 1.12), (-.22, .30, 1.30), (-.36, .45, 1.32)], [.2, .11, .03])]
    if k == 'bob':
        for a in np.linspace(.62, pi, 7):
            for s in ((-1, 1) if a < pi-.01 else (1,)): x, y = s*math.sin(a), -math.cos(a); bui.append(loi([(x*.92, y*.92+.1, .45), (x*1.12, y*1.12+.1, -.20), (x*1.02, y*1.02+.06, -.72)], [.24, .26, .10]))
    if k == 'dai':
        for a in np.linspace(.70, pi, 6):
            for s in ((-1, 1) if a < pi-.01 else (1,)): x, y = s*math.sin(a), -math.cos(a); bui.append(loi([(x*.92, y*.92+.1, .45), (x*1.10, y*1.12+.12, -.35), (x*.98, y*1.02+.30, -1.25)], [.24, .26, .12]))
    def lon(p):
        q = q_(p); d = np.full(len(p), 9.)
        for P, r in bui:
            c = np.linspace(0, 1, 7); P = A(P); Q = [(1-u)**2*P[0]+2*u*(1-u)*(2*P[1]-(P[0]+P[2])/2)+u*u*P[2] for u in c]; R = np.interp(c, [0, .5, 1], r); s = np.min([cap(q, Q[j], Q[j+1], R[j], R[j+1]) for j in range(6)], 0); d = smin(.035, d, s)
        return d*co
    xuong = {'bob': -.35, 'dai': -.35}.get(k, -.30); f = lambda p: smax(.02*co, smin(.05*co, th(p, xuong), lon(p)), -(H(p)+.03*co)); bien = 1.75*co
    m2 = nhat(mau, .10)
    def to(v): q = q_(v); g = .5+.5*np.sin(11*np.arctan2(q[:, 0], q[:, 1]-.2)+2.5*q[:, 2]); return A(mau)+(A(m2)-A(mau))*(g*buoc(.2, 1., q[:, 2]))[:, None]
    t.phan('toc', f, D+A((-1.5, -1.55, -1.55))*co, D+A((1.5, 1.6, 1.6))*co, .055*co, to, 'toc', xuong='dau', nhom='dau')
    ch = ct.get('no', '#ff5d7a')
    for ten, ds in X.chuoi.items():
        if not ten.startswith('toc'): continue
        P = [X.D[ds[0]], *[X.C[i] for i in ds]]; R = [.15, .27, .24, .07]; fb = lambda p: np.min([cap(p, P[j], P[j+1], R[j]*co, R[j+1]*co) for j in range(3)], 0); fb2 = lambda p: fb(p)-.02*co*np.sin(16*(p[:, 2]-P[0][2])/co+1.5*np.sin(6*np.arctan2(p[:, 0]-P[1][0], p[:, 1]-P[1][1]))); lo, hi = A(P).min(0)-.36*co, A(P).max(0)+.36*co
        v, tg = luoi(fb2, lo, hi, .055*co, 3); l = [np.linalg.norm(A(P[j+1])-P[j]) for j in range(3)]; Dk = np.stack([cap(v, P[j], P[j+1], .1*co, .1*co) for j in range(3)], 1); i, w = trong_so(Dk, .10*co); i = A(ds)[i]; t.luoi(ten, v, tg, to, 'toc', i, w)
        t.mon('day_'+ten, [tien([(.155*co, -.055*co), (.20*co, -.045*co), (.215*co, 0), (.20*co, .045*co), (.155*co, .055*co)], 24, 'z')], mau_hex(ch), 'nhua', X.ten[ds[0]]); q = t.manh[-1]; q['v'] = q['v']@huong_toi(LEN, chuan(A(P[1])-P[0])).T+P[0]+chuan(A(P[1])-P[0])*.06*co


MAU = {'na': dict(ten='Bé Na', tuoi='be', gioi='nu', da='vang', mat='#6b3f1c', toc=dict(kieu='hai_bim', mau='#2b1a16', no='#ff5d7a'), ao=dict(kieu='coc', mau='#ffc233', mau2='#ffffff'), quan=dict(kieu='ngan', mau='#2f7fd0'), giay=dict(mau='#ff5d5d', mau2='#ffffff'))}
