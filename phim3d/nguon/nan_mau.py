"""Nặn nhân vật theo ảnh mẫu: thân, đầu, đuôi do các khối mềm trong công thức hoà thành một lớp da liền, không theo dáng có sẵn nào.

ct = {"loai": "nan_mau", "ma", "ten", "gia_tri": {...}, "nan": {...}, "khoi": [...]}
Toạ độ của `nan` tính theo chiều cao nhân vật: chân chạm z = 0, đỉnh đầu z = 1, y âm là phía trước, x dương là bên trái nhân vật. Mọi khối lệch giữa tự có bản soi gương.

    xuong  {hong, co, dau: cao độ z; vai: [x, z]; hang: x của chân; tay: dài từ vai tới cổ tay; ban_tay: cỡ bàn tay; ban_chan: dài bàn chân}
    than   [{hinh: cau|nang|hop, tam: [x, y, z], co: [nửa ngang, nửa sâu, nửa cao], xoay: [độ, độ, độ],      (cau, hop)
             tu: [x, y, z], den: [x, y, z], r: [bán kính đầu, bán kính cuối],                                  (nang)
             mau, hoa: 0..0.15 độ hoà vào khối khác, khoet: true là khoét lõm}]
    tay, chan  {r: [gốc, giữa, cuối], mau, mau_ban}; chan có kieu: tran | giay
    duoi   [[y, z, bán kính], ... 4 điểm], mau_duoi
    Con bốn chân (gia_tri.dang = bon_chan): xuong = {lung_z: cao độ sống lưng, truoc_y, sau_y: y của chân trước và sau, chan_x, goc_co: [y, z], dau_khop: [y, z], ban_chan};
           tay là chân trước, chan là chân sau, đầu về phía y âm; chan.kieu thêm mong | voi.
    mat    {z, co: bán kính một mắt, cach: x của mắt, mieng_z}
`khoi` như may_moc (sừng, gai, giáp, vuốt...), thêm `diem`: [x, y, z] tuyệt đối thay cho vi_tri."""
import numpy as np
from math import pi, radians as rad
import may_moc as M_
from thu import A, ell, cap, smin, doi, buoc, nhieu, pha, tron_mau

def so(x, md, a, b): return float(np.clip(x, a, b)) if isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x) else md
def day(x, md, a=-2., b=2.):
    """Danh sách số đúng độ dài như md; sai thì lấy md."""
    if not isinstance(x, (list, tuple)) or len(x) != len(md): return A(md, float)
    return A([so(q, m, a, b) for q, m in zip(x, md)], float)
def bang_(x): return x if isinstance(x, dict) else {}
def _m(x): return M_.mau(x) if M_._la_mau(x) else None

def khoi_mem(q):
    """Hàm khoảng cách của một khối mềm; khối lệch giữa chỉ khai một bên."""
    if q.get('hinh') == 'nang':
        a, b, r = day(q.get('tu'), (0, 0, .3)), day(q.get('den'), (0, 0, .5)), np.clip(day(q.get('r'), (.1, .1)), .006, .6)
        if a[0]+b[0] < 0: a, b = a*(-1, 1, 1), b*(-1, 1, 1)
        if np.linalg.norm(b-a) < .01: b = a+A((0, 0, .01))
        return lambda p: cap(p, a, b, float(r[0]), float(r[1]))
    c, r, x = day(q.get('tam'), (0, 0, .5)), np.clip(day(q.get('co'), (.1, .1, .1)), .008, .8), np.radians(day(q.get('xoay'), (0, 0, 0), -360, 360))
    if c[0] < 0: c, x = c*(-1, 1, 1), x*(1, -1, -1)
    R = M_.Rz(x[2])@M_.Ry(x[1])@M_.Rx(x[0]); n = 2. if q.get('hinh') != 'hop' else 4.5
    if n == 2.: return lambda p: ell((p-c)@R, (0, 0, 0), r)
    return lambda p: ((abs((p-c)@R/r)**n).sum(1)**(1/n)-1)*float(min(r))

