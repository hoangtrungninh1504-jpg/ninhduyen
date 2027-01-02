"""Xe biết nói nặn theo ảnh mẫu: thân do các khối mềm trong công thức hoà thành, gắn lên khung xe chung (bánh, giảm xóc, miệng, mắt, chỗ ngồi).

ct['nan_xe'] = {than: [khối như nan_mau.than], banh: {truoc_y, sau_y, x, r, rong, mau}, mieng: {z, rong, cao}, mat: {x, z, co}, son: {nham, bong, kim}, khoi: [khối cứng, diem tuyệt đối; khop "ham" thì theo hàm dưới]}
Toạ độ tính theo chiều dài xe: đầu xe ở y = -0.5, đuôi ở y = 0.5, mặt đất z = 0, x dương là bên trái xe; khối lệch giữa tự có bản soi gương."""
import numpy as np
from math import radians as rad
import may_moc as M_, nan_mau as N_, xe_song as X_, xe_quai as Q_, thu as T_
from thu import A, doi
DAI = 4.4      # mét, trước khi phóng lên cỡ quái vật

def dung(ct, col, g):
    from tu_tao_nv import mau
    n = N_.bang_(ct.get('nan_xe')); so, L = N_.so, DAI; s = X_.Xe('xe_nan', col, nh=.8, chui_=.6, ngh=.6, lai=.8)
    b = N_.bang_(n.get('banh')); r = so(b.get('r'), .17, .07, .26)*L; w = so(b.get('rong'), .14, .04, .24)*L; bx = so(b.get('x'), .26, .12, .42)*L; by = (so(b.get('truoc_y'), -.30, -.46, -.1)*L, so(b.get('sau_y'), .30, .1, .46)*L)
    than = [q for q in (n.get('than') or ()) if isinstance(q, dict)][:60]; ds = [(N_.khoi_mem(q), so(q.get('hoa'), .03, .002, .12), bool(q.get('khoet')), N_._m(q.get('mau'))) for q in sorted(than, key=lambda q: bool(q.get('khoet')))]
    if not ds or ds[0][2]: raise ValueError('nan_xe.than cần ít nhất một khối mềm')
    def ham(f):      # hàm trên mảng điểm -> hàm (x, y, z) của khung xe
        def h(x, y, z): x, y, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), np.asarray(z, float)); return f(doi(np.stack([x.ravel(), y.ravel(), z.ravel()], 1)/L)).reshape(x.shape)*L
        return h
    def than_(p):
        d = None
        for f, k, dao, _ in ds: x = f(p); d = (np.maximum(d, -x) if dao else x if d is None else T_.smin(k, d, x))
        return d
    f0 = ham(than_); G = np.stack(np.meshgrid(np.linspace(0, .6, 25), np.linspace(-.8, .8, 65), np.linspace(0, .95, 39), indexing='ij'), -1).reshape(-1, 3); t = G[than_(G) < .01]
    if len(t) < 6: raise ValueError('thân xe quá nhỏ hoặc nằm ngoài khung')
    lo, hi = t.min(0)*L, t.max(0)*L; s.lo, s.hi = (-hi[0]-.12, lo[1]-.12, max(lo[2]-.12, .12)), (hi[0]+.12, hi[1]+.12, hi[2]+.12); s.tam = float(min(.55*r+.45*lo[2]+.3, hi[2]*.5)); s.than.location.z = s.than['tam'] = s.tam
    def f1(x, y, z):
        d = f0(x, y, z); ax = np.abs(x)
        for c in by: d = X_.smax(d, -np.maximum(X_.tru_x(y, z, c, r+.03, r+.14), bx-w*.72-ax), .03)
        return d
    s.f0, s.f1 = f0, f1; q_ = N_.bang_(n.get('son')); nh, bo = so(q_.get('nham'), .2, .05, 1), so(q_.get('bong'), 1., 0, 1); mn = {}
    for f, _, dao, m in ds:
        if m is not None and not dao: mn.setdefault(tuple(np.round(m, 4)), []).append(f)
    s.lop = [dict(f=ham(lambda p, fs=fs: np.min([f(p) for f in fs], 0)-.003), mau=m, nham=nh, bong=bo) for m, fs in list(mn.items())[:7]]
    son = mau(g['mau_than']); m = N_.bang_(n.get('mieng')); z = so(m.get('z'), .24, .06, .7)*L; W, H = so(m.get('rong'), .15, .04, .34)*L, so(m.get('cao'), .05, .015, .16)*L
    s.nanh = m.get('rang') != 'deu'; gm, th, cr = s.M('gam'), s.M('thep'), s.M('crom')
    s.mieng(z, W, H, sau=.42, ha=.20, ban_le=1.0, bulge=.04, lip=.06, mau=X_.ma_xe(son), mau_moi=mau(g['mau_moi']), rang=(11, 10), can=dict(rong=min(W*1.05, hi[0]), cao=.06, day=.08, z=max(z-H-.16, .2), vl=gm, om=.45))
    s.M('mi', mau=tuple(.75*c for c in son), nham=.3, phu_bong=bo); s.M('may', mau=tuple(.5*c for c in son), nham=.3, phu_bong=bo); e = N_.bang_(n.get('mat')); s.mat(so(e.get('x'), .11, .03, .3)*L, so(e.get('z'), .40, .1, .85)*L, so(e.get('co'), .05, .015, .12)*L, mong=mau(g['mau_mat']), xoe=.18, mo=46, duoi=56, may_day=.26, ra=.12, xam=.22)
    for t_, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): Q_.banh_lon(s, t_, x, y, r, w, y < 0, N_._m(b.get('mau')) or mau(g['mau_mam']))
    zk = max(lo[2]+.05, r*.9)
    for y in by: s.g0.them(X_.ong([(-bx+.1, y, r), (bx-.1, y, r)], .07), gm); s.g0.them(X_.bien(X_.cau((.17, .16, .16), n=20), None, (0, y, r)), th)
    for x in (-1, 1):
        s.g.them(X_.ong([(x*bx*.34, by[0], zk), (x*bx*.34, by[1], zk)], .055), gm)
        for y in by: a_, b_ = A((x*bx*.62, y, r+.04)), A((x*bx*.44, y, max(zk, r+.05)+.28)); s.g.them(T_.lo_xo(a_, b_, .075, .018, 6), s.M('vang', mau=(.95, .62, .08), nham=.25, kim_loai=.8)); s.g.them(X_.ong([a_, b_], .034), cr)
    for i, q in enumerate(q for q in (n.get('khoi') or ()) if isinstance(q, dict) and q.get('hinh') in M_.HINH):
        if i >= 120: break
        v, f = M_._mot_khoi(q, L); a = np.radians(N_.day(q.get('xoay'), (0, 0, 0), -720, 720)); v = v@(M_.Rz(a[2])@M_.Ry(a[1])@M_.Rx(a[0])).T+N_.day(q.get('diem'), (0, 0, .5))*L; mq = N_._m(q.get('mau')) or (.8, .8, .8); nq, kq, sq = so(q.get('nham'), .4, .03, 1), so(q.get('kim_loai'), 0., 0, 1), so(q.get('sang'), 0., 0, 5)
        vq = s.M(f'nan_{abs(hash((mq, nq, kq, sq))) % 10**8}', mau=mq, nham=nq, kim_loai=kq, phat_sang=sq, phu_bong=.3); (s.gh if q.get('khop') == 'ham' else s.g).them((v, [tuple(k) for k in f]), vq, bool(q.get('doi_xung')))
    yg = .04*L; zg = float(s.tren(0., yg)[2]); s.ghe((0, yg, zg-.03), .50); s.cho_ngoi('lai', (0, yg, zg+.02), zg-.38, (hi[0]+max(bx+w/2-hi[0], 0)+.5, yg), (hi[0]*.6, yg, zg+.25), None, yen=.24)
    s.vo(son, .030, 46000, nham=nh); s.goc['may'], s.goc['cuoi'] = -.6, .5; return s
