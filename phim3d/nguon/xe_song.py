"""Gia đình xe biết nói: 6 xe nguyên bản. Mắt = đèn pha, miệng = cản trước có hàm bản lề.

    from xe_song import XE, dung
    goc = dung('bac_buyt', col); goc['ham'] = .6; goc.update_tag()

Hướng tới -Y, mét. Thuộc tính trên gốc (keyframe được, driver tự nối):
  quang_duong mét (+ = tiến)   lai rad (+ = rẽ về +X, tức bên TRÁI xe)   nhun m
  nghieng rad (+ = ngả về +X)  chui rad (+ = chúi mũi)
  ham 0..1  cuoi -1..1  tron 0..1  nham_mat 0..1  may -1..1  nhin_x (+ = +X)  nhin_z  sang 0..1
  ben_ut có thêm 'ben' 0..1 (nâng thùng).
'<ten>_GHE' (con của thân) = chỗ đặt nhân vật; ['co'] = tỉ lệ nên dùng (1 = đế rộng 1.6 m).
  Đặt GHE cho xe mới: đầu thú vươn tới 2..3 m x co về trước GHE, cằm thấp hơn đáy .25 m x co, thân tựa từ 0 đến 1.5 m x co phía sau.
nhun, nghieng, chui, lai nhân hệ số riêng từng xe (Xe(nh, chui_, ngh, lai)); thân tự nhấc khi gầm hoặc cản sắp chạm đất.
"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter, map_coordinates

pi = math.pi
A = lambda *a: np.array(a, float)

# ───────────────────────── SDF (mọi hàm nhận mảng broadcast) ─────────────────────────
def smin(a, b, k):
    if k >= .05:      # chỗ nối lớn: độ cong cũng liền, vệt sáng đi qua không gãy
        k = k * 1.5; h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * h * k / 6
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def hop3(x, y, z, c, h, r):
    q = [np.abs(v - m) - (s - r) for v, m, s in zip((x, y, z), c, h)]
    ngoai = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q))
    return ngoai + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
def hop2(u, v, cu, cv, hu, hv, r):
    a, b = np.abs(u - cu) - (hu - r), np.abs(v - cv) - (hv - r)
    return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r
def elip(x, y, z, c, r):
    p = [(v - m) / s for v, m, s in zip((x, y, z), c, r)]
    k0 = np.sqrt(sum(v * v for v in p))
    k1 = np.sqrt(sum((v / s) ** 2 for v, s in zip(p, r)))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def tru_x(y, z, cy, cz, r): return np.sqrt((y - cy) ** 2 + (z - cz) ** 2) - r
def bo_goc(P, r):
    """Bo các góc đa giác. r: số hoặc danh sách."""
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(r, n); ra = []
    for i in range(n):
        p, a, b = P[i], P[i - 1], P[(i + 1) % n]
        la, lb = np.linalg.norm(a - p), np.linalg.norm(b - p)
        d = min(r[i], la * .49, lb * .49)
        if d < 1e-4: ra.append(p); continue
        pa, pb = p + (a - p) / la * d, p + (b - p) / lb * d
        for t in np.linspace(0, 1, int(np.clip(d / .012, 7, 28))): ra.append((1 - t) ** 2 * pa + 2 * t * (1 - t) * p + t * t * pb)
    return np.array(ra)
_BANG = {}
def da_giac(P, r=0, o=.006, le=.3):
    """SDF đa giác 2D bo góc, tính sẵn thành bảng rồi nội suy (dò tia gọi hàm này hàng chục nghìn lần)."""
    khoa = str((P, r, o, le))
    if khoa in _BANG: return _BANG[khoa]
    P = bo_goc(P, r); g = _da_giac(P); lo, hi = P.min(0) - le, P.max(0) + le; n = np.ceil((hi - lo) / o).astype(int) + 1
    B = g((lo[0] + np.arange(n[0]) * o)[:, None], (lo[1] + np.arange(n[1]) * o)[None, :]); B = gaussian_filter(B, 1.5)
    def f(u, v):
        p, q = (np.asarray(u, float) - lo[0]) / o, (np.asarray(v, float) - lo[1]) / o
        p, q = np.broadcast_arrays(p, q); a, b = np.clip(p, 0, n[0] - 1.001), np.clip(q, 0, n[1] - 1.001)
        d = map_coordinates(B, [a.ravel(), b.ravel()], order=3, prefilter=False, mode='nearest').reshape(a.shape)      # nội suy bậc ba: độ cong liền, vệt sáng trên sơn không gợn theo ô bảng
        xa = np.hypot(p - a, q - b) * o
        return np.where(xa > .01, np.maximum(xa + le, d), d)
    _BANG[khoa] = f; return f
def _da_giac(P):
    def f(u, v):
        d, s = None, None
        for i in range(len(P)):
            a, b = P[i], P[i - 1]
            e = b - a; wu, wv = u - a[0], v - a[1]
            t = np.clip((wu * e[0] + wv * e[1]) / max(e @ e, 1e-12), 0, 1)
            dd = (wu - e[0] * t) ** 2 + (wv - e[1] * t) ** 2
            c1, c2, c3 = v >= a[1], v < b[1], e[0] * wv > e[1] * wu
            lat = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
            d = dd if d is None else np.minimum(d, dd)
            s = lat if s is None else s ^ lat
        return np.where(s, -1, 1) * np.sqrt(d)
    return f

def luoi_sdf(f, ax, vx, k=10):
    """Tính SDF trên lưới, chỉ tính kỹ các khối k³ gần mặt; khối ở xa lấy giá trị tâm (chỉ cần đúng dấu)."""
    o = lambda x, y, z: (x[:, None, None], y[None, :, None], z[None, None, :])
    cat = [[a[i:i + k] for i in range(0, len(a), k)] for a in ax]
    tam = [np.array([(c[0] + c[-1]) / 2 for c in C], 'f4') for C in cat]; n = [len(a) for a in ax]
    T = np.broadcast_to(f(*o(*tam)), [len(c) for c in tam]); V = np.empty(n, 'f4'); gan = np.abs(T) < vx * k * 1.35 + .02
    for i, X_ in enumerate(cat[0]):
        for j, Y_ in enumerate(cat[1]):
            c = gan[i, j]; w = slice(i * k, i * k + len(X_)), slice(j * k, j * k + len(Y_))
            V[w] = np.repeat(T[i, j], [len(q) for q in cat[2]])
            m = np.flatnonzero(c)
            if len(m):          # gộp các khối gần mặt trên cùng cột thành một dải
                a, b = m[0] * k, min((m[-1] + 1) * k, n[2])
                V[(*w, slice(a, b))] = f(*o(X_, Y_, ax[2][a:b]))
    return V

def tia(f, o, huong, xa=9., buoc=110):
    """Dò tia tới mặt f. o: Nx3. Tia trượt: dừng ở chỗ gần mặt nhất."""
    o = np.asarray(o, float); h = np.asarray(huong, float)
    t = np.zeros(len(o)); tot = np.full(len(o), 9e9); tt = t.copy()
    for _ in range(buoc):
        p = o + t[:, None] * h
        d = f(p[:, 0], p[:, 1], p[:, 2])
        m = d < tot - 1e-5
        tot = np.where(m, d, tot); tt = np.where(m, t, tt)
        t2 = np.minimum(t + np.where(np.abs(d) < 5e-4, 0, d * .85), xa)
        if np.abs(t2 - t).max() < 1e-6: break
        t = t2
    return o + tt[:, None] * h

# ───────────────────────── Hình cơ bản: trả (đỉnh, mặt) ─────────────────────────
def luoi_vong(V, kin_u=False, nap=(False, False)):
    """V: (nu, nv, 3), v luôn khép vòng."""
    nu, nv = V.shape[:2]; v = V.reshape(-1, 3); m = []
    for i in range(nu if kin_u else nu - 1):
        a, b = i * nv, ((i + 1) % nu) * nv
        for j in range(nv):
            k = (j + 1) % nv
            m.append((a + j, a + k, b + k, b + j))
    if nap[0]: m.append(tuple(range(nv))[::-1])
    if nap[1]: m.append(tuple(range((nu - 1) * nv, nu * nv)))
    return v, m
def tien(P, n=32, truc='x'):
    """Tiện tròn: P = [(bán kính, dọc trục)]."""
    P = np.asarray(P, float); a = np.linspace(0, 2 * pi, n, endpoint=False)
    r, t = P[:, 0, None], P[:, 1, None] * np.ones(n)
    V = np.stack([t, r * np.cos(a), r * np.sin(a)], -1)
    if truc == 'y': V = V[..., [2, 0, 1]]
    if truc == 'z': V = V[..., [1, 2, 0]]
    v, m = luoi_vong(V, nap=(P[0, 0] > 1e-6, P[-1, 0] > 1e-6))
    return v, [f[::-1] for f in m]
def quet(P, td, len_=(0, 0, 1), kin=False, bo=None):
    """Quét tiết diện td (Nx2: ngang, đứng) dọc đường P; bo = bán kính bo tròn hai đầu."""
    P = np.asarray(P, float); td = np.asarray(td, float); n = len(P)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not kin: T[0], T[-1] = P[1] - P[0], P[-1] - P[-2]
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    U = np.zeros_like(P); u = A(*len_)
    for i in range(n):
        w = (A(*len_) if len_ != (0, 0, 0) else u); w = w - T[i] * (w @ T[i])
        if np.linalg.norm(w) < .15: w = u - T[i] * (u @ T[i])
        u = w / (np.linalg.norm(w) + 1e-12); U[i] = u
    S = np.cross(T, U); tl = np.ones(n)
    if bo and not kin:
        nb = 6 if bo > .03 else 3; w_ = np.linspace(.12, pi / 2 * .88, nb); g, q = 1 - np.cos(w_), np.sin(w_)      # đầu bo tròn hẳn, không nhọn như bút chì
        P = np.vstack([P[0] - T[0] * bo * (1 - g)[:, None], P, P[-1] + T[-1] * bo * (1 - g)[::-1, None]])
        S = np.vstack([np.repeat(S[:1], nb, 0), S, np.repeat(S[-1:], nb, 0)])
        U = np.vstack([np.repeat(U[:1], nb, 0), U, np.repeat(U[-1:], nb, 0)])
        tl = np.concatenate([q, tl, q[::-1]])
    V = P[:, None] + tl[:, None, None] * (S[:, None] * td[None, :, :1] + U[:, None] * td[None, :, 1:])
    v, m = luoi_vong(V, kin, (not kin, not kin))
    return v, [f[::-1] for f in m]
def tron_td(r, n=10, r2=None):
    a = np.linspace(0, 2 * pi, n, endpoint=False)
    return np.stack([np.cos(a) * r, np.sin(a) * (r2 or r)], 1)
def vuong_td(a, b, r):
    return bo_goc([(-a, -b), (a, -b), (a, b), (-a, b)], r * 1.4)[::2]
def ong(P, r, kin=False, n=10): return quet(P, tron_td(r, n), (0, 0, 0) if False else (.03, .02, 1), kin, None if kin else r)
def cong(P, n=24):
    """Catmull-Rom qua các điểm."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); ra = []
    k = len(P) - 1
    for t in np.linspace(0, k, n):
        i = min(int(t), k - 1); u = t - i; a, b, c, d = Q[i:i + 4]
        ra.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(ra)
def hop(h, r, c=(0, 0, 0), k=3):
    """Hộp bo cạnh, nửa kích thước h."""
    h = A(*h); r = min(r, h.min() * .999); vs, ms, o = [], [], 0
    s = np.linspace(0, 1, k + 1)
    ax = [np.concatenate([-H + r * s, H - r * s[::-1]]) for H in h]
    for d in range(3):
        a, b = (d + 1) % 3, (d + 2) % 3
        for sg in (-1, 1):
            U, V = np.meshgrid(ax[a], ax[b], indexing='ij'); q = np.zeros((*U.shape, 3))
            q[..., a], q[..., b], q[..., d] = U, V, sg * h[d]
            nu, nv = U.shape; I = np.arange(nu * nv).reshape(nu, nv) + o
            f = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
            ms.append(f if sg > 0 else f[:, ::-1]); vs.append(q.reshape(-1, 3)); o += nu * nv
    q = np.vstack(vs); c0 = np.clip(q, -(h - r), h - r); e = q - c0
    q = c0 + r * e / (np.linalg.norm(e, axis=1)[:, None] + 1e-12)
    _, i, inv = np.unique(np.round(q, 5), axis=0, return_index=True, return_inverse=True)
    return q[i] + A(*c), [tuple(f) for f in inv.ravel()[np.vstack(ms)]]
def cau(r, c=(0, 0, 0), n=24, duoi=0., tren=pi):
    """Cầu/chỏm trục Z; r có thể là 3 bán kính; duoi..tren = góc từ cực trên."""
    r = np.broadcast_to(r, 3); t = np.linspace(duoi, tren, max(4, int(n * (tren - duoi) / pi)))
    v, m = tien([(max(math.sin(k), 1e-7), math.cos(k)) for k in t], n, 'z')
    return v * r + A(*c), [f[::-1] for f in m]
def bien(g, R=None, T=(0, 0, 0)):
    v = np.asarray(g[0], float)
    if R is not None: v = v @ np.array(R).T
    return v + A(*T), g[1]
def quay(x=0, y=0, z=0):
    return np.array((Matrix.Rotation(z, 3, 'Z') @ Matrix.Rotation(y, 3, 'Y') @ Matrix.Rotation(x, 3, 'X')))
def guong_x(g): return np.asarray(g[0]) * A(-1, 1, 1), [tuple(f)[::-1] for f in g[1]]

class Gom:
    """Gom nhiều mảnh thành một mesh nhiều vật liệu."""
    def __init__(s): s.v, s.f, s.i, s.vl, s.o = [], [], [], [], 0
    def them(s, g, vl, doi=False):
        if vl not in s.vl: s.vl.append(vl)
        for q in ([g, guong_x(g)] if doi else [g]):
            s.v.append(np.asarray(q[0])); s.f += [tuple(int(k) + s.o for k in f) for f in q[1]]
            s.i += [s.vl.index(vl)] * len(q[1]); s.o += len(q[0])
    def xong(s, ten, col, cha, goc=(0, 0, 0), sac=40):
        m = mesh(ten, np.vstack(s.v) - A(*goc), s.f, s.vl, s.i)
        if sac: m.set_sharp_from_angle(angle=math.radians(sac))
        return vat_the(ten, m, col, cha)

# ───────────────────────── Vật liệu ─────────────────────────
def _nut(m):
    n, l = m.node_tree.nodes, m.node_tree.links
    def toan(op, a, b=0., c=0.):
        k = n.new('ShaderNodeMath'); k.operation = op
        for i, v in enumerate((a, b, c)):
            if hasattr(v, 'links'): l.new(v, k.inputs[i])
            else: k.inputs[i].default_value = v
        return k.outputs[0]
    def tron(f, a, b, mau=True):
        k = n.new('ShaderNodeMix'); k.data_type = 'RGBA' if mau else 'FLOAT'; o = 6 if mau else 2
        for i, v in ((0, f), (o, a), (o + 1, b)):
            if hasattr(v, 'links'): l.new(v, k.inputs[i])
            else: k.inputs[i].default_value = (*v[:3], 1) if (mau and i) else v
        return k.outputs[2 if mau else 0]
    return n, l, toan, tron
def son_xe(ten, mau, lop, nham=.22):
    """Sơn bóng nhiều lớp; mỗi lớp là một thuộc tính khoảng cách 'd<i>' trên đỉnh nên mép luôn sắc.
    lop: dict(f, mau, nham, kim, bong, vien=(rộng, màu, kim), khe=nửa bề rộng)"""
    m = bpy.data.materials.new(ten); m.use_nodes = True
    n, l, T, X = _nut(m); b = n['Principled BSDF']
    m.diffuse_color = (*mau, 1)
    tc = n.new('ShaderNodeTexCoord').outputs['Object']
    c, r, k, bg = (*mau, 1.), nham, 0., 1.
    cao = None
    for i, L in enumerate(lop):
        a = n.new('ShaderNodeAttribute'); a.attribute_name = f'd{i}'; d = a.outputs['Fac']
        if 'khe' in L:
            t = T('LESS_THAN', T('ABSOLUTE', d), L['khe'])
            c = X(t, c, L.get('mau', (.012, .012, .014))); r = X(t, r, L.get('nham', .6), False)
            k = X(t, k, L.get('kim', 0.), False); bg = X(t, bg, L.get('bong', 0.), False)
            continue
        if 'vien' in L:
            w, vm, vk = L['vien']; t = T('LESS_THAN', d, w)
            c = X(t, c, vm); r = X(t, r, .14 if vk else .5, False); k = X(t, k, vk, False); bg = X(t, bg, 0., False)
            q = T('MULTIPLY', T('SUBTRACT', 1., T('ABSOLUTE', T('DIVIDE', T('SUBTRACT', d, w / 2), w / 2))), 1.)
            q = T('SQRT', T('MAXIMUM', q, 0.)); cao = q if cao is None else T('ADD', cao, q)
        t = T('LESS_THAN', d, 0.)
        lm = L['mau']
        if L.get('kinh'):
            z = n.new('ShaderNodeSeparateXYZ'); l.new(tc, z.inputs[0]); z0, z1 = L['kinh'] if isinstance(L['kinh'], tuple) else (0., 3.)
            lm = X(T('MULTIPLY', T('SUBTRACT', z.outputs[2], z0), 1 / (z1 - z0)), tuple(v * .55 for v in lm), tuple(min(1, v * 3.4 + .015) for v in lm))      # kính sẫm ở dưới, sáng dần lên phía trời
        c = X(t, c, lm); r = X(t, r, L.get('nham', nham), False)
        k = X(t, k, L.get('kim', 0.), False); bg = X(t, bg, L.get('bong', 1.), False)
    l.new(c, b.inputs['Base Color']); l.new(r, b.inputs['Roughness'])
    for v, ten_ in ((k, 'Metallic'), (bg, 'Coat Weight')):
        if hasattr(v, 'links'): l.new(v, b.inputs[ten_])
        else: b.inputs[ten_].default_value = v
    b.inputs['Coat Roughness'].default_value = .06
    if cao is not None:
        bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .012
        l.new(cao, bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m
def vl_mat(ten, mong):
    """Nhãn cầu-đèn pha: con ngươi, mống phát sáng, lòng trắng phẳng."""
    m = bpy.data.materials.new(ten); m.use_nodes = True
    n, l, T, X = _nut(m); b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord').outputs['Object']
    vm = n.new('ShaderNodeVectorMath'); vm.operation = 'NORMALIZE'; l.new(tc, vm.inputs[0])
    s = n.new('ShaderNodeSeparateXYZ'); l.new(vm.outputs[0], s.inputs[0])
    g = T('ARCCOSINE', T('MULTIPLY', s.outputs[1], -1.))
    cao = T('MULTIPLY_ADD', s.outputs[2], .5, .5)      # 0 ở đáy mắt, 1 ở đỉnh
    trang = X(T('MULTIPLY_ADD', cao, 1.9, -.95), (.95, .94, .91), (.60, .66, .76))      # lòng trắng ngả bóng mí ở trên
    sg = tuple(min(1, v * 2.1 + .16) for v in mong); dam = tuple(v * .30 for v in mong); vua = tuple(v * .62 for v in mong)
    ir = X(T('MULTIPLY_ADD', cao, -2.6, 1.85), vua, sg)      # mống sẫm ở trên, sáng như có nắng rọi qua ở dưới
    ir = X(T('DIVIDE', T('SUBTRACT', g, .60), .16), ir, dam)      # viền mống sẫm dần ra ngoài
    ir = X(T('MULTIPLY', T('DIVIDE', T('SUBTRACT', .50, g), .12), .6), ir, dam)      # sát con ngươi sẫm lại: thấy sâu
    c = X(T('LESS_THAN', g, .80), trang, tuple(v * .10 for v in mong))
    c = X(T('LESS_THAN', g, .755), c, ir)
    c = X(T('LESS_THAN', g, .39), c, (.003, .003, .005))
    l.new(c, b.inputs['Base Color']); l.new(c, b.inputs['Emission Color'])
    e = X(T('LESS_THAN', g, .755), .16, .45, False); e = X(T('LESS_THAN', g, .39), e, 0., False)
    sang = n.new('ShaderNodeValue'); sang.name = 'SANG'; sang.outputs[0].default_value = .5
    l.new(T('MULTIPLY', e, sang.outputs[0]), b.inputs['Emission Strength'])
    b.inputs['Roughness'].default_value = .10; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02
    return m
def vl_den(ten, mau, manh):
    m = bpy.data.materials.new(ten); m.use_nodes = True
    n, l, T, X = _nut(m); b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*mau, 1); b.inputs['Emission Color'].default_value = (*mau, 1)
    b.inputs['Roughness'].default_value = .1; b.inputs['Coat Weight'].default_value = 1
    s = n.new('ShaderNodeValue'); s.name = 'SANG'; s.outputs[0].default_value = .5
    l.new(T('MULTIPLY', s.outputs[0], manh), b.inputs['Emission Strength'])
    m.diffuse_color = (*mau, 1)
    return m
