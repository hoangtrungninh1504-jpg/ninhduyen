"""Nhiều con tựa nhau: dựa vai, gối đầu, nằm gác lên nhau; con nhỏ đứng, đi trên mình con lớn đang nằm.

Chỗ chạm tính trên chính lưới da của từng con: bày dáng thả lỏng, rồi thả rơi (hoặc đẩy ngang) tới khi da chạm da, chạm đất.
Vì vậy vóc dáng nào cũng khít mà không xuyên. Phần này chỉ cần numpy; nối vào phim ở dien_vien.py.
    Mau(nv)                 da, xương của một diễn viên
    xep(ds, kieu)           -> Cum: dáng từng con trong hệ của cụm (gốc là con đầu tiên, +X trái, -Y trước, +Z lên)
"""
import copy, math
import numpy as np
from xuong import A, LEN, TRAI, TRUOC, T_, cnx, muot, nhan, quanh

O = .012                                                                      # ô lưới dò chạm (mét)
KIEU = {'dua_vai': 'ngồi sát cạnh nhau, người ngả vào nhau', 'goi_dau': 'nằm, đầu gối lên bụng con trước', 'gac_len': 'nằm sấp gác ngực lên mình con trước'}
TEN_KHAC = {'dua vai': 'dua_vai', 'tua vai': 'dua_vai', 'ngoi dua': 'dua_vai', 'goi dau': 'goi_dau', 'goi dau len bung': 'goi_dau', 'goi bung': 'goi_dau', 'gac len': 'gac_len', 'nam gac': 'gac_len', 'nam gac len nhau': 'gac_len', 'chong len': 'gac_len'}
DUOI = ('hong', 'lung', 'nguc', 'co', 'dau')


def _dinh_mat(o):
    me = o.data; v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, 'i'); me.loop_triangles.foreach_get('vertices', t)
    M = np.array(o.matrix_world); return v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3], t.reshape(-1, 3)


