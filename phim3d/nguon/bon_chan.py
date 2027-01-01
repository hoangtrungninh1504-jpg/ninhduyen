"""Khung bốn chân. Thân nằm ngang, đầu ở phía -Y. Đứng lên bằng hai chân sau thì chân trước thành tay (kênh dung)."""
from hai_chan import *


def xuong_bon_chan(d):
    """d: cao (vai), dai (hông tới vai), rong (nửa bề ngang chỗ chân), day, co (vectơ cổ: trước, lên), dau_z, ban (dài bàn chân), duoi [(y, z)...] so với hông."""
    X = Xuong(); X.kieu = 'bon_chan'; X.do = dict(d, ban_tay=d['ban']*.95, ban_chan=d['ban'], vai_x=d['rong'], tay=d['cao']); g = d.get; h, l, r = d['cao'], d['dai'], g('day', .05); ys, yt = l*.5, -l*.5; hs = h*g('hong_cao', 1.)
    P = [(0, ys+.10*l, hs), (0, ys-.22*l, (hs*.75+h*.25)), (0, ys-.48*l, (hs+h)/2), (0, yt+.24*l, h), (0, yt-.10*l, h+.02)]
    for i, (t, rr) in enumerate((('hong', g('r_hong', .1)), ('lung1', g('r_bung', .1)), ('lung2', g('r_bung', .1)), ('nguc', g('r_nguc', .1)))): X.them(t, None if i == 0 else X.ten[i-1], P[i], P[i+1], rr)
    c0 = A(P[4]); c1 = c0+A((0, -d['co'][0], d['co'][1]))/2; c2 = c0+A((0, -d['co'][0], d['co'][1])); X.them('co1', 'nguc', c0, c1, g('r_co', .06)); X.them('co2', 'co1', c1, c2, g('r_co', .06)); X.them('dau', 'co2', c2, c2+A((0, 0, 2*d['dau_z'])), g('r_dau', .15))
    X.vai_tro = dict(hong=0, lung=[1, 2], nguc=3, co=[4, 5], dau=6); X.he_nguc = np.stack([TRAI, -LEN, TRUOC], 1); X.long0 = {t: A((0, 0, -1.)) for t in BEN}; b = d['ban']; cc = g('co_chan', .30*b)
    for ten, y, cao, goc, bez in (('truoc_', yt+.02*l, h-.02, 'nguc', 1), ('chan_', ys, hs-.02, 'hong', -1)):
        for t, sg in BEN.items():
            x = sg*d['rong']; H = A((x, y, cao*.88)); C = A((x, y+.02*h, cc)); G = (H+C)/2+A((0, .035*h*bez, 0)); B = C+A((0, -.40*b, -.62*cc)); n = 'T' in t
            q = ('dui_', 'cang_', 'ban_', 'mui_') if bez < 0 else ('tay_tren_', 'tay_duoi_', 'ban_tay_', 'mui_truoc_'); tr = X.them(q[0]+t, goc, H, G, r*1.35); du = X.them(q[1]+t, q[0]+t, G, C, r*1.05); ba = X.them(q[2]+t, q[1]+t, C, B, r); mu = X.them(q[3]+t, q[2]+t, B, B+A((0, -.32*b, 0)), r)
            c = X.chi[ten+t] = Chi(ten+t, 'chan', sg, X.so(goc), tr, du, ba, mui=mu, be=(0, bez, 0)); c.mui_diem, c.got_diem = (x, B[1], 0.), (x, C[1]+.22*b, 0.)
    p = [A((0, ys+.12*l+y, hs+z)) for y, z in d['duoi']]
    for j in range(len(p)-1): X.them(f'duoi{j}', 'hong' if j == 0 else f'duoi{j-1}', p[j], p[j+1], r*.6)
    X.chuoi['duoi'] = [X.so(f'duoi{j}') for j in range(len(p)-1)]; return X


def ban_chan_thu(t, X, mau, h, chan=(('ban_', 'mui_', 'cang_'),), to=1., mong=None, dem=None, vl='da'):
    """Bàn chân thú: bầu tròn, ba ngón mũm mĩm."""
    b = X.do['ban_chan']; I = doi_xung(X)
    for a0, a1, a2 in chan:
        C, B = X.D[X.so(a0+'T')], X.D[X.so(a1+'T')]; x0, y0 = C[0], C[1]; r = X.r[X.so(a2+'T')]; ng = [(x0+dx*b, y0-.60*b+abs(dx)*.35*b) for dx in (-.21*to, 0, .21*to)]
        f = lambda p: np.maximum(smin(.05*b, smin(.12*b, ell(p, (x0, y0-.22*b, .17*b), (.33*b*to, .42*b, .22*b)), cap(p, (x0, y0, .18*b), C+A((0, 0, .12*b)), .25*b, r*.92)), *[ell(p, (x, y, .145*b), (.135*b*to, .19*b, .15*b)) for x, y in ng]), -p[:, 2]); lo, hi = (x0-.6*b*to, y0-1.0*b, -.01), (x0+.6*b*to, y0+.45*b, C[2]+.32*b)
        v, tg = luoi(lambda p: np.maximum(f(p), p[:, 2]-C[2]-.05*b), lo, hi, h, 3); s = buoc(B[1]+.08*b, B[1]-.10*b, v[:, 1]); W = np.zeros((len(v), X.n)); W[:, X.so(a1+'T')] = s; W[:, X.so(a0+'T')] = 1-s; k = buoc(C[2]-.05*b, C[2]+.10*b, v[:, 2]); W[:, X.so(a2+'T')] += k*.5; i, w = t.bon(W)
        t.luoi('ban_chan_T', v, tg, mau, vl, i, w); t.luoi('ban_chan_P', v*(-1, 1, 1), tg[:, ::-1], mau, vl, I[i], w)
        if mong is not None:
            ds = [tien([(max(math.sin(q), 1e-6)*.055*b, math.cos(q)*.05*b) for q in np.linspace(0, pi, 9)], 12, 'z') for _ in ng]; ds = [(g[0]*(1, 1.2, 1)+A((x, y-.17*b, .13*b)), [q[::-1] for q in g[1]]) for g, (x, y) in zip(ds, ng)]; v, f_, _ = noi(ds); t.luoi('mong_T', v, f_, mong, 'nhua', *t.cung(v, a1+'T')); t.luoi('mong_P', v*(-1, 1, 1), [q[::-1] for q in f_], mong, 'nhua', *t.cung(v, a1+'P'))