def vl_kinh(ten, mau=(.75, .85, .9)):
    m = bpy.data.materials.new(ten); m.use_nodes = True
    n, l, T, X = _nut(m); n.remove(n['Principled BSDF'])
    fr = n.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.5
    a, g, x = n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeBsdfGlossy'), n.new('ShaderNodeMixShader')
    a.inputs[0].default_value = (*mau, 1); g.inputs['Roughness'].default_value = .03
    l.new(T('MINIMUM', 1., T('ADD', fr.outputs[0], .04)), x.inputs[0]); l.new(a.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2])
    l.new(x.outputs[0], n['Material Output'].inputs[0])
    return m

# ───────────────────────── Khung chung của một xe ─────────────────────────
THUOC_TINH = dict(  # tên: (mặc định, min, max, mô tả)
    quang_duong=(0., -1e5, 1e5, 'mét đã đi, + = tiến'), lai=(0., -.55, .55, 'góc lái rad, + = về +X (trái xe)'),
    nhun=(0., -.12, .15, 'nhún thân, m'), nghieng=(0., -.2, .2, 'nghiêng thân rad, + = về +X'),
    chui=(0., -.12, .12, 'chúi mũi rad'), ham=(0., 0., 1., 'há hàm'), cuoi=(.5, -1., 1., 'buồn..cười'),
    tron=(0., 0., 1., 'miệng tròn O/U'), nham_mat=(0., 0., 1., 'chớp mắt'), may=(.1, -1., 1., 'mày giận..ngạc nhiên'),
    nhin_x=(0., -1., 1., 'nhìn ngang, + = +X'), nhin_z=(0., -1., 1., 'nhìn dọc'), sang=(.5, 0., 1., 'độ sáng đèn; >.5 bật đèn rọi'))

KHOANG = False  # len_xe.py bật khi dựng bản khoét rỗng buồng lái (khoang_xe.py) cho người ngồi vào; bình thường xe cũ giữ nguyên từng đỉnh
TUY = None      # tu_tao_nv.py đặt khi dựng xe tự tạo: ma, vl, son, lop, vien, mat, chu, ria, rau, banh; None là xe có sẵn

def ma_xe(c): return tuple(.80 * v for v in c)      # vùng quanh miệng: cùng màu thân, sậm hơn một chút để mắt vẫn là chỗ nổi nhất mà má không xỉn nâu

def chia_mep(f, v, m, lop, vx, vong=5):
    """Chẻ thêm cạnh ở chỗ lưới đã giảm không theo kịp: mặt còn cong, hoặc mép lớp sơn, khe cửa đi cong giữa hai đỉnh. Cạnh chung chẻ cùng một điểm nên không hở."""
    def ve_mat(p):
        e = vx * .3; F = f(*p.T); G = np.stack([f(*(p + d).T) - f(*(p - d).T) for d in np.eye(3) * e], 1) / (2 * e); return p - np.clip(F / np.maximum((G * G).sum(1), .25), -.5 * vx, .5 * vx)[:, None] * G
    gt = lambda L, p: np.broadcast_to(L['f'](*p.T), len(p)).astype(float); D = [gt(L, v) for L in lop]
    for _ in range(vong):
        E = np.sort(np.concatenate([m[:, [0, 1]], m[:, [1, 2]], m[:, [2, 0]]]), 1); u, inv = np.unique(E[:, 0].astype('i8') * len(v) + E[:, 1], return_inverse=True); a, b = u // len(v), u % len(v)
        L_ = np.linalg.norm(v[a] - v[b], axis=1); giua = (v[a] + v[b]) / 2; p = ve_mat(giua); can = (np.linalg.norm(p - giua, axis=1) > .11 * vx) & (L_ > 1.1 * vx); Dm = [gt(L, p) for L in lop]
        for L, d, dm in zip(lop, D, Dm):
            kh = 'khe' in L; x, y = d[a], d[b]; muc = (-L['khe'], L['khe']) if 'khe' in L else (0., L['vien'][0]) if 'vien' in L else (0.,); lin = (x + y) / 2
            for k in muc: can |= (np.minimum(np.abs(dm - k), np.abs(lin - k)) < .6 * L_) & (np.abs(dm - lin) > (.085 if kh else .11) * vx) & (L_ > (.33 if kh else .48) * L.get('tho_hon', 1.) * vx)
        if not can.any(): break
        so = np.full(len(u), -1); so[can] = len(v) + np.arange(can.sum()); v = np.concatenate([v, p[can]]); D = [np.r_[d, dm[can]] for d, dm in zip(D, Dm)]
        g = so[inv].reshape(3, -1).T; c = g >= 0; n = c.sum(1); ra = [m[n == 0]]
        q = n == 3; A_, B_, C_ = m[q].T; x, y, z = g[q].T; ra += [np.stack(k, 1) for k in ((A_, x, z), (x, B_, y), (z, y, C_), (x, y, z))]
        for i in range(3):      # xoay để cạnh chẻ đứng đầu
            j, k = (i + 1) % 3, (i + 2) % 3
            q = (n == 1) & c[:, i]; P, Q, R = m[q, i], m[q, j], m[q, k]; x = g[q, i]; ra += [np.stack((P, x, R), 1), np.stack((x, Q, R), 1)]
            q = (n == 2) & ~c[:, k]; P, Q, R = m[q, i], m[q, j], m[q, k]; x, y = g[q, i], g[q, j]; ra += [np.stack((x, Q, y), 1), np.stack((P, x, y), 1), np.stack((P, y, R), 1)]
        m = np.concatenate(ra)
    return v, m
def vom(r, x0, x1, n=8):
    """Các điểm tiện cho một vòm tròn từ bán kính r ở x0 tới tâm ở x1."""
    return [(max(r * math.cos(a), 1e-4), x0 + (x1 - x0) * math.sin(a)) for a in np.linspace(0, pi / 2, n)]
GAI = dict(lo=(24, .070, 'khoi'), tai=(20, .095, 'khoi'), sao=(34, .050, 'khoi'), nan=(40, .038, 'vat'), quat=(32, .050, 'vat'), day=(3, .040, 'vong'), tron=(3, .030, 'vong'), hoa=(18, .080, 'khoi'))      # mâm nào đi với lốp nấy: (số khối gai, sâu rãnh, kiểu gai)
def lop_min(r, w, rm, so=28, sau=.055, kieu='khoi'):
    """Lốp có gai thật: hông phồng có gờ nổi, vai bo, ba rãnh dọc. kieu: khoi khối gai so le, vat gai vát hình chữ V, vong chỉ có rãnh dọc."""
    h = w / 2; d = r - rm
    hong = [(rm * .99, .80), (rm * 1.03, .93), (rm + d * .22, .985), (rm + d * .30, .985), (rm + d * .36, 1.03), (rm + d * .44, 1.03), (rm + d * .50, .985), (rm + d * .68, .975)]
    gai = [(.965, 2), (.86, 2), (.80, 1), (.50, 1), (.45, 0), (.38, 0), (.33, 1), (.05, 1), (.0, 0)]      # (ngang, 2 vai lốp, 1 mặt gai, 0 đáy rãnh) của nửa lốp
    sau_ = min(sau * r, d * .24); P, loai = [(a, -b * h) for a, b in hong], [0] * len(hong)
    for u, g in gai: P.append((r - (0 if g else sau_) - (d * .22 if u > .9 else d * .065 if u > .84 else .012 * r * u * u), -u * h)); loai.append(1 if g else 0)
    P += [(a, -b) for a, b in P[:-1][::-1]]; loai += loai[:-1][::-1]; P = np.array(P); loai = np.array(loai); m = len(P)
    a = ((np.arange(so)[:, None] + np.array([0., .17, .25, .92])) * 2 * pi / so).ravel(); n = len(a); ranh = np.tile([1, 1, 0, 0], so)
    if kieu == 'vong': n = 72 if r > .2 else 40; a = np.arange(n) * 2 * pi / n; ranh = np.zeros(n, int)
    R_ = np.repeat(P[:, 0, None], n, 1); day = r - sau_ * .8
    k = loai > 0; R_[k] = np.where(ranh, np.minimum(R_[k] - sau_ * .5, day), R_[k])      # rãnh ngang
    u = P[:, 1] / h; lech = np.where(k & (((u > -.44) & (u < 0)) | (u > .44)), .5, 0.) if kieu == 'khoi' else np.where(np.abs(u) < .97, 1.1 * np.abs(u), 1.07) if kieu == 'vat' else 0 * u; g = a + lech[:, None] * 2 * pi / so      # bốn dải gai so le
    V = np.stack([np.repeat(P[:, 1, None], n, 1), R_ * np.cos(g), R_ * np.sin(g)], -1); v, f = luoi_vong(V); return v, [k[::-1] for k in f]

