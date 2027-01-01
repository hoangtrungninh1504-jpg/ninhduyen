"""Nhạc phim "Đom Đóm đuổi Bánh Kem", 180 giây, 120 phách mỗi phút, phách 1 ở giây 0.

    python phim3d/nhac_mau/dom_dom.py ra.wav [thư_mục_bè]

Mọi chỗ ghi bằng giây của bảng đạo diễn; hai phách là một giây. Chạy lần nào cũng ra đúng một bản.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'nguon'))
import numpy as np
import am_thanh as A, nhac_phim as N

G = 2      # phách mỗi giây
NGHI = [(2., 2.5), (50., 52.), (56., 58.), (62., 64.), (154., 155.5)]
CHUONG = (17., 70., 95., 126.)
# độ to từng đoạn (giây, dB)
TO = [(0, -2), (3, -1.5), (8, -3), (10, 0), (20, -1), (39, .5), (44, -.5), (72, -1), (84, -1), (90, -.5), (97, -1), (100, -1), (114, 0), (126, 1), (130, -.5), (134, 0), (138, .5), (142, 1), (146, -2), (148, 1), (153, 1), (155.5, 1.5), (162, -1), (166, 1.5), (178, 1.5)]


def chu(p, t0, tu, den, nc, goc, cau='A', thu=False, gian=1., rong=.95, them=0):
    """Chơi khúc [tu, den) phách của chủ đề bắt đầu ở phách t0. nc: [(nhạc cụ, lệch nửa cung, mạnh)]. Trả về phách kết."""
    H = N.hop(cau, thu)
    for t, d, n in N.cau(cau, thu):
        if tu <= t < den:
            for c, o, v in nc:
                m = goc+n+(o if o != 'hai' else 0); m = N._duoi_bac(m, N._hop_tai(H, t)[2], goc) if o == 'hai' else m; m = m-12 if c == 'na' else m
                p.n(c, t0+(t-tu)*gian, d*gian*rong, m, v*(1. if t % 2 == 0 else .92))
    return t0+(den-tu)*gian


def hoa(tu, den, cau='A', thu=False): return [(max(t, tu)-tu, min(t+d, den)-max(t, tu), ns, tr) for t, d, ns, tr in N.hop(cau, thu) if t < den and t+d > tu]


def tram(goc, tr, lo=34): b = goc-24+tr; return lo+(b-lo) % 12


def dem(p, t0, H, goc, kieu, v=1.):
    """Trầm và đệm theo kiểu nhạc của từng nơi."""
    for t, d, ns, tr in H:
        b = tram(goc, tr); q = b+7 if b < 41 else b-5; V = N._the(ns, goc, 61, 73); u0 = t0+t
        R = lambda *x: [(u, l, w) for u, l, w in x if u < d-.01]
        if kieu == 'que':      # đồng quê nhún nhảy
            for u in np.arange(0, d, 1): p.n('tuba', u0+u, .5, b if u % 2 == 0 else q, .9*v); p.n('tram', u0+u, .45, b if u % 2 == 0 else q, .5*v)
            for u in np.arange(.5, d, 1): [p.n(c, u0+u+i*.018, .28, m-(12 if c == 'guitar' else 0), .75*v) for c in ('uke', 'guitar') for i, m in enumerate(V)]
        elif kieu == 'bien':      # nhiệt đới, trầm đi nhịp ba chấm
            for u, l, w in R((0, 1.2, 1.), (1.5, 1.2, .85), (3, .8, .9)): p.n('tram', u0+u, l, b, w*v)
            for u, l, w in R((.5, .3, .8), (1, .25, .55), (2, .3, .7), (2.5, .3, .85), (3.5, .3, .7)): [p.n('uke', u0+u+i*.015, l, m, w*v) for i, m in enumerate(V)]; [p.n('moc', u0+u, l, m, .5*v) for m in V[:2]]
        elif kieu == 'tuyet':
            for u in np.arange(0, d, 2): p.n('bup', u0+u, .3, b+12, .85*v); p.n('tram', u0+u, .9, b, .6*v); [p.n('bup', u0+u+1, .2, m, .65*v) for m in V]
            L = [*V, V[0]+12, V[2], V[1]]; [p.n('hop_nhac', u0+j*.5, .5, L[j % len(L)]+12, .4*v) for j in range(int(d*2))]; [p.n('day', u0, d, m, .5*v) for m in V]
        elif kieu == 'duoi':
            for j, u in enumerate(np.arange(0, d, .5)): p.n('tram', u0+u, .36, b+(12 if j % 4 == 3 else 0), (1. if j % 2 == 0 else .8)*v); [p.n('day_ngat', u0+u, .12, m, (.85 if j % 4 in (0, 3) else .55)*v) for m in V]
        elif kieu == 'dinh':      # cao trào: dây chạy gấp đôi
            for j, u in enumerate(np.arange(0, d, .5)): p.n('tram', u0+u, .4, b+(12 if j % 2 else 0), v)
            for j, u in enumerate(np.arange(0, d, .25)): p.n('day_ngat', u0+u, .1, V[(0, 2, 1, 2)[j % 4] % len(V)], (.9 if j % 4 == 0 else .6)*v)
            for u, l, w in R((0, .6, 1.), (1.5, .4, .85), (2.5, .4, .9), (3.25, .5, .9)): [p.n('ken', u0+u, l, m, w*.9*v) for m in V]
        elif kieu == 'mung':
            for u, l, w in R((0, .6, 1.), (.75, .55, .85), (1.5, .4, .9), (2.5, .4, .9), (3.25, .6, .95)): [p.n('sieu', u0+u, l, m, w*v) for m in V]; [p.n('ken', u0+u, l*.7, m, .8*w*v) for m in V[-2:]]
            for u, l, w in R((0, .4, 1.), (.5, .4, .8), (1.5, .4, .9), (2, .4, 1.), (2.5, .4, .8), (3.5, .4, .9)): p.n('tram', u0+u, l, b+(12 if u % 1 else 0), w*v)
            L = [*V, V[0]+12]; [p.n('gay', u0+j*.25, .2, L[(j*3) % len(L)]+12, (.7 if j % 4 == 0 else .48)*v) for j in range(int(d*4))]; [p.n('uke', u0+u+i*.016, .25, m, .8*v) for u in np.arange(.5, d, 1) for i, m in enumerate(V)]
        elif kieu == 'rong':      # bay: hợp âm trải rộng, không nhịp
            [p.n(c, u0, d, m, w*v) for c, w, ms in (('day', 1., [b+12, *V, V[0]+12, V[1]+12]), ('nen', .9, V), ('sieu', .5, V)) for m in ms]; p.n('tram', u0, d, b, .8*v)
            L = [*V, *[m+12 for m in V]]; [p.n('hop_nhac', u0+j*.25, .5, L[(j*2+j//6) % 6]+12, .5*v) for j in range(int(d*4))]


def trong(p, t0, B, hang, v=1.):
    """hang: mẫu trống một ô, lặp tới hết B phách."""
    q = N.Ban(t0+B); q.tu = t0; [q.mau(t0+4*o, hang, v) for o in range(int(np.ceil(B/4)))]; p.trong += q.trong


def chuong(p, t, goc, v=1., xa=False):
    """Mô típ của Bánh Kem: ba nốt chuông đi lên."""
    for i, n in enumerate((7, 12, 16)): p.n('chuong', t+i*.5, 1.5, goc+n+12, .9*v); p.n('hop_nhac', t+i*.5, 2., goc+n+12, .9*v); xa or p.n('thep', t+i*.5, .6, goc+n, .6*v)


def dam(p, t, goc, v=1., ba=4, lon=False):
    """Cú nhấn cả dàn."""
    for c, ms in (('ken', (0, ba, 7)), ('day_ngat', (-12, 0, 7)), ('ken_to', (-24, -12)), ('moc', (0, 12))): [p.n(c, t, .5 if not lon else 1.4, goc+m, v) for m in ms]
    for x in ('cai', 'tom3', 'cham', 'con')[:4 if lon else 3]: p.t(x, t, v)
    if lon: [p.n('sieu', t, 1.6, goc+m, 1.) for m in (-12, 0, ba, 7, 12)]; p.n('tram', t, 1.5, tram(goc, 0), 1.); [p.n('chuong', t+i*.125, 1.5, goc+n+12, .7) for i, n in enumerate((0, 4, 7, 12, 16))]; p.n('na', t, 1.4, goc+7, .9); p.n('na', t, 1.4, goc+4, .8); p.t('vo', t, 1.)


def chay_len(p, t, n, goc, nc='xylo', gam=(0, 2, 4, 5, 7, 9, 11), buoc=.25, tu=0, v=.75, xuong=False):
    d = [gam[k % 7]+12*(k//7)+tu for k in range(n)]; [p.n(nc, t+i*buoc, buoc*.9, goc+m, v*(.6+.4*i/max(1, n-1))) for i, m in enumerate(d[::-1] if xuong else d)]


def cuon(p, t, d, v0=.2, v1=1., x='con', buoc=.25): k = int(round(d/buoc)); [p.t(x, t+i*buoc, v0+(v1-v0)*i/max(1, k-1)) for i in range(k)]


def bay_len(p, t, d): p.len_.append((t, d))      # tiếng gió dâng trước một cú nhấn


QUE = {'cai': 'X.......X.......', 'con': '....o.......o...', 'vo': '....X.......X...', 'xoc': 'x.oxx.oxx.oxx.ox', 'bung': '..............x.'}
BIEN = {'cai': 'X.......X.....x.', 'conga': '..x...xx..x...x.', 'conga2': 'x.......x...x...', 'vo': '....x.......x...', 'xoc': 'xoxoxoxoxoxoxoxo', 'go': 'x..x..x...x.x...'}
TUYET = {'chuong_xe': 'X.o.x.o.X.o.x.o.', 'cai': 'X.......x.......', 'mu': '....o.......o...', 'bung': '....x.......x...'}
DUOI = {'cai': 'X..x..X.X..x..X.', 'con': '....X.......X..o', 'mu': 'x.o.x.o.x.o.x.o.', 'xoc': 'oxoxoxoxoxoxoxox'}
DINH = {'cai': 'X...X...X...X...', 'con': '..X...X...X...X.', 'mu': 'xoxoxoxoxoxoxoxo', 'lac': 'x.x.x.x.x.x.x.x.'}
NHAY = {**N.TRONG_MUNG, 'vo': 'x...X...x...X...', 'con': '....X.......X...'}


def viet():
    p = N.Ban(360); p.len_ = []; k = N.Ban(360); C = 72      # k: tiếng rất khẽ trong lúc im
    s = lambda giay: giay*G
    # 0-10: rón rén, bánh mở mắt, chạy
    for u, m in ((0, -12), (1, -5), (2, -12), (3, -6)): p.n('bup', u, .25, C+m, .8); p.t('go' if u % 2 else 'go2', u+.5, .5)
    for u, m in ((.5, 0), (1.5, 4), (2.5, 9)): p.n('moc', u, .4, C+m, .65); p.n('hop_nhac', u, .6, C+m+12, .5)
    k.n('hop_nhac', s(2), 1.2, C+23, .5); k.n('hop_nhac', s(2)+.25, 1., C+24, .5)      # mắt chớp
    chay_len(p, s(2.5), 4, C, 'bup', tu=7, v=.9)
    dam(p, s(3), C, .8); H = hoa(16, 26); dem(p, 6, H, C, 'duoi', .9); trong(p, 6, 10, {x: y[8:]+y[:8] for x, y in DUOI.items()}, .9); chu(p, 6, 16, 26, [('xylo', 12, .85), ('bup', 0, .8), ('moc', 0, .7)], C)
    for i, m in enumerate((7, 6, 5)): p.n('ken_to', s(8)+i*.75, .6 if i < 2 else .9, C-12+m, .75); p.n('tuba', s(8)+i*.75, .5, C-24+m, .7)      # hụt hơi
    cuon(p, s(9), 2, .25, 1.); [p.t(x, s(9.5)+i*.25, .9) for i, x in enumerate(('tom1', 'tom1', 'tom2', 'tom3'))]; bay_len(p, s(9), 2); chay_len(p, s(9), 8, C, 'day_ngat', tu=0, v=.9)
    # 10-20: chủ đề đầy đủ
    dam(p, s(10), C, 1.); dan = [('moc', 0, .9), ('ken', 0, .8), ('chuong', 12, .65), ('na', 0, .75)]
    chu(p, 20, 0, 14, dan, C); dem(p, 20, hoa(0, 14), C, 'mung', .85); trong(p, 20, 14, N.TRONG_VUI); dem(p, 34, [(0, 2, [0, 4, 7], 0)], C, 'que', .8); p.t('xoc', 35, .6)
    chu(p, 36, 28, 32, dan, C); dem(p, 36, hoa(28, 32), C, 'mung', .85); trong(p, 36, 4, N.TRONG_VUI); N._lan_trong(p, 40, 'nhe')
    # 20-44: rừng, đồng quê
    huyt = [('huyt', 12, .85), ('bup', 0, .8), ('uke', 0, .8)]; chu(p, 40, 0, 16, huyt, C); dem(p, 40, hoa(0, 16), C, 'que'); trong(p, 40, 16, QUE)
    for g, n in ((22, 2), (28, 7)): dam(p, s(g), C+(-5 if n == 7 else 0), .85, 3); [p.n('xylo', s(g)+.5+i*.125, .1, C+12+12-i, .8) for i in range(5)]
    chu(p, 56, 16, 24, [*huyt, ('sao', 12, .7)], C); dem(p, 56, hoa(16, 24), C, 'que'); trong(p, 56, 8, QUE)
    for i, (ns, tr) in enumerate((([2, 5, 9], 2), ([4, 7, 11], 4), ([5, 9, 12], 5), ([7, 11, 14], 7))):      # 32-39 dồn lên
        d = 4 if i < 3 else 2; dem(p, 64+4*i, [(0, d, ns, tr)], C, 'duoi', .75+.08*i); [p.n(c, 64+4*i+u, .45, C+ns[int(u*2) % 3]+(12 if u >= 2 else 0), .7+.08*i) for c in ('moc', 'huyt', 'ken')[:2+(i > 1)] for u in np.arange(0, d, .5)]
    trong(p, 64, 14, QUE | {'mu': 'oooooooooooooooo'}); cuon(p, 74, 4, .2, 1.); bay_len(p, 74, 4)
    dam(p, s(39), C, .8); p.n('huyt', s(39), 3.6, C+19, .8); dem(p, s(39), [(0, 4, [5, 9, 12, 19], 5)], C, 'rong'); chay_len(p, s(39), 14, C, 'hop_nhac', v=.7)
    dam(p, s(41), C, 1.); dem(p, 82, [(0, 6, [0, 4, 7], 0)], C, 'que'); trong(p, 84, 4, QUE); chu(p, 84, 28, 32, [*huyt, ('moc', 0, .8)], C); N._lan_trong(p, 88, 'nhe')
    # 44-72: biển, đứng im
    D = C+2; thep = [('thep', 0, .95), ('moc', 0, .6), ('sao', 12, .6)]
    for t0, tu, den, cau in ((88, 0, 12, 'B'), (104, 16, 24, 'B'), (116, 0, 8, 'A'), (128, 16, 32, 'A')):
        chu(p, t0, tu, den, thep if t0 < 128 else [*thep, ('na', 0, .7)], D, cau)
        H = hoa(tu, den, cau) if t0 < 128 else [h for h in hoa(tu, den, cau) if h[0] < 12]+[(12, 4, [0, 4, 7], 0)]; dem(p, t0, H, D, 'bien'); trong(p, t0, den-tu, BIEN); p.t('cham', t0, .75)
        if t0 > 88: dam(p, t0, D, .7)
    for t in (50, 56, 62): dam(p, s(t)-.5, D, .55); [k.n('bup', s(t)+1+i, .15, D+12+m, .45) for i, m in enumerate((0, 1, 0))]; k.t('go', s(t)+2.5, .5)      # im: chỉ vài bước khẽ
    dam(p, s(66), D, .9)
    p.not_ = [x for x in p.not_ if not (s(70) <= x[0] < s(71) and x[2] in ('thep', 'moc', 'sao', 'na'))]
    # 72-100: phố tuyết
    F = C+5; tl = [('hop_nhac', 12, .9), ('bup', 0, .8), ('chuong', 12, .55)]; chu(p, 144, 0, 24, tl, F-12+12); dem(p, 144, hoa(0, 24), F, 'tuyet'); trong(p, 144, 24, TUYET)
    for t in (76, 78): [p.n('hop_nhac', s(t)+i*.125, .2, F+12+(0, 4, 7, 12, 7, 4)[i % 6], .75) for i in range(12)]; [p.n('bup', s(t)+i*.25, .12, F+(0, 4, 7, 12, 7, 4)[i % 6], .7) for i in range(6)]
    for o in range(3):      # 84-90 rón rén tìm
        u = 168+4*o; [p.n('bup', u+i, .2, F-24+12+m, .85) for i, m in enumerate((0, 7, 0, 6))]; [p.n('tuba', u+i, .3, F-24+m, .6) for i, m in ((0, 0), (2, 0))]; [p.n('moc', u+x, .3, F-12+m, .75) for x, m in (((.5, 0), (1, 3), (1.5, 8)) if o % 2 == 0 else ((.5, 2), (1, 3), (2.5, -1)))]; trong(p, u, 4, {'go': 'x.......x.......', 'go2': '....x.......x...', 'chuong_xe': 'o.......o.......'}, .8)
    cuon(p, 178, 2, .15, .7, 'mu'); bay_len(p, 178, 2)
    dam(p, s(90), F, 1.); chay_len(p, 180, 8, F, 'xylo', buoc=.125, v=.9); chu(p, 180, 16, 26, [*tl, ('ken', -12, .8), ('moc', 0, .8)], F); dem(p, 180, hoa(16, 26), F, 'tuyet'); dem(p, 180, hoa(16, 26), F, 'que', .7); trong(p, 180, 10, {**TUYET, 'con': '....x.......x...'})
    dem(p, 190, [(0, 4, [0, 4, 7], 0)], F, 'tuyet', .7); trong(p, 190, 4, {'chuong_xe': 'x.o.x.o.x.o.x.o.'}, .8)
    for i, (x, m) in enumerate(((0, 9), (.5, 7), (1.5, 9), (2, 12), (3, 7), (3.5, 5), (4.5, 4))): p.n('hop_nhac', 194+x, .5, F+12+m, .5); p.n('bup', 194+x, .2, F+m, .45)      # thì thầm
    p.n('nen', 194, 6, F-12, .6); p.n('nen', 194, 6, F-5, .6)
    # 100-126: tuyết dày, mỏng dần, rồi một mình cây đàn
    for i, (ns, tr) in enumerate((([9, 12, 16], 9), ([5, 9, 12], 5), ([2, 5, 9], 2), ([9, 12, 16], 9), ([5, 9, 12], 5), ([0, 4, 7], 4), ([7, 12, 14], 7))):
        t = 200+4*i; V = N._the(ns, F, 60, 72); [p.n('nen', t, 4, m, .7) for m in V]
        if i < 6: [p.n('day', t, 4, m, .55-.04*i) for m in V[:2]]
        if i < 4: [p.n('hop_nhac', t+j*.5, .5, V[(0, 2, 1, 2)[j % 4]]+12, .5-.07*i) for j in range(8)]; p.n('tram', t, 3.5, tram(F, tr), .5)
        if i < 3: trong(p, t, 4, {'chuong_xe': 'x...o...x...o...'}, .8-.2*i)
        if i < 5: p.n('bup', t, .3, tram(F, tr)+12, .6); p.n('bup', t+2, .3, V[0], .45)
        [p.n('sao' if i < 4 else 'hop_nhac', t+x, l, F+m, .55) for x, l, m in (((0, 1.5, ns[1]), (2, 1.8, ns[2])) if i % 2 == 0 else ((1, 2.6, ns[1]),))]
    for t0, tu, den in ((228, 0, 8), (244, 28, 32)):
        chu(p, t0, tu, den, [('dan', 0, .78)], F, gian=2., rong=1.25)
        for t, d, ns, tr in hoa(tu, den):
            a = tram(F, tr, 41); V = N._the(ns, F, 57, 68); p.n('dan', t0+2*t, 2*d, a, .55)
            for j, u in enumerate(np.arange(1, 2*d, 1)): p.n('dan', t0+2*t+u, 1.8, V[(0, 2, 1)[j % 3]], .38)
    [p.n('day', 244, 8, F-12+m, .4) for m in (0, 7, 16)]
    [p.n('day', 252, 4, C+m, .6) for m in (-7, 0, 9)]; [p.n('day', 256, 4, C+m, .8) for m in (-5, 2, 11, 17)]; p.n('tram', 256, 3.5, tram(C, 7), .7); chay_len(p, 256, 16, C, 'hop_nhac', tu=-5, v=.7); cuon(p, 256, 4, .1, 1.); bay_len(p, 256, 4)
    # 130-153: cao trào, bay, đáp
    lop = [[('xylo', 12, .9), ('bup', 0, .9)], [('xylo', 12, .9), ('ken', 0, .9)], [('xylo', 12, .9), ('ken', 0, .9), ('ken', -12, .8), ('na', 0, .8)], [('xylo', 12, 1.), ('ken', 0, 1.), ('ken', -12, .9), ('na', 0, .95), ('na', 'hai', .7), ('chuong', 12, .8)]]
    dam(p, s(130), C, 1.)
    for i in range(4):
        t = 260+8*i; chu(p, t, 8*i, 8*i+8, lop[i], C); dem(p, t, hoa(8*i, 8*i+8), C, 'dinh' if i else 'duoi', .85+.05*i); trong(p, t, 8, DUOI if i == 0 else DINH if i < 3 else DINH | {'xoc': 'xxxxxxxxxxxxxxxx', 'vo': '....X.......X...'}, .85+.05*i); p.t('cham', t, .7+.1*i); N._lan_trong(p, t+8, 'nhe')
    p.n('day', s(146), 4, C+7, .5); p.n('day', s(146), 4, C+17, .5); cuon(p, s(146), 4, .05, 1.); bay_len(p, s(146), 4); chay_len(p, s(147), 8, C, 'day_ngat', tu=-5, v=.9)
    dam(p, s(148), C, 1., lon=True); H = [(0, 4, [5, 9, 12, 19], 5), (4, 4, [0, 4, 7, 14], 4), (8, 1.25, [7, 11, 14], 7)]; dem(p, 296, H, C, 'rong', 1.)
    for t, l, m in ((0, 2, 9), (2, 1, 12), (3, 1, 16), (4, 2.5, 19), (6.5, 1.5, 16), (8, 1.25, 14)): p.n('na', 296+t, l, C+m-12, .85); p.n('day', 296+t, l, C+m, .9); p.n('sao', 296+t, l, C+m+(12 if m < 12 else 0), .7); p.n('ken', 296+t, l, C+m-12, .6)
    dam(p, s(153), C, 1.); [p.t(x, s(153), 1.) for x in ('con', 'vo', 'tom2')]; p.n('tram', s(153), 1., tram(C, 0), 1.); [p.n('sieu', s(153), .5, C+m, 1.) for m in (-12, 0, 4, 7)]; [p.n('xylo', 306.5+i*.25, .15, C+24-2*i, .8-.1*i) for i in range(6)]
    k.n('bup', 309, .2, C+7, .4); k.n('bup', 310, .2, C+7, .5)
    # 155,5: đèn sáng
    dam(p, 311, C, 1., lon=True); [p.t('vo', 311.5+i*.25, .5) for i in range(2)]
    chu(p, 312, 16, 28, [*dan, ('huyt', 12, .7)], C); dem(p, 312, hoa(16, 28), C, 'mung', .9); trong(p, 312, 12, N.TRONG_VUI)
    # 162-166: chờ thổi nến
    E = C+2
    for i, m in enumerate((-5, 2, 4, 7)): p.n('day', 324+i, 6-i, E+m, .6+.05*i)
    cuon(p, 324, 6, .08, .7); [p.n('bup', 324+i, .2, E-5+(0, 2, 4, 5, 7, 9)[i], .7) for i in range(6)]; bay_len(p, 326, 4)
    p.t('cham', 330, .5); [p.n('chuong', 330+i*.125, .8, E+24-(0, 1, 3, 5, 7, 8, 10, 12)[i], .6-.04*i) for i in range(8)]; [p.t('tom1' if i < 2 else 'tom2', 331+i*.25, .7+.1*i) for i in range(4)]
    # 166-180: nhảy múa
    full = [('na', 0, 1.), ('na', 'hai', .75), ('ken', 0, .85), ('moc', 0, .8), ('chuong', 12, .75), ('huyt', 12, .6)]; dam(p, 332, E, 1., lon=True)
    for t0, tu, den in ((332, 0, 16), (348, 24, 32)):
        chu(p, t0, tu, den, full, E); dem(p, t0, hoa(tu, den), E, 'mung'); trong(p, t0, den-tu, NHAY)
    for t in (335, 343, 351): p.n('na', t, .42, E+4, 1.); p.n('na', t, .42, E-5, .9); p.t('vo', t, 1.)
    p.t('cham', 340, .8); p.t('cham', 348, 1.); N._lan_trong(p, 348); N._lan_trong(p, 356)
    dam(p, 356, E, 1., lon=True); [p.n(c, 357.5, .4, E+m, .9) for c, m in (('ken', 7), ('moc', 7), ('day_ngat', -5))]
    dam(p, 358, E, 1.); p.t('vo', 358, 1.); p.n('dan', 358, 1.6, E-24, .9); [p.n(c, 358, 1.4, E+m, .8) for c in ('dan', 'uke', 'chuong') for m in (0, 4, 7)]
    for t, key, v, xa in ((17, C, 1., False), (70, D, 1., False), (95, F, 1., False), (126, F, .6, True)): chuong(p, s(t), key, v, xa)
    return p, k


def thanh_giay(p, nghi, g=True):
    r = N._r('dom_dom', len(p.not_)); ng = lambda t: any(a-.005 <= t < b-.02 for a, b in nghi)
    db = lambda t: 10**([d for a, d in TO if a <= t+.01][-1]/20) if g else 1.
    lech = lambda u: 0. if u % 2 < .01 else 1.
    no = [(max(0., u/G+lech(u)*r.normal(0, .003)), min([l/G]+[max(.03, a-u/G) for a, b in nghi if u/G < a]), c, m, v*(1+r.normal(0, .03)), db(u/G)) for u, l, c, m, v in p.not_]
    tr = [(max(0., u/G+lech(u)*r.normal(0, .0015)), x, min(1.1, v*(1+r.normal(0, .04))), db(u/G)) for u, x, v in p.trong]
    return {'not': [(t, max(.05, l), *x) for t, l, *x in no if not ng(t)], 'trong': [x for x in tr if not ng(x[0])], 'dai': 180., 'nghi': nghi}


def dung():
    p, k = viet(); b = thanh_giay(p, NGHI); be = N.tron(b)
    for t, d in p.len_: x = N._dang_len(1, N._r('len', t), d/G); i = int(t/G*N.HZ); be['trong'][i:i+len(x)] += x*np.float32(.11/max(1e-6, N._to_tai(x))*.5)
    for x, y in N.tron(thanh_giay(k, [], False)).items(): be[x] = be[x]+y*np.float32(.8) if x in be else y*np.float32(.8)
    y = N.hoan_thien(be); m = int(.25*N.HZ); y[-m:] *= (np.linspace(1, 0, m, dtype=np.float32)**1.5)[:, None]; return y, be, b


if __name__ == '__main__':
    y, be, b = dung(); A.ghi_wav(sys.argv[1], y, N.HZ)
    if len(sys.argv) > 2: os.makedirs(sys.argv[2], exist_ok=True); [A.ghi_wav(os.path.join(sys.argv[2], f'{t}.wav'), v*np.float32(.8/max(float(np.abs(z).max()) for z in be.values())), N.HZ) for t, v in be.items()]
    print(json.dumps({'dai': len(y)/N.HZ, 'lufs': round(A.do_to(y), 2), 'dinh_that_db': round(20*float(np.log10(N.dinh_that(y))), 2), 'not': len(b['not']), 'trong': len(b['trong'])}))