class Mau:
    """Da của một diễn viên: điểm rải đều trên mặt lưới, mỗi điểm tối đa 4 xương. Mét, hệ lúc dựng, đã nhân cỡ co."""
    def __init__(s, nv, buoc=.011):
        X = s.X = nv.X; s.co = nv.co; r = nv.t.r; s.ten = nv.ten; s.loai = r.get('goc_loai') or ''; Ps, Js, Ws = [], [], []; rng = np.random.default_rng(7)
        mau = [(o, {k: np.asarray(w, float) for k, w in W.items() if k in X.ten}) for o, W in nv.t.da]+[(o, k) for o, k in nv.t.cung if getattr(o, 'type', '') == 'MESH' and k in X.ten and not o.name.split('.')[0].split('_')[-2:-1] == ['vat']]
        for o, W in mau:
            if not len(o.data.polygons): continue
            v, t = nv.t_goc(o) if hasattr(nv, 't_goc') else _dinh_mat(o)
            if isinstance(W, str): J = np.tile([X.so(W), 0, 0, 0], (len(v), 1)); w = np.tile([1., 0, 0, 0], (len(v), 1))
            else:
                ten = list(W); B = np.stack([W[k] for k in ten], 1); i = np.argsort(-B, 1)[:, :4]; w = np.take_along_axis(B, i, 1); J = A([X.so(k) for k in ten])[i]
                if w.shape[1] < 4: z = 4-w.shape[1]; w = np.pad(w, ((0, 0), (0, z))); J = np.pad(J, ((0, 0), (0, z)))
                w = w/np.maximum(w.sum(1, keepdims=True), 1e-9)
            a, b, c = (v[t[:, k]] for k in range(3)); S = np.linalg.norm(np.cross(b-a, c-a), axis=1)/2*s.co**2; n = np.maximum(1, np.ceil(S/buoc**2)).astype(int); i = np.repeat(np.arange(len(t)), n); u = rng.random((len(i), 2)); g = u.sum(1) > 1; u[g] = 1-u[g]; bc = np.c_[1-u.sum(1), u]
            Ps += [v, np.einsum('nk,nkj->nj', bc, v[t[i]])]; Js += [J, J[t[i, bc.argmax(1)]]]; Ws += [w, w[t[i, bc.argmax(1)]]]
        s.P0, s.J, s.W = np.concatenate(Ps), np.concatenate(Js), np.concatenate(Ws); s.nang = s.J[np.arange(len(s.J)), s.W.argmax(1)]; s.h1 = np.c_[s.P0, np.ones(len(s.P0))]; s.kho = {}
        s.thua = np.zeros(len(s.P0), bool); s.thua[rng.permutation(len(s.P0))[:len(s.P0)//7]] = True; s.khop = {k: A(tuple(v), float) for k, v in nv.t.r['khop'].items()}; s.vay = 'nguoi' if 'vay_0_1' in X.ten else 'thu' if 'phu_vay_0' in X.ten else None
        s.con = {i: [j for j in range(X.n) if s._thuoc(j, i)] for i in range(X.n)}; s.bon = X.kieu == 'bon_chan'; s.bet = s.bon and s.loai in ('ech', 'bo_sat')
        s.chi = [c for c in X.chi.values()]; s.cua_chi = {c.ten: np.isin(s.nang, s.con[c.tren]) for c in s.chi}; s.la_chi = np.any([m for m in s.cua_chi.values()] or [np.zeros(len(s.P0), bool)], 0)
        s.duoi_ = np.isin(s.nang, [i for i, t in enumerate(X.ten) if t.startswith(('duoi', 'tai', 'phu', 'toc', 'vay', 'canh'))]); s.than = ~s.la_chi & ~s.duoi_; s.dau = np.isin(s.nang, s.con[X.vai_tro['dau']]) & ~s.duoi_; q = s.P0[s.than]*s.co; s.cao = float(np.ptp(s.P0[~s.duoi_][:, 2]))*s.co; s.dai = float(np.ptp(q[:, 1] if s.bon else q[:, 2])); s.rong = float(np.ptp(q[:, 0]))

    def _thuoc(s, j, i):
        while j >= 0:
            if j == i: return True
            j = s.X.cha[j]
        return False


class Dat:
    """Một con đã bày dáng: R riêng từng khớp (so với khớp cha), R0 quay cả con, p0 chỗ của hông (mét, hệ cụm)."""
    def __init__(s, m, goc, R0):
        s.m, s.R0 = m, np.asarray(R0, float); s.r = np.broadcast_to(np.eye(3), (m.X.n, 3, 3)).copy(); s.p0 = np.zeros(3); s.phong = None; s.nang_j = np.zeros(m.X.n)
        for k, g in goc.items():
            if k in m.X.ten: s.r[m.X.so(k)] = cnx(A(g, float))
        s.tinh()

    def tinh(s):
        X = s.m.X; G = np.empty((X.n, 3, 3)); P = np.empty((X.n, 3))
        for i in range(X.n):
            c = X.cha[i]
            if c < 0: G[i] = s.R0@s.r[i]; P[i] = s.p0
            else: G[i] = G[c]@s.r[i]; P[i] = P[c]+G[c]@(X.D[i]-X.D[c])*s.m.co
        s.G, s.P = G, P; return s

    def mac_vay(s, nen):
        """Váy nằm theo đùi như trong phim, nan nào chạm đất, chạm con khác thì vén lên."""
        m, X = s.m, s.m.X
        if not m.vay: return
        h = X.so('hong')
        if m.vay == 'nguoi': import nguoi; M = nguoi.xoay_vay(m.khop, s.G[h][None], {k: (s.P[X.so(k)]/m.co)[None] for k in X.ten if k[:5] in ('hang_', 'goi_T', 'goi_P', 'co_ch')}, set(X.ten))
        else: import vay_thu; M = vay_thu.xoay(m.khop, s.G[h][None], {k: (s.P[X.so(k)]/m.co)[None] for k in ('hang_T', 'hang_P', 'goi_T', 'goi_P')})
        for k in sorted(M, key=lambda k: X.so(k)): i = X.so(k); c = X.cha[i]; s.r[i] = (s.G[c].T if c >= 0 else s.R0.T)@M[k][0]; s.tinh()
        for k in sorted(M, key=lambda k: X.so(k)):
            j = X.so(k); g = np.isin(m.nang, m.con[j]) | ((m.J == j) & (m.W > .3)).any(1)
            if g.sum() < 10: continue
            v = s.da(loc=g).mean(0)-s.P[j]; v[2] = 0; tr = np.cross(v/max(np.linalg.norm(v), 1e-6), LEN)
            for _ in range(12):
                if nen.ho(s.da(loc=g)).min() > -.004: break
                _quay_khop(s, j, tr/max(np.linalg.norm(tr), 1e-6), math.radians(6))

    def da(s, phong=0., loc=None):
        """Điểm da trong hệ cụm. phong: bụng phồng thêm bao nhiêu phần."""
        m = s.m; X = m.X; M = np.empty((X.n, 3, 4)); M[..., :3] = s.G*m.co; M[..., 3] = s.P-np.einsum('nij,nj->ni', s.G, X.D)*m.co
        if phong: 
            for i in bung(X): c = M[i, :, :3]@((X.D[i]+X.C[i])/2)+M[i, :, 3]; M[i, :, :3] *= 1+phong; M[i, :, 3] = (1+phong)*M[i, :, 3]-phong*c
        k = None if loc is None else loc.tobytes(); kho = m.kho
        if k not in kho:      # gom sẵn điểm của nhóm này; nhóm ít điểm thì gộp thành một phép nhân ma trận
            g = np.arange(len(m.P0)) if loc is None else np.flatnonzero(loc); J, W, h = m.J[g], m.W[g], m.h1[g]; js = np.unique(J[W > 0]) if len(g) else np.zeros(0, int); B = None
            if 0 < len(g)*len(js) < 250000:
                B = np.zeros((len(g), len(js), 4)); vt = np.searchsorted(js, J).clip(0, len(js)-1)
                for q in range(4): B[np.arange(len(g)), vt[:, q]] += W[:, q:q+1]*h*(js[vt[:, q]] == J[:, q])[:, None]
                B = B.reshape(len(g), -1)
            if len(kho) > 90: kho.clear()
            kho[k] = J, W, h, js, B
        J, W, h, js, B = kho[k]
        if B is not None: return B@M[js].transpose(0, 2, 1).reshape(-1, 3)
        ra = np.zeros((len(h), 3))
        for q in range(4):
            g = np.flatnonzero(W[:, q] > 1e-4) if q else slice(None)
            if q and not len(g): continue
            ra[g] += W[g, q:q+1]*np.einsum('nij,nj->ni', M[J[g, q]], h[g])
        return ra


def bung(X): return X.vai_tro['lung'] or [X.vai_tro['hong']]


class Nen:
    """Mặt trên của những thứ đã đặt (đất ở z = 0), nhìn theo một hướng. huong: cột 2 là hướng 'lên' của phép dò."""
    def __init__(s, P, H=np.eye(3), san=0., o=O):
        Q = P@H if len(P) else np.zeros((0, 3)); s.H, s.o, s.san = H, o, san; s.ban = {}
        if len(Q): s.lo = Q[:, :2].min(0)-3*o; n = np.ceil((Q[:, :2].max(0)-s.lo)/o).astype(int)+3; s.z = np.full(n, san); i = ((Q[:, :2]-s.lo)/o).astype(int); np.maximum.at(s.z, (i[:, 0], i[:, 1]), Q[:, 2]); s._lap()
        else: s.lo, s.z = np.zeros(2), np.full((1, 1), san)

    def _lap(s):      # ô trống lọt giữa các điểm da thì lấy theo bốn ô bên cạnh
        z = s.z; q = np.pad(z, 1, constant_values=s.san); k = np.sort(np.stack([q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]]), 0)[1]; s.z = np.where(z <= s.san, np.maximum(z, k), z)

    def cao(s, xy):
        i = np.floor((xy-s.lo)/s.o).astype(int); g = (i >= 0).all(1) & (i < s.z.shape).all(1); ra = np.full(len(xy), s.san); ra[g] = s.z[i[g, 0], i[g, 1]]; return ra

    def ho(s, P):
        """Khoảng hở theo hướng dò của từng điểm (âm là lún)."""
        Q = P@s.H; return Q[:, 2]-s.cao(Q[:, :2])


def _roi(d, nen, loc):
    """Thả rơi thẳng xuống tới khi phần loc chạm nền."""
    P = d.da(loc=loc); h = float(nen.ho(P).min()); d.p0 = d.p0-A((0, 0, h)); d.tinh(); return d


def _quay_khop(d, j, truc, g):
    """Quay khớp j quanh trục (hệ cụm) g radian."""
    c = d.m.X.cha[j]; Gc = d.G[c] if c >= 0 else d.R0; d.r[j] = Gc.T@quanh(A(truc, float), g)@Gc@d.r[j]; d.tinh()


def _tha_chi(d, nen, c, xuong=75., len_=100.):
    """Chân tay buông theo trọng lực quanh khớp gốc tới khi chạm; đang lún thì nhấc lên."""
    m = d.m; loc = m.cua_chi[c.ten]
    for j, ha, nh in ((c.tren, xuong, len_), (c.duoi, 50., 80.)):
        g = loc if j == c.tren else np.isin(m.nang, m.con[c.duoi])
        if g.sum() < 20: continue
        huong = d.da(loc=g).mean(0)-d.P[j]; huong[2] = 0; l = np.linalg.norm(huong)
        if l < .02*m.cao: continue
        tr = np.cross(huong/l, LEN); tr /= np.linalg.norm(tr); r0 = d.r[j].copy()      # quay dương quanh tr là nhấc lên

        def ho(a): d.r[j] = r0; d.tinh(); _quay_khop(d, j, tr, a); return float(nen.ho(d.da(loc=g)).min())
        h = ho(0.)
        if abs(h) < .004: continue
        if j == c.duoi and h > 0: h = ho(0.); continue
        cu, buoc = 0., math.radians(4)*(1 if h < 0 else -1); dich = math.radians(nh if h < 0 else ha)
        tot = (0., h)
        while abs(cu) < dich:
            moi = cu+buoc; k = ho(moi)
            if (k >= 0) != (h >= 0):
                a, b = (cu, moi) if h < 0 else (moi, cu)      # a lún, b hở
                for _ in range(7):
                    q = (a+b)/2
                    if ho(q) < 0: a = q
                    else: b = q
                tot = (b, 0.); break
            if h < 0 and k > tot[1] or h > 0 and k < tot[1]: tot = (moi, k)
            cu = moi
        ho(tot[0])


def _duoi_thang(d, huong):
    """Đuôi duỗi theo một hướng ngang, để không kẹt dưới mình."""
    X = d.m.X; ds = [X.so(k) for k in X.ten if k.startswith('duoi_')]
    if not ds: return
    from xuong import huong_toi
    for i in ds: v = d.G[i]@(X.C[i]-X.D[i]); M = huong_toi(v, A(huong, float)+A((0, 0, .12))); c = X.cha[i]; d.r[i] = d.G[c].T@(M@d.G[i]); d.tinh()


def _tha_het(d, nen):
    """Chân tay và đuôi buông xuống cho chạm, không lún; váy vén theo."""
    m = d.m; X = m.X
    for c in m.chi: _tha_chi(d, nen, c)
    for k in sorted(k for k in X.ten if k.startswith(('duoi_', 'phu_', 'toc')) and not k.startswith('phu_vay')):
        j = X.so(k); g = np.isin(m.nang, m.con[j])
        if g.sum() < 10: continue
        v = d.da(loc=g).mean(0)-d.P[j]; v[2] = 0; l = np.linalg.norm(v); tr = np.cross(v/l, LEN) if l > 1e-3 else TRAI
        for _ in range(20):
            if nen.ho(d.da(loc=g)).min() > -.003: break
            _quay_khop(d, j, tr/np.linalg.norm(tr), math.radians(5 if k[:3] == 'duo' else 8))
    for t in 'TP':      # tai rủ đè vào đất thì vểnh lên
        if f'tai_{t}' in X.ten:
            j = X.so(f'tai_{t}'); g = np.isin(m.nang, m.con[j]); v = d.da(loc=g).mean(0)-d.P[j] if g.any() else TRAI; v = v*(1, 1, 0); tr = np.cross(v/max(np.linalg.norm(v), 1e-6), LEN)
            if not g.any() or nen.ho(d.da(loc=g)).min() > -.004: continue
            r0 = d.r[j].copy(); tot = (-9., 0., None)
            for tr_ in (tr/max(np.linalg.norm(tr), 1e-6), d.G[X.vai_tro['dau']][:, 1], d.G[X.vai_tro['dau']][:, 0]):
                for a in np.radians((12, 24, 36, 50, 65, 80, 100, 120, -12, -24, -36, -50, -65, -80, -100, -120)):
                    d.r[j] = r0; d.tinh(); _quay_khop(d, j, tr_, a); h = min(float(nen.ho(d.da(loc=g)).min()), 0)-.01*abs(a)
                    if h > tot[0]: tot = (h, a, tr_)
            d.r[j] = r0; d.tinh(); _quay_khop(d, j, tot[2], tot[1])
    j = (X.vai_tro['co'] or [X.vai_tro['dau']])[0]; g = np.isin(m.nang, m.con[j]); v = (d.da(loc=g).mean(0)-d.P[j])*(1, 1, 0); tr = np.cross(v/max(np.linalg.norm(v), 1e-6), LEN)
    for _ in range(12):      # tai kẹp dưới đầu thì nghếch đầu lên một chút
        if nen.ho(d.da(loc=g)).min() > -.008: break
        _quay_khop(d, j, tr/max(np.linalg.norm(tr), 1e-6), math.radians(2.5))
    d.mac_vay(nen); h = float(nen.ho(d.da(loc=~m.duoi_)).min())
    if h < -.004: d.p0 = d.p0-A((0, 0, h)); d.tinh()      # gốc đùi, vai còn lún thì nhấc cả con lên


def _nga_dau(d, nen, toi=40., tr=None, xuong=True):
    """Đầu ngả quanh cổ tới khi chạm nền (hoặc hết cỡ cổ)."""
    X = d.m.X; j = (X.vai_tro['co'] or [X.vai_tro['dau']])[0]; g = np.isin(d.m.nang, d.m.con[j]); r0 = d.r[j].copy()
    if tr is None: h = d.da(loc=g).mean(0)-d.P[j]; h[2] = 0; tr = np.cross(h/max(np.linalg.norm(h), 1e-6), LEN)

    def ho(a): d.r[j] = r0; d.tinh(); _quay_khop(d, j, tr, a); return float(nen.ho(d.da(loc=g)).min())
    h = ho(0.); dau = 1 if h < 0 else -1; cu = 0.
    for a in np.radians(np.arange(3, toi+.1, 3))*dau:
        if (ho(a) >= 0) != (h >= 0):
            x, y = (cu, a) if h < 0 else (a, cu)
            for _ in range(7):
                q = (x+y)/2
                if ho(q) < 0: x = q
                else: y = q
            ho(y); return True
        cu = a
    return False


# ───────────────────────── dáng thả lỏng ─────────────────────────
def _hai(**k):
    """Góc hai bên: tên khớp không có đuôi thì áp cho cả trái, phải (soi gương)."""
    ra = {}
    for t, g in k.items():
        if t in DUOI or t[-2:] in ('_T', '_P'): ra[t] = g
        else: ra[t+'_T'] = g; ra[t+'_P'] = (g[0], -g[1], -g[2])
    return ra


def dang(m, kieu):
    """(góc khớp, R0) cho một con theo kiểu nằm, ngồi. Đầu hướng về -Y với con nằm sấp, nằm ngửa."""
    if m.bon:
        gon = m.bet      # ếch, cóc, rùa, thằn lằn: dáng đứng đã bẹt sẵn
        if kieu == 'ngua': return _hai(vai=(25, 6, 0), khuyu=(-70, 0, 0), hang=(-25, 6, 0), goi=(45, 0, 0), dau=(-12, 0, 0)), cnx(A((0., 180., 0.)))
        if kieu == 'nghieng': return _hai(vai=(-28, 0, 0), khuyu=(-25, 0, 0), hang=(-22, 0, 0), goi=(28, 0, 0), dau=(14, 0, 0), lung=(6, 0, 0), nguc=(8, 0, 0)), cnx(A((0., 90., 0.)))
        if kieu == 'ngoi': return ({} if gon else _hai(vai=(36, 0, 0), hang=(-52, 4, 0), goi=(62, 0, 0), dau=(24, 0, 0), co=(8, 0, 0))), cnx(A((-4. if gon else -36., 0, 0)))
        return ({} if gon else _hai(vai=(-62, 8, 0), khuyu=(-18, 0, 0), hang=(-38, 10, 0), goi=(52, 0, 0), co=(10, 0, 0))), np.eye(3)
    if kieu == 'goi': g, R0 = dang(m, 'ngua'); return {**g, 'vai_T': (0, -42, 0), 'vai_P': (0, 42, 0), 'khuyu_T': (0, -38, 0), 'khuyu_P': (0, 38, 0)}, R0      # làm gối cho con khác: hai tay dang lên đầu, chừa bụng
    if kieu == 'ngua': return _hai(vai=(0, 58, 0), khuyu=(0, 8, -14), hang=(-4, -9, 9), goi=(9, 0, 0), dau=(12, 0, 0), co=(6, 0, 0)), cnx(A((-90., 0, 180.)))
    if kieu == 'nghieng': return {**_hai(hang=(-38, 0, 0), goi=(58, 0, 0), lung=(8, 0, 0), nguc=(8, 0, 0), dau=(10, 0, 0)), 'vai_T': (0, 40, -75), 'vai_P': (0, -40, 75), 'khuyu_T': (0, 0, -35), 'khuyu_P': (0, 0, 35)}, cnx(A((0, 90., 0)))@cnx(A((-90., 0, 0)))
    if kieu == 'ngoi': return _hai(vai=(0, 56, -34), khuyu=(0, 12, -52), hang=(-76, -7, 0), goi=(16, 0, 0), lung=(6, 0, 0), nguc=(8, 0, 0), dau=(4, 0, 0)), cnx(A((-6., 0, 0)))
    return _hai(vai=(0, -24, 0), khuyu=(0, -40, 0), hang=(4, -8, 0), goi=(4, 0, 0), co=(-14, 0, 0), dau=(-26, 0, 0)), cnx(A((90., 0, 0)))


def nam_xuong(m, kieu, nen, xoay=0., p=(0, 0)):
    """Đặt một con nằm hoặc ngồi trên nền. xoay: độ, quanh trục đứng."""
    g, R0 = dang(m, kieu); d = Dat(m, g, quanh(LEN, math.radians(xoay))@R0); d.p0 = A((*p, 1.)); d.tinh(); _roi(d, nen, m.than)
    X = m.X; v = d.P[X.vai_tro['hong']]-d.P[X.vai_tro['nguc']]; v = v*(1, 1, 0)
    if kieu in ('ngua', 'goi') and not m.bon: _duoi_thang(d, v/max(np.linalg.norm(v), 1e-6))
    elif kieu == 'ngoi' and not m.bon: _duoi_thang(d, (0, 1., 0))
    _tha_het(d, nen)
    if kieu in ('ngua', 'goi', 'nghieng', 'sap'): _nga_dau(d, nen, 28.)
    return d


# ───────────────────────── con này tựa lên con kia ─────────────────────────
def _hai_dau(d, nen, v, truoc, loc):
    """Ngóc thân quanh trục ngang tới khi đầu dưới chạm đất và đầu trên cùng chạm con kia. v: hướng nằm từ mông tới đầu (ngang). truoc: điểm da tính là phần trên."""
    tr = np.cross(v, LEN); tr /= np.linalg.norm(tr); R = d.R0.copy(); p = d.p0.copy()

    def thu(a):
        d.R0 = quanh(tr, a)@R; d.p0 = p.copy(); d.tinh(); P = d.da(loc=loc); h = nen.ho(P); i = int(h.argmin()); d.p0 = d.p0-A((0, 0, h[i])); d.tinh(); return bool(truoc[loc][i]) and nen.cao(P[i:i+1, :2])[0] > .01, h-h[i]
    a = 0.; tren, h = thu(a)
    if not tren: return 0., 9.      # đầu chưa với tới con kia
    while tren and a < math.radians(62): b = a; a += math.radians(3); tren, h = thu(a)
    if tren: return math.degrees(a), 0.
    for _ in range(9):
        q = (a+b)/2
        if thu(q)[0]: b = q
        else: a = q
    _, h = thu(a); return math.degrees(a), float(h[truoc[loc]].min())


def _bung_cao(d):
    """Chỗ kê trên mình con đang nằm: tâm bụng (x, y) và bề rộng hai bên."""
    X = d.m.X; j = [X.vai_tro['hong'], *X.vai_tro['lung'], X.vai_tro['nguc']]; P = d.da(loc=np.isin(d.m.nang, j)); return (d.P[j].mean(0)*(1, 1, 0)+A((0, 0, P[:, 2].max()))), P


def tua_len(m, kieu, goi, nen, huong, doc=0., phan=None, dang_=None):
    """Đặt con m tựa lên con goi (Dat đã nằm). huong (độ): m nằm về phía nào quanh bụng con goi. doc: dời dọc mình con goi (mét). Trả (điểm xấu, Dat) chưa buông chân tay."""
    dang_ = dang_ or ('sap' if kieu == 'gac_len' or m.bon else 'ngua'); v = -A((math.cos(math.radians(huong)), math.sin(math.radians(huong)), 0.)); tam, Pb = _bung_cao(goi) if phan is None else (phan.mean(0), phan)
    truc = goi.P[goi.m.X.vai_tro['nguc']]-goi.P[goi.m.X.vai_tro['hong']]; truc = truc*(1, 1, 0); truc /= max(np.linalg.norm(truc), 1e-6); tam = tam+truc*doc; nua = float(((Pb-tam)@v*-1).max())      # mép bụng phía m
    g, R0 = dang(m, dang_); goc = math.atan2(v[0], -v[1]); d = Dat(m, g, quanh(LEN, goc+(math.pi if not m.bon and dang_ in ('ngua', 'nghieng') else 0))@(R0 if dang_ != 'ngua' or m.bon else cnx(A((-90., 0, 0)))))
    loc = m.than & m.thua; d.p0 = A((0, 0, 1.)); d.tinh(); X = m.X
    if not m.bon: _duoi_thang(d, -v)
    co = d.P[(X.vai_tro['co'] or [X.vai_tro['dau']])[0]]@v; nguc = d.P[X.vai_tro['nguc']]@v; day = co if kieu == 'goi_dau' else (nguc*.75+co*.25)      # phần thân này nằm đúng mép bụng con kia
    ngang = A((-v[1], v[0], 0)); tren = (d.da()@v > (d.P[X.vai_tro['lung'][0] if X.vai_tro['lung'] else 0]@v)); R_ = d.R0.copy(); tot = None; lech = (d.P[X.vai_tro['dau']]-d.P[0])@ngang
    for s_ in (.02, -.03, -.07, .07, -.12, .13, -.18, -.26):
        s_ *= m.cao; d.R0 = R_.copy(); d.p0 = A((*(tam[:2]-v[:2]*(nua+s_+day-d.P[0]@v)), 1.))-ngang*lech; d.tinh(); a, h = _hai_dau(d, nen, v, tren, loc); treo = float(d.da(loc=loc)[:, 2].min()); diem = abs(a-22)*.004+min(max(0, h)*30, 50)+max(0, treo-.01)*30+(a > 50)*.4+abs(s_)*.5
        if tot is None or diem < tot[0]: tot = (diem, d.R0.copy(), d.p0.copy(), a)
        if diem < .06: break
    d.R0, d.p0 = tot[1], tot[2]; d.tinh(); d.goc_tua = tot[3]; d.goi = goi; d.v = v; return tot[0], d


def hoan_dang(d, nen):
    """Đã có chỗ: thả nốt cho chạm bằng toàn bộ điểm da, rồi buông chân tay, ngả đầu."""
    _roi(d, nen, d.m.than); _tha_het(d, nen); _nga_dau(d, nen, 30.); return d


def dua_vai(m, nen_ds, phia, xa):
    """Ngồi sát cạnh những con đã ngồi. phia: +1 bên trái (+X), -1 bên phải."""
    g, R0 = dang(m, 'ngoi'); g = dict(g); ng = -phia
    g['lung'] = tuple(A(g.get('lung', (0, 0, 0)), float)+A((0, ng*(4 if m.bon else 7), 0))); g['nguc'] = tuple(A(g.get('nguc', (0, 0, 0)), float)+A((0, ng*(4 if m.bon else 8), 0)))
    d = Dat(m, g, cnx(A((0, ng*3., 0)))@R0); d.p0 = A((0, 0, 1.)); d.tinh(); dat = Nen(np.zeros((0, 3))); _roi(d, dat, m.than)
    _tha_het(d, dat)
    co = np.concatenate([q.da() for q in nen_ds]); giua = nen_ds[0].P[0]; P = d.da(); d.p0 = d.p0+A((phia*3., giua[1]-d.P[0][1]+(nen_ds[0].da(loc=nen_ds[0].m.than)[:, 1].max()-nen_ds[0].P[0][1])-(d.da(loc=m.than)[:, 1].max()-d.P[0][1]), 0)); d.tinh()      # lưng thẳng hàng
    H = np.stack([A((0, 1., 0)), A((0, 0, 1.)) if phia > 0 else A((0, 0, -1.)), A((phia, 0, 0.))], 1); ben = Nen(co, H, san=-50.); h = ben.ho(d.da()); d.p0 = d.p0-A((phia, 0, 0))*float(h.min()); d.tinh()
    j = (m.X.vai_tro['co'] or [m.X.vai_tro['dau']])[0]; r0 = d.r[j].copy(); g_ = np.isin(m.nang, m.con[j]); cu = 0.      # đầu ngả sang cho chạm vai, đầu bạn
    for a in np.radians(np.arange(2, 33, 2)):
        d.r[j] = r0; d.tinh(); _quay_khop(d, j, (0, 1., 0), ng*a)
        if ben.ho(d.da(loc=g_)).min() < 0: break
        cu = a
    d.r[j] = r0; d.tinh(); _quay_khop(d, j, (0, 1., 0), ng*cu); d.goi = nen_ds[-1] if len(nen_ds) < 3 else nen_ds[-2]; return d


PHONG = {'goi_dau': .05, 'gac_len': .05, 'dua_vai': .03}; THO = .012      # thở: bụng phồng thêm ít nhất bao nhiêu phần, và ít nhất bao nhiêu mét


def phong_cua(d, it=.05):
    """Hít vào thì bụng phồng thêm bao nhiêu phần: người gầy phồng nhiều phần hơn cho nhìn thấy; đang ngồi dựa nhau thì thở nhẹ hơn."""
    g = np.isin(d.m.nang, bung(d.m.X)); q = d.da(loc=g)[:, 2] if g.sum() > 20 else A((0, .3)); ngoi = getattr(d, 'ngoi', False); return float(np.clip(THO*(.6 if ngoi else 1)/max(np.ptp(q)/2, .01), min(it, .03) if ngoi else it, .07 if ngoi else .14))


class Cum:
    """Kết quả xếp: ds các Dat theo đúng thứ tự đưa vào. tho(i, T) là nhịp thở 0..1 của con i; nang(i, T) là con i được nâng bao nhiêu mét vì con đỡ thở."""
    def __init__(s, ds, kieu):
        s.ds, s.kieu = ds, kieu; s.do = []; s.phong = [phong_cua(d, PHONG[kieu]) for d in ds]
        for i, d in enumerate(ds):
            g = getattr(d, 'goi', None); k = next((j for j, q in enumerate(ds) if q is g), None); X = d.m.X; d.w = np.zeros(X.n)
            if k is None or kieu == 'dua_vai' or getattr(d, 'ngoi', False): s.do.append(None); continue
            h = d.P[X.vai_tro['hong']]; c = d.P[X.vai_tro['nguc']]; v = (c-h)*(1, 1, 0); w = lambda p: np.clip((p-h)@v/max(v@v, 1e-9), 0, 1); than = {X.vai_tro['hong'], *X.vai_tro['lung'], X.vai_tro['nguc'], *X.vai_tro['co'], X.vai_tro['dau']}
            for j in range(X.n): d.w[j] = 1. if getattr(d, 'len_', False) else w(d.P[j]) if j in than else d.w[X.cha[j]] if X.cha[j] >= 0 else 0
            P = d.da(); a, b = Nen(g.da()).ho(P), Nen(g.da(s.phong[k])).ho(P); s.do.append((k, float(np.clip(a.min()-b.min(), 0, .05)), float(g.w[bung(g.m.X)[0]])))      # chỗ đang chạm bị nâng bao nhiêu

    def tho(s, i, T): c = 3.3+.35*((i*7) % 3); return .5-.5*np.cos(2*math.pi*(np.asarray(T)/c+.37*i))
    def nang(s, i, T):
        if s.do[i] is None: return 0*np.asarray(T, float)
        k, a, b = s.do[i]; return a*s.tho(k, T)+b*s.nang(k, T)


def nen_cua(ds): return Nen(np.concatenate([d.da() for d in ds]) if ds else np.zeros((0, 3)))


def ap_sat(d):
    """Hở bao nhiêu tới con mình tựa; còn hở theo phương đứng thì đẩy ngang cho sát. Lún quá 8 mm thì trả số lớn."""
    D = d.goi.da(); P = d.da(); c = Nen(D, san=-9.).cao(P[:, :2]); g = c > -5; x = float((P[g, 2]-c[g]).min()) if g.any() else 9.
    if x < -.008: return 1-x
    if x < .012: return abs(x)
    b = -d.v; h = float(Nen(D, np.stack([np.cross(LEN, b), LEN, b], 1), san=-50.).ho(P).min())
    if not 0 < h < .12*d.m.dai: return x
    d.p0 = d.p0+d.v*h; d.tinh(); return .002


PHAN = {'bụng': 'bung', 'ngực': 'nguc', 'vai': 'vai', 'lưng': 'lung', 'đầu': 'dau', 'hông': 'hong', 'đùi': 'dui', 'chân': 'chan'}


def ten_phan(k):
    from dong_tac import chuan
    import difflib
    q = chuan(k); co = {**{v: v for v in PHAN.values()}, 'mong': 'hong', 'mat': 'dau', 'co': 'dau', 'long': 'dui', 'goi': 'dui', 'suon': 'bung', 'bung lung': 'bung'}
    if q in co: return co[q]
    g = difflib.get_close_matches(q, list(co), 1, .5); raise ValueError(f"không có chỗ tựa '{k}'. Có: "+', '.join(PHAN)+(f". Ý bạn là '{next(a for a, b in PHAN.items() if b == co[g[0]])}'?" if g else ''))


def khop_phan(X, phan):
    """Số các khớp mang da của một phần thân."""
    v = X.vai_tro; than = [v['hong'], *v['lung'], v['nguc']]; co = lambda *d: [X.so(k) for k in d if k in X.ten]
    return {'bung': [v['hong'], *v['lung']] if len(v['lung']) else than, 'nguc': [v['nguc']], 'vai': [v['nguc'], *co('vai_T', 'vai_P')], 'lung': than, 'hong': [v['hong']], 'dau': [v['dau'], *v['co']], 'dui': co('hang_T', 'hang_P', 'goi_T', 'goi_P'), 'chan': co('hang_T', 'hang_P', 'goi_T', 'goi_P', 'co_chan_T', 'co_chan_P')}[phan]


def da_phan(d, phan):
    """Da của phần thân phan; 'lưng' chỉ lấy nửa sau."""
    m = d.m; g = np.isin(m.nang, khop_phan(m.X, phan)) & ~m.duoi_
    if phan == 'lung': y = m.P0[:, 1] if not m.bon else m.P0[:, 2]; g &= y > np.median(y[g])      # bốn chân: lưng là mặt trên
    if g.sum() < 40: j = khop_phan(m.X, phan); x = np.min([np.linalg.norm(m.P0-m.X.D[i], axis=1) for i in j], 0)+9*~m.than; g = x <= np.sort(x)[len(x)//25]      # thân liền khối, không có da riêng cho phần này: lấy da quanh khớp đó
    return d.da(loc=g)


def cach(P, Q, ky=1):
    """Khoảng cách gần nhất giữa hai đám điểm da (mét)."""
    if not len(Q) or not len(P): return .5
    lo, hi = Q.min(0)-.25, Q.max(0)+.25; P = P[((P > lo) & (P < hi)).all(1)]
    if not len(P): return .5
    Q = Q[::max(1, len(Q)//(2500*ky))]; P = P[::max(1, len(P)//(5000*ky))]
    try: from mathutils.kdtree import KDTree
    except ImportError: KDTree = None
    if KDTree:
        c = KDTree(len(Q)); [c.insert(q, i) for i, q in enumerate(Q.tolist())]; c.balance(); return float(min(c.find(p)[2] for p in P.tolist()))
    return float(np.sqrt(min(((P[i:i+400, None]-Q[None])**2).sum(2).min() for i in range(0, len(P), 400))))


def xich(d, ds, that):
    """Xích con vừa đặt lại cho chạm đúng đám da that."""
    da_ = ~d.m.duoi_
    for _ in range(3):      # còn hở tới đúng phần đó thì xích lại, không quá khoảng trống thật tới con gần nhất nên không lún vào ai
        if not .006 < d.xa_phan < .06: break
        D = d.da(loc=da_); E = D[((D > that.min(0)-.07) & (D < that.max(0)+.07)).all(1)]; E = E[::max(1, len(E)//3000)]; Q = that[::max(1, len(that)//2000)]; a = ((E[:, None]-Q[None])**2).sum(2); i, j = np.unravel_index(a.argmin(), a.shape); v = Q[j]-E[i]; l = float(np.linalg.norm(v)); v[2] = max(v[2], .002-D[:, 2].min()); di = min(l, min(cach(D, (W := q.da(loc=~q.m.duoi_))[((W > D.min(0)-.06) & (W < D.max(0)+.06)).all(1)], 6) for q in ds))-.006
        if di < .002: break
        d.p0 = d.p0+v*(di/max(l, 1e-6)); d.tinh(); d.xa_phan = cach(d.da(loc=da_), that)
    return d


def tua_cho(m, goi, phan, dang_, ds, o=None):
    """Đặt con m tựa đúng phần phan của con goi, không đụng ai khác. o: chỗ nó đang đứng. Trả Dat; xa_phan là còn cách phần đó bao xa."""
    nen = nen_cua(ds); P = da_phan(goi, phan); tam = P.mean(0); khac = [d.da() for d in ds if d is not goi]; khac = Nen(np.concatenate(khac)) if khac else None; ung = []; X = goi.m.X; c = goi.da(loc=goi.m.than).mean(0)
    dong = [v/max(np.linalg.norm(v), 1e-6) for v in ((d.P[d.m.X.vai_tro['hong']]-c)[:2] for d in ds if d is not goi)]; minh = Nen(goi.da(loc=~np.isin(goi.m.nang, khop_phan(X, phan))))

    Tg = goi.da(loc=goi.m.than & goi.m.thua)

    def thu(g, lech):
        h = math.radians(g); d_ = A((math.cos(h), math.sin(h), 0)); be = A((-d_[1], d_[0], 0))*lech*m.rong; q, d = tua_len(m, 'goi_dau' if dang_ != 'sap' or m.bon else 'gac_len', goi, nen, g, 0., P+be, dang_); Q = d.da(loc=m.than & m.thua); tren = lambda N: float((N.cao(Q[:, :2]) > .05).mean())
        q += (1.5*tren(khac) if khac else 0)+.6*tren(minh)+.3*max([0, *(float(v@d_[:2]) for v in dong)])+.15*abs(lech)+min(1.2, 4*max(0, float((Tg@d_).max()-(P@d_).max()))/m.dai)+(.05*min(4, np.linalg.norm(d.P[0][:2]-o[:2])) if o is not None else 0); ung.append((q, len(ung), d, g))
    for g in range(0, 360, 30): thu(g, 0.)      # mỗi hướng một lần, đông bạn bên nào thì tránh bên đó
    for g in [u[3] for u in sorted(ung, key=lambda u: u[:2])[:4]]: thu(g, .6); thu(g, -.6)
    tot = None; kq = []; dich_ = da_phan(goi, phan); dich_ = dich_[::max(1, len(dich_)//1500)]; da_ = ~m.duoi_

    def xet(d, q):
        nonlocal tot
        x = ap_sat(d); D = d.da(loc=da_); k = cach(D, dich_); h = float(nen.ho(D).min()); diem = max(0, x-.012)*20+max(0, k-.014)*30+max(0, -h-.005)*40+max(0, D[:, 2].min()-.015)*15+.12*min(q, 3)
        kq.append((diem, len(kq), copy.deepcopy(_trang(d)), k))
        if tot is None or diem < tot[0]: tot = (diem, copy.deepcopy(_trang(d)), k, x, h)
        return k
    for so, (q, _, d, _) in enumerate(sorted(ung, key=lambda u: u[:2])[:18]):
        if so > 5 and tot[2] < .02: break
        G0, r0, p0 = d.R0.copy(), d.r.copy(), d.p0.copy(); hoan_dang(d, nen); k = xet(d, q)
        for lan in range(3):      # chạm nhầm chỗ: trượt dọc, ngang cho phần trên của mình tới đúng phần cần tựa, đặt lại từ đầu
            if k < .016 or tot[0] < .05: break
            T_r = d.da(loc=(m.dau | np.isin(m.nang, [m.X.vai_tro['nguc']])) & m.thua & da_); a = np.sqrt(((T_r[:, None]-dich_[None, ::3])**2).sum(2)); u = np.unravel_index(a.argmin(), a.shape); v = (dich_[::3][u[1]]-T_r[u[0]])*(1, 1, 0); v *= min(1, .25*m.cao/max(np.linalg.norm(v), 1e-6)); p0 = p0+v*1.15+A((0, 0, .6*m.cao)); d.R0, d.r, d.p0 = G0.copy(), r0.copy(), p0.copy(); d.tinh(); _hai_dau(d, nen, d.v, d.da()@d.v > d.P[m.X.vai_tro['lung'][0] if m.X.vai_tro['lung'] else 0]@d.v, m.than & m.thua); hoan_dang(d, nen); k = xet(d, q)
        if tot[0] < .05: break
    d = ung[0][2]; d.R0, d.r, d.p0 = tot[1]; d.tinh()
    if tot[2] > .013:      # sát rồi mà chưa đúng phần: dò quanh vài chỗ tốt nhất, mỗi lần đặt lại cho vừa chạm
        loc = np.flatnonzero(da_)[::2]; ca = goi.da(loc=~goi.m.duoi_); nhat = None

        def cham(p):
            d.p0 = p.copy(); d.tinh(); D = d.da(loc=loc); h = float(nen.ho(D).min()); d.p0 = d.p0-A((0, 0, h)); D = D-A((0, 0, h)); d.tinh(); k = cach(D, dich_, 2); return max(0, k-.006)*30+max(0, cach(D, ca)-.012)*30+max(0, D[:, 2].min()-max(day, .012))*10, d.p0.copy(), k
        chon = []
        for w in sorted(kq, key=lambda w: w[:2]):
            if all(np.linalg.norm(w[2][2]-c[2][2]) > .08*m.cao for c in chon): chon.append(w)
        for w in chon[:12]:
            d.R0, d.r, p = w[2][0].copy(), w[2][1].copy(), w[2][2]; d.p0 = p.copy(); d.tinh(); day = d.da(loc=loc)[:, 2].min(); hay = cham(p)
            for b in (.12, .09, .07, .045, .03, .03, .015, .015, .008):
                moi = min((cham(hay[1]+A((math.cos(g), math.sin(g), 0))*b*m.cao) for g in np.linspace(0, 2*math.pi, 13)[:-1]), key=lambda w: w[0])
                if moi[0] < hay[0]-.01: hay = moi
                if hay[2] < .008 and hay[0] < .05: break
            diem = (hay[2] > .014, hay[0])
            if nhat is None or diem < nhat[0]: nhat = (diem, w[2], hay)
            if hay[2] < .013 and hay[0] < .2: break
        d.R0, d.r, d.p0 = nhat[1][0], nhat[1][1], nhat[2][1]; d.tinh(); tot = (*tot[:2], nhat[2][2], *tot[3:])
    d.goi = goi; d.tinh(); d.xa_phan = tot[2]; return xich(d, ds, da_phan(goi, phan))


def _trang(d): return d.R0, d.r, d.p0


def ngoi_cho(m, goi, phan, ds, o=None):
    """Con m ngồi bệt dựa vào phần phan của con goi: bên cạnh một con đang ngồi thì ngả vai, còn lại thì dựa lưng. Trả Dat như tua_cho."""
    that = da_phan(goi, phan); tam = that.mean(0); ben_ = getattr(goi, 'ngoi', False) and phan in ('vai', 'dau'); khac = [d.da() for d in ds if d is not goi]; khac = Nen(np.concatenate(khac)) if khac else None; C = np.concatenate([d.da(phong_cua(d)*.5) for d in ds]); dat = Nen(np.zeros((0, 3))); co = (m.X.vai_tro['co'] or [m.X.vai_tro['dau']])[0]; dau = np.isin(m.nang, m.con[co]); ung = []; sg_ = goi.G[goi.m.X.vai_tro['hong']]@A((0, -1., 0)); truoc = math.degrees(math.atan2(sg_[1], sg_[0]))
    for nga in ((3.,) if ben_ else (0., 10., 20.)):      # một dáng ngồi dùng lại cho mọi hướng
        g, R0 = dang(m, 'ngoi'); g = dict(g); R0 = R0@cnx(A((-nga, 0, 0))) if not ben_ else R0; b0 = Dat(m, g, R0); b0.p0 = A((0, 0, 1.)); b0.tinh(); _roi(b0, dat, m.than)
        if not m.bon: _duoi_thang(b0, (1., 0, 0) if not ben_ else (0, 1., 0))
        _tha_het(b0, dat); r0 = b0.r.copy(); b0.ngoi = True; ph = phong_cua(b0)*.5
        for h in ((truoc+90, truoc-90) if ben_ else range(0, 360, 30)):
            u = A((math.cos(math.radians(h)), math.sin(math.radians(h)), 0.)); be = A((-u[1], u[0], 0))
            for lech in ((0., .25, -.25) if ben_ else (0., .3, -.3)):
                Z = quanh(LEN, math.atan2(sg_[0], -sg_[1]) if ben_ else math.atan2(u[0], -u[1])); d = Dat(m, {}, Z@R0); d.r = r0.copy(); d.p0 = Z@(b0.p0*(0, 0, 1)); d.tinh(); d.p0 = d.p0+(tam-d.da(loc=m.than & m.thua).mean(0))*(1, 1, 0)+u*4+be*lech*m.rong; d.tinh(); ben = Nen(C, np.stack([np.cross(LEN, u), LEN, u], 1), san=-50.); d.p0 = d.p0-u*float(ben.ho(d.da(ph)).min()); d.tinh(); cu = 0.
                tr = -np.cross(LEN, u)      # đầu ngả về phía bạn tới khi chạm
                for a in np.radians(np.arange(2, 27 if ben_ else 17, 3)):
                    d.r[co] = r0[co]; d.tinh(); _quay_khop(d, co, tr, a)
                    if ben.ho(d.da(loc=dau)).min() < 0: break
                    cu = a
                d.r[co] = r0[co]; d.tinh(); _quay_khop(d, co, tr, cu); D = d.da(loc=~m.duoi_); k = cach(D, that); q = (1.5*float((khac.cao(D[::9, :2]) > .05).mean()) if khac else 0)+.1*abs(lech)+nga*.004+(.05*min(4, np.linalg.norm(d.P[0][:2]-o[:2])) if o is not None else 0); ung.append((max(0, k-.014)*30+q, len(ung), d, k))
    _, _, d, k = min(ung, key=lambda w: w[:2]); d.goi, d.ngoi, d.xa_phan, d.v = goi, True, k, (tam-d.P[0])*(1, 1, 0); return xich(d, ds, that)


def len_minh(m, goi, phan, dang_, ds, o=None, huong=None):
    """Con nhỏ m nằm (ngồi) hẳn trên phần phan của con goi: nghiêng mình theo mặt da bên dưới, tay chân rủ theo. o: chỗ (x, y) muốn nằm, huong: hướng đầu (rad)."""
    nen = nen_cua(ds); P = da_phan(goi, phan); khac = [d.da() for d in ds if d is not goi]; khac = Nen(np.concatenate(khac)) if khac else None; X = goi.m.X; truc = (goi.P[X.vai_tro['nguc']]-goi.P[X.vai_tro['hong']])[:2]; truc = truc/max(np.linalg.norm(truc), 1e-6); tam = P.mean(0)[:2] if o is None else A(o[:2]); cao_ = np.percentile(P[:, 2], 90); g, R0 = dang(m, dang_); b0 = Dat(m, g, R0); b0.p0 = A((0, 0, 1.)); b0.tinh(); _roi(b0, Nen(np.zeros((0, 3))), m.than); loc = m.than & m.thua; duoi = b0.da(loc=loc); v0 = (b0.P[m.X.vai_tro['nguc']]-b0.P[0])[:2] if dang_ != 'ngoi' else A((0, -1.)); goc0 = math.atan2(v0[1], v0[0]); goc_t = math.atan2(truc[1], truc[0]) if huong is None else huong; ung = []; day = duoi[duoi[:, 2] < .12*max(m.dai, m.rong)]; be = A((-truc[1], truc[0]))

    def dat_(goc, q):
        Z = quanh(LEN, goc-goc0); c = b0.da(loc=loc).mean(0); D = (day-c*(1, 1, 0))@Z.T; z = nen.cao(q+D[:, :2]); tot_ = z > .3*cao_; f = float(tot_.mean())
        if f < .35: return None
        M = np.c_[D[tot_, :2], np.ones(tot_.sum())]; a, b, _ = np.linalg.lstsq(M, z[tot_], rcond=None)[0]; l = math.hypot(a, b); a, b = A((a, b))*min(1, .55/max(l, 1e-6)); n = A((-a, -b, 1.)); n /= np.linalg.norm(n); tr = np.cross(LEN, n); s_ = np.linalg.norm(tr); N = quanh(tr/s_, math.asin(min(1, s_))) if s_ > 1e-4 else np.eye(3)
        d = Dat(m, g, N@Z@R0); d.p0 = A((0, 0, 2.)); d.tinh(); d.p0 = d.p0+A((*(q-d.da(loc=loc).mean(0)[:2]), 0)); d.tinh(); _roi(d, nen, loc); H = nen.ho(d.da(loc=loc)); E = d.da(loc=loc); gan = H < .03*m.cao+.015; tl = E[gan][:, :2]; lech = np.linalg.norm(tl.mean(0)-E[:, :2].mean(0)) if len(tl) else 1.      # chỗ đỡ lệch xa tâm mình thì sẽ lăn
        return 2.5*lech/m.rong+1.2*(1-f)+.8*l+.6*max(0, .2-float(gan.mean()))*5+(2*float((khac.cao(E[:, :2]) > E[:, 2]-.03).mean()) if khac else 0), d
    for dg in ((0, 180, 90, -90, 45, -45) if huong is None else (0, 20, -20)):
        for i in (0, .1, -.1, .2, -.2):
            for j in (0, .12, -.12):
                q = dat_(goc_t+math.radians(dg), tam+truc*i*goi.m.dai*(1 if huong is None else .5)+be*j*goi.m.rong)
                if q: ung.append((q[0]+(abs(i)+abs(j))*.8+abs(dg)*.0008, len(ung), q[1]))
    if not ung: raise ValueError(f"{m.ten} không nằm vừa trên {phan_ten(phan)} của {goi.m.ten}: chọn chỗ khác hoặc thu nhỏ co=")
    tot = None
    for q, _, d in sorted(ung, key=lambda w: w[:2])[:5]:
        if not m.bon and dang_ != 'ngoi': w = (d.P[0]-d.P[m.X.vai_tro['nguc']])*(1, 1, 0); _duoi_thang(d, w/max(np.linalg.norm(w), 1e-6))
        _roi(d, nen, m.than); _tha_het(d, nen)
        if dang_ != 'ngoi': _nga_dau(d, nen, 30.)
        h = float(nen.ho(d.da(loc=~m.duoi_)).min()); x = h if h > 0 else -4*h-.01; diem = q+max(0, x-.004)*40
        if tot is None or diem < tot[0]: tot = (diem, d)
        if diem < .35: break
    d = tot[1]; d.goi, d.v, d.len_ = goi, A((0., 0, -1)), True; return d


def phan_ten(p): return next(a for a, b in PHAN.items() if b == p)


def xep_rieng(maus, dat_, kieu, dang_o=None):
    """Mỗi con tựa đúng chỗ được chỉ. dat_[i] = (số con dựa vào, phần thân, dáng) hoặc (None, None, dáng) với con nằm trên đất."""
    ds = [None]*len(maus); con = list(range(len(maus)))
    while con:
        i = next((i for i in con if dat_[i][0] is None or ds[dat_[i][0]] is not None), None)
        if i is None: raise ValueError('các con đang tựa vòng tròn vào nhau: phải có một con nằm trên đất, không tựa ai')
        con.remove(i); g, phan, dg = dat_[i]; m = maus[i]; co = [d for d in ds if d is not None]
        dg = dg or ('ngoi' if kieu == 'dua_vai' else None)
        if g is None: ds[i] = nam_xuong(m, dg or ('nghieng' if m.bon and not m.bet else 'sap' if m.bet else 'goi'), nen_cua(co)); ds[i].ngoi = dg == 'ngoi'; continue
        d = ngoi_cho(m, ds[g], phan, co, None if dang_o is None else A(dang_o[i])) if dg == 'ngoi' else tua_cho(m, ds[g], phan, dg or ('sap' if m.bon or kieu == 'gac_len' else 'ngua'), co, None if dang_o is None else A(dang_o[i]))
        if d.xa_phan > .02: print(f"CẢNH BÁO: {m.ten} nằm sát {maus[g].ten} nhưng không tới được {next(a for a, b in PHAN.items() if b == phan)} (bị che hoặc không đủ chỗ), còn cách {d.xa_phan*100:.0f} cm: nên chọn phần khác, hoặc ghi con này trước con đang chắn", flush=True)
        ds[i] = d
    return Cum(ds, 'goi_dau')


def xep(maus, kieu, dang_o=None):
    """Xếp 2 tới 5 con. Con đầu là chỗ dựa, nên để con to nhất đứng đầu. dang_o: chỗ từng con đang đứng so với con đầu (hệ cụm), để ai ở bên nào thì vào bên đó."""
    if kieu == 'dua_vai':
        a = nam_xuong(maus[0], 'ngoi', nen_cua([])); trai, phai, ds = [a], [a], [a]
        for i, m in enumerate(maus[1:]):
            b = (trai if i % 2 == 0 else phai) if dang_o is None else min((trai, phai) if dang_o[i+1][0] > 0 else (phai, trai), key=lambda v: len(v) > 2); d = dua_vai(m, [b[-1], *b[:-1]] if len(b) > 1 else b, 1 if b is trai else -1, 0); d.goi = b[-1]; b.append(d); ds.append(d)
        return Cum(ds, kieu)
    goc = maus[0]; a = nam_xuong(goc, 'sap' if goc.bet or goc.bon and kieu == 'gac_len' else 'nghieng' if goc.bon else 'goi', nen_cua([])); ds = [a]
    huong_ = lambda g: math.degrees(math.atan2(*(g.P[g.m.X.vai_tro['nguc']]-g.P[g.m.X.vai_tro['hong']])[[1, 0]]))
    dau_ = 90 if dang_o is None or float(A((math.cos(math.radians(huong_(a)+90)), math.sin(math.radians(huong_(a)+90))))@(dang_o[1][:2]-(dang_o[2][:2] if len(dang_o) > 2 else 0))) >= 0 else -90      # con thứ hai nằm bên nào
    for i, m in enumerate(maus[1:]):
        nen = nen_cua(ds); ung = []; than = np.concatenate([d.da(loc=d.m.than & d.m.thua) for d in ds[1:]]) if len(ds) > 1 else np.zeros((0, 3))
        for g in ds if i > 1 else ds[:1]:
            for canh in ((dau_, -dau_) if i % 2 == 0 else (-dau_, dau_)) if i != 1 else (-dau_,):      # con thứ ba luôn nằm bên còn lại
                for doc in ((0, .12, -.12) if i < 2 else (0, .2, -.2, .4, -.4)):
                    q, d = tua_len(m, kieu, g, nen, huong_(g)+canh, doc*g.m.dai)
                    if len(than):      # đè lên con không phải chỗ dựa của mình thì xấu
                        P = d.da(loc=m.than & m.thua); lo, hi = P.min(0), P.max(0); q += .8*float(((than > lo) & (than < hi)).all(1).mean())
                    d.canh = canh; ung.append((q+.03*ds.index(g)+abs(doc)*.1+(.25 if i == 0 and canh != dau_ else 0), len(ung), d))
                    if q < .08: break
        tot = None
        for _, _, d in sorted(ung, key=lambda q: q[:2])[:8]:      # đặt kỹ bằng toàn bộ điểm da rồi xem có chạm thật không
            hoan_dang(d, nen); x = ap_sat(d)
            if tot is None or x < tot[0]: tot = (x, d)
            if x < .012: break
        ds.append(tot[1])
        if i == 0: dau_ = tot[1].canh
    return Cum(ds, kieu)


def sau(d, ds):
    """Độ lún sâu nhất theo phương đứng của d vào những con đã đặt và đất."""
    return float(max(0., -nen_cua(ds).ho(d.da()).min()))


# ───────────────────────── nối vào phim ─────────────────────────
VAO, RA = 1.5, 1.3                                                            # giây nằm xuống, đứng lên


class Nam:
    """Một con trong cụm, ở trong phim: từ giây t0 tới t1 giữ dáng đã xếp; goc, huong: chỗ của cụm ngoài đời."""
    def __init__(s, cum, i, t0, t1, goc, huong, san_sang, ra=RA): s.ra, s._kho_dau = ra, None; s.cum, s.i, s.t0, s.t1, s.goc, s.huong, s.san_sang = cum, i, t0, t1, A(goc, float), huong, san_sang; s.d = cum.ds[i]
    def muc(s, T):
        """0: dáng riêng của phim, 1: đúng dáng đã xếp (t0 tới t1)."""
        vao = np.ones(len(T)) if s.san_sang else muot((T-s.t0+VAO)/VAO); return np.minimum(vao, 1-muot((T-s.t1)/s.ra) if s.t1 < 1e3 else 1.)
    def khop(s, T):
        """Phép quay và chỗ từng khớp ngoài đời theo giây: (G (n,3,3), P (T,n,3))."""
        Z = quanh(LEN, s.huong); d = s.d; P = s.goc+d.P@Z.T; n = s.cum.nang(s.i, T); return Z@d.G, P[None]+d.w[None, :, None]*n[:, None, None]*A((0, 0, 1.))
    def quay_dau(s, E):
        """Góc đầu xin thêm (T,3) độ -> phép quay (T,3,3), bớt lại vừa đủ để đầu không lún vào con đang kê."""
        d = s.d; m = d.m; j = m.X.vai_tro['dau']; E = np.clip(E, -28, 28)
        if s._kho_dau is None: s._kho_dau = nen_cua([q for q in s.cum.ds if q is not d]), np.flatnonzero(m.dau & m.thua), {}
        nen, g, nho = s._kho_dau; L_ = (d.da(loc=m.dau & m.thua)-d.P[j])@d.G[j]; h0 = min(0., float(nen.ho(d.P[j]+L_@d.G[j].T).min()))-.004; he = np.ones(len(E))
        for i, e in enumerate(np.round(E/2).astype(int)):
            k = tuple(e)
            if k not in nho:
                for q in (1, .75, .5, .3, .15, 0):
                    if nen.ho(d.P[j]+L_@cnx(A(e*2.*q)).T@d.G[j].T).min() >= h0: break
                nho[k] = q
            he[i] = nho[k]
        he = -_dinh(-he, 3) if len(he) > 8 else he; return cnx(E*he[:, None])
    def da(s, t):
        """Da ngoài đời ở giây t."""
        d = s.d; P = d.da(s.cum.phong[s.i]*float(s.cum.tho(s.i, t))); n = float(s.cum.nang(s.i, A([t]))[0]); w = (d.w[d.m.J]*d.m.W).sum(1); return s.goc+(P+np.outer(w*n, (0, 0, 1.)))@quanh(LEN, s.huong).T


def dat(nv, R, T, pos, h, phan=None, dau=None):
    """Đè dáng đã xếp lên kết quả giải của diễn viên. phan: chỉ đặt lại các khớp có tên bắt đầu như vậy (đuôi đã lắc theo quán tính, váy đã xoay theo đùi). dau (T,3): góc đầu phim đang xin thêm (nhìn, gật, nét mặt), độ."""
    from xuong import tron_xoay
    X = nv.X; Zt = T_(quanh(LEN, h)); R.phong = getattr(R, 'phong', None) if getattr(R, 'phong', None) is not None else np.zeros(len(T))
    for m in nv.tua:
        u = m.muc(T); k = np.flatnonzero(u > 1e-4)
        if not len(k): continue
        G, P = m.khop(T[k]); w = u[k]; I = Zt[k]; loc = []; cd = X.vai_tro['dau']; xin = m.quay_dau(dau[k]) if dau is not None else None; d_dau = set(m.d.m.con[cd])-{cd}
        for i in range(X.n): c = X.cha[i]; loc.append((G[c].T@G[i] if c >= 0 else None, T_(R.G[k, c])@R.G[k, i] if c >= 0 else None))
        la = [i for i in range(X.n) if phan is None or X.ten[i].startswith(phan)]; thu = [i for i in range(X.n)]
        cu = {i: (R.G[k, i].copy(), R.P[k, i].copy()) for i in thu}
        for i in thu:
            c = X.cha[i]
            if i not in la: continue
            if c < 0: g = tron_xoay(R.G[k, i], I@G[i], w); p = R.P[k, i]*(1-w[:, None])+nhan(I, P[:, i]-pos[k])/nv.co*w[:, None]
            else:
                mem = phan is None and X.ten[i].startswith(('tai', 'toc', 'phu', 'vay', 'canh')); g = R.G[k, c]@(loc[i][1] if mem else tron_xoay(loc[i][1], np.broadcast_to(loc[i][0], (len(k), 3, 3)) if i != cd or xin is None else loc[i][0]@xin, w)); p = R.P[k, c]+nhan(R.G[k, c], X.D[i]-X.D[c])
                if not mem: w0 = w[:, None]; p = p*(1-(w0 > .999))+nhan(I, P[:, i]-pos[k])/nv.co*(w0 > .999) if (w0 > .999).any() and not (xin is not None and i in d_dau) else p
            R.G[k, i], R.P[k, i] = g, p
        R.phong[k] = m.cum.phong[m.i]*m.cum.tho(m.i, T[k])*w
    return R


def san_san(nv, T):
    """(T,) 0..1: lúc đang nằm trong cụm."""
    return np.max([np.zeros(len(T)), *(m.muc(T) for m in getattr(nv, 'tua', ()))], 0)


def _mau(nv):
    if getattr(nv, '_mau_tn', None) is None: nv._mau_tn = Mau(nv)
    return nv._mau_tn


def ten_kieu(k):
    from dong_tac import chuan
    import difflib
    q = chuan(k); ten = q.replace(' ', '_')
    if ten in KIEU: return ten
    if q in TEN_KHAC: return TEN_KHAC[q]
    gan = difflib.get_close_matches(q, [*TEN_KHAC, *(x.replace('_', ' ') for x in KIEU)], 1, .5); raise ValueError(f"không có kiểu tựa nhau '{k}'"+(f", ý bạn là '{gan[0]}'?" if gan else '')+' Có: '+', '.join(f'{a} ({b})' for a, b in KIEU.items()))


def ten_dang(k):
    from dong_tac import chuan
    q = chuan(k).replace('_', ' ') if isinstance(k, str) else ''
    if q not in DANG_NAM: raise ValueError(f"không có dáng nằm '{getattr(k, 'ten', k)}'. Có: ngửa, nghiêng, sấp, ngồi")
    return DANG_NAM[q]


def _tach_tren(ds):
    """Tách những con nằm hẳn lên mình con khác: 'trên bụng', 'trên lưng'... -> (còn lại, [(con, ai, phần, dáng)])."""
    from dong_tac import chuan
    con, tren = [], []
    for x in ds:
        if isinstance(x, (tuple, list)) and len(x) in (3, 4) and isinstance(x[2], str) and chuan(x[2]).startswith('tren '): tren.append((x[0], x[1], ten_phan(chuan(x[2])[5:]), ten_dang(x[3]) if len(x) == 4 else None))
        else: con.append(x)
    nv = [x[0] if isinstance(x, (tuple, list)) else x for x in con]
    for x in tren:
        if not any(x[1] is y for y in nv): raise ValueError(f"{getattr(x[0], 'ten', x[0])} phải nằm trên một con có trong cùng danh sách và con đó không nằm trên ai")
    return con, tren


def _doc_cho(ds):
    """[con, (con, tựa ai, phần), ...] -> (danh sách diễn viên, [(số, phần, dáng)] hoặc None nếu không ai chỉ rõ)."""
    nv = [x[0] if isinstance(x, (tuple, list)) else x for x in ds]
    if not any(isinstance(x, (tuple, list)) for x in ds): return ds, None
    ra = []
    for i, x in enumerate(ds):
        x = tuple(x) if isinstance(x, (tuple, list)) else (x,); dg = None
        if len(x) in (2, 4): dg = ten_dang(x[-1]); x = x[:-1]      # (con, 'ngồi') hoặc (con, tựa ai, phần, 'ngồi')
        if len(x) == 1 or len(x) == 3 and x[1] is None: ra.append((None, None, dg) if not i or dg or len(x) == 3 else (0, 'bung', None)); continue
        if len(x) != 3: raise ValueError("mỗi con tựa ghi (con, tựa vào ai, 'phần thân') hoặc thêm dáng ở cuối, ví dụ (ech2, ech1, 'vai', 'ngồi')")
        g = next((j for j, y in enumerate(nv) if y is x[1]), None)
        if g is None or g == i: raise ValueError(f"{getattr(x[0], 'ten', x[0])} phải tựa vào một con khác có trong cùng danh sách")
        ra.append((g, ten_phan(x[2]), dg))
    return nv, ra


def tua_nhau(phim, t, ds, kieu='goi_dau', den=None, mat='ngu', quay=0., mot=None, day='êm'):
    """2 tới 5 diễn viên tựa vào nhau. Con đầu là chỗ dựa; ghi (con, tựa vào ai, 'phần thân') để chỉ rõ chỗ tựa. quay: xoay cả cụm (độ). day='giật mình': tới den thì giật mình bật dậy. Trả về giây xong."""
    from dong_tac import chuan
    giat = {'em': False, 'tu tu': False, 'giat minh': True, 'nhanh': True}.get(chuan(day))
    if giat is None: raise ValueError(f"day là 'êm' hoặc 'giật mình', không phải '{day}'")
    kieu = ten_kieu(kieu); ds, tren_ = _tach_tren(list(ds)); ds, rieng = _doc_cho(ds); t = float(t); mot = 'goi' if tren_ and len(ds) == 1 and not rieng and not ds[0].X.kieu == 'bon_chan' else 'nghieng' if tren_ and len(ds) == 1 and not rieng else mot; het = float(den) if den is not None else 1e4
    if len(ds)+len(tren_) > 5 or not 1 <= len(ds) or len(ds) == 1 and not mot: raise ValueError(f'tua_nhau cần 2 tới 5 diễn viên, đang có {len(ds)+len(tren_)}')
    if len({id(x) for x in ds}) < len(ds): raise ValueError('mỗi diễn viên chỉ ghi một lần trong tua_nhau')
    if het-t < 1: raise ValueError('tua_nhau cần ít nhất 1 giây, kiểm lại t và den')
    for x in ds:
        if not getattr(x, 'ghep', False): raise ValueError(f"{getattr(x, 'ten', x)} không phải diễn viên (p.dien_vien) nên không tựa được")
        if not any(c.loai == 'chan' for c in x.X.chi.values()) or getattr(x.X, 'chan_them', ()) or x.t.r.get('chan_phu'): raise ValueError(f'{x.ten} không có hai hoặc bốn chân nên chưa nằm tựa được')
        if x.chuyen_xe: raise ValueError(f'{x.ten} đang đi xe, xuống xe rồi mới tựa được')
        for m in getattr(x, 'tua', ()):
            if t-VAO < m.t1+RA and m.t0 < het+RA: raise ValueError(f'{x.ten} đang tựa từ giây {m.t0:g} rồi, đợi xong hãy tựa tiếp')
    P, h, _, _ = ds[0]._vi_tri(t); goc = A(P, float); huong = h+math.radians(quay); Z = quanh(LEN, huong); dau = t < .35; o_ = None if dau else [(A(x._vi_tri(max(0., t-VAO-1))[0], float)-goc)@Z for x in ds]; cum = xep([_mau(x) for x in ds], kieu, o_) if not mot and not rieng else xep_rieng([_mau(x) for x in ds], rieng, kieu, o_) if not mot else Cum([nam_xuong(_mau(ds[0]), mot, nen_cua([]))], 'goi_dau'); giua = (cum.ds[0].P[0]*(1, 1, 0)); goc = goc-Z@giua
    for i, x in enumerate(ds):
        m = Nam(cum, i, t, het, goc, huong, dau, .55+.08*i if giat else RA); x.tua = [*getattr(x, 'tua', ()), m]; x.cat.append((t-VAO, het+RA, True)); cho = goc+Z@(cum.ds[i].P[0]*(1, 1, 0))
        q, n = _nguoc(x, cho); G0 = Z@cum.ds[i].G[0]; truoc, tren = G0@A((0, -1., 0)), G0@A((0, 0, 1.)); mat_ = truoc if abs(truoc[2]) < .7 else tren*(1 if truoc[2] < 0 else -1); goc_ = math.degrees(math.atan2(mat_[0], -mat_[1])-x._toa(q, n)[1])      # đứng dậy thì nhìn về phía này
        if dau: x.s0, x.lan = q, n; x.huong0 = math.radians(goc_)
        elif i: x.di(max(0., t-VAO-max(.8, min(4., math.hypot(q-x.s0-x._s(t), n-x._lan(t))/.9))), s=q, ngang=n, den=max(.3, t-VAO))
        if not dau: x.quay(max(0., t-VAO+.05), goc=goc_, trong=.5)
        if mat: x.cam_xuc(max(0., t-.2), mat, .8)
        x._kq = None; x._cho = (None,)
        if (mat or giat) and het < 1e3: x.cam_xuc(het-(.12 if giat else 0), 'ngac_nhien' if giat else 'vui', .12 if giat else .6)
    for x, g, phan, dg in tren_: nam_tren(x, 0. if dau else t+.2, g, phan_ten(phan), dg, None if het > 1e3 else het, mat, day)
    return round(min(het, phim.giay), 3)


def _nguoc(x, P):
    """Chỗ ngoài đời -> (mét dọc, mét ngang)."""
    q, n = x.s0+x._s(0), x.lan
    for _ in range(6):
        C, h = x._toa(q, 0.); d = P[:2]-A(C)[:2]; D = A(x._toa(q+.5, 0.)[0])[:2]-A(C)[:2]; D = D/max(np.linalg.norm(D), 1e-9); q += float(d@D); n = float(d@A((math.cos(h), math.sin(h))))
    return q, n


DANG_NAM = {'ngua': 'ngua', 'nam ngua': 'ngua', 'nghieng': 'nghieng', 'nam nghieng': 'nghieng', 'sap': 'sap', 'nam sap': 'sap', 'ngoi': 'ngoi', 'ngoi bet': 'ngoi'}


def nam(x, t, dang='ngửa', den=None, mat='ngu', quay=0., day='êm'):
    """Một mình nằm hoặc ngồi bệt ngủ, thở. dang: ngửa, nghiêng, sấp, ngồi. Trả về giây xong."""
    return tua_nhau(x.p, t, [x], 'goi_dau', den, mat, quay, ten_dang(dang), day)


# ───────────────────────── đứng, đi trên mình con đang nằm ─────────────────────────
CHO = {'chan': ('goi_T', 'goi_P'), 'hong': ('hong',), 'mong': ('hong',), 'bung': ('hong', 'lung', 'nguc'), 'lung': ('hong', 'lung', 'nguc'), 'nguc': ('nguc',), 'vai': ('vai_T', 'vai_P'), 'dau': ('dau',)}
LEN_ = .55                                                                    # giây nhảy lên, nhảy xuống


class Tren:
    """Con nhỏ ở trên mình một cụm đang nằm: nhảy lên từ giây t0, nhảy xuống xong ở giây t1; mặt da (kể cả lúc thở) thay cho mặt đất."""
    def __init__(s, nam, t0, t1, san_sang):
        s.nam, s.t0, s.t1, s.san_sang = nam, t0, t1, san_sang; s.san = float(nam.goc[2]); s.nhay = []
        cum = getattr(nam, 'cum2', nam.cum); ds = [Nam(cum, i, 0, 1, nam.goc, nam.huong, True) for i in range(len(cum.ds))]; da = lambda ds, th, o: Nen(np.concatenate([P for P in (s._da(q, th) for q in ds)] or [np.zeros((0, 3))]), san=s.san, o=o)
        s.ban = [s._min(da(ds, th, .01)) for th in (0., 1.)]; s.khac = da([q for q in ds if q.i != nam.i], 1., O); P = np.concatenate([s._da(q, 1.)[::9, :2] for q in ds]); g = (P.min(0)+P.max(0))/2; s.cao_lo = g, float(np.linalg.norm(P-g, axis=1).max())      # mặt da lúc thở ra hết, hít vào hết; và riêng những con khác trong cụm

    def _da(s, q, th):
        d = q.d; c = q.cum; p = d.da(c.phong[q.i]*th); n = (c.do[q.i] or (0, 0., 0))[1]*th; w = (d.w[d.m.J]*d.m.W).sum(1); return (q.goc+(p+np.outer(w*n, (0, 0, 1.)))@quanh(LEN, q.huong).T)[~np.isin(d.m.nang, [i for i, t in enumerate(d.m.X.ten) if t.startswith('duoi')])]
    def _min(s, N):
        z = np.pad(N.z, 1, mode='edge'); b = sum(z[1+a:z.shape[0]-1+a, 1+b:z.shape[1]-1+b] for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)))/4; N.z = np.where(N.z > s.san+.01, np.maximum(N.z, (N.z+b)/2), N.z); return N
    def tren(s, T):
        """(T,) 1 khi đang đứng trên mình con kia, 0 khi ở đất hoặc đang nhảy."""
        return ((T >= (s.t0+LEN_ if not s.san_sang else -9)-1e-6) & (T <= s.t1-LEN_+1e-6))*1.
    def bay(s, T):
        """(T,) 0..1 tiến trình nhảy lên và nhảy xuống; -1 là không nhảy."""
        u = -np.ones(len(T)); ra = []
        for a, ok in ((s.t0, not s.san_sang), (s.t1-LEN_, s.t1 < 1e3)):
            v = (T-a)/LEN_; ra.append(np.where((v > 0) & (v < 1), v, -1) if ok else u)
        return ra
    def cao(s, xy, T):
        """Mặt da ngay dưới từng chỗ (T,2), mét ngoài đời. T là None: lúc hít vào hết."""
        a, b = (N.cao(xy) for N in s.ban); return np.maximum(a, b) if T is None else a+(b-a)*s.nam.cum.tho(s.nam.i, T)


def _cho_tren(nam, cho):
    from dong_tac import chuan
    import difflib
    k = chuan(cho)
    if k not in CHO: g = difflib.get_close_matches(k, list(CHO), 1, .5); raise ValueError(f"không có chỗ '{cho}' trên mình. Có: chân, hông, bụng, lưng, ngực, vai, đầu"+(f". Ý bạn là '{g[0]}'?" if g else ''))
    d = nam.d; X = d.m.X; P = np.mean([d.P[X.so(q)] for q in CHO[k] if q in X.ten] or [d.P[0]], 0); return (nam.goc+P@quanh(LEN, nam.huong).T)[:2]


class _Cho:
    """Chấm điểm một chỗ đứng trên mình con lớn: bốn chân gần ngang nhau, mình không đâm vào ai."""
    def __init__(s, m, k):
        s.m, s.k = m, k; X = m.X; s.ban = A([X.D[c.ban][:2] for c in m.chi if c.loai == 'chan'])*m.co; r = .035*m.cao; s.ban = (s.ban[:, None]+A(((0, 0), (r, 0), (-r, 0), (0, r), (0, -2*r)))).reshape(-1, 2); g = (m.than | np.any([v for q, v in m.cua_chi.items() if 'tay' not in q], 0)) & m.thua; P = m.P0[g]*m.co; P = P-A((0, 0, m.P0[:, 2].min()*m.co)); s.P = P[P[:, 2] > .16*m.cao][::3]
    def __call__(s, q, goc):
        Z = quanh(LEN, goc)[:2, :2]; c = s.k.cao(q+s.ban@Z.T, None); z = c.mean(); v = s.k.cao(q+s.P[:, :2]*1.12@Z.T, None)-z-s.P[:, 2]+.03*s.m.cao; return float(1.6*np.ptp(c)+5*max(0, v.max()-.01)+(3 if c.min() < s.k.san+.02 else 0)+2*(s.k.khac.cao(q+s.ban*1.15@Z.T) > z-.06*s.m.cao).mean()), float(z)
    def trong(s, q, goc):
        """Chỗ này ở đất có trống không."""
        Z = quanh(LEN, goc)[:2, :2]; return bool((s.k.cao(q+np.concatenate([s.P[:, :2], s.ban])@Z.T*1.08, None) <= s.k.san+.01).all())


def di_tren(x, t, lon, den=None, tu=None, toi=None, cho=None, quay=None):
    """Con nhỏ x đi (tu -> toi) hoặc đứng (cho) trên mình con lớn đang nằm. Trả về giây xong."""
    t = float(t); cuoi = den is None or float(den) >= x.p.giay-.05; het = float(den) if den is not None else x.p.giay
    ung = [m for m in getattr(lon, 'tua', ()) if m.t0 <= t+.05 and m.t1 >= het-.05]
    if not ung: raise ValueError(f"{getattr(lon, 'ten', lon)} không nằm suốt từ giây {t:g} tới {het:g}: gọi p.tua_nhau(...) hoặc {getattr(lon, 'ma', 'con lớn')}.nam(...) trước, rồi mới cho {x.ten} lên")
    if het-t < 2: raise ValueError('di_tren cần ít nhất 2 giây (nhảy lên, ở trên, nhảy xuống)')
    if x is lon or any(m.t0 < het and m.t1 > t for m in x.tua): raise ValueError(f'{x.ten} đang nằm nên không đi trên mình con khác được')
    if not getattr(x, 'ghep', False) or not any(c.loai == 'chan' for c in x.X.chi.values()) or getattr(x.X, 'chan_them', ()) or x.t.r.get('chan_phu') or x.chuyen_xe: raise ValueError(f'{x.ten} không có hai hoặc bốn chân nên không đi trên mình con khác được')
    m = ung[0]; a = _mau(x); b = m.d.m; to = max(a.cao, a.dai)/max(b.cao, b.dai)
    if to > .7: raise ValueError(f"{x.ten} to quá so với {lon.ten}. Gọi lại {x.ten} bằng p.dien_vien(..., co={max(.15, .45/to*x.co):.2f})")
    d = m.d; X = d.m.X; truc = (quanh(LEN, m.huong)@(d.P[X.vai_tro['nguc']]-d.P[0]))[:2]; truc = truc/max(np.linalg.norm(truc), 1e-6); ngang = A((-truc[1], truc[0])); k = Tren(m, t, 1e4 if cuoi else het, t < .35); cham = _Cho(a, k); huong_ = lambda v: math.atan2(v[0], -v[1]); di_ = bool(tu or toi) and not cho
    def ung_vien(ten, h, so):      # quanh chỗ người dùng gọi, tìm chỗ bằng phẳng và trống nhất
        q0 = _cho_tren(m, ten); ra = []
        for i in np.linspace(-.3, .3, 13):
            for j in np.linspace(-.3, .3, 9): q = q0+truc*i*b.dai+ngang*j*b.rong; e, _ = cham(q, h); ra.append((e+(abs(i)+abs(j)*.5)*.35*b.dai, len(ra), q))
        return sorted(ra, key=lambda v: v[:2])[:so]
    if not di_: h0 = huong_(truc) if quay is None else None; h0 = h0 if h0 is not None else x._toa(_nguoc(x, m.goc)[0], 0.)[1]+math.radians(quay); diem, _, A_ = ung_vien(cho or 'bụng', h0, 1)[0]; B_ = A_
    else:
        v = _cho_tren(m, toi or 'ngực')-_cho_tren(m, tu or 'chân'); h0 = huong_(truc if v@truc >= 0 else -truc); tot = None
        doi_ = sorted(((e1+e2-2.6*min(l, .5*b.dai), i_, j_, p, q) for i_, (e1, _, p) in enumerate(ung_vien(tu or 'chân', h0, 45)) for j_, (e2, _, q) in enumerate(ung_vien(toi or 'ngực', h0, 45)) for l in (float(np.linalg.norm(q-p)),) if l > .12*b.dai and (q-p)@v > .7*l*np.linalg.norm(v)), key=lambda w: w[:3])
        for e, _, _, p, q in doi_[:160]:      # quãng dài mà suốt đường không vướng ai
            h = huong_(q-p); e = e+sum(cham(p+(q-p)*u, h)[0] for u in (0, .2, .4, .6, .8, 1))*.5
            if tot is None or e < tot[0]: tot = (e, p, q, h)
        if tot is None: raise ValueError(f"trên mình {lon.ten} không đủ chỗ cho {x.ten} đi từ {tu or 'chân'} tới {toi or 'ngực'}: cho đứng yên bằng cho='bụng' hoặc thu nhỏ co=")
        _, A_, B_, h0 = tot
    def duong(a_, b_):
        """Đi vòng quanh những con đang nằm: các chỗ rẽ từ a_ tới b_."""
        C = k.cao_lo[0]; rong_ = .55*a.rong; ro = lambda p, q: (k.cao(np.concatenate([p+(q-p)*w[:, None]+e for w in (np.linspace(0, 1, max(3, int(np.linalg.norm(q-p)/.06))),) for e in (A((0, 0)), A((rong_, 0)), A((-rong_, 0)), A((0, rong_)), A((0, -rong_)))]), None) <= k.san+.01).mean() > .985
        if ro(a_, b_): return [b_]
        vong = [C+(k.cao_lo[1]+.3*a.dai+.08)*A((math.cos(v), math.sin(v))) for v in np.linspace(0, 2*math.pi, 17)[:-1]]; nut = [a_, *vong, b_]; n = len(nut); xa = np.full(n, 1e9); tu_ = [-1]*n; xa[0] = 0; con = set(range(n))
        while con:      # đường ngắn nhất qua các điểm trên vòng tròn quanh cụm
            i = min(con, key=lambda v: xa[v]); con.discard(i)
            for j in con:
                l = xa[i]+np.linalg.norm(nut[j]-nut[i])
                if l < xa[j] and ro(nut[i], nut[j]): xa[j], tu_[j] = l, i
        if tu_[-1] < 0: return [b_]
        ra, j = [], n-1
        while j > 0: ra.append(nut[j]); j = tu_[j]
        return ra[::-1]
    def cho_dat(q, h_, gan=None):      # chỗ đất trống gần nhất để lấy đà, để đáp; đường bay không vắt qua đầu ai
        z0 = float(k.cao(q[None], None)[0]); tot = None
        for g in range(-180, 180, 15):
            v = quanh(LEN, math.radians(g))[:2, :2]@-truc; hv = huong_(v if gan is None else -v); be = A((-v[1], v[0]))*.5*a.rong
            for l in np.arange(.2, 4., .08):
                p = q+v*l
                if not (cham.trong(p, huong_(-v)) and cham.trong(p, huong_(v))): continue
                w = np.linspace(.08, .95, 24); ben = np.concatenate([q+v*l*w[:, None]+e for e in (0, be, -be)]); cao = max(0., float((k.cao(ben, None)-(z0*(1-np.tile(w, 3))+k.san*np.tile(w, 3))).max())-.15*a.cao); e = l+4*cao+(.25*min(1.5, cham(q, hv)[0])+.5*abs(math.remainder(hv-h_, 2*math.pi))/math.pi)+(.25*np.linalg.norm(p-gan) if gan is not None else 0)
                if tot is None or e < tot[0]: tot = (e, p, v)
                break
        return tot[1:] if tot else (q-truc*3, -truc)
    x.tren = [*x.tren, k]; q0, n0 = _nguoc(x, A((*A_, 0.))); q1, n1 = _nguoc(x, A((*B_, 0.))); doi = lambda g, q: math.degrees(g-x._toa(q, 0.)[1]); len0 = t if k.san_sang else t+LEN_
    if k.san_sang: x.s0, x.lan = q0, n0; x.huong0 = math.radians(doi(h0, q0))
    else:
        luc = lambda v: A(x._toa(x.s0+x._s(v), x._lan(v))[0], float)[:2]; g0, v = cho_dat(A_, h0, luc(t)); s_, n_ = _nguoc(x, A((*g0, 0.))); ray = duong(luc(t), g0); xa = np.linalg.norm(np.diff([luc(t), *ray], axis=0), axis=1); het_ = max(.3, t-.12); dai_ = max(.8, min(5., xa.sum()/1.1)); luc_ = max(0., het_-dai_); moc = luc_+(het_-luc_)*np.r_[0, np.cumsum(xa)]/max(xa.sum(), 1e-6)
        for p, a0, b0 in zip(ray, moc, moc[1:]):
            if b0-a0 > .02: q_, l_ = _nguoc(x, A((*p, 0.))); x.di(a0, s=q_, ngang=l_, den=b0)
        x.quay(max(0., t-.4), goc=doi(huong_(-v), s_), trong=.35); x.di(t, s=q0, ngang=n0, den=t+LEN_); x.quay(t+LEN_*.6, goc=doi(h0, q0), trong=.4); k.nhay.append((g0, A_))
    h1 = h0
    if di_:      # thong thả tới nơi; dư giờ mà chỗ đủ rộng để quay mình thì đi qua đi lại, không thì đứng lại ngó nghiêng
        a0, b0 = len0+.25, (het if cuoi else het-LEN_)-.3; l = float(np.linalg.norm(B_-A_)); di1 = max(.7, l/(.55*max(a.dai, .7*a.cao))); rong_ = l > .3*b.dai and max(cham(q, h0+math.radians(g))[0] for q in (A_, B_) for g in (45, 90, 135)) < .8; so = int(np.clip((b0-a0+.5)/(di1+.5), 1, 5)) if rong_ else 1; nhip = (b0-a0+.5)/so if rong_ else min(b0-a0+.5, 2.2*di1+.5)
        for i in range(so):
            c0 = a0+i*nhip; q_, n__ = (q1, n1) if i % 2 == 0 else (q0, n0); x.di(c0, s=q_, ngang=n__, den=c0+nhip-.5)
            if i+1 < so: x.quay(c0+nhip-.5, goc=doi(h0+(math.pi if i % 2 == 0 else 0), q_), trong=.45)
        if so % 2 == 0: B_, h1 = A_, h0+math.pi
    if not cuoi: g1, v = cho_dat(B_, h1); s_, n_ = _nguoc(x, A((*g1, 0.))); x.quay(het-LEN_-.25, goc=doi(huong_(v), s_), trong=.35); x.di(het-LEN_, s=s_, ngang=n_, den=het); k.nhay.append((B_, g1))
    x._kq = None; x._cho = (None,); return round(het, 3)


def nam_tren(x, t, lon, cho='bụng', dang=None, den=None, mat='ngu', day='êm'):
    """Con nhỏ x nhảy lên mình con lớn đang nằm rồi nằm xuống đó, lên xuống theo nhịp thở; tới den thì đứng dậy, nhảy xuống. Trả về giây xong."""
    from dong_tac import chuan
    t = float(t); cuoi = den is None or float(den) >= x.p.giay-.05; het = x.p.giay if den is None else float(den); san = t < .35; phan = ten_phan(cho); giat = chuan(day) in ('giat minh', 'nhanh'); ra = .55 if giat else 1.; dg = ten_dang(dang) if isinstance(dang, str) and dang not in DANG_NAM.values() else dang; dg = dg or ('sap' if x.X.kieu == 'bon_chan' else 'ngua')
    can = (0 if san else LEN_+1.3)+1+(0 if cuoi else ra+LEN_+.15)
    if het-t < can: raise ValueError(f'nam_tren lần này cần ít nhất {can:.1f} giây (nhảy lên, nằm, đứng dậy, nhảy xuống), đang có {het-t:.1f}')
    di_tren(x, t, lon, den, cho={'dui': 'chân', 'chan': 'chân'}.get(phan, phan_ten(phan))); nm = next(m for m in lon.tua if m.t0 <= t+.05 and m.t1 >= het-.05); cum = nm.cum; t0 = t if san else t+LEN_+1.3; P, h, _, _ = x._vi_tri(t0); Z = quanh(LEN, nm.huong)
    cum2 = getattr(nm, 'cum2', cum); d = len_minh(_mau(x), nm.d, phan, dg, cum2.ds, (A(P, float)-nm.goc)@Z if not san else None, None if san else h-math.pi/2-nm.huong); cum2 = nm.cum2 = Cum([*cum2.ds, d], 'goi_dau'); i = len(cum2.ds)-1; n = Nam(cum2, i, t0, 1e4 if cuoi else het-LEN_-.15-ra, nm.goc, nm.huong, san, ra); x.tua = [*x.tua, n]; x.cat.append((t0-VAO, het, True))
    if mat: x.cam_xuc(max(0., t0-.2), mat, .8)
    if not cuoi and (mat or giat): x.cam_xuc(n.t1-(.12 if giat else 0), 'ngac_nhien' if giat else 'vui', .12 if giat else .5)
    x._kq = None; x._cho = (None,); return round(het, 3)


def _em(v, n=3):
    w = np.hanning(2*n+3)[1:-1]; w /= w.sum(); return np.convolve(np.pad(v, n, mode='edge'), w, 'valid')


def _dinh(v, n=2):
    """Lớn nhất trong 2n+1 khung quanh mỗi khung rồi làm êm: không thấp hơn v."""
    q = np.pad(v, n, mode='edge'); return _em(np.max([q[i:len(q)-2*n+i] for i in range(2*n+1)], 0), n)


def mat_da(x, pos, h, T):
    """Đặt thân con nhỏ theo mặt da dưới các chân; lúc nhảy thì theo đường cong. Trả (pos, độ dốc dọc thân theo khung)."""
    doc = np.zeros(len(T)); X = x.X; ch = [c for c in X.chi.values() if c.loai == 'chan']; L = X.L*x.co; x._bay_tren = []
    for k in x.tren:
        u = k.tren(T); g = np.flatnonzero(u > 0)
        if not len(g): continue
        Z = quanh(LEN, h[g]); cao = []; y = []
        for c in ch: p = nhan(Z, np.broadcast_to(X.D[c.ban]*(1, 1, 0)*x.co, (len(g), 3))); cao.append(k.cao(pos[g, :2]+p[:, :2], T[g])); y.append(X.D[c.ban][1]*x.co)
        C, y = A(cao), A(y); C = np.maximum(C, C.max(0)-.35*L); pos[g, 2] = _em(C.mean(0))
        if np.ptp(y) > .1*L: tr, sau = C[y < y.mean()].mean(0), C[y > y.mean()].mean(0); doc[g] = _em(np.degrees(np.arctan2(tr-sau, np.ptp(y))))
        for so, v in enumerate(k.bay(T)):
            i = np.flatnonzero(v >= 0)
            if not len(i): continue
            a, b = max(i[0]-1, 0), min(i[-1]+1, len(T)-1); w = v[i]; z0, z1 = pos[a, 2], pos[b, 2]; be = z0+(z1-z0)*w; can = np.max([k.cao(pos[i, :2]+e, None) for e in A(((0, 0), (.2, 0), (-.2, 0), (0, .2), (0, -.2)))*L], 0)+.04*L; s_ = np.maximum(4*w*(1-w), .05); g_ = (w > .12) & (w < .88); cao_ = max(.25*L, float(((can-be)[g_]/s_[g_]).max()) if g_.any() else 0.); pos[i, 2] = be+min(cao_, 1.6*L+abs(z1-z0))*4*w*(1-w); doc[i] = (1 if z1 > z0 else -1)*16*np.cos(math.pi*w)*np.sin(math.pi*w)**.5+doc[a]*(1-w)+doc[b]*w; x._bay_tren.append((a, b))
    return pos, np.clip(doc, -32, 32)


def cao_chan(x, pos, T, goc):
    """Thay hàm đo đất dưới từng bàn chân: trên mình con khác thì là mặt da con đó, đang nhảy thì co chân."""
    L = X_L = x.X.L*x.co
    def do(P):
        ra = goc(P)
        for k in x.tren:
            u = k.tren(T); ra = ra*(1-u)+np.clip(k.cao(P[:, :2], T)-pos[:, 2], -.5*L, .5*L)*u
            for v in k.bay(T): ra = np.where(v >= 0, .2*L*np.sin(math.pi*np.clip(v, 0, 1)), ra)
        return ra
    return do


def sua_chan(x, kq):
    """Sau khi giải: đo da bàn chân, da thân con nhỏ với mặt da con dưới, ghi phần phải nhấc thêm hay hạ xuống cho lượt giải sau. Trả True nếu cần giải lại."""
    m = _mau(x); X = x.X; R, pos, T, Z = kq['R'], kq['pos'], kq['T'], quanh(LEN, kq['h']); n = len(T); bu = x._bu_tren; lan = bu.get('lan', 0); u = np.max([k.tren(T) for k in x.tren], 0)*(san_san(x, T) < .01); g = np.flatnonzero(u > 0); xau = 0.
    if lan >= 4 or not len(g): return False
    def ho(chon):      # (khung,) khoảng hở nhỏ nhất theo phương đứng của một nhóm điểm da
        q = np.flatnonzero(chon); ra = np.empty(len(g)); M = R.G[g]*x.co; D = R.P[g]*x.co-np.einsum('tnij,nj->tni', R.G[g], X.D)*x.co; J, W, h1 = m.J[q], m.W[q], m.P0[q]
        for t, i in enumerate(g):
            P = sum(W[:, a:a+1]*(np.einsum('nij,nj->ni', M[t, J[:, a]], h1)+D[t, J[:, a]]) for a in range(4))@Z[i].T+pos[i]; c = np.max([k.cao(P[:, :2], np.full(len(P), T[i])) for k in x.tren if k.tren(T[i:i+1])[0]], 0); ra[t] = (P[:, 2]-c).min()
        return ra
    for c in X.chi.values():
        if c.loai != 'chan': continue
        h = ho(np.isin(m.nang, m.con[c.ban])); dat_ = kq['dat'][c.ten][2][g] > .6; sua = np.where(dat_ | (h < 0), -h, 0.); xau = max(xau, float(abs(sua).max())); v = bu.setdefault(c.ten, np.zeros(n)); v[g] = np.clip(v[g]+_em(sua, 1), -.5*X.L*x.co, .5*X.L*x.co)
    ban = np.isin(m.nang, sum((m.con[c.ban] for c in X.chi.values() if c.loai == 'chan'), [])); la_duoi = np.isin(m.nang, X.chuoi.get('duoi', [])); h = ho(~ban & ~la_duoi & ((np.arange(len(ban)) % 2 == 0) | m.dau)); sua = np.maximum(-h+.002, 0); xau = max(xau, float(sua.max())); v = bu.setdefault('than', np.zeros(n)); v[g] = np.minimum(v[g]+_dinh(sua, 3), .6*m.cao)
    if la_duoi.any(): h = ho(la_duoi); dai = max(.05, float(np.ptp(m.P0[la_duoi], 0).max())*x.co); sua = np.degrees(np.maximum(-h+.002, 0)/dai*1.5); v = bu.setdefault('duoi', np.zeros(n)); v[g] = np.minimum(v[g]+_dinh(sua, 3), 95); xau = max(xau, float(-h.min()))
    bu['lan'] = lan+1; return xau > .003


def nang_duoi(x, R):
    """Đuôi chạm mình con dưới thì cong lên."""
    a = x._bu_tren.get('duoi'); ds = x.X.chuoi.get('duoi', [])
    if a is None or not ds or not a.any(): return
    X = x.X; q = [(i, T_(R.G[:, X.cha[i]])@R.G[:, i]) for i in ds]
    for k, (i, g) in enumerate(q): R.dat(i, quanh(A((1., 0, 0)), np.radians(a))@R.G[:, i] if k == 0 else R.G[:, X.cha[i]]@g)