class Xe:
    def __init__(s, ten, col, them=None, nh=1., chui_=1., ngh=1., lai=1.):
        s.tuy = TUY or {}; ten = s.tuy.get('ma', ten); s.ten = ten; s.col = bo_suu_tap(ten + '_XE', col)
        g = bpy.data.objects.new(ten + '_GOC', None); s.col.objects.link(g); g.empty_display_size = .5; s.goc = g
        for k, (d, a, b, mo) in {**THUOC_TINH, **(them or {})}.items():
            g[k] = float(d); g.id_properties_ui(k).update(default=d, min=a, max=b, soft_min=a, soft_max=b, description=mo)
        s.tam = .5; s.he = nh, chui_, ngh, lai
        s.than = s.rong('THAN', g, (0, 0, s.tam))
        # nh/chui_/ngh/lai: hệ số riêng từng xe, để hết cỡ nút lốp vẫn không cạ vè (nhún nối ở _san_dat)
        s.dk(s.than, 'rotation_euler', f'a*{chui_:.2f}', 0, a='chui'); s.dk(s.than, 'rotation_euler', f'a*{ngh:.2f}', 1, a='nghieng')
        s.g, s.gh, s.g0 = Gom(), Gom(), Gom()   # chi tiết gắn thân / gắn hàm / gắn gầm
        s.lai_, s.cho_ = [], {}      # tay lái quay được; chỗ ngồi cho diễn viên có tay chân (xem cho_ngoi)
        s.vl = {}; s.den_vl = []; s.lop = []; s.win = None; s.hoc_ = []; s.khung = None; s.vl_gioang = None; s.gong = ('crom', 'don')
    def rong(s, t, cha, vt=(0, 0, 0), co=.15):
        o = vat_the(f'{s.ten}_{t}', None, s.col, cha, vt); o.empty_display_size = co; return o
    def dk(s, o, duong, bt, i=-1, **bien_):
        fc = o.driver_add(duong, i) if i >= 0 else o.driver_add(duong)
        for md in list(fc.modifiers): fc.modifiers.remove(md)
        d = fc.driver; d.type = 'SCRIPTED'
        for k, p in bien_.items():
            v = d.variables.new(); v.name = k; v.type = 'SINGLE_PROP'
            v.targets[0].id = s.goc; v.targets[0].data_path = f'["{p}"]'
        d.expression = bt
    def M(s, k, *a, **kw):
        """Vật liệu theo tên; có bảng dựng sẵn."""
        if k in s.vl: return s.vl[k]
        t = f'{s.ten}_{k}'
        ban = dict(crom=dict(mau=(.88, .87, .85), nham=.20, kim_loai=1), thep=dict(mau=(.50, .50, .51), nham=.32, kim_loai=1),
            cao_su=dict(mau=(.046, .044, .043), nham=.82), nhua=dict(mau=(.035, .036, .04), nham=.45),
            rang=dict(mau=(.95, .93, .87), nham=.22, phu_bong=.6, phat_sang=.34), loi=dict(mau=(.55, .12, .13), nham=.3, phu_bong=.5),
            luoi=dict(mau=(.72, .16, .18), nham=.34, phu_bong=.5, go=.25, ti_le_go=30), hong=dict(mau=(.16, .012, .018), nham=.5),
            gam=dict(mau=(.03, .031, .034), nham=.7, kim_loai=.3, lem=.4), dong=dict(mau=(.96, .58, .10), nham=.28, kim_loai=.7, phu_bong=.4), den_bong=dict(mau=(.035, .036, .040), nham=.18, phu_bong=1))
        if k == 'kinh': m = vl_kinh(t)
        elif k.startswith('den') and k != 'den_bong': m = vl_den(t, *a); s.den_vl.append(m)
        else: kw = kw or ban[k]; m = vat_lieu(t, **({**kw, 'mau': s.tuy['vl'][k]} if k in s.tuy.get('vl', ()) else kw))
        s.vl[k] = m; return m
    # ---- vỏ SDF
    def _ve_mep(s, v, mep, vx):
        v = np.asarray(v, float).copy(); k = np.flatnonzero((np.abs(mep[0](*v.T)) < .62 * vx) & (np.abs(mep[1](*v.T)) < .62 * vx)); e = vx * .25
        for _ in range(4):
            if not len(k): break
            P = v[k]; F = np.stack([g(*P.T) for g in mep], 1); J = np.stack([np.stack([(g(*(P + d).T) - g(*(P - d).T)) / (2 * e) for d in np.eye(3) * e], 1) for g in mep], 1)
            a, b, c = (J[:, 0]**2).sum(1) + 1e-6, (J[:, 0] * J[:, 1]).sum(1), (J[:, 1]**2).sum(1) + 1e-6; D = a * c - b * b; ok = D > .05 * a * c; D = np.where(ok, D, 1.)
            x, y = (c * F[:, 0] - b * F[:, 1]) / D, (a * F[:, 1] - b * F[:, 0]) / D; d = -(x[:, None] * J[:, 0] + y[:, None] * J[:, 1]) * ok[:, None]; v[k] = P + d * np.minimum(1, vx / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]
        return v
    def khoi(s, t, f, lo, hi, vx, cha, vl, lop=(), dinh=None, goc=(0, 0, 0), mep=None, vong=5):
        """mep: (fa, fb) khi f = max(fa, fb): kéo các đỉnh sát giao tuyến về đúng giao tuyến, mép cắt thẳng nét chứ không răng cưa."""
        ax = [np.arange(a - 2 * vx, b + 2.01 * vx, vx, dtype='f4') for a, b in zip(lo, hi)]
        V = luoi_sdf(f, ax, vx)
        v, m, _, _ = marching_cubes(V, 0., spacing=(vx,) * 3, gradient_direction='ascent')
        v = v + A(*[a[0] for a in ax])
        if mep: v = s._ve_mep(v, mep, vx)
        me = mesh(f'{s.ten}_{t}', v, m[:0], [vl])
        me.clear_geometry(); me.from_pydata(v.tolist(), [], m.tolist())
        if dinh and len(v) > dinh:
            o = bpy.data.objects.new('tam', me); bpy.context.scene.collection.objects.link(o)
            d = o.modifiers.new('d', 'DECIMATE'); d.ratio = dinh / len(v)
            bpy.context.view_layer.update()
            m2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            bpy.data.objects.remove(o); bpy.data.meshes.remove(me); me = None; m2.calc_loop_triangles(); tg = np.empty(len(m2.loop_triangles) * 3, 'i4'); m2.loop_triangles.foreach_get('vertices', tg); p = np.empty(len(m2.vertices) * 3, 'f4'); m2.vertices.foreach_get('co', p); bpy.data.meshes.remove(m2); p = p.reshape(-1, 3).astype(float)
        else: p, tg = v, m
        if dinh:
            p, tg = chia_mep(f, p, np.asarray(tg).reshape(-1, 3).astype('i8'), lop, vx, vong); bpy.data.meshes.remove(me) if me else None; me = bpy.data.meshes.new(f'{s.ten}_{t}'); me.from_pydata(p.tolist(), [], tg.tolist())
        if not me.materials: me.materials.append(vl)
        n = len(me.vertices); p = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3).astype(float)
        X_ = [p[:, i] for i in range(3)]; e = vx * .45; N = np.zeros((n, 3))
        for i in range(3):
            a, b = list(X_), list(X_); a[i] = a[i] + e; b[i] = b[i] - e; N[:, i] = f(*a) - f(*b)
        if not mep:      # lưới chia ô và giảm lưới làm đỉnh lệch mặt vài mm, vệt sáng bị gợn: đẩy đỉnh về đúng mặt
            G = N / (2 * e); F = f(*X_); d = np.clip(F / np.maximum((G * G).sum(1), .25), -.35 * vx, .35 * vx); p = p - d[:, None] * G; X_ = [p[:, i] for i in range(3)]
            if not any(goc): me.vertices.foreach_set('co', p.astype('f4').ravel())
        if mep:      # đỉnh trên mép: pháp tuyến theo mặt ngoài, khỏi vệt sáng tối dọc khe
            k = np.abs(mep[0](*X_) - mep[1](*X_)) < vx * .12; Y = [x[k] for x in X_]
            for i in range(3) if k.any() else ():
                a, b = list(Y), list(Y); a[i] = a[i] + e; b[i] = b[i] - e; N[k, i] = mep[0](*a) - mep[0](*b)
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        q = me.polygons[len(me.polygons) // 3]; d = sum(np.dot(np.array(q.normal), N[k]) for k in q.vertices)
        if d < 0: me.flip_normals()
        for i, L in enumerate(lop):
            at = me.attributes.new(f'd{i}', 'FLOAT', 'POINT')
            at.data.foreach_set('value', np.broadcast_to(L['f'](*X_), n).astype('f4'))
        if any(goc): me.vertices.foreach_set('co', (p - A(*goc)).astype('f4').ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
        me.normals_split_custom_set_from_vertices(N.tolist())
        return vat_the(f'{s.ten}_{t}', me, s.col, cha)
    # ---- chiếu điểm lên vỏ
    def truoc(s, x, z, ra=0.):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); sh = x.shape
        p = tia(s.f0, np.stack([x.ravel(), np.full(x.size, s.lo[1] - .3), z.ravel()], 1), (0, 1, 0), 2.6)
        p[:, 1] -= ra; return p.reshape(*sh, 3)
    def hong_(s, y, z, ra=0.):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); sh = y.shape
        p = tia(s.f0, np.stack([np.full(y.size, s.hi[0] + .3), y.ravel(), z.ravel()], 1), (-1, 0, 0), s.hi[0] + .2)
        p[:, 0] += ra; return p.reshape(*sh, 3)
    def tren(s, x, y, ra=0.):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); sh = x.shape
        p = tia(s.f0, np.stack([x.ravel(), y.ravel(), np.full(x.size, s.hi[2] + .3)], 1), (0, 0, -1), s.hi[2])
        p[:, 2] += ra; return p.reshape(*sh, 3)

    # ---- MIỆNG
    def mieng(s, z, W, H, sau=.4, ha=.2, day=.0, rong=None, ban_le=1.1, bulge=.03, lip=.05, mau=(.9, .85, .7), mau_moi=None,
              rang=(9, 8), rang_duoi=1., cui=.0, can=None, khoang=.05):
        """z,W,H: tâm, nửa rộng, nửa cao; sau: sâu khoang; khoang: hở sau lớp lót miệng; ha: độ hạ hàm; can=dict(rong,cao,day,z,vl)"""
        lip, bulge = lip * .84, bulge * 1.05      # môi tròn căng, má phồng nhẹ: miệng có khối ngang với mắt
        km = min(1., W / .45)      # mặt nhỏ thì khe, gờ quanh miệng cũng nhỏ theo
        yF = float(s.truoc(0., z)[1]); s.yF, s.mz, s.mW, s.mH = yF, z, W, H
        s.ha = ha; th = ha / ban_le; bl = A(0, yF + ban_le, z)
        s.ham_e = s.rong('HAM', s.than, bl - A(0, 0, s.tam)); s.ham_g = bl
        s.dk(s.ham_e, 'rotation_euler', f'a*{th:.5f}', 0, a='ham')
        Wj = rong or W + .045
        lo_ = lambda x, zz: ((np.abs(x / W) ** 3 + np.abs((zz - z) / H) ** 3 + 1e-9) ** (1 / 3) - 1) * H
        lom = lambda x, y, zz: np.maximum(lo_(x, zz), y - (yF + sau + khoang))
        vung = lambda x, y, zz: np.maximum(np.maximum(zz - z, np.abs(x) - Wj), y - (yF + sau + khoang + .02))
        s.khoet_mieng = lambda f, x, y, zz: smax(smax(f, -lom(x, y, zz), .025 * km), -vung(x, y, zz), .015 * km)
        s.vo_ham = lambda x, y, zz: smax(smax(s.f0(x, y, zz), -(lom(x, y, zz)), .025 * km), vung(x, y, zz) + .012 * km, .02 * km)
        s.ham_hop = ((-Wj, yF - .15, s.lo[2]), (Wj, yF + sau + khoang + .05, z + .02))
        # lưới môi
        nphi = 104; phi = np.linspace(0, 2 * pi, nphi, endpoint=False); C, S = np.cos(phi), np.sin(phi)
        mu = lambda v, e: np.sign(v) * np.abs(v) ** e
        ngoai = np.stack([W * mu(C, .72), z + H * mu(S, .72)], 1)
        ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
        wo, wi = ss((-S + .02) / .3), np.where(S < 0, .3 + .7 * ss(-S / .75), .3 * (1 - ss(S / .5)))
        def dang(cuoi=0., buon=0., tron_=0., ham=0.):
            tr = 1 - tron_
            w = ((.76 if getattr(s, 'nanh', False) else .64) + (.10 if getattr(s, 'nanh', False) else .19) * cuoi - .06 * buon - .05 * ham) * W * tr + tron_ * min(.36 * W, 1.0 * H)
            hu = ((.30 if getattr(s, 'nanh', False) else .03) + .13 * cuoi + .02 * buon + .34 * ham) * H * tr + tron_ * .42 * H
            hl = ((.42 if getattr(s, 'nanh', False) else .05) + (.24 if getattr(s, 'nanh', False) else .58) * cuoi + .02 * buon + .12 * ham) * H * tr + tron_ * .42 * H
            goc_ = (.24 + .30 * cuoi - .62 * buon) * H * tr; z0 = (-.02 - .04 * cuoi + .28 * buon) * H * tr
            trong = np.stack([w * C, z + z0 + goc_ * np.abs(C) ** 1.7 + np.where(S > 0, hu, hl) * S], 1)
            n = ngoai - trong; L = np.linalg.norm(n, axis=1)[:, None]; n = n / L
            tien_ = .06 * tron_ * (H / .16)
            R = []
            def vong(p, dy, wj, tuck=0):
                P = s.truoc(p[:, 0], p[:, 1]); P[:, 1] += dy
                if ham:
                    t = -th * 0 + th * ham * wj; d = P - bl
                    P = np.stack([P[:, 0], bl[1] + d[:, 1] * np.cos(t) - d[:, 2] * np.sin(t), bl[2] + d[:, 1] * np.sin(t) + d[:, 2] * np.cos(t)], 1)
                R.append(P)
            kq = lip * 1.35; go_ = lip * .46
            nr_ = (ngoai - A(0, z)) / np.linalg.norm(ngoai - A(0, z), axis=1)[:, None]
            vong(ngoai + nr_ * .03 * km, .045, wo)
            for a in np.linspace(.1, 1, 6) * pi: vong(ngoai + nr_ * (.010 * km + go_ * math.cos(a)), .008 * km - go_ * .9 * math.sin(a), wo)      # gờ tròn che khe giữa má và vỏ
            for t in (.03, .1, .22, .38, .55, .72, .88, 1.):   # má: từ mép ngoài tới chân môi
                p = ngoai * (1 - t) + (trong + n * np.minimum(kq, L * .8)) * t
                vong(p, .008 * km - bulge * (math.sin(min(1, t * 1.6) * pi / 2) + .55 * math.sin(t * pi) * np.abs(C) ** 2) * (1 + .5 * cuoi * (np.abs(C) ** 3)) - tien_ * t, wo * (1 - t) + wi * t)
            for a in np.linspace(0, 1, 9):                       # cuộn môi
                q = a * pi
                vong(trong + n * lip * (1 - .3 * np.abs(C) ** 3)[:, None] * .55 * (1 + math.cos(q)) , -bulge - tien_ - math.sin(q) * lip * .62 + a * lip * .7, wi)
            k = len(R)
            for a, dy in ((.35, .035), (.85, .045), (.95, .07), (.93, .2), (.8, 1.)):
                vong(trong * (1 - a) + (A(0, z) + (ngoai - A(0, z)) * .97) * a, bulge * 0 + (lip * .75 if dy < .05 else 0) + (dy if dy < 1 else sau), wo * a + wi * (1 - a))
            return np.stack(R), k
        V0, k = dang(); nr = len(V0)
        me = mesh(f'{s.ten}_MIENG', *(lambda g: (g[0] - A(0, 0, s.tam), [f[::-1] for f in g[1]]))(luoi_vong(V0, nap=(False, True))),
                  [s.M('ma', mau=mau, nham=.3, phu_bong=.7, lem=.08), s.M('moi', mau=mau_moi or tuple(v * .62 for v in mau), nham=.3, phu_bong=.7), s.M('hong'), s.M('go_ma', mau=tuple(v * .50 for v in mau), nham=.35, phu_bong=.6)],
                  sum([[3] * nphi if i < 6 else [0] * nphi if i < 15 else [1] * nphi if i < k else [2] * nphi for i in range(nr - 1)], []) + [2])
        o = vat_the(f'{s.ten}_MIENG', me, s.col, s.than); o.shape_key_add(name='Goc')
        for t, kw, bt, bi in (('cuoi', dict(cuoi=1.), 'max(a,0)*(1-.75*b)', dict(a='cuoi', b='tron')), ('buon', dict(buon=1.), 'max(-a,0)*(1-.75*b)', dict(a='cuoi', b='tron')),
                          ('tron', dict(tron_=1.), 'a', dict(a='tron')), ('ham', dict(ham=1.), 'a', dict(a='ham'))):
            kb = o.shape_key_add(name=t); kb.data.foreach_set('co', (dang(**kw)[0].reshape(-1, 3) - A(0, 0, s.tam)).astype('f4').ravel())
            s.dk(kb, 'value', bt, **bi)
        # răng
        def ham_rang(n, zc, h, cha, ten, lui, day_, goc_, rongr, nuou):
            G = Gom(); xs = np.linspace(-rongr, rongr, n + 1)
            yy = lambda x: s.truoc(x, z)[..., 1] + lui + .35 * (np.abs(x) / rongr) ** 2.4 * sau * .55
            for i in range(n):
                xm = (xs[i] + xs[i + 1]) / 2; r_ = (xs[i + 1] - xs[i]) / 2 * .97
                dd = float(yy(np.array([xs[i + 1]]))[0] - yy(np.array([xs[i]]))[0]); g_ = math.atan2(dd, 2 * r_)
                hh = h * (1 - .22 * (abs(xm) / rongr) ** 2)
                if getattr(s, 'nanh', False):      # nanh nhọn dài ngắn xen kẽ, chĩa ra ngoài một chút
                    k_ = (1.75, 1.15, 1.45)[(i + (i > n / 2)) % 3] * (1 - .25 * (abs(xm) / rongr) ** 2); L_ = 2 * hh * k_; u_ = np.linspace(0, 1, 7); g0_ = tien([(1e-4, .0)] + [(r_ * 1.02 * (1 - q) ** .7 + .003, L_ * q) for q in u_], 12, 'z')
                    V_ = g0_[0] * A(1, .8, -nuou) + A(0, 0, nuou * hh * .9); V_[:, 1] -= .22 * (1 - np.abs(V_[:, 2] - nuou * hh) / max(L_, 1e-6)) * 0 + .18 * np.abs(V_[:, 2] - nuou * hh * .9); G.them(bien((V_, g0_[1] if nuou < 0 else [q[::-1] for q in g0_[1]]), quay(z=g_), (xm, float(yy(np.array([xm]))[0]) + day_, zc + (h - hh) * nuou)), s.M('rang')); continue
                G.them(bien(hop((r_ / math.cos(g_), day_, hh), min(r_, day_, hh) * .75, k=2), quay(z=g_), (xm, float(yy(np.array([xm]))[0]) + day_, zc + (h - hh) * nuou)), s.M('rang'))
            xx = np.linspace(-rongr * 1.03, rongr * 1.03, 21)
            G.them(quet(np.stack([xx, yy(xx) + day_, np.full(21, zc + nuou * h * .95)], 1), tron_td(day_ * 1.25, 10, h * .42), bo=.02), s.M('loi'))
            o_ = G.xong(f'{s.ten}_{ten}', s.col, cha, goc_); return o_
        lui = lip * .75 + .055
        rt = ham_rang(rang[0], z + .26 * H, .42 * H, s.than, 'RANG_TREN', lui, .022 * W / .5, (0, 0, s.tam), (.80 if getattr(s, 'nanh', False) else .66) * W, 1)
        s.dk(rt, 'location', f'a*{.36 * H:.4f}', 2, a='tron')
        rd = ham_rang(rang[1], z - .60 * H, .30 * H * rang_duoi, s.ham_e, 'RANG_DUOI', lui + .012, .02 * W / .5, tuple(bl), (.74 if getattr(s, 'nanh', False) else .60) * W, -1)
        s.dk(rd, 'location', f'-a*{.22 * H:.4f}', 2, a='tron')
        # lưỡi
        v, f = cau(1., n=28); v = v.copy()
        v[:, 2] = np.where(v[:, 2] > 0, v[:, 2] * (1 - .45 * np.exp(-(v[:, 0] / .16) ** 2)), v[:, 2])
        v = v * A(.40 * W, sau * .36, .26 * H) + A(0, 0, 0); v[:, 2] += .10 * H * ((v[:, 1] / (sau * .36)) ** 2)
        G = Gom(); G.them((v + A(0, yF + lui + .06 + sau * .36, z - .62 * H), f), s.M('luoi'))
        G.xong(f'{s.ten}_LUOI', s.col, s.ham_e, tuple(bl))
        # cản = hàm dưới
        if can:
            xx = np.linspace(-can['rong'], can['rong'], 81); zz = can.get('z', z - H - can['cao'] - .012)
            P = s.truoc(xx, np.full(81, zz), can.get('ra', can['day'] * .55))
            P[:, 1] = np.minimum(P[:, 1], P[40, 1] + can.get('om', .5))
            k = np.hanning(25)[1:-1]; P[:, 1] = np.convolve(np.pad(P[:, 1], 11, 'reflect', reflect_type='odd'), k / k.sum(), 'valid'); P[:, 2] = zz      # cản cong êm, vệt sáng không gãy khúc
            s.can_P = P[::2].copy()
            s.gh.them(quet(P, vuong_td(can['day'], can['cao'], can.get('r', can['cao'] * .7)), bo=can['day']), can['vl'])

    # ---- MẮT
    def mat(s, x, z, R, mong=(.1, .5, .8), xoe=.12, mo=62, duoi=58, vo=None, long_mi=False, ra=.0, may_day=.085, xam=0.):
        """R bán kính nhãn cầu; xoe: xoay hốc đèn ra ngoài; mo/duoi: góc mở mí; xam: nghiêng mí sẵn"""
        x0, z0 = x, z
        if 'mat' in s.tuy: x, z, R, mong, mo, may_day, long_mi, xam = s.tuy['mat'](x, z, R, mong, mo, may_day, long_mi, xam)
        vl_m = vl_mat(f'{s.ten}_MAT', mong); s.den_vl.append(vl_m); vo = vo or s.M('mi')
        y = float(s.truoc(x0, z0)[1]) - R * (.12 + ra); s.mat_vt = (x, y, z, R)
        v, f = tien([(R * max(math.sin(a), 1e-6), -R * math.cos(a)) for a in (0, .13, .26, .39, .45, .51, .57, .63, .69, .755, .80, .9, 1.02, 1.16, 1.32, 1.5, 1.7, 2.0, 2.5, pi)], 64, 'y'); nc = mesh(f'{s.ten}_NHANCAU', v, f, [vl_m])
        # hốc đèn
        H_ = Gom(); a = np.linspace(-.5, 1, 9)
        H_.them(tien([(R * 1.12, -R * .02), (R * 1.13, R * .5), (R * .6, R * 1.0), (.0001, R * 1.05)], 48, 'y'), s.M('nhua'))
        H_.them(tien([(R * 1.30, 0), (R * 1.33, R * .3), (R * 1.28, R * .9), (R * .95, R * 1.5)], 48, 'y'), s.M('hoc', mau=(.5, .5, .5), nham=.3))
        vg, kg = s.gong; vg = vg if hasattr(vg, 'node_tree') else s.M(vg); q = np.linspace(0, 2 * pi, 13)      # gọng đèn: (vật liệu, kiểu)
        vanh_ = lambda r0, a_, b_, y0=-.02: tien([(R * (r0 + a_ * math.cos(t)), R * (y0 - b_ * math.sin(t))) for t in q], 64, 'y')
        dinh_ = lambda n, rr, y0, d, vl: [H_.them(bien(tien([(R * d, 0), (R * d, -R * .02)] + [(x_, -R * .02 - y_) for x_, y_ in vom(R * d, 0, R * d * .55, 4)], 12, 'y'), None, (R * rr * math.cos(t), y0 * R, R * rr * math.sin(t))), vl) for t in np.arange(n) * 2 * pi / n + pi / n]
        if kg == 'don': H_.them(vanh_(1.215, .125, .15), vg); dinh_(4, 1.215, -.15, .045, s.M('thep'))
        elif kg == 'kep': H_.them(vanh_(1.27, .075, .12), vg); H_.them(vanh_(1.125, .055, .10, -.07), s.M('crom'))      # hai vành lồng nhau
        elif kg == 'dinh': H_.them(tien([(R * 1.10, R * .05), (R * 1.10, -R * .10), (R * 1.13, -R * .135), (R * 1.30, -R * .135), (R * 1.34, -R * .10), (R * 1.34, R * .25)], 64, 'y'), vg); dinh_(10, 1.215, -.13, .042, s.M('thep'))      # vành dẹt bắt bu lông
        elif kg == 'mong': H_.them(vanh_(1.17, .055, .075, -.04), vg); H_.them(vanh_(1.30, .030, .05, .04), s.M('crom'))      # vành mảnh thanh
        elif kg == 'loe': H_.them(tien([(R * 1.10, -R * .02), (R * 1.13, -R * .16), (R * 1.18, -R * .24), (R * 1.235, -R * .255), (R * 1.275, -R * .22), (R * 1.29, -R * .10), (R * 1.33, R * .10), (R * 1.33, R * .3)], 64, 'y'), vg); H_.them(vanh_(1.245, .028, .028, -.245), s.M('crom'))      # chụp đèn loe ra trước
        hm = H_.xong(f'{s.ten}_HOCDEN_', s.col, None); hm_m = hm.data; bpy.data.objects.remove(hm)
        def mi(t, sg):
            G = Gom(); Rl = R * 1.075
            v, f = cau(Rl, n=40, duoi=0 if sg > 0 else pi / 2, tren=pi / 2 if sg > 0 else pi); G.them((v, f), vo)
            v2, f2 = cau(R * 1.02, n=32, duoi=0 if sg > 0 else pi / 2, tren=pi / 2 if sg > 0 else pi); G.them((v2, [k[::-1] for k in f2]), s.M('nhua'))
            c = np.linspace(0, 2 * pi, 64, endpoint=False)
            G.them(quet(np.stack([np.cos(c) * R * 1.05, np.sin(c) * R * 1.05, 0 * c], 1), tron_td(R * .042, 8), kin=True), s.M('crom'))
            if long_mi and sg > 0:
                for g in np.linspace(-.95, .95, 7):
                    d = A(math.sin(g), -math.cos(g), 0); L = R * (.34 + .08 * math.sin(abs(g)))
                    P = [d * R * 1.04, d * (R * 1.04 + L * .5) + A(0, 0, L * .1), d * (R * 1.04 + L) + A(0, 0, L * .42)]
                    v3, f3 = quet(cong(P, 6), tron_td(R * .035, 6)); G.them((v3, f3), s.M('nhua'))
            o = G.xong(t, s.col, None); d = o.data; bpy.data.objects.remove(o); return d
        mt, md = mi(f'{s.ten}_MITREN', 1), mi(f'{s.ten}_MIDUOI', -1)
        r = math.radians
        for sg, tn in ((1, 'T'), (-1, 'P')):
            e = s.rong(f'MATDEN_{tn}', s.than, (sg * x, y, z - s.tam)); e.rotation_euler = (0, 0, sg * xoe)
            vat_the(f'{s.ten}_HOCDEN_{tn}', hm_m, s.col, e)
            nn = vat_the(f'{s.ten}_NHANCAU_{tn}', nc, s.col, e)
            s.dk(nn, 'rotation_euler', '-.34*a', 0, a='nhin_z'); s.dk(nn, 'rotation_euler', f'.42*a-{sg * xoe:.4f}', 2, a='nhin_x')
            kx = r(12)
            o = vat_the(f'{s.ten}_MITREN_{tn}', mt, s.col, e)
            s.dk(o, 'rotation_euler', f'-(({r(mo):.4f}+{r(24):.4f}*m+.12*z)*(1-b)-{kx:.4f}*b)', 0, m='may', b='nham_mat', z='nhin_z')
            s.dk(o, 'rotation_euler', f'{sg}*(.46*min(m,0)+.1*max(m,0)-{xam})*(1-b)', 1, m='may', b='nham_mat')
            o = vat_the(f'{s.ten}_MIDUOI_{tn}', md, s.col, e)
            s.dk(o, 'rotation_euler', f'({r(duoi):.4f}-.2*max(c,0)+.12*min(m,0)-.1*z)*(1-b)+{kx:.4f}*b', 0, m='may', b='nham_mat', c='cuoi', z='nhin_z')
            # mày: lưỡi trai kim loại
            G = Gom(); t = np.linspace(pi / 2 - 1.02, pi / 2 + 1.02, 25)
            P = np.stack([np.cos(t) * R * 1.40, 0 * t - R * .12, np.sin(t) * R * 1.40], 1)
            G.them(quet(P[::-1], vuong_td(R * .52, R * may_day, R * .07), len_=(0, -1, 0) if False else (0, 0, 1), bo=R * .1), vo) if False else None
            n_, T_ = 25, vuong_td(R * may_day, R * .50, R * .08)
            V = np.stack([np.stack([(R * 1.42 + T_[:, 0] * (.35 + .65 * math.sin((i + .5) / n_ * pi) ** .5)) * math.cos(a_), T_[:, 1] * (.5 + .5 * math.sin((i + .5) / n_ * pi) ** .5) - R * .28,
                                     (R * 1.42 + T_[:, 0] * (.35 + .65 * math.sin((i + .5) / n_ * pi) ** .5)) * math.sin(a_)], 1) for i, a_ in enumerate(t)])
            vv, ff = luoi_vong(V, nap=(True, True)); G.them((vv, ff), s.M('may'))
            o = G.xong(f'{s.ten}_MAY_{tn}', s.col, e)
            s.dk(o, 'location', f'{R * .15:.4f}*max(m,0)+{R * .06:.4f}*min(m,0)', 2, m='may')
            s.dk(o, 'rotation_euler', f'{sg}*(.52*min(m,0)+.16*max(m,0)-{xam})', 1, m='may')
            # đốm sáng & đèn rọi
            dm = bpy.data.meshes.get(f'{s.ten}_DOM') or mesh(f'{s.ten}_DOM', *cau((R * .15, R * .03, R * .18), n=16), [s.M('dom', mau=(1, 1, 1), nham=.2, phat_sang=1.6)])
            for ds_, k_, d in (('', 1., A(-.30, -.86, .42)), ('2', .45, A(.24, -.94, -.24))):
                d = d / np.linalg.norm(d); do = vat_the(f'{s.ten}_DOM{ds_}_{tn}', dm, s.col, nn, d * R * 1.0, ti_le=(k_, 1, k_)); do.rotation_euler = Vector(d).to_track_quat('-Y', 'Z').to_euler()
            L = bpy.data.lights.new(f'{s.ten}_ROI_{tn}', 'SPOT'); L.spot_size, L.spot_blend, L.color, L.shadow_soft_size = 1.1, .6, (1, .9, .7), .08
            lo = vat_the(f'{s.ten}_ROI_{tn}', L, s.col, e, (0, -R * 1.5, 0), (r(-82), 0, 0)); s.dk(L, 'energy', 'max(a-.5,0)*1600', a='sang')
        s.vl_hoc = s.vl['hoc']

    # ---- BÁNH
    def banh(s, t, x, y, r, w, kieu, lai=False, mau=None, gai=None):
        kieu = s.tuy.get('banh') or kieu
        nm = f'{s.ten}_LOP_{r:.2f}_{w:.2f}_{kieu}'
        me = bpy.data.meshes.get(nm)
        if not me:
            G = Gom(); rm = r * .60; h = w / 2; lop_, mat_ = lop_min(r, w, rm, *(gai or GAI.get(kieu, ()))); G.them((lop_, mat_), s.M('cao_su'))
            sm = s.M('mam', mau=mau or (.8, .8, .8), nham=.25, phu_bong=.8, lem=.15); cr = s.M('crom')
            vanh = tien([(rm * 1.0, -h * .8), (rm * .93, -h * .6), (rm * .93, h * .55), (rm * 1.03, h * .78), (rm * 1.06, h * .88), (rm * 1.055, h * .945), (rm * 1.02, h * .975), (rm * .975, h * .955), (rm * .95, h * .88), (rm * .925, h * .70), (rm * .90, h * .5)], 56 if r > .2 else 32)
            G.them((vanh[0], [k for k in vanh[1] if len(k) < 5]), cr)      # bỏ nắp phẳng hai đầu để thấy mâm bên trong
            G.them(tien([(rm * .94, -h * .6), (.0001, -h * .55)], 32), s.M('gam'))
            if kieu == 'chup':     # chụp tròn cổ điển
                G.them(tien([(rm * .94, h * .50), (rm * .915, h * .60), (rm * .86, h * .655), (rm * .80, h * .66), (rm * .74, h * .62), (rm * .68, h * .60), (rm * .63, h * .64), (rm * .59, h * .74), (rm * .54, h * .81), (rm * .48, h * .835), (rm * .38, h * .84)], 48), sm)
                G.them(tien([(rm * .625 + rm * .022 * math.cos(q), h * .66 + h * .055 * math.sin(q)) for q in np.linspace(-.6, pi + .4, 6)][::-1], 48), cr)      # chỉ crôm
                for i in range(12):      # khe gió bầu dục quanh mâm
                    q = i * pi / 6; v_, f_ = tien([(1., 0), (.0001, .1)], 16); G.them(bien((v_ * A(h * .05, rm * .088, rm * .040), f_), quay(x=q + pi / 2), (h * .664, rm * .80 * math.cos(q), rm * .80 * math.sin(q))), s.M('gam'))
                G.them(tien([(rm * .45, h * .80), (rm * .455, h * .88), (rm * .435, h * .925), (rm * .40, h * .935), (rm * .375, h * .925)] + vom(rm * .36, h * .925, h * 1.11), 40), cr)
                G.them(tien([(rm * .15, h * 1.06), (rm * .15, h * 1.105)] + vom(rm * .135, h * 1.115, h * 1.15, 4), 28), sm)      # núm giữa cùng màu mâm
            elif kieu == 'lo':      # mâm thép đục lỗ
                G.them(tien([(rm * .93, h * .3), (rm * .88, h * .5), (rm * .6, h * .42), (rm * .42, h * .25), (0.0001, h * .25)], 48), sm)
                for i in range(8):
                    q = i * pi / 4; c = A(h * .475, rm * .74 * math.cos(q), rm * .74 * math.sin(q)); G.them(bien(tien([(rm * .100, 0), (.0001, h * .02)], 18), None, c), s.M('gam')); G.them(bien(tien([(rm * (.108 + .016 * math.cos(w)), h * .045 * math.sin(w)) for w in np.linspace(-.3, pi + .3, 5)][::-1], 18), None, c), sm)
                G.them(tien([(rm * .3, h * .2), (rm * .295, h * .62)] + vom(rm * .28, h * .66, h * .9), 36), cr)
                for i in range(8):
                    q = (i + .5) * pi / 4; G.them(bien(tien([(rm * .05, 0), (rm * .05, h * .2), (rm * .03, h * .25)], 6), None, (h * .27, rm * .48 * math.cos(q), rm * .48 * math.sin(q))), s.M('thep'))
            elif kieu == 'nan':     # chong chóng: nan cong
                G.them(tien([(rm * .93, 0), (.0001, 0)], 32), s.M('gam'))
                for i in range(7):
                    q = i * 2 * pi / 7; P_ = []
                    for u in np.linspace(.16, .95, 8): P_.append((h * (.62 + .2 * (u - .5) ** 2), rm * u * math.cos(q + .75 * (u - .16)), rm * u * math.sin(q + .75 * (u - .16))))
                    G.them(quet(P_, vuong_td(rm * .085, h * .13, h * .06), len_=(1, 0, 0)), sm)
                G.them(tien([(rm * .24, 0), (rm * .24, h * .66)] + vom(rm * .225, h * .70, h * .9), 32), cr)
            elif kieu == 'sao':     # năm chấu đôi phay xước, chụp nhỏ
                G.them(tien([(rm * .92, h * .05), (.0001, h * .05)], 40), s.M('gam')); td = vuong_td(rm * .062, h * .15, h * .05)
                for i in range(5):
                    for d_ in (-.17, .17):
                        q = i * 2 * pi / 5; G.them(quet([(h * (.72 - .16 * u ** 2), rm * u * math.cos(q + d_ * (.35 + .9 * u)), rm * u * math.sin(q + d_ * (.35 + .9 * u))) for u in np.linspace(.20, .96, 7)], td, len_=(1, 0, 0)), sm)
                G.them(tien([(rm * .30, h * .30), (rm * .30, h * .70), (rm * .27, h * .77), (rm * .17, h * .79)] + vom(rm * .15, h * .80, h * .88, 5), 36), sm); G.them(tien([(rm * .155, h * .77), (rm * .155, h * .83)] + vom(rm * .14, h * .84, h * .92, 5), 24), cr)
                for i in range(5): q = (i + .5) * 2 * pi / 5; G.them(bien(tien([(rm * .035, 0), (rm * .035, h * .06)] + vom(rm * .03, h * .06, h * .10, 3), 8), None, (h * .74, rm * .225 * math.cos(q), rm * .225 * math.sin(q))), cr)
            elif kieu == 'tai':     # xe tải nặng: lòng sâu, moay ơ nhô, năm lỗ lớn, mười ốc
                G.them(tien([(rm * .93, h * .20), (rm * .92, h * .56), (rm * .89, h * .58), (rm * .84, h * .40), (rm * .78, h * .34), (rm * .46, h * .34), (rm * .41, h * .44), (.0001, h * .44)], 48), sm)
                for i in range(5):
                    q = i * 2 * pi / 5; c = A(h * .345, rm * .62 * math.cos(q), rm * .62 * math.sin(q)); G.them(bien(tien([(rm * .128, 0), (.0001, h * .02)], 20), None, c), s.M('gam')); G.them(bien(tien([(rm * (.135 + .020 * math.cos(w)), h * .06 * math.sin(w)) for w in np.linspace(-.3, pi + .3, 5)][::-1], 20), None, c), cr)
                G.them(tien([(rm * .25, h * .18), (rm * .25, h * .60), (rm * .22, h * .68), (rm * .15, h * .70), (rm * .15, h * .86), (rm * .13, h * .93), (.0001, h * .95)], 32), cr)
                for i in range(10): q = i * pi / 5; G.them(bien(tien([(rm * .036, 0), (rm * .036, h * .12), (rm * .028, h * .15), (rm * .018, h * .15), (rm * .016, h * .22), (.0001, h * .23)], 8), None, (h * .43, rm * .33 * math.cos(q), rm * .33 * math.sin(q))), s.M('thep'))
            elif kieu == 'quat':     # chụp tua bin
                G.them(tien([(rm * .94, h * .46), (rm * .90, h * .58), (rm * .84, h * .60), (rm * .80, h * .50), (rm * .30, h * .58), (.0001, h * .6)], 48), sm)
                for i in range(18): q = i * 2 * pi / 18; G.them(quet([(h * (.55 + .07 * (1 - u)), rm * u * math.cos(q + .35 * u), rm * u * math.sin(q + .35 * u)) for u in np.linspace(.33, .80, 5)], vuong_td(rm * .020, h * .06, h * .03), len_=(1, 0, 0)), cr)
                G.them(tien([(rm * .32, h * .50), (rm * .32, h * .70)] + vom(rm * .29, h * .72, h * .92), 40), cr); G.them(tien([(rm * .12, h * .86), (rm * .12, h * .91)] + vom(rm * .10, h * .92, h * .95, 4), 20), s.M('den_bong'))
            elif kieu == 'day':     # chụp trăng tròn liền khối, hai gờ, vành trắng trên hông lốp
                G.them(tien([(rm * .94, h * .52), (rm * .91, h * .64), (rm * .86, h * .68), (rm * .80, h * .66), (rm * .74, h * .69), (rm * .68, h * .73), (rm * .62, h * .72)] + vom(rm * .56, h * .74, h * 1.04, 9), 56), sm)
                G.them(tien([(rm * (.59 + .022 * math.cos(q)), h * (.735 + .06 * math.sin(q))) for q in np.linspace(-.5, pi + .5, 6)][::-1], 48), cr)
                k_ = r - rm; G.them(tien([(rm + k_ * .12, h * .985), (rm + k_ * .16, h * 1.018), (rm + k_ * .30, h * 1.045), (rm + k_ * .42, h * 1.045), (rm + k_ * .48, h * .99)][::-1], 64), s.M('hong_trang', mau=(.90, .88, .82), nham=.6))
            elif kieu == 'tron':     # mâm đĩa trơn kiểu máy bay
                G.them(tien([(rm * .94, h * .55), (rm * .90, h * .66)] + vom(rm * .84, h * .68, h * .90, 9), 48 if r > .2 else 28), sm); G.them(tien([(rm * .2, h * .84), (rm * .2, h * .92)] + vom(rm * .17, h * .93, h * 1.02, 5), 24), cr)
                for i in range(6): q = i * pi / 3; G.them(bien(tien([(rm * .045, 0), (rm * .045, h * .03), (.0001, h * .05)], 8), None, (h * .80, rm * .50 * math.cos(q), rm * .50 * math.sin(q))), s.M('thep'))
            elif kieu == 'hoa':     # 5 cánh hoa
                G.them(tien([(rm * .93, h * .1), (.0001, h * .1)], 32), s.M('gam'))
                for i in range(5):
                    q = i * 2 * pi / 5
                    G.them(bien(cau((h * .28, rm * .34, rm * .25), n=20), quay(x=q), (h * .42, rm * .56 * math.cos(q), rm * .56 * math.sin(q))), sm)
                G.them(cau((h * .45, rm * .28, rm * .28), (h * .5, 0, 0), 20), s.M('nhuy', mau=(.95, .6, .08), nham=.25, phu_bong=1))
            o = G.xong(nm, s.col, None, sac=32); me = o.data; me.name = nm; bpy.data.objects.remove(o)
        l = s.rong(f'LAI_{t}', s.goc, (x, y, r)); s.hoc_.append((y, r))
        if lai: s.dk(l, 'rotation_euler', f'a*{s.he[3]:.2f}', 2, a='lai')
        q = s.rong(f'QUAY_{t}', l); s.dk(q, 'rotation_euler', f'a/{r}', 0, a='quang_duong')
        vat_the(f'{s.ten}_BANH_{t}', me, s.col, q, xoay=(0, 0, 0 if x >= 0 else pi))
        if x == 0: vat_the(f'{s.ten}_BANH_{t}b', me, s.col, q, xoay=(0, 0, pi), ti_le=(1, .995, .995))
        return l
    def cau_xe(s, y, r, x, day=.045):
        s.g0.them(tien([(day, -x), (day, x)], 14), s.M('gam')); s.g0.them(cau((day * 3, day * 2.6, day * 2.6)), s.M('gam'))
        n = len(s.g0.v)
        for i in (n - 2, n - 1): s.g0.v[i] = s.g0.v[i] + A(0, y, r)

    # ---- phụ kiện
    def tay_nam(s, y, z, L=.09, vl='crom', doi=True, ben_=1):
        if KHOANG and s.win:
            import khoang_xe, cua_xe
            if khoang_xe.KIEU not in cua_xe.CUA: return      # cửa đã khoét thủng
        p = s.hong_([y - L, y + L], [z, z]); P = cong([p[0], p[0] + A(.035, .01, 0), p[1] + A(.035, -.01, 0), p[1]], 14)
        g = quet(P, vuong_td(.011, .016, .008), bo=.01)
        s.g.them(g if ben_ > 0 else guong_x(g), s.M(vl), doi)
    def guong_chieu(s, p, d, h=(.03, .10, .13), vl='crom', canh=None):
        """p: gốc cần, d: vị trí mặt gương"""
        p, d = A(*p), A(*d); n0 = len(s.g.v); s.neo_ = {**getattr(s, 'neo_', {}), **{n0 + i: p * A(-1 if i % 2 else 1, 1, 1) for i in range(6)}}      # gương gắn ở đâu thì đi theo chỗ đó
        s.g.them(ong(cong([p, (p + d) / 2 + A(.02, 0, .04), d], 12), .013), s.M('thep'), True)
        hx, hw, hh = h[0], h[1], h[2]
        s.g.them(bien(hop((hw, hx, hh), min(h) * .95), quay(z=-.25), d + A(hw * .7, 0, 0)), s.M(vl), True)
        s.g.them(bien(hop((hw * .84, .006, hh * .84), .005), quay(z=-.25), d + A(hw * .7 + hx * .25, hx * .98, 0)), s.M('guong', mau=(.75, .82, .86), nham=.03, kim_loai=1), True)
    def gat_nuoc(s, x0, z0, L, goc=.5, doi=True):
        if KHOANG: return
        t = np.linspace(0, 1, 12); d = A(math.sin(goc), math.cos(goc))
        for u in ([1, -1] if doi else [1]):
            xx = u * x0 + d[0] * L * .55 * t; P = s.truoc(xx, z0 + d[1] * L * .55 * t, .028); s.g.them(ong(P, .008), s.M('nhua'))
            m = A(u * x0 + d[0] * L * .55, z0 + d[1] * L * .55); k = np.linspace(-.5, .5, 14); e = A(math.cos(goc) * -.35 + d[0] * .8, d[1] * .8 + .1); e /= np.linalg.norm(e)
            s.g.them(quet(s.truoc(m[0] + e[0] * L * k, m[1] + e[1] * L * k, .014), vuong_td(.007, .014, .004)), s.M('cao_su'))
            c = s.truoc(u * x0, z0, .02); s.g.them(cau(.022, c, 12), s.M('nhua'))
    def den_nho(s, p, r, vl, huong='y', day=.02, sg=-1, vien=True, doi=True):
        """đèn tròn dẹt: xi nhan, đèn hậu"""
        h = day * 2.2; g = tien([(r, -sg * day * .6)] + [(x_, sg * y_) for x_, y_ in vom(r, day * .4, h, 7)], 28, huong)
        if sg < 0: g = (g[0], [f[::-1] for f in g[1]])
        s.g.them(bien(g, None, p), vl, doi)
        if vien:      # đế và chụp: vành bo ôm chân đèn
            q = np.linspace(-.5 * pi, pi, 8); g = tien([(r * (1.16 + .17 * math.cos(a)), sg * (day * .25 + r * .24 * max(math.sin(a), -1.2))) for a in q], 32, huong)
            if sg < 0: g = (g[0], [f[::-1] for f in g[1]])
            s.g.them(bien((g[0], [f for f in g[1] if len(f) < 5]), None, p), s.M('crom'), doi)
    def chu(s, t, noi, co, vt, xoay, vl, cha=None, day=.006):
        dai = 0
        if 'chu' in s.tuy:      # chữ của người dùng, dài quá thì bóp ngang cho vừa bảng
            dai = co*{'TEN': 6.2, 'TUYEN': 7.2, 'CHU1': 8., 'CHU-1': 8.}.get(t, 3.9); noi = s.tuy['chu']
            if not noi: return
        c = bpy.data.curves.new('chu', 'FONT'); c.body = noi; c.size = co; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = day; c.resolution_u = 4
        o = bpy.data.objects.new('chu', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
        me.name = f'{s.ten}_{t}'; me.materials.clear(); me.materials.append(vl)
        if dai and len(me.vertices): v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[:, 0] *= min(1, dai / max(np.ptp(v[:, 0]), 1e-6)); me.vertices.foreach_set('co', v.ravel()); me.update()
        return vat_the(me.name, me, s.col, cha or s.than, A(*vt) - A(0, 0, s.tam), xoay)
    def bien_so(s, y, z, noi, mau=(.93, .92, .86), rong=.26, cao=.085, x=0.):
        s.g.them(hop((rong, .012, cao), .01, (x, y, z)), s.M('bien', mau=mau, nham=.4)); s.g.them(hop((rong + .018, .008, cao + .018), .008, (x, y - .008, z)), s.M('crom'))
        s.chu('BIEN', noi, cao * 1.35, (x, y + .014, z), (pi / 2, 0, pi), s.M('muc', mau=(.03, .05, .12), nham=.5))
    def ghe(s, vt, co, cha=None, goc_cha=None):
        o = vat_the(f'{s.ten}_GHE', None, s.col, cha or s.than, A(*vt) - A(*(goc_cha or (0, 0, s.tam)))); o.empty_display_size = .3
        o['co'] = float(co); s.goc['co_ghe'] = float(co); return o
    # ---- chỗ cho diễn viên có tay chân (len_xe.py đọc), toạ độ tính từ gốc xe trên mặt đất
    def tay_lai(s, truc, nga, he=1.):
        """Khung tay lái quay theo nút lai quanh trục (0, cos nga, sin nga) đi qua truc; nga 90 là trục dựng đứng. Trả về Gom để thêm vành lái, ghi đông, càng trước bằng toạ độ xe như s.g.
        Vô lăng: truc là tâm vành, he 1.8. Ghi đông liền bánh trước: he bằng hệ số lai của xe (Xe(lai=...))."""
        G = Gom(); s.lai_.append((G, tuple(map(float, truc)), float(nga), float(he))); return G
    def _dung_tay_lai(s):
        for i, (G, truc, nga, he) in enumerate(s.lai_):
            R = quay(x=-math.radians(90 - nga)); e = s.rong(f'TRUCLAI{i}', s.than, A(*truc) - A(0, 0, s.tam)); e.rotation_euler = (-math.radians(90 - nga), 0, 0); q = s.rong(f'TAYLAI{i}', e); s.dk(q, 'rotation_euler', f'a*{he:.3f}', 2, a='lai')
            if G.v: G.v = [(v - A(*truc)) @ R for v in G.v]; G.xong(f'{s.ten}_TAYLAI{i}_LUOI', s.col, q)
    def cho_ngoi(s, ten, ngoi, san, cua, qua=None, tay=None, chan=None, yen=0., truot=(0., 0.), tran=None, mat=None, ke=0., quay=0., truoc=None):
        """Khai một chỗ ngồi. ten: 'lai', 'ben', 'sau', 'sau_2'...
        ngoi: (x, y, z) giữa mặt ghế chỗ mông chạm; san: độ cao chỗ để bàn chân; cua: (x, y) chỗ đứng dưới đất lúc lên xuống (ngoài thân xe chừng .45 m); qua: (x, y, z) điểm giữa khoang cửa mà người nhảy qua, None là nhảy thẳng.
        tay: ('vanh', x, y, z, bán kính, nga, he) vô lăng; ('can', x, y, z, truc, nga, he) ghi đông hoặc cần: x, y, z là chỗ nắm tay TRÁI (x > 0), tay phải đối xứng qua mặt giữa của truc; None: tay để trên đùi.
        chan: (x, y, z) chỗ đặt gót chân trái so với ghế dọc giữa (đối xứng), None: tự duỗi chân trên sàn. yen > 0: ngồi dạng chân hai bên yên rộng nửa bề bằng yen. truot: người nhích tới, lui được mấy mét so với ngoi[1] (âm là tới trước) cho vừa tay.
        tran: trần thấp nhất trên đầu; mat: độ cao mắt nên có để mặt lọt khung cửa; ke: kê ghế cao thêm tối đa. quay: độ, 0 nhìn tới trước, 90 nhìn sang trái. truoc: y của vách trước, chân không quá đó."""
        s.cho_[ten] = {k: v for k, v in dict(ngoi=ngoi, san=san, cua=cua, qua=qua, tay=tay, chan=chan, yen=yen, truot=truot, tran=tran, mat=mat, ke=ke, quay=quay, truoc=truoc).items() if v is not None}
    def vo(s, mau, vx=.025, dinh=42000, **kw):
        """Đúc thân + hàm + gom chi tiết, nối đèn."""
        if KHOANG:
            import khoang_xe, cua_xe
            khoang_xe.mo(s)
        mau = s.tuy.get('son', mau); s.lop = [{**L, **({'mau': s.tuy['lop'][i]} if i in s.tuy.get('lop', ()) else {}), **({'vien': (L['vien'][0], s.tuy['vien'][i], L['vien'][2])} if i in s.tuy.get('vien', ()) else {})} for i, L in enumerate(s.lop)]
        s.lop = [{**L, 'kinh': (s.lo[2], s.hi[2])} if L.get('kinh') else L for L in s.lop]
        if s.hoc_ and s.f0 is not s.f1:      # lòng hốc bánh lót nhựa đen, không phải sơn bóng
            hoc = lambda x, y, z: np.maximum(s.f0(x, y, z) + .04, np.minimum.reduce([np.sqrt((y - a)**2 + (z - b)**2) - b - .155 for a, b in set(s.hoc_)])); s.lop.append(dict(f=hoc, mau=(.018, .018, .020), nham=.8, bong=0., tho_hon=2.5))
        if s.win or s.khung: s.vien_kinh()
        if s.win: s.lop = [{**L, 'tho_hon': 3.5} if L.get('kinh') else L for L in s.lop]      # gioăng đã che mép kính, chẻ thưa là đủ
        lop = s.lop; vl = son_xe(f'{s.ten}_SON', mau, lop, **kw); s.vl['son'] = vl
        s.vl_hoc.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*mau, 1)
        s.vl_hoc.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1
        f1 = cua_xe.tach(s, khoang_xe.KIEU, vx, vl, lop) if KHOANG else s.f1
        f = lambda x, y, z: s.khoet_mieng(f1(x, y, z), x, y, z); vx, dinh = vx * .80, int(dinh * .44)      # lưới mịn, giảm mạnh ở chỗ phẳng rồi chẻ lại đúng chỗ cong và mép sơn (chia_mep)
        s.khoi('VO', f, s.lo, s.hi, vx, s.than, vl, lop, dinh, mep=getattr(s, 'mep_', None)).location = (0, 0, -s.tam)
        o = s.khoi('VOHAM', s.vo_ham, *s.ham_hop, .013 if s.mW < .5 else .017, s.ham_e, vl, lop, 9000, goc=tuple(s.ham_g))
        s.xong()
    def vien_kinh(s, r=.021):
        """Gioăng cao su bo quanh từng ô kính, ôm theo mặt vỏ: mép kính tròn đều dù lưới vỏ thưa."""
        from skimage.measure import marching_cubes as mc
        vx = .05; co = min(1., s.hi[0] / 1.1); r = r * co; G_ = lambda g, P: np.stack([(g(*(P + d).T) - g(*(P - d).T)) / .008 for d in np.eye(3) * .004], 1)
        ax = [np.arange(a - 2 * vx, b + 2.01 * vx, vx, dtype='f4') for a, b in zip(s.lo, s.hi)]; v, m, _, _ = mc(luoi_sdf(s.f0, ax, vx), 0., spacing=(vx,) * 3, gradient_direction='ascent'); v = v + A(*[a[0] for a in ax])
        win = s.win if s.win is not None else s.khung; w = lambda x, y, z: win(x, y, z) - .012 * co; d = np.broadcast_to(w(*v.T), len(v)); am = d[m] > 0; t = m[am.any(1) & ~am.all(1)]; ke = {}; diem = {}
        for q in t:      # nối các đoạn đường mức thành vòng
            c = [tuple(sorted((int(q[i]), int(q[i - 1])))) for i in range(3) if (d[q[i]] > 0) != (d[q[i - 1]] > 0)]
            for i, j in (c, c[::-1]): ke.setdefault(i, []).append(j); k = d[i[0]] / (d[i[0]] - d[i[1]]); diem[i] = v[i[0]] * (1 - k) + v[i[1]] * k
        con = set(ke)
        while con:
            a = con.pop(); vong = [a]; kin = False
            while True:
                n = [q for q in ke[vong[-1]] if q in con]
                if not n: kin = a in ke[vong[-1]] and len(vong) > 8; break
                con.discard(n[0]); vong.append(n[0])
            if not kin: continue
            P = np.array([diem[q] for q in vong]); L = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); q = np.r_[0, np.cumsum(L)]; n = int(np.clip(q[-1] / (.050 * co), 24, 72)); P = np.stack([np.interp(np.linspace(0, q[-1], n, endpoint=False), q, np.r_[P[:, i], P[:1, i]]) for i in range(3)], 1)
            for lan in range(5):      # kéo về đúng giao của mép kính và mặt vỏ, xen kẽ vuốt cho đều
                if lan < 3: P = P * .5 + (np.roll(P, 1, 0) + np.roll(P, -1, 0)) * .25
                for g in (w, s.f0, w, s.f0): J = G_(g, P); P = P - np.clip(g(*P.T), -.03, .03)[:, None] * J / np.maximum((J * J).sum(1), .3)[:, None]
            N = G_(s.f0, P); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; T_ = np.roll(P, -1, 0) - np.roll(P, 1, 0); T_ /= np.linalg.norm(T_, axis=1)[:, None] + 1e-9; B = np.cross(T_, N)
            if np.abs(w(*P.T)).max() > .02: continue
            ra = P + np.sign((B * G_(w, P)).sum(1))[:, None] * B * .035 * co
            if KHOANG and np.percentile(s.f1(*ra.T), 90) > .04: continue      # khung cửa đã khoét rộng hơn ô kính: không để gioăng lơ lửng
            td = tron_td(1., 7); V = P[:, None] + B[:, None] * (td[None, :, :1] * r * 1.25) + N[:, None] * (td[None, :, 1:] * r * .8); v_, f_ = luoi_vong(V, True)
            if np.dot(np.cross(v_[f_[0][1]] - v_[f_[0][0]], v_[f_[0][2]] - v_[f_[0][0]]), v_[f_[0][0]] - P[0]) < 0: f_ = [q[::-1] for q in f_]
            s.g.them((v_, f_), s.M(s.vl_gioang) if s.vl_gioang else s.M('gioang', mau=(.016, .016, .018), nham=.38))
    def vien_hoc(s, by, r, R, vl='crom', day=.016, lui=.008, t0=-.17, dinh=0, det=1.):
        """Viền ôm miệng hốc bánh, bán kính R quanh tâm (y, r). dinh: số đinh tán rải đều; det: bề ngang so với bề dày."""
        for b in np.atleast_1d(by):
            t = np.linspace(t0, pi - t0, 40); P = s.hong_(b + R * np.cos(t), r + R * np.sin(t), lui); P[:, 0] = np.convolve(np.pad(P[:, 0], 2, 'edge'), np.ones(5) / 5, 'valid')
            s.g.them(quet(P, tron_td(day * det, 8, day), len_=(1, 0, 0), bo=day * .9), s.M(vl), True)
            if dinh: t = np.linspace(t0 + .12, pi - t0 - .12, dinh); s.dinh_tan(s.hong_(b + R * np.cos(t), r + R * np.sin(t), lui + day * .7), day * .55)
    def dinh_tan(s, P, r, vl='thep', N=(1, 0, 0), doi=True):
        """Đinh tán đầu tròn ở các điểm P, nhô theo hướng N."""
        v, f = tien(vom(r, 0, r * .6, 4), 8, 'x'); R = np.array(Vector((1, 0, 0)).rotation_difference(Vector(N)).to_matrix())
        for p in np.atleast_2d(P): s.g.them(bien((v, f), R, p), s.M(vl), doi)
    def nep(s, y0, y1, z, vl='crom', a=.024, b=.015, ben_=(1, -1), ra=.004):
        """Nẹp chạy dọc hông từ y0 tới y1 ở độ cao z (số hoặc hàm của y)."""
        yy = np.linspace(y0, y1, max(8, int(abs(y1 - y0) / .07))); g = quet(s.hong_(yy, z(yy) if callable(z) else 0 * yy + z, ra), tron_td(a, 8, b), bo=b * .9)
        for k in ben_: s.g.them(g if k > 0 else guong_x(g), s.M(vl))
    def _san_dat(s):
        """Nối nút nhún; thân tự nhấc vừa đủ khi chúi + nghiêng + há hàm sắp làm gầm hay cản chạm đất."""
        nh, ch, ng, _ = s.he; bpy.context.view_layer.update(); day = {}
        for o in s.goc.children_recursive:
            if o.type != 'MESH' or '_BANH_' in o.name or o.name.endswith('_GAM'): continue
            v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); M_ = np.array(o.matrix_world); z = (v.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3])[:, 2].min()
            k = o.parent == s.ham_e; day[k] = min(day.get(k, 9.), float(z))
        L, W_ = max(-s.lo[1], s.hi[1]) * ch, s.hi[0] * ng; g_ = f'{L:.3f}*abs(c)+{W_:.3f}*abs(n)'
        s.dk(s.than, 'location', f'{s.tam}+max(a*{nh:.2f},{g_}-{day[False] - .03:.3f},{g_}+{s.ha * 1.15:.3f}*h-{day[True] - .03:.3f})', 2, a='nhun', c='chui', n='nghieng', h='ham')
    def xong(s):
        s._dung_tay_lai()
        if KHOANG: import cua_xe; cua_xe.chi_tiet(s)
        if s.cho_: s.goc['cho_ngoi'] = json.dumps(s.cho_)
        if s.g.v: s.g.xong(f'{s.ten}_CHITIET', s.col, s.than, (0, 0, s.tam))
        if s.gh.v: s.gh.xong(f'{s.ten}_CAN', s.col, s.ham_e, tuple(s.ham_g))
        if s.g0.v: s.g0.xong(f'{s.ten}_GAM', s.col, s.goc)
        s._san_dat()
        for m in s.den_vl: s.dk(m.node_tree.nodes['SANG'].outputs[0], 'default_value', 'a', a='sang')