def _van(kieu):
    """Vân bề mặt: độ nhô (theo chiều cao nhân vật) tại từng điểm."""
    def o(p, k):      # ô gần nhất và nhì, cho vảy và đá tảng
        q = p*k; c0 = np.floor(q); D = []
        for i in range(27):
            c = c0+A((i % 3-1, i//3 % 3-1, i//9-1)); r = np.sin(c@A([[127.1, 269.5, 113.5], [311.7, 183.3, 271.9], [74.7, 246.1, 124.6]]))*43758.5453; D.append(np.linalg.norm(c+.5+.7*(r-np.floor(r)-.5)-q, axis=1))
        return np.sort(np.stack(D), 0)[:2]
    ria = lambda p, k, r: np.clip((lambda d: d[1]-d[0])(o(p, k)), 0, r)/r
    if kieu == 'vay': return lambda p: .0075*ria(p*(1, 1, .8), 19, .45)
    if kieu == 'da_tang': return lambda p: .011*ria(p, 8.5, .22)+.003*nhieu(p, 30, 2)
    if kieu == 'nhan': return lambda p: -.006*np.abs(np.sin(p[:, 2]*50+4*nhieu(p, 9, 4)))**.5+.002*nhieu(p, 40, 7)
    if kieu == 'tay_nan': return lambda p: .0065*nhieu(p, 15, 6)+.0026*nhieu(p, 34, 8)
    return None

def xuong_bon(B, N, n, xg, hv, g):
    """Khớp và bốn chân của con đứng bốn chân: chân trước mang tên khớp tay, như con_vat.bon_chan, nên dùng chung động tác."""
    from con_vat import ban4
    zb = so(xg.get('lung_z'), .55, .12, .95); yt, ys = so(xg.get('truoc_y'), -.30, -1.6, .2), so(xg.get('sau_y'), .35, -.2, 2.); ys = max(ys, yt+.2); hx = so(xg.get('chan_x'), .11, .03, .5); f = so(xg.get('ban_chan'), .12, .04, .4); to = f/.115
    co = day(xg.get('goc_co'), (yt-.06, zb+.05), -2, 2); dau = day(xg.get('dau_khop'), (yt-.20, zb+.18), -2, 2); dau = dau if np.linalg.norm(dau-co) > .03 else co+A((-.06, .05)); L = ys-yt; zg = zb-.10*zb; K = B.khop
    K.update(hong=(0, ys-.06*L, zg), lung=(0, yt+.55*L, zg), nguc=(0, yt+.18*L, zg), co=(0, co[0], co[1]), dau=(0, dau[0], dau[1])); ch = zg
    t = [A(q) for q in ((hx, yt+.03, zg-.02), (hx+.004, yt+.055, ch*.62), (hx+.002, yt+.02, ch*.32), (hx, yt+.01, .33*f))]; s = [A(q) for q in ((hx, ys-.03, zg-.01), (hx+.006, ys-.075, ch*.62), (hx+.004, ys+.03, ch*.34), (hx, ys-.005, .33*f))]
    for q, ten in ((t, ('vai', 'khuyu', 'co_tay', 'ban_tay')), (s, ('hang', 'goi', 'co_chan', 'mui_chan'))):
        for p, k in zip(q, ten): K[k+'_T'] = tuple(p); K[k+'_P'] = tuple(p*(-1, 1, 1))
    di = lambda a, b: (A(K[b])-A(K[a]))/max(np.linalg.norm(A(K[b])-A(K[a])), 1e-6)
    B.cot = M_.chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [K['lung'], K['nguc'], K['co'], K['dau']], [(0, -1, 0), (0, -1, 0), di('nguc', 'co'), di('co', 'dau')], [.10*L, .10*L, .05, .04]); N.chuoi['than'] = B.cot
    def chan():
        for q, ten, k0, cha in ((t, ('vai', 'khuyu', 'co_tay', 'ban_tay'), 'tay', 'nguc'), (s, ('hang', 'goi', 'co_chan', 'mui_chan'), 'chan', 'hong')):
            y = bang_(n.get(k0)); r = [float(x) for x in np.clip(day(y.get('r'), (.085, .05, .04)), .012, .3)]; m = _m(y.get('mau')) or hv; kb = y.get('kieu') if y.get('kieu') in ('mong', 'voi') else 'vuot'; c = 'chan_'+k0
            N.them(lambda p, q=q, r=r: smin(.03, cap(p, q[0], q[1], r[0], r[1]), cap(p, q[1], q[2], r[1], r[2]), cap(p, q[2], q[3]+A((0, 0, .1*f)), r[2], r[2]*.95)), c, m, so(y.get('hoa'), .06, .005, .15)); N.chuoi[c] = M_.chuoi([cha]+[x+'_T' for x in ten], list(q), [q[1]-q[0], q[2]-q[1], q[3]-q[2], (0, -.3, -1)], [r[0]*.9, r[1]*1.1, r[2]*.9, .12*f])
            N.them(ban4(q[3][0], q[3][1], to, kb), c, _m(y.get('mau_ban')) or m, .10*f)
    B.loai_than = 'bon_chan'; return chan, hx, f, dau[1]

def lam(B, ct, g):
    n = bang_(ct.get('nan')); xg = bang_(n.get('xuong')); N = M_.Nan(); c1, c2, c3 = (M_.mau(g[k]) for k in ('mau_da', 'mau_bung', 'mau_van'))
    bon = g['dang'] == 'bon_chan'; hv = M_._hoa_van(dict(g, bung=False), c1, c2, c3, .05, 1., lambda q: np.ones(len(q)))
    if bon: B.H0 = 1.; g = dict(g, co_tay=False, co_chan=False); nan_bon, hx, f, dau = xuong_bon(B, N, n, xg, hv, g); K = B.khop; B.tay = dict(co_tay=A((.3, 0, .3))); h = .1; co = K['co'][2]
    else: hong, co = so(xg.get('hong'), .32, .08, .8), so(xg.get('co'), .62, .2, .93); hong = min(hong, co-.10); dau = max(so(xg.get('dau'), co+.04, .2, .95), co+.015); vx, vz = day(xg.get('vai'), (.17, co-.06), .03, .95); vz = min(vz, 1.); hx = so(xg.get('hang'), .09, .02, .4); L = so(xg.get('tay'), .34, .06, 1.2); h = so(xg.get('ban_tay'), .12, .03, .35); f = so(xg.get('ban_chan'), .17, .05, .45)
    if not bon: B.H0 = 1.; B.xuong(hong, hong+(co-hong)*.33, hong+(co-hong)*.66, co, dau, (vx, 0, vz), L*.52, L*.48, h, (hx, 0, hong-.02), (hx+.004, -.006, (hong-.02+.45*f)/2+.01), (hx+.008, 0, .45*f), (hx+.02, -.42*f, .15*f)); K = B.khop
    if not bon: B.cot = M_.chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [K['lung'], K['nguc'], K['co'], K['dau']], [(0, 0, 1)]*4, [.05, .05, .04, .03]); N.chuoi['than'] = B.cot
    than = [q for q in (n.get('than') or ()) if isinstance(q, dict)][:80]
    if not [q for q in than if not q.get('khoet')]: raise ValueError('nan.than cần ít nhất một khối mềm')
    cao = max(.5, *(so((q.get('tam') or q.get('den') or [0, 0, .5])[-1], .5, 0, 1.4) for q in than)); bung = lambda q: np.ones(len(q))
    for q in sorted(than, key=lambda q: bool(q.get('khoet'))): N.them(khoi_mem(q), 'than', _m(q.get('mau')) or hv, so(q.get('hoa'), .04, .002, .15), bool(q.get('khoet')))
    F0 = M_.Nan(); F0.m = list(N.m); da_so = so(g['san'], 0., 0, 1)*.010
    # đuôi ba khớp
    d = n.get('duoi'); ymax = .0
    if isinstance(d, list) and len(d) == 4:
        D = [day(q, (.2, .3, .04)) for q in d]; P = [A((0, q[0], q[1])) for q in D]; r = [float(np.clip(q[2], .006, .3)) for q in D]
        for i in range(3): K[f'duoi_{i+1}'] = tuple(P[i])
        N.them(lambda p: np.minimum.reduce([cap(p, P[i], P[i+1], r[i], r[i+1]) for i in range(3)]), 'duoi', _m(n.get('mau_duoi')) or hv, .06); N.chuoi['duoi'] = M_.chuoi(['hong', 'duoi_1', 'duoi_2', 'duoi_3'], P[:3], [P[i+1]-P[i] for i in range(3)], [.05, .04, .04]); ymax = max(q[1] for q in P)+max(r)
    # tay, chân
    y = bang_(n.get('tay')); rt = np.clip(day(y.get('r'), (.06, .05, .045)), .012, .3); mt = _m(y.get('mau')) or hv
    if g['co_tay']: B.nan_tay(N, rt, mt, _m(y.get('mau_ban')) or mt, k=so(y.get('hoa'), .05, .005, .15))
    y2 = bang_(n.get('chan')); rc = np.clip(day(y2.get('r'), (.08, .06, .05)), .015, .3); mc = _m(y2.get('mau')) or hv
    if g['co_chan']: B.nan_chan(N, rc, mc, _m(y2.get('mau_ban')) or mc, f, 'giay' if y2.get('kieu') == 'giay' else 'tran', so(y2.get('hoa'), .05, .005, .15))
    if bon: nan_bon()
    goc_f = N.f; van = _van(g['be_mat']); phang = g['khoi_phang']; nhan_ = [None]
    if (da_so or van) and not phang:
        def f_van(p, chi=None):
            d = goc_f(p, chi); i = np.abs(d) < .05; q = p[i]      # chỉ tính vân ở sát bề mặt cho nhanh
            if not len(q): return d
            x = da_so*(nhieu(q, 22, 3)+.5*nhieu(q, 47, 9)) if da_so else np.zeros(len(q))
            if van: x = x+van(doi(q))
            d = d.copy(); d[i] -= x*buoc(0, .05, q[:, 2])*nhan_[0](q); return d
        N.f = f_van
    # khối đúc: đo hộp bao của thân rồi thêm chỗ cho tay chân
    G = np.stack(np.meshgrid(np.linspace(0, .9, 31), np.linspace(-.9, .9, 61) if not bon else np.linspace(-2., 2.2, 120), np.linspace(-.02, 1.5, 52), indexing='ij'), -1).reshape(-1, 3); t = G[F0.f(G) < .02]
    if len(t) < 4: raise ValueError('khối thân quá nhỏ hoặc nằm ngoài khung 0..1')
    W = B.tay['co_tay']; x1 = max(t[:, 0].max()+.05, W[0]+1.8*h if g['co_tay'] else 0, hx+.3*f+.05); y0, y1, z1 = min(t[:, 1].min()-.06, -.85*f-.03, K['ban_tay_T'][1]-f if bon else 9), max(t[:, 1].max()+.06, ymax+.03, .3*f, K['mui_chan_T'][1]+f if bon else -9), t[:, 2].max()+.06; e = .085*h; ho = .0165
    ho = {'vua': .0165, 'cao': .0125, 'rat_cao': .0110}[g['chi_tiet']]
    if phang: ho, e = .047, .034
    tx = ((W[0]-.3*h, W[0]+1.8*h, e),) if g['co_tay'] else (); ty = ((-.95*h, .55*h, e),) if g['co_tay'] else (); tz = ((W[2]-.45*h, W[2]+.45*h, e),) if g['co_tay'] else ()
    ch = tuple((-b, -a, c) for a, b, c in tx); cat = M_.hoa_van_cat(dict(g, bung=False), bung); dai = {'khong': 0., 'ngan': .018, 'vua': .040, 'xu': .075}[g['kieu_long']]
    ms = bang_(n.get('mat')); z, R = so(ms.get('z'), (dau+1)/2, .1, 1.2), so(ms.get('co'), .07, .015, .2); sep = so(ms.get('cach'), R*1.25, R*.5, .4); zm = so(ms.get('mieng_z'), z-R*1.8, .05, 1.1)
    ym, rm = (-.3, .6) if not bon else ((t[:, 1].min()+K['dau'][1])/2, max((K['dau'][1]-t[:, 1].min())/2, .08))      # vùng mặt: con bốn chân chỉ từ gáy ra trước, kẻo trụi lông cổ
    nhan_[0] = lambda q: np.where(q[:, 1] < 0, buoc(0., .05, smin(.03, ell(doi(q), (sep, ym, z), (R*1.5, rm, R*1.4)), ell(doi(q), (0, ym, zm), (R*1.6*g['mieng_to'], rm, R*.9)))), 1.) if g['co_mat'] else np.ones(len(q))      # quanh mắt, miệng để nhẵn cho mặt diễn được
    def long(v, N_):
        if not dai: return None
        w = N_.trong_so(v); q = doi(v); d = np.full(len(v), dai)*buoc(.0, .10, v[:, 2]); d *= 1-buoc(0, .7, sum((x for j, x in w.items() if j.startswith(('ban_tay', 'ngon', 'co_tay') if not bon else ('ban_tay', 'mui_chan'))), np.zeros(len(v))))
        if g['co_mat']: m = smin(.05, ell(q, (sep, ym, z), (R*1.7, rm, R*1.5)), ell(q, (0, ym, zm), (R*1.5*g['mieng_to'], rm, R*.9))); d = np.where(v[:, 1] < 0, d*buoc(0., .09, m), d)
        return np.maximum(d, 0)
    B.duc_nan(N, ((-x1, y0, -.012), (x1, y1, z1)), ho, M_.vat_lieu(f"MMNan_{g['nham']:.2f}_{g['bong']:.2f}_{g['kim']:.2f}_{int(bool(dai))}", nham=.80 if dai else float(g['nham']), kim_loai=float(g['kim']), thuoc_tinh='Mau', phu_bong=0. if dai else float(g['bong'])*.5), (tx+ch, ty, tz+((0, .3*f, .012),)), long, cat=() if phang else cat); B.mem[-1]['phang'] = phang
    B.than.append(M_.duc(F0.f, [M_.truc_luoi(-x_, x_, .022) for x_ in (t[:, 0].max()+.06,)]+[M_.truc_luoi(t[:, 1].min()-.06, t[:, 1].max()+.06, .022), M_.truc_luoi(max(t[:, 2].min()-.06, -.05), z1, .022)], 1)); B.k = g['cao']
    if not g['co_mat']: return M_.Mat(B, None, None)
    s = max(.16, sep+R*2.2); be = M_.BeMat(B.bvh(), 0, (z+zm)/2, min(s, .34), -1, 80); return M_.bo_mat(B, be, dict(g, trang=None), z, R, c1 if not _m(ms.get('mau_mi')) else _m(ms['mau_mi']), sep=sep, zm=zm, mat_day=.62)