def kinh_xe(f0, wins, sau=.022):
    """Lõm vùng cửa kính xuống."""
    def f(x, y, z):
        d = f0(x, y, z); w = wins(x, y, z)
        return smax(d, -smax(w, -(d + sau), .008), .012)
    return f
def nhieu_min(fs):
    def f(*a):
        d = fs[0](*a)
        for g in fs[1:]: d = np.minimum(d, g(*a))
        return d
    return f
KINH = dict(mau=(.018, .035, .045), nham=.04, bong=1., kinh=1)
CROM = (.78, .79, .80)

# ═════════════════════════ 1. ĐOM ĐÓM ═════════════════════════
def dom_dom(col):
    s = Xe('dom_dom', col, nh=.45, chui_=.6, ngh=.45, lai=.72); LX = (.56, .82, .015); s.lo, s.hi = (-.74, -1.08, .14), (.74, 1.26, 1.12)
    r = .29; by = (-.60, .68); bx = .56
    ghe_z = .60
    def f0(x, y, z):
        ax = np.abs(x)
        d = elip(x, y, z, (0, -.52, .44), (.50, .50, .36))
        d = smin(d, hop3(x, y, z, (0, .04, .40), (.50, .70, .185), .13), .12)
        cn = smin(elip(x, y, z, (0, .72, .46), (.53, .47, .46)), 9., .01)
        d = smin(d, cn, .07)
        d = smax(d, -hop3(x, y, z, (0, .03, ghe_z + .5), (.8, .42, .5), .06), .07)
        for b in by: d = smin(d, elip(ax, y, z, (.55, b, .34), (.16, .40, .35)), .07)
        return smax(d, .19 - z, .05)
    def f1(x, y, z):
        d = f0(x, y, z); ax = np.abs(x)
        for b in by: d = smax(d, -np.maximum(tru_x(y, z, b, r, r + .065), (.36 if b < 0 else .40) - ax), .02)
        return d
    s.f0, s.f1 = f0, f1
    canh = lambda x, y, z: np.maximum(elip(x, y, z, (0, .72, .46), (.545, .485, .475)), .50 - z + .25 * np.maximum(y - .5, 0))
    cham = nhieu_min([lambda x, y, z, c=c: np.sqrt((np.abs(x) - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - c[3]
                      for c in ((.22, .66, .90, .095), (.40, .82, .70, .085), (.17, 1.0, .73, .07), (.42, .52, .72, .055))])
    s.lop = [dict(f=canh, mau=(.10, .34, .05), nham=.16, vien=(.02, (.95, .72, .10), 0.)),
             dict(f=lambda x, y, z: np.maximum(cham(x, y, z), canh(x, y, z) + .01), mau=(.98, .80, .10), nham=.2),
             dict(f=lambda x, y, z: np.where((y > .2) & (canh(x, y, z) < .02), x, 9.), khe=.007),
             dict(f=lambda x, y, z: np.where(z > .5, np.maximum(hop2(x, y, 0, -.60, .24, .24, .16), -9), 9.), khe=.005)]
    CR = (.95, .90, .66)
    s.mieng(.44, .285, .115, sau=.27, ha=.125, ban_le=.75, bulge=.02, lip=.032, mau=ma_xe(LX), mau_moi=(.17, .28, .02), rang=(6, 5),
            can=dict(rong=.33, cao=.034, day=.035, z=.262, vl=s.M('crom'), om=.22), khoang=.14)
    s.M('mi', mau=(.42, .62, .03), nham=.25, phu_bong=1); s.M('may', mau=(.10, .34, .05), nham=.2, phu_bong=1)
    s.gong = ('dong', 'kep')
    s.mat(.265, .73, .165, mong=(.95, .50, .04), xoe=.16, mo=70, duoi=66)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): s.banh(t, x, y, r, .19, 'hoa', y < 0, (.97, .93, .78))
    for y in by: s.cau_xe(y, r, .5, .03)
    G = s.g
    # râu đom đóm
    db = s.M('den_duoi', (.80, 1., .18), 9.); p0 = s.tren(.11, -.60)
    R_ = cong([p0 - A(0, 0, .02), p0 + A(.03, -.04, .20), p0 + A(.12, -.17, .37), p0 + A(.25, -.33, .40)], 22)
    if s.tuy.get('rau', True):      # râu là vật riêng: có khách thì cất đi, vì quả cầu nằm ngay trước mặt khách (thu.gan_ngoi)
        Q = Gom(); Q.them(ong(R_, .0125), s.M('nhua'), True); Q.them(cau(.052, R_[-1], 20), db, True); Q.xong(f'{s.ten}_RAU', s.col, s.than, (0, 0, s.tam))['an_khi_cho'] = 1
        G.them(tien([(.03, 0), (.035, .02), (.02, .05)], 14, 'z') and bien(tien([(.032, 0), (.034, .015), (.018, .04)], 14, 'z'), None, p0 - A(0, 0, .015)), s.M('crom'), True)
    # đuôi phát sáng
    G.them(bien(cau((.20, .17, .16), n=28), None, (0, 1.16, .42)), db)
    for i, (y, q) in enumerate(((1.125, .212), (1.205, .196), (1.275, .148))):
        t = np.linspace(0, 2 * pi, 36, endpoint=False); G.them(quet(np.stack([np.cos(t) * q, 0 * t + y, .42 + np.sin(t) * q * .8], 1), tron_td(.011, 8), (0, 1, 0), True), s.M('nhua'))
    # ghế, tay nắm, kính chắn thấp
    nem = s.M('nem', mau=(.36, .15, .06), nham=.5, go=.2, ti_le_go=40)
    G.them(hop((.38, .34, .04), .04, (0, .03, ghe_z + .015)), nem)
    for i in (-1, 0, 1): G.them(ong([(i * .15, -.26, ghe_z + .056), (i * .15, .32, ghe_z + .056)], .006), s.M('muc2', mau=(.2, .07, .03), nham=.6))
    G.them(ong(cong([(-.30, -.50, .76), (-.24, -.46, .92), (0, -.44, .95), (.24, -.46, .92), (.30, -.50, .76)], 30), .014), s.M('crom'))
    v = [[(x * (1 - .18 * k), -.50 + .055 * k, .74 + .19 * k * (1 - .25 * (x / .3) ** 2)) for k in np.linspace(0, 1, 6)] for x in np.linspace(-.29, .29, 14)]
    V = np.array(v); n1, n2 = V.shape[:2]
    G.them((V.reshape(-1, 3), [(i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j) for i in range(n1 - 1) for j in range(n2 - 1)]), s.M('kinh'))
    G.them(hop((.24, .28, .085), .07, (0, .67, .905)), nem)      # yên trên mu cánh: đầu khách nằm sau đôi mắt xe
    # bậc lên, xi nhan, đèn hậu
    G.them(quet([(.535, -.24, .27), (.535, .24, .27)], vuong_td(.05, .018, .012), bo=.03), s.M('crom'), True)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    p = s.truoc(.55, .52, 0.); s.den_nho(p + A(0, .01, 0), .032, xn)
    p = tia(f0, A((.52, 2, .55)), (0, -1, 0), 2.); s.den_nho(p[0], .04, dh, sg=1)
    s.bien_so(.985, .235, 'BUG 01', rong=.13, cao=.04) if False else None
    s.ghe((0, .42, .985), .40)
    s.vien_hoc(by, r, r + .082, 'dong', .0095, .004, t0=-.05)
    s.vo(LX, .0135, 38000); return s

# ═════════════════════════ 2. LAM LAM ═════════════════════════
def lam_lam(col):
    s = Xe('lam_lam', col, nh=.6, chui_=.6, ngh=.45); NG = (.008, .50, .48); KEM = (.93, .86, .68); s.lo, s.hi = (-.84, -1.85, .24), (.84, 1.80, 2.0)
    r = .33; bs = (.62, 1.00)
    cab = da_giac([(-1.66, .30), (-1.74, .55), (-1.70, .92), (-1.50, 1.12), (-1.27, 1.72), (-1.10, 1.86), (-.36, 1.86), (-.36, .30)], [.1, .2, .25, .22, .16, .2, .04, .05])
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(cab(y, z), hop2(x, y, 0, -.70, .66, 1.05, .40), .14), ax - .66 + .10 * np.maximum(z - 1.0, 0) + .15 * np.maximum(.6 - z, 0), .1)
        h = hop3(x, y, z, (0, .68, 1.17), (.72, 1.06, .74), .085)
        rong_ = hop3(x, y, z, (0, .72, 1.20), (.64, .98, .56), .06)          # lòng thùng
        rong_ = smin(rong_, hop3(x, y, z, (0, .68, 1.33), (1.2, .92, .31), .09), .01)   # ô thoáng hai bên
        rong_ = smin(rong_, hop3(x, y, z, (0, 1.6, 1.20), (.48, .5, .54), .09), .01)    # cửa sau
        h = smax(h, -rong_, .025)
        d = smin(d, h, .03)
        return smin(d, elip(ax, y, z, (.66, bs[1], .42), (.18, .50, .42)), .05)
    kt = lambda x, y, z: np.maximum(hop2(x, z, 0, 1.45, .47, .235, .10), y + 1.1)
    ks = lambda x, y, z: np.maximum(da_giac([(-1.20, 1.18), (-1.05, 1.68), (-.52, 1.68), (-.52, 1.18)], .09)(y, z), .4 - np.abs(x))
    win = nhieu_min([kt, ks]); s.win = win; f0k = kinh_xe(f0, win)
    def f1(x, y, z):
        d = f0k(x, y, z); ax = np.abs(x)
        d = smax(d, -np.maximum(tru_x(y, z, bs[1], r, r + .09), .42 - ax), .02)
        return smax(d, -np.maximum(np.maximum(tru_x(y, z, -.98, r, r + .09), ax - .30), z - .82), .02)
    s.f0, s.f1 = f0, f1
    cua = lambda x, y, z: np.where(np.abs(x) > .45, hop2(y, z, -.82, 1.08, .43, .68, .1), 9.)
    s.lop = [dict(f=lambda x, y, z: np.where(y < -.36, 1.065 - z, np.minimum(1.62 - z, .0 * z + np.abs(z - .95) - .055)), mau=KEM, nham=.25, vien=(.014, CROM, 1.)),
             dict(f=cua, khe=.006), dict(f=win, vien=(.026, (.02, .02, .02), 0.), **KINH)]
    s.mieng(.625, .37, .125, sau=.26, ha=.165, ban_le=.95, bulge=.025, lip=.04, mau=ma_xe(NG), mau_moi=(.86, .36, .24), rang=(8, 7),
            can=dict(rong=.55, cao=.042, day=.045, z=.435, vl=s.M('crom'), om=.45))
    s.M('mi', mau=(.02, .42, .42), nham=.25, phu_bong=1); s.M('may', mau=KEM, nham=.25, phu_bong=1)
    s.gong = ('may', 'don')
    s.mat(.365, .945, .185, mong=(.55, .24, .05), xoe=.12, mo=72, duoi=62)
    s.banh('T', 0., -.98, r, .22, 'day', True, (.008, .46, .45))
    for t, x in (('ST', bs[0]), ('SP', -bs[0])): s.banh(t, x, bs[1], r, .23, 'day', False, (.008, .46, .45))
    s.cau_xe(bs[1], r, .55, .035)
    G = s.g; go = s.M('go', mau=(.42, .22, .09), nham=.5, lem=.45, go=.3, ti_le_go=14)
    # càng bánh trước
    for x in (.15, -.15): s.g0.them(ong([(x, -.98, r), (x, -.92, .66)], .026), s.M('thep'))
    # băng ghế gỗ hai bên lòng thùng
    G.them(hop((.13, .88, .025), .012, (.48, .70, .92)), go, True); G.them(hop((.62, .95, .02), .01, (0, .70, .655)), s.M('gam'))
    # bạt cuộn & dây buộc
    bat = s.M('bat', mau=(.80, .42, .16), nham=.85, go=.4, ti_le_go=24)
    if not KHOANG: G.them(quet([(.735, -.18, 1.665), (.745, .68, 1.655), (.735, 1.54, 1.665)], tron_td(.052, 14), bo=.03), bat, True)
    for y in () if KHOANG else (.02, .68, 1.34):      # chở khách thì tháo bạt cho thấy mặt
        t = np.linspace(0, 2 * pi, 18, endpoint=False); G.them(quet(np.stack([.742 + np.cos(t) * .057, 0 * t + y, 1.66 + np.sin(t) * .057], 1), tron_td(.011, 6), (0, 1, 0), True), go, True)
    # chấn song ô thoáng
    for z in (1.10, 1.18): G.them(ong([(.695, -.2, z), (.695, 1.56, z)], .013), s.M('crom'), True)
    # giá nóc
    zr = 1.91
    for z in (zr + .035, zr + .12):
        P = bo_goc([(-.60, .42), (.60, .42), (.60, 1.62), (-.60, 1.62)], .16); G.them(ong(np.c_[P, np.full(len(P), z)], .016, True), s.M('crom'))
    for x, y in ((.60, .60), (.60, 1.02), (.60, 1.44), (.25, .42), (.25, 1.62)): G.them(ong([(x, y, zr - .03), (x, y, zr + .12)], .012), s.M('crom'), True)
    for i in range(5): G.them(hop((.555, .085, .014), .009, (0, .56 + i * .23, zr + .024)), go)
    s.guong_chieu(s.hong_(-1.27, 1.25), (.75, -1.42, 1.38), (.025, .062, .085))
    s.gat_nuoc(.20, 1.17, .34, -.35)
    s.tay_nam(-.50, 1.02, .055); s.tay_nam(-.50, 1.02, .055)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    s.den_nho(s.truoc(.53, .72), .036, xn); s.den_nho((.60, 1.735, .76), .045, dh, sg=1); s.den_nho((.60, 1.735, .64), .035, xn, sg=1)
    G.them(quet([(-.66, 1.78, .48), (.66, 1.78, .48)], vuong_td(.03, .04, .02), bo=.03), s.M('crom')); G.them(hop((.45, .12, .015), .012, (0, 1.80, .53)), s.M('thep'))
    s.bien_so(1.80, .40, 'LAM·88', rong=.15, cao=.045)
    # biển tên trên trán cabin
    p = s.truoc(0., 1.765); G.them(bien(hop((.30, .02, .05), .018), quay(x=-.35), p - A(0, .01, 0)), s.M('bien2', mau=(.82, .16, .12), nham=.3, phu_bong=1))
    s.chu('TEN', 'LAM LAM', .085, p - A(0, .034, -.002), (pi / 2 - .35, 0, 0), s.M('chu', mau=KEM, nham=.4))
    G.them(hop((.50, .54, .065), .05, (0, 1.02, zr + .10)), s.M('dem', mau=(.80, .30, .20), nham=.6))
    s.ghe((0, .56, zr + .160), .72)
    for y0, y1 in ((-1.45, -1.275), (-1.215, -.425)): s.nep(y0, y1, 1.065, a=.014, b=.010)      # nẹp eo, rời ở mép cửa
    for z in (.893, 1.007): s.nep(-.32, 1.68, z, a=.010, b=.008)
    s.vien_hoc(bs[1], r, r + .118, day=.011)
    s.vo(NG, .0195, 42000); return s

# ═════════════════════════ 3. BÁC BUÝT ═════════════════════════
def bac_buyt(col):
    s = Xe('bac_buyt', col, nh=.6, chui_=.4, ngh=.4, lai=.9); CAM = (.90, .235, .012); KEM = (.95, .87, .68); s.lo, s.hi = (-1.30, -2.80, .34), (1.30, 2.70, 3.0)
    r = .60; bx = .97; by = (-1.38, 1.48)
    ben = da_giac([(-2.55, .44), (-2.68, .85), (-2.62, 1.55), (-2.32, 2.54), (-1.82, 2.88), (1.92, 2.88), (2.46, 2.48), (2.58, 1.3), (2.45, .44)], [.12, .3, .45, .4, .6, .6, .6, .45, .18])
    mt = da_giac([(-1.05, .44), (-1.16, .80), (-1.16, 1.45), (-1.04, 2.40), (-.70, 2.90), (.70, 2.90), (1.04, 2.40), (1.16, 1.45), (1.16, .80), (1.05, .44)], [.1, .2, .35, .4, .5, .5, .4, .35, .2, .1])
    def f0(x, y, z):
        d = smax(smax(ben(y, z), hop2(x, y, 0, -.05, 1.16, 2.64, .60), .12), mt(x, z), .12)
        for b in by: d = smin(d, smax(np.maximum(tru_x(y, z, b, r, r + .17), np.abs(np.abs(x) - 1.0) - .19), .40 - z, .11), .12)
        return d
    kt = lambda x, y, z: np.maximum(hop2(np.abs(x), z, .455, 2.10, .405, .30, .15), y + 1.6)
    ds = [(-.90 + i * .80) for i in range(4)]
    kb = nhieu_min([lambda x, y, z, c=c: np.maximum(hop2(y, z, c, 2.05, .33, .28, .13), .6 - np.abs(x)) for c in ds] +
                   [lambda x, y, z: np.maximum(hop2(y, z, -1.70, 2.05, .30, .28, .13), .6 - np.abs(x)), lambda x, y, z: np.maximum(hop2(x, z, 0, 2.05, .70, .28, .14), 1.8 - y)])
    # cửa gấp bên phải (-X)
    win = nhieu_min([kt, kb])
    if KHOANG:      # cửa mở được: kính nằm gọn trong từng cánh, không vắt ngang khe cửa
        cu, ben_p = win, nhieu_min([lambda x, y, z, c=c, w=w: hop2(y, z, c, 2.05, w, .28, min(w * .9, .13)) for c, w in ((-.90, .33), (-.135, .115), (.235, .115), (.755, .275), (1.50, .33))])
        win = lambda x, y, z: np.where((x < -.6) & (y > -.8) & (y < 1.4), ben_p(x, y, z), cu(x, y, z))
    s.win = win; f0k = kinh_xe(f0, win)
    def f1(x, y, z):
        d = f0k(x, y, z)
        for b in by: d = smax(d, -np.maximum(tru_x(y, z, b, r, r + .12), (.47 if b < 0 else .62) - np.abs(x)), .045)
        return d
    s.f0, s.f1 = f0, f1
    s.lop = [dict(f=lambda x, y, z: 1.66 - z, mau=KEM, nham=.24, vien=(.022, CROM, 1.)),
             dict(f=lambda x, y, z: np.maximum(np.abs(z - 1.52) - .035, -2.05 - y), mau=(.36, .07, .03), nham=.25),
             dict(f=lambda x, y, z: np.where(x < -.6, hop2(y, z, .05, 1.47, .37, .93, .12), 9.), khe=.009),
             dict(f=lambda x, y, z: np.where((x < -.6) & (np.abs(z - 1.47) < .92), y - .05, 9.), khe=.007),
             dict(f=win, vien=(.020, (.02, .02, .02), 0.), **KINH)]
    s.mieng(.80, .68, .21, sau=.40, ha=.25, ban_le=1.30, bulge=.035, lip=.058, mau=ma_xe(CAM), mau_moi=(.30, .07, .02), rang=(9, 8),
            can=dict(rong=1.06, cao=.072, day=.08, z=.505, vl=s.M('crom'), om=.62))
    s.M('mi', mau=(.84, .20, .012), nham=.22, phu_bong=1); s.M('may', mau=(.95, .90, .78), nham=.24, phu_bong=1)
    s.mat(.60, 1.44, .315, mong=(.28, .15, .05), xoe=.10, mo=60, duoi=60, may_day=.12)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): s.banh(t, x, y, r, .36, 'chup', y < 0, KEM)
    for y in by: s.cau_xe(y, r, .9)
    G = s.g
    # ria mép = nan ga-lăng cong
    for i in range(4 if s.tuy.get('ria', True) else 0):
        t = np.linspace(0, 1, 26); xx = .035 + t * (.43 - .035 * i); zz = 1.135 + .066 * (i - 1) * (1 - .35 * t) - .16 * np.sin(t * pi * .62) ** 2 * (1 - .12 * i) + .10 * t ** 4
        tl = np.sin(np.clip(t * .93 + .07, 0, 1) * pi) ** .6
        P = s.truoc(xx, zz, .075); td = tron_td(1., 10)
        V = P[:, None] + np.stack([0 * td[:, 0] * tl[:, None], td[:, 0] * .036 * tl[:, None], td[:, 1] * .031 * tl[:, None]], -1)
        v, f = luoi_vong(V, nap=(True, True)); G.them((v, [k[::-1] for k in f]), s.M('crom'), True)
    G.them(bien(cau((.10, .08, .085), n=24), None, s.truoc(0., 1.23, .06)), s.M('dong'))       # mũi: huy hiệu tròn trơn
    # nẹp crôm ngang hông, chừa cửa; viền crôm ôm miệng hốc bánh
    for bn, y0, y1 in ((1, -1.28 if KHOANG else -2.02, 2.16), (-1, -2.02, -.37), (-1, .47, 2.16)):
        yy = np.linspace(y0, y1, max(8, int((y1 - y0) / .09))); g = quet(s.hong_(yy, 0 * yy + 1.668, .004), tron_td(.024, 8, .015), bo=.014); G.them(g if bn > 0 else guong_x(g), s.M('crom'))
    s.vien_hoc(by, r, r + .150, day=.017)
    # biển tuyến
    p = s.truoc(0., 2.60); G.them(bien(hop((.56, .06, .10), .04), quay(x=-.50), p + A(0, .01, 0)), s.M('nhua'))
    s.chu('TUYEN', 'CITY – FOREST', .135, p - A(0, .052, -.024), (pi / 2 - .50, 0, 0), s.M('den_bien', (1., .72, .25), 3.))
    s.gat_nuoc(.40, 1.84, .46, -.45); s.guong_chieu(s.hong_(-2.16, 1.90), (1.22, -2.42, 2.05), (.05, .11, .18))
    # giá nóc: đệm gỗ
    z0 = 2.895; go = s.M('go', mau=(.45, .24, .10), nham=.5, lem=.45, go=.3, ti_le_go=10)
    for i in range(7): G.them(hop((.80, .10, .02), .012, (0, .22 + i * .24, z0 + .055)), go)
    for x in (.45, .0): G.them(hop((.03, .84, .03), .01, (x, .92, z0 + .008)), s.M('thep'), x > 0)
    for z in (z0 + .08, z0 + .16):
        P = bo_goc([(-.86, .06), (.86, .06), (.86, 1.80), (-.86, 1.80)], .2); G.them(ong(np.c_[P, np.full(len(P), z)], .028, True), s.M('crom'))
    for y in (.28, .93, 1.58): G.them(ong([(.86, y, z0 - .22), (.86, y, z0 + .16)], .022), s.M('crom'), True)
    # thang sau, đèn, tay nắm, máng nước
    for x in (.62, .92): G.them(ong(cong([(x, 2.66, .85), (x, 2.70, 1.5), (x, 2.62, 2.3), (x, 2.26, 2.84), (x, 2.02, 2.93)], 20), .018), s.M('crom'))
    for z in np.linspace(1.0, 2.25, 5): G.them(ong([(.62, 2.69 - .08 * max(0, z - 1.5), z), (.92, 2.69 - .08 * max(0, z - 1.5), z)], .018), s.M('crom'))
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    s.den_nho(s.truoc(.93, 1.0), .055, xn); sau_ = lambda x, z: tia(f0, A((x, 5, z)), (0, -1, 0), 4.)[0]
    s.den_nho(sau_(.86, 1.0), .075, dh, sg=1); s.den_nho(sau_(.86, .82), .055, xn, sg=1)
    P = np.array([sau_(x, .56) + A(0, .04, 0) for x in np.linspace(-1.0, 1.0, 21)]); G.them(quet(P, vuong_td(.06, .07, .04), bo=.05), s.M('crom'))
    s.bien_so(sau_(0, .8)[1] + .02, .80, 'BB–1975', rong=.24, cao=.075)
    s.tay_nam(-.06, 1.40, .05, doi=False, ben_=-1); s.tay_nam(.16, 1.40, .05, doi=False, ben_=-1)
    for y in by: G.them(hop((.13, .012, .13), .01, (bx, y + r + .16, .42)), s.M('cao_su'), True)
    G.them(hop((.74, .78, .09), .07, (0, .94, z0 + .155)), s.M('dem', mau=(.10, .30, .32), nham=.6))
    s.ghe((0, .22, z0 + .235), 1.0)
    s.vo(CAM, .027, 38000); return s

# ═════════════════════════ 4. LỬA NHỎ ═════════════════════════
def cuu_hoa(col):
    s = Xe('cuu_hoa', col, nh=.6, chui_=.4, ngh=.4, lai=.9); DO = (.66, .012, .012); TR = (.92, .90, .84); s.lo, s.hi = (-1.26, -2.75, .36), (1.26, 2.62, 2.66)
    r = .60; bx = .95; by = (-1.34, 1.42)
    cab = da_giac([(-2.50, .44), (-2.62, .85), (-2.57, 1.55), (-2.36, 2.30), (-2.10, 2.52), (-.42, 2.52), (-.33, 2.41), (-.33, .44)], [.1, .25, .4, .3, .3, .12, .12, .05])
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(cab(y, z), hop2(x, y, 0, -1.03, 1.12, 1.59, .40), .09), ax - 1.12 + .09 * np.maximum(z - 1.5, 0), .1)
        d = smin(d, hop3(x, y, z, (0, 1.04, 1.40), (1.10, 1.44, .84), .13), .01)
        d = smin(d, hop3(x, y, z, (0, 0, .78), (.85, 2.35, .25), .05), .01)
        for b in by: d = smin(d, smax(np.maximum(tru_x(y, z, b, r, r + .17), np.abs(ax - .98) - .19), .40 - z, .10), .08)
        return d
    kt = lambda x, y, z: np.maximum(da_giac([(-.90, 1.74), (-.82, 2.30), (.82, 2.30), (.90, 1.74)], .16)(x, z), y + 1.7)
    ks = nhieu_min([lambda x, y, z: np.maximum(da_giac([(-2.18, 1.70), (-2.00, 2.26), (-1.50, 2.26), (-1.50, 1.70)], .12)(y, z), .6 - np.abs(x)),
                    lambda x, y, z: np.maximum(hop2(y, z, -.89, 1.98, .37, .28, .11), .6 - np.abs(x))])
    tu_ = [(.16, .42, .78, 2.00), (1.06, .38, 1.46, 2.00), (1.92, .38, 1.46, 2.00)]     # khoang cửa cuốn (tâm y, nửa rộng, z0, z1)
    kh = nhieu_min([lambda x, y, z, c=c: np.maximum(hop2(y, z, c[0], (c[2] + c[3]) / 2, c[1], (c[3] - c[2]) / 2, .05), .8 - np.abs(x)) for c in tu_])
    win = nhieu_min([kt, ks]); s.win = win; f0k = kinh_xe(kinh_xe(f0, win), kh, .06)
    def f1(x, y, z):
        d = f0k(x, y, z)
        for b in by: d = smax(d, -np.maximum(tru_x(y, z, b, r, r + .12), (.45 if b < 0 else .60) - np.abs(x)), .04)
        return d
    s.f0, s.f1 = f0, f1
    cua = nhieu_min([lambda x, y, z: np.where(np.abs(x) > .7, da_giac([(-2.27, 1.42), (-2.06, 2.35), (-1.38, 2.35), (-1.38, 1.42)], .1)(y, z), 9.),
                     lambda x, y, z: np.where(np.abs(x) > .7, hop2(y, z, -.88, 1.885, .45, .465, .1), 9.)])
    s.lop = [dict(f=lambda x, y, z: np.maximum(2.385 - z, y + .335), mau=TR, nham=.25, vien=(.014, CROM, 1.)),
             dict(f=lambda x, y, z: np.maximum(np.maximum(np.abs(z - 1.50) - .06, .95 - np.abs(x)), y - 2.38), mau=TR, nham=.25),
             dict(f=cua, khe=.008), dict(f=kh, mau=(.25, .25, .26), nham=.5, bong=0., vien=(.025, CROM, 1.)), dict(f=win, vien=(.032, (.02, .02, .02), 0.), **KINH)]
    s.mieng(.81, .68, .21, sau=.40, ha=.25, ban_le=1.25, bulge=.035, lip=.056, mau=ma_xe(DO), mau_moi=(.92, .42, .34), rang=(8, 7),
            can=dict(rong=1.04, cao=.075, day=.085, z=.51, vl=s.M('crom'), om=.5))
    s.M('mi', mau=(.58, .02, .025), nham=.22, phu_bong=1); s.M('may', mau=(.95, .62, .06), nham=.25, phu_bong=1)
    s.gong = ('dong', 'loe')
    s.mat(.59, 1.44, .32, mong=(.03, .24, .62), xoe=.08, mo=76, duoi=68)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): s.banh(t, x, y, r, .36, 'lo', y < 0, (.95, .62, .06))
    for y in by: s.cau_xe(y, r, .9)
    G = s.g; cr = s.M('crom'); nh = s.M('nhom', mau=(.62, .63, .65), nham=.32, kim_loai=1, lem=.15)
    for c in tu_:                                                # nan cửa cuốn
        n = int((c[3] - c[2]) / .062)
        for i in range(n): G.them(quet([(1.056, c[0] - c[1] + .012, c[2] + .03 + i * .062), (1.056, c[0] + c[1] - .012, c[2] + .03 + i * .062)], vuong_td(.014, .029, .012)), nh, True)
        G.them(ong([(1.085, c[0] - .1, c[2] + .06), (1.085, c[0] + .1, c[2] + .06)], .014), cr, True)
    # mặt nạ giữa hai mắt: loa + lưới thông gió tròn
    p = s.truoc(0., 1.42)
    for i, q in enumerate((.115, .07)):
        t = np.linspace(0, 2 * pi, 36, endpoint=False); G.them(quet(s.truoc(np.cos(t) * q, 1.42 + np.sin(t) * q, .012 + .008 * i), tron_td(.015, 8), (0, 1, 0), True), cr)
    G.them(cau((.05, .03, .045), p - A(0, .02, 0), 18), s.M('dong'))
    # dàn đèn ưu tiên
    G.them(hop((.72, .11, .03), .025, (0, -2.24, 2.435)), cr)
    xd, cam = s.M('den_xanh', (.03, .18, 1.), 7.), s.M('den_cam', (1., .35, .02), 5.)
    for x, v in ((.52, xd), (.27, cam)):
        G.them(bien(cau((.11, .10, .10), n=24, tren=pi / 2), None, (x, -2.24, 2.46)), v, True); G.them(bien(tien([(.12, 0), (.12, .015), (.10, .025)], 24, 'z'), None, (x, -2.24, 2.455)), cr, True)
    v, f = tien([(.0, .13), (.035, .125), (.055, .06), (.085, .01), (.095, 0), (.08, .0), (.0, .03)], 24, 'z'); G.them((v * .85 + A(0, -2.24, 2.45), f), s.M('dong'))
    # thang trên nóc thùng
    P = lambda y: 2.44 + (y + .55) * .085
    for tang, (xr, y0, y1, dz) in enumerate(((.36, .62, 2.62, .0), (.28, .58, 2.40, .105))):
        for z in (0, .15): G.them(quet([(xr, y0, P(y0) + dz + z), (xr, y1, P(y1) + dz + z)], vuong_td(.026, .032, .018), bo=.02), nh, True)
        for y in np.arange(y0 + .12, y1, .27):
            G.them(ong([(-xr, y, P(y) + dz + .02), (xr, y, P(y) + dz + .02)], .024), nh)
            G.them(ong([(xr, y, P(y) + dz), (xr, min(y + .13, y1), P(y) + dz + .15)], .013), nh, True)
    G.them(bien(tien([(.42, 0), (.42, .07), (.34, .10), (.34, .16), (.2, .2)], 36, 'z'), None, (0, 1.55, 2.22)), s.M('son2', mau=DO, nham=.25, phu_bong=1)); G.them(hop((.30, .05, .16), .03, (0, .72, 2.38)), cr); G.them(hop((.44, .06, .16), .03, (0, 2.05, 2.42)), s.M('son2'))
    # vòi rồng cuộn hai bên nóc & lăng phun
    voi = s.M('voi', mau=(.88, .74, .42), nham=.8, go=.3, ti_le_go=60)
    for k in range(4):
        P_ = bo_goc([(.60, -.12 + k * .05), (1.0, -.12 + k * .05), (1.0, 1.08 - k * .05), (.60, 1.08 - k * .05)], .2); P_[:, 0] = .8 + (P_[:, 0] - .8) * (1 - k * .24)
        G.them(ong(np.c_[P_, np.full(len(P_), 2.27)], .036, True, n=8), voi, True)
    G.them(bien(tien([(.05, 0), (.045, .2), (.028, .42), (.036, .5), (.03, .5)], 20, 'y'), quay(z=.1), (.74, 1.32, 2.29)), s.M('dong'), True)
    # tang cuộn vòi phía sau, van đồng
    G.them(tien([(.34, -.30), (.34, -.27), (.10, -.26), (.10, .26), (.34, .27), (.34, .30)], 36) and bien(tien([(.36, -.32), (.36, -.28), (.10, -.27), (.10, .27), (.36, .28), (.36, .32)], 40), None, (0, 2.60, 1.50)), s.M('son2'))
    for i in range(7): G.them(bien(tien([(.2 , -.04), (.30, -.03), (.30, .03), (.2, .04)], 32), None, (-.24 + i * .08, 2.60, 1.50)), voi)
    for x in (.62, .85): G.them(bien(tien([(.075, 0), (.075, .05), (.05, .06), (.05, .14), (.065, .14), (.065, .19), (.0001, .19)], 20, 'y'), None, (x, 2.46, .90)), s.M('dong'), True)
    G.them(quet([(-1.08, 2.52, .62), (1.08, 2.52, .62)], vuong_td(.13, .035, .03), bo=.05), nh)
    s.guong_chieu(s.hong_(-2.20, 1.84), (1.20, -2.40, 2.02), (.05, .11, .18)); s.gat_nuoc(.35, 1.78, .48, -.45)
    s.tay_nam(-1.50, 1.60, .06); s.tay_nam(-.56, 1.60, .06)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    s.den_nho(s.truoc(.92, 1.0), .055, xn); s.den_nho((.90, 2.48, 2.0), .06, xd, sg=1); s.den_nho((.90, 2.48, 1.26), .07, dh, sg=1); s.den_nho((.90, 2.48, 1.08), .05, xn, sg=1)
    for sg, q in ((1, pi / 2), (-1, -pi / 2)): s.chu(f'CHU{sg}', 'FIRE', .155, (sg * 1.10, 1.02, 2.105), (pi / 2, 0, q), s.M('chu', mau=(.98, .80, .25), nham=.3))
    s.bien_so(2.49, .84, 'LN–114', rong=.22, cao=.07)
    s.ghe((0, -1.0, 2.725), .75)
    G.them(hop((.62, .48, .11), .07, (0, -.74, 2.625)), s.M('dem', mau=(.95, .62, .06), nham=.6))   # đệm nóc cabin
    s.vien_hoc(by, r, r + .150, day=.017)
    yy = np.linspace(-.16, 2.34, 21); s.dinh_tan(s.hong_(yy, 0 * yy + 2.095, .002), .016, 'dong')      # hàng đinh đồng dưới mép thùng
    s.nep(-.20, 2.38, 2.165, 'dong', a=.012, b=.009)
    s.vo(DO, .026, 37000); return s

# ═════════════════════════ 5. BẾN ÚT ═════════════════════════
def ben_ut(col):
    s = Xe('ben_ut', col, dict(ben=(0., 0., 1., 'nâng thùng ben')), nh=.6, chui_=.45, ngh=.4, lai=.9); VA = (.96, .50, .008); DE = (.03, .031, .034); s.lo, s.hi = (-1.24, -2.62, .44), (1.24, .15, 2.66)
    r = .62; bx = .97; by = (-1.24, 1.28)
    mui = da_giac([(-2.36, .52), (-2.48, .90), (-2.43, 1.52), (-2.18, 1.76), (-.9, 1.88), (-.9, .52)], [.1, .25, .3, .28, .02, .02])
    cab = da_giac([(-1.32, .62), (-1.32, 1.75), (-1.12, 2.42), (-.98, 2.56), (-.12, 2.56), (0, 2.44), (.02, .62)], [.02, .1, .2, .2, .15, .15, .05])
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(mui(y, z), hop2(x, y, 0, -1.38, .88, 1.10, .28), .10), hop2(x, z, 0, 1.18, .88, .72, .26), .08)
        c = smax(smax(cab(y, z), hop2(x, y, 0, -.65, 1.0, .68, .16), .07), ax - 1.0 + .10 * np.maximum(z - 1.6, 0), .07)
        d = smin(d, c, .05)
        return smin(d, smax(np.maximum(tru_x(y, z, by[0], r, r + .22), np.abs(ax - .95) - .22), .70 - z, .07), .07)
    kt = lambda x, y, z: np.maximum(da_giac([(-.80, 1.96), (-.74, 2.38), (.74, 2.38), (.80, 1.96)], .12)(x, z), np.maximum(y + .8, 1.8 - z))
    ks = lambda x, y, z: np.maximum(da_giac([(-1.10, 1.78), (-.96, 2.34), (-.24, 2.34), (-.24, 1.78)], .11)(y, z), .6 - np.abs(x))
    win = nhieu_min([kt, ks, lambda x, y, z: np.maximum(hop2(x, z, 0, 2.20, .5, .12, .06), -.2 - y)]); s.win = win; f0k = kinh_xe(f0, win)
    def f1(x, y, z):
        d = f0k(x, y, z)
        return smax(d, -np.maximum(np.maximum(tru_x(y, z, by[0], r, r + .13), .44 - np.abs(x)), y + .42), .025)
    s.f0, s.f1 = f0, f1
    s.lop = [dict(f=lambda x, y, z: np.maximum(z - .84, -1.0 - y), mau=DE, nham=.4, bong=.2),
             dict(f=lambda x, y, z: np.where(np.abs(x) > .8, da_giac([(-1.18, 1.62), (-1.02, 2.42), (-.14, 2.42), (-.14, .92), (-.36, .92), (-.52, 1.40), (-.80, 1.62)], .08)(y, z), 9.), khe=.008),
             dict(f=lambda x, y, z: np.maximum(np.maximum(np.abs(x) - .20, 1.66 - z), y + 1.36), mau=DE, nham=.35, bong=.6),
             dict(f=win, vien=(.03, (.02, .02, .02), 0.), **KINH)]
    s.mieng(.90, .62, .205, sau=.38, ha=.25, ban_le=1.15, bulge=.035, lip=.056, mau=ma_xe(VA), mau_moi=(.36, .12, .03), rang=(7, 6), rang_duoi=1.5,
            can=dict(rong=1.06, cao=.09, day=.09, z=.60, vl=s.M('nhua'), om=.30, r=.05))
    s.M('mi', mau=(.88, .46, .02), nham=.28, phu_bong=1); s.M('may', mau=DE, nham=.35, phu_bong=.5)
    s.gong = ('den_bong', 'dinh')
    s.mat(.49, 1.50, .295, mong=(.50, .20, .05), xoe=.05, mo=48, duoi=52, may_day=.15, xam=.10)
    for i, y in enumerate(by):
        for tn, sg in (('T', 1), ('P', -1)): s.banh(f'{"TS"[i]}{tn}', sg * bx, y, r, .40, 'tai', i == 0, VA)
        s.cau_xe(y, r, .9, .06)
    G = s.g; cr, th, gm = s.M('crom'), s.M('thep'), s.M('gam'); vg = s.M('son2', mau=VA, nham=.28, phu_bong=1, lem=.12)
    # vằn cảnh báo trên cản (theo hàm)
    P = s.can_P
    for i in range(1, 40, 4):
        V = []
        for j, k in zip(range(i, i + 3), (-1, 0, 1)):      # vằn nằm đúng trên mặt cong của cản
            T_ = P[min(j + 1, 40)] - P[max(j - 1, 0)]; n = A(T_[1], -T_[0], 0) / math.hypot(T_[0], T_[1]); n = n if n[1] < 0 else -n; V += [P[j] + n * .094 + A(-.022, 0, -.046), P[j] + n * .094 + A(.022, 0, .046)]
        V = np.array(V); W_ = np.vstack([V, V + A(0, .03, 0)])
        F = [(0, 2, 3, 1), (2, 4, 5, 3), (0, 1, 7, 6), (4, 10, 11, 5), (1, 3, 9, 7), (3, 5, 11, 9), (0, 6, 8, 2), (2, 8, 10, 4)]
        s.gh.them((W_, F), vg)
    for x in (.42,): s.gh.them(bien(ong(cong([(0, 0, 0), (0, -.09, 0), (0, -.09, -.08), (0, 0, -.08)], 14), .017), None, s.truoc(x, .58, .10)), s.M('do', mau=(.6, .03, .03), nham=.35, phu_bong=.6), True)
    # ga-lăng khe dọc giữa mắt
    for x in (-.06, 0, .06): G.them(ong(s.truoc(np.full(6, x), np.linspace(1.22, 1.62 - abs(x) * .3, 6), .012), .020), cr)
    # khung gầm + bậc thang + bình dầu
    s2 = lambda *a: G.them(hop(*a), gm)
    for x in (.38, -.38): s2((.07, 1.75, .12), .02, (x, .50, .98))
    for y in (.1, .8, 2.1): s2((.36, .05, .07), .02, (0, y, .98))
    v, f = tien([(.20, -.24), (.23, -.21), (.23, .21), (.20, .24)], 28, 'y'); G.them((v + A(.80, .27, .86), f), cr, True)
    for y in (.15, .39): G.them(bien(quet(np.stack([np.cos(np.linspace(0, 2 * pi, 24, endpoint=False)) * .236, np.zeros(24), np.sin(np.linspace(0, 2 * pi, 24, endpoint=False)) * .236], 1), vuong_td(.012, .025, .006), (0, 1, 0), True), None, (.80, y, .86)), gm, True)
    for z in (.56, .80): G.them(hop((.10, .16, .02), .012, (1.0, -.22, z)), th, True)
    for y in (-.36, -.08): G.them(ong([(1.0, y, .56), (.97, y, 1.0)], .02), th, True)
    # ống xả đứng (sau cabin, hai bên)
    G.them(ong(cong([(.90, .13, 1.0), (.90, .13, 1.5), (.90, .13, 2.24), (.92, .16, 2.38), (.96, .26, 2.46)], 26), .065, n=16), cr, True)
    G.them(bien(tien([(.09, 0), (.10, .03), (.10, .52), (.09, .55)], 24, 'z'), None, (.90, .13, 1.60)), th, True)
    # đèn nóc cabin, còi, gương, gạt nước
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    for x in (.0, .24, .48): G.them(bien(cau((.05, .07, .035), n=16), None, (x, -.86, 2.565)), xn, x > 0)
    s.guong_chieu(s.hong_(-1.08, 1.84), (1.12, -1.26, 2.08), (.05, .12, .19), 'nhua')
    s.gat_nuoc(.30, 2.0, .36, -.6); s.tay_nam(-.28, 1.60, .06)
    s.den_nho(s.truoc(.98, 1.18, .01), .06, xn)
    # --- thùng ben (bản lề phía sau)
    bl = A(0, 2.10, 1.34); be = s.rong('BEN', s.than, bl - A(0, 0, s.tam)); s.dk(be, 'rotation_euler', 'a*-.80', 0, a='ben')
    def ft(x, y, z):
        ax = np.abs(x); lo = .10 * (z - 1.42)
        ng = smax(smax(da_giac([(.34, 1.34), (.27, 2.28), (2.48, 2.20), (2.28, 1.34)], .07)(y, z), ax - 1.08 - lo, .07), 1.34 - z, .03)
        tr = smax(smax(da_giac([(.45, 1.47), (.39, 2.8), (2.50, 2.8), (2.20, 1.47)], .08)(y, z), ax - .98 - lo, .05), 1.47 - z, .05)
        gan = np.minimum(np.minimum.reduce([hop2(y, z, c, 1.82, .06, .36, .04) for c in (.55, 1.05, 1.55, 2.05)]), hop2(y, z, 1.3, 2.15, 1.6, .065, .05))
        ng = smin(ng, np.maximum(np.maximum(gan, ax - 1.14 - lo), .8 - ax), .03)
        d = smax(ng, -tr, .03)
        return d
    da_giac_long = da_giac([(.42, 1.44), (.36, 2.8), (2.55, 2.8), (2.23, 1.44)], .08)      # lòng thùng: thép trần
    lopb = [dict(f=lambda x, y, z: np.maximum(z - 1.44, 1.0 - np.abs(x)), mau=DE, nham=.4, bong=.3),
            dict(f=lambda x, y, z: np.maximum(np.maximum(np.abs(x) - 1.01 - .10 * (z - 1.42), z - 2.16), da_giac_long(y, z)), mau=(.30, .29, .28), nham=.45, kim=.7, bong=0.)]
    s.khoi('THUNG', ft, (-1.30, .15, 1.28), (1.30, 2.60, 2.40), .024, be, son_xe(f'{s.ten}_SONTHUNG', s.tuy.get('son', VA), lopb), lopb, 17000, goc=tuple(bl))
    # rơm bó chất cao trong thùng: khách ngồi trên, đầu gác qua nóc cabin
    Gt = Gom(); rom, day_ = s.M('rom', mau=(.93, .70, .26), nham=.85), s.M('day', mau=(.62, .14, .06), nham=.7)
    for z, hx, y0, y1 in ((1.69, .46, .50, 2.14), (2.13, .42, .62, 2.06), (2.57, .37, .80, 2.0)):
        for x in (-hx, hx):
            Gt.them(hop((hx * .985, (y1 - y0) / 2, .225), .09, (x, (y0 + y1) / 2, z)), rom)
            for u in (.25, .75): Gt.them(hop((hx * .985 + .008, .03, .233), .09, (x, y0 + (y1 - y0) * u, z)), day_)
    Gt.them(tien([(.05, -1.0), (.05, 1.0)], 16) and bien(tien([(.05, -1.0), (.05, 1.0)], 16), None, tuple(bl)), th)
    Gt.xong(f'{s.ten}_THUNGCT', s.col, be, tuple(bl))
    # ben thủy lực: hai ống lồng, tự nhắm vào nhau
    a0, b0 = A(0, .55, 1.0), A(0, .66, 1.32)
    e0 = s.rong('XILANH', s.than, a0 - A(0, 0, s.tam)); e1 = s.rong('PITTONG', be, b0 - bl)
    m0 = s.rong('XILANH_MOC', s.than, a0 - A(0, 0, s.tam)); m1 = s.rong('PITTONG_MOC', be, b0 - bl)    # mốc riêng để hai ống không phụ thuộc vòng
    for e_, d_ in ((e0, m1), (e1, m0)):
        c = e_.constraints.new('DAMPED_TRACK'); c.target = d_; c.track_axis = 'TRACK_Z'
    for e_, rr, L, m_, t_ in ((e0, .085, .14, vg, 'a'), (e1, .055, .12, cr, 'b')):
        o = Gom(); o.them(tien([(rr, -.03), (rr, 1.0)], 20, 'z'), m_); ob = o.xong(f'{s.ten}_BENTL_{t_}', s.col, e_); s.dk(ob, 'scale', f'.16+{.72 if t_ == "a" else .95}*b', 2, b='ben')
    # đuôi: đèn, chắn bùn, biển
    G.them(hop((.95, .04, .07), .03, (0, 2.24, .98)), gm); s.den_nho((.80, 2.28, .98), .05, dh, sg=1); s.den_nho((.62, 2.28, .98), .04, xn, sg=1); s.bien_so(2.29, .98, 'BEN–60', rong=.2, cao=.055)
    G.them(hop((.18, .015, .24), .012, (bx, 2.22, .72)), s.M('cao_su'), True)
    s.ghe((0, .98, 2.79), .85, be, tuple(bl))
    s.vien_hoc(by[0], r, r + .178, 'cao_su', day=.030, lui=.006, t0=.16, dinh=9)      # vè cao su bắt đinh
    s.vo(VA, .024, 34000); return s

# ═════════════════════════ 6. GIÓ ═════════════════════════
def gio(col):
    s = Xe('gio', col, nh=.35, chui_=.4, ngh=.3, lai=.8); TI = (.23, .022, .54); BA = (.70, .71, .76); s.lo, s.hi = (-1.05, -2.02, .18), (1.05, 1.98, 1.34)
    r = .43; bx = .84; by = (-1.12, 1.14)
    ben = da_giac([(-1.76, .24), (-1.90, .48), (-1.80, .78), (-1.1, .96), (-.55, 1.0), (.8, 1.0), (1.38, 1.09), (1.80, 1.05), (1.84, .74), (1.70, .28)], [.1, .22, .28, .5, .3, .3, .35, .10, .15, .12])
    plan = da_giac([(-.60, -1.93), (-.90, -1.56), (-.94, -1.06), (-.87, -.1), (-.96, 1.0), (-.88, 1.6), (-.64, 1.87), (.64, 1.87), (.88, 1.6), (.96, 1.0), (.87, -.1), (.94, -1.06), (.90, -1.56), (.60, -1.93)], .3)
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(ben(y, z), plan(x, y), .14), ax - .97 + .55 * np.maximum(z - .74, 0) ** 1.3 + .25 * np.maximum(.44 - z, 0), .08)
        d = smin(d, elip(ax, y, z, (.73, by[0], .50), (.25, .62, .53)), .20)
        d = smin(d, elip(ax, y, z, (.73, by[1] + .02, .52), (.28, .78, .57)), .26)
        d = smin(d, elip(ax, y, z, (.36, 1.04, .88), (.19, .56, .23)), .20)       # hai bướu tựa đầu
        return d
    buong = lambda x, y, z: hop3(x, y, z, (0, .14, 1.10), (.64, .60, .46), .18)
    def f1(x, y, z):
        d = smax(f0(x, y, z), -buong(x, y, z), .04); ax = np.abs(x)
        for b in by: d = smax(d, -np.maximum(tru_x(y, z, b, r, r + .085), (.47 if b < 0 else .58) - ax), .035)
        # hốc gió bên hông
        return smax(d, -elip(ax, y, z, (1.02, .40, .66), (.13, .22, .10)), .04)
    s.f0, s.f1 = f0, f1
    s.lop = [dict(f=lambda x, y, z: z - .35 - .05 * np.sin(np.clip((y + 1.) / 2, 0, 1) * pi), mau=BA, nham=.2, kim=.9, vien=(.008, (.02, .02, .02), 0.)),
             dict(f=lambda x, y, z: np.abs(x) - .125, khe=.034, mau=BA, nham=.2, kim=.9),
             dict(f=lambda x, y, z: np.where(np.abs(x) > .6, da_giac([(-.50, .94), (-.56, .46), (.42, .44), (.52, .70), (.50, .98)], .08)(y, z), 9.), khe=.006),
             dict(f=lambda x, y, z: np.maximum(buong(x, y, z) - .012, z - 1.6), mau=(.80, .74, .66), nham=.5, bong=.1),
             dict(f=lambda x, y, z: elip(np.abs(x), y, z, (1.02, .40, .66), (.12, .20, .09)), mau=(.02, .02, .025), nham=.5, bong=0.)]
    s.mieng(.53, .49, .14, sau=.27, ha=.17, ban_le=.85, bulge=.025, lip=.042, mau=ma_xe(TI), mau_moi=(.80, .22, .55), rang=(9, 8),
            can=dict(rong=.74, cao=.042, day=.055, z=.335, vl=s.M('crom'), om=.42))
    s.M('mi', mau=(.20, .02, .48), nham=.2, phu_bong=1); s.M('may', mau=(.09, .015, .24), nham=.2, phu_bong=1)
    s.gong = (s.M('son2', mau=TI, nham=.2, phu_bong=1), 'mong')
    s.mat(.60, .92, .235, mong=(.03, .50, .34), xoe=.12, mo=46, duoi=62, may_day=.05, long_mi=True, ra=.05)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): s.banh(t, x, y, r, .30, 'nan', y < 0, BA)
    for y in by: s.cau_xe(y, r, .75, .035)
    G = s.g; cr = s.M('crom')
    # kính chắn gió cong
    U = np.linspace(-1, 1, 25); K = np.linspace(0, 1, 9)
    V = np.array([[(u * (.70 - .08 * k), -.82 + .26 * u * u + k * (.16 + .02 * u * u), .945 + .03 * u * u + k * .20 * (1 - .10 * u * u) - .035 * abs(u) ** 3) for k in K] for u in U])
    n1, n2 = V.shape[:2]; G.them((V.reshape(-1, 3), [(i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j) for i in range(n1 - 1) for j in range(n2 - 1)]), s.M('kinh'))
    G.them(ong(np.vstack([V[0], V[1:-1, -1], V[-1, ::-1]]), .014), cr); G.them(ong(V[:, 0], .016), s.M('cao_su'))
    # nội thất: tựa lưng, vô lăng thấp, táp lô
    da = s.M('da', mau=(.62, .16, .24), nham=.45, phu_bong=.2)
    for i in range(6): G.them(hop((.088, .05, .12), .045, (-.45 + i * .18, .67, .83)), da)
    G.them(hop((.56, .44, .045), .04, (0, .16, .665)), da)
    t = np.linspace(0, 2 * pi, 32, endpoint=False); Q = quay(x=-.45)
    if not KHOANG: G.them(bien(quet(np.stack([np.cos(t) * .13, 0 * t, np.sin(t) * .13], 1), tron_td(.014, 8), (0, 1, 0), True), Q, (.32, -.42, .95)), s.M('nhua'))      # có người lái thì vô lăng là vật riêng, quay được
    for a in () if KHOANG else (0, 2.1, 4.2): G.them(bien(ong([(0, 0, 0), (math.cos(a + pi / 2) * .13, 0, math.sin(a + pi / 2) * .13)], .010), Q, (.32, -.42, .95)), cr)
    # cánh gió đuôi thanh mảnh như dải lụa
    xx = np.linspace(-.80, .80, 31); G.them(quet(np.stack([xx, 1.74 - .10 * (xx / .8) ** 2, 1.30 + .05 * np.cos(xx / .8 * pi)], 1), vuong_td(.125, .024, .022), bo=.04), s.M('son2', mau=TI, nham=.2, phu_bong=1))
    for x in (.42,): G.them(quet([(x, 1.62, 1.0), (x, 1.71, 1.29)], vuong_td(.06, .020, .016), len_=(1, 0, 0)), cr, True)
    # đèn hậu dải, ống xả đôi, gương, tay nắm chìm
    sau_ = lambda x, z: tia(f0, A((x, 4, z)), (0, -1, 0), 3.)[0]
    dh = s.M('den_hau', (.9, .02, .10), 2.5); xn = s.M('den_xn', (1., .38, .03), 1.5)
    G.them(quet(np.array([sau_(x, .84) for x in np.linspace(.26, .80, 16)]), tron_td(.024, 10, .036), bo=.02), dh, True)
    for x in (.36, .48): G.them(bien(tien([(.045, -.20), (.045, .06), (.052, .07), (.038, .07), (.036, -.1), (.0001, -.1)], 20, 'y'), None, (x, 1.86, .40)), cr, True)
    p = s.hong_(-.52, .93); s.guong_chieu(p - A(.03, 0, 0), p + A(.10, -.02, .13), (.05, .09, .07), 'son2')
    s.tay_nam(.32, .84, .07); s.den_nho(s.truoc(.80, .60), .036, xn)
    s.bien_so(sau_(0, .62)[1] + .012, .62, 'ZOOM–77', rong=.19, cao=.055)
    G.them(hop((.34, .40, .055), .05, (0, .96, 1.045)), da)      # đệm nắp sau; đầu khách nằm trong khoang, sau kính gió
    s.ghe((0, .58, 1.095), .40)
    s.vien_hoc(by, r, r + .108, 'den_bong', day=.011, lui=.003, t0=.10)
    s.nep(-.58, .60, lambda y: .395 + .05 * np.sin(np.clip((y + 1.) / 2, 0, 1) * pi), 'crom', a=.012, b=.009)
    s.vo(TI, .0205, 46000, nham=.14); return s

XE = {  # tên: (hàm, tên hiển thị, dài m, tính cách)
    'dom_dom': (dom_dom, 'Đom Đóm', 2.35, 'xe bọ tí hon dũng cảm'), 'lam_lam': (lam_lam, 'Lam Lam', 3.5, 'xe lam hay chuyện'),
    'bac_buyt': (bac_buyt, 'Bác Buýt', 5.4, 'buýt già hiền hậu, ria mép'), 'cuu_hoa': (cuu_hoa, 'Lửa Nhỏ', 5.2, 'cứu hỏa hăng hái'),
    'ben_ut': (ben_ut, 'Bến Út', 4.9, 'xe ben cau có'), 'gio': (gio, 'Gió', 3.8, 'xe thể thao mui trần điệu đà')}

# Xe thêm sau, mỗi tệp vài xe, cùng cách dựng
import xe_hai_banh, xe_uu_tien, xe_di_xa, xe_quai
for _m in (xe_hai_banh, xe_uu_tien, xe_di_xa, xe_quai): XE.update(getattr(_m, 'XE', {}))

def dung(ten, col=None):
    """Dựng xe vào collection col, trả về Empty gốc."""
    return XE[ten][0](col or bpy.context.scene.collection).goc

# ───────────────────────── Thử ─────────────────────────
def _studio(L, H):
    s = bpy.context.scene; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    g = n.new('ShaderNodeTexGradient'); m = n.new('ShaderNodeMapping'); t = n.new('ShaderNodeTexCoord'); r = n.new('ShaderNodeValToRGB')
    m.inputs['Rotation'].default_value = (0, pi / 2, 0); l.new(t.outputs['Generated'], m.inputs[0]); l.new(m.outputs[0], g.inputs[0]); l.new(g.outputs[0], r.inputs[0])
    e = r.color_ramp.elements; e[0].position, e[0].color = 0., (.55, .72, .95, 1); e[1].position, e[1].color = 1., (.25, .22, .2, 1)
    l.new(r.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = .75
    vat_the('San', mesh('San', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], [vat_lieu('San', (.42, .40, .37), .7)]), s.collection)
    mat_troi(42, -38, 3.6)
    d = bpy.data.lights.new('Phu', 'AREA'); d.energy = 60 * L; d.size = L; o = vat_the('Phu', d, s.collection, vi_tri=(L, -L * 1.1, L * .8)); nhin_vao(o, (0, 0, H / 2))

if __name__ == '__main__':
    import time
    ten = sys.argv[1]; che = sys.argv[2] if len(sys.argv) > 2 else 'goc,truoc,ben,mat'; ra = sys.argv[3] if len(sys.argv) > 3 else '/tmp/xe'
    os.makedirs(ra, exist_ok=True); t0 = time.time(); sc = canh_moi(); g = dung(ten); print('dựng', round(time.time() - t0, 1), 's')
    L = XE[ten][2]; H = max((o.matrix_world @ Vector(c)).z for o in g.children_recursive if o.type == 'MESH' for c in o.bound_box) if not bpy.context.view_layer.update() else 1
    luu(f'{ra}/{ten}.blend'); print('MB', round(os.path.getsize(f'{ra}/{ten}.blend') / 1e6, 2), 'cao', round(H, 2), 'đỉnh', sum(len(o.data.vertices) for o in g.children_recursive if o.type == 'MESH'))
    _studio(L, H); sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
    def bo(**kw):
        for k, v in THUOC_TINH.items(): g[k] = float(v[0])
        if 'ben' in g: g['ben'] = 0.
        for k, v in kw.items(): g[k] = float(v)
        g.update_tag(); bpy.context.view_layer.update()
    def anh(t, vt, d, f=50, w=640, h=360):
        c = bpy.data.objects.get('MayQuay')
        if c: bpy.data.objects.remove(c)
        may_quay(vt, d, f); render(f'{ra}/{ten}_{t}.png', w, h, 12)
    D = L * .5 + H; m = Vector((0, 0, H * .46))
    if 'goc' in che: bo(); anh('goc', (D * 1.35, -D * 1.95, H * .85), m, 46)
    if 'truoc' in che: bo(); anh('truoc', (0, -L * .5 - H * 2.6, H * .55), m, 50)
    if 'ben' in che: bo(); anh('ben', (D * 3.1, 0, H * .7), m, 50)
    if 'sau' in che: bo(ben=1.) if ten == 'ben_ut' else bo(); anh('sau', (-D * 1.45, D * 1.95, H * 1.5), m, 46)
    if 'mat' in che:                                     # bảng biểu cảm
        bd = dict(cuoi=dict(cuoi=1.), ha=dict(ham=1., cuoi=.5), o=dict(tron=1., ham=.25, may=.7), nham=dict(nham_mat=1.), gian=dict(may=-1., cuoi=-1., nhin_x=.5), lai=dict(lai=.5, ham=.4, nhin_x=1., nhin_z=.5, may=1., chui=.06, nghieng=.08, sang=1.))
        from PIL import Image
        B = Image.new('RGB', (960, 540)); e = bpy.data.objects[ten + '_HAM'].matrix_world.translation; x, y, z, R = [bpy.data.objects[ten + '_MATDEN_T'].matrix_world.translation[i] for i in range(3)] + [0]
        t = Vector((0, y + .1, z * .72)); q = max(x * 2.6, z)
        for i, (k, kw) in enumerate(bd.items()):
            bo(**kw); anh('_t', (q * 1.1, y - q * 2.7, z * 1.15), t, 48, 320, 270); B.paste(Image.open(f'{ra}/{ten}__t.png').convert('RGB'), (i % 3 * 320, i // 3 * 270))
        B.save(f'{ra}/{ten}_mat.png'); os.remove(f'{ra}/{ten}__t.png')
    if 'kiem' in che:                                    # khách có chạm xe không?
        bo(); gh = bpy.data.objects[ten + '_GHE']; p = gh.matrix_world.translation; R = .8 * gh['co']; print('GHE', [round(v, 3) for v in p], 'co', gh['co'])
        for o in g.children_recursive:
            if o.type != 'MESH': continue
            v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); M_ = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3] - np.array(p)
            k = (np.hypot(v[:, 0], v[:, 1]) < R) & (v[:, 2] > .012) & (v[:, 2] < 2 * R)
            if k.any(): print('  CHẠM', o.name, int(k.sum()), 'bán kính nhỏ nhất', round(float(np.hypot(v[k, 0], v[k, 1]).min()), 3), 'cao', round(float(v[k, 2].max()), 3))
    print('xong', round(time.time() - t0, 1), 's')
