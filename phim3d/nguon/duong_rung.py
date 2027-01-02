"""Bối cảnh ĐƯỜNG RỪNG kiểu hoạt hình game 3D: trời xanh, nắng trưa, khối to, màu sạch.

dung(col) -> {'duong': fn, 'dai': 600}; fn(s) -> (Vector tim đường, góc hướng), s = 0..600 m, xe hướng -Y.
Các đoạn: 0-150 rừng dày · 150-260 bãi trống nhìn xuống thung lũng (phía -X) · 270-370 rừng xen đồng cỏ ·
383 cầu gỗ qua suối · 468-552 khúc cua vách đá · 552-600 rừng.

Thử:  python duong_rung.py [kiem] [luu=tep.blend] [ra=thư_mục] [rong=640] [mau=12] [tên góc máy ...]
"""
import bpy, math, sys, os, time
from scipy.interpolate import CubicSpline, PchipInterpolator
import numpy as np
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from scipy.interpolate import RegularGridInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chung as C, bc_chung

NUA = 4.5             # nửa bề rộng mặt đường
NANG_CAO, NANG_HUONG = 56, 50
DAI = 600
VAO, RA = -190., 800.  # đường kéo dài quá đoạn 0..600 để không thấy đầu cụt
S_THUNG, S_CAU, S_DA = 205., 383., (468., 552.)
CAU_NUA = 6.6         # nửa chiều dài cầu

# ───────────────────────── toán nền ─────────────────────────
_o = {}
def on(x, y, buoc, hat=0, tang=1):
    """Nhiễu mượt, khoảng -1..1; ít tầng nên ra gò đồi tròn trịa."""
    if hat not in _o:
        _o[hat] = np.random.default_rng(900 + hat).uniform(-1, 1, (64, 64))
    g, r, a, t = _o[hat], 0., 1., 0.
    x, y = np.asarray(x, float) / buoc, np.asarray(y, float) / buoc
    for k in range(tang):
        r = r + a * map_coordinates(g, [(x * 2**k + 17.3 * k) % 64, (y * 2**k + 9.1 * k) % 64], order=3, mode='grid-wrap')
        t += a; a *= .5
    return r / t * 1.5

def muot(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def dv(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def _tim_duong():
    y = np.arange(500, -500, -.05)
    x = 15 * np.sin(2 * np.pi * y / 135 + .4) * (1 + .15 * np.sin(y / 90)) + 2.2 * np.sin(2 * np.pi * y / 88 + 1) + 16 * np.sin(2 * np.pi * y / 430 + .8)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    s -= np.interp(-262, -y, s)
    q = np.arange(VAO, RA + .01, .25)
    return q, np.interp(q, s, x), np.interp(q, s, y), .012 * q + 1.7 * np.sin(q / 43.)
S, TX, TY, TZ = _tim_duong()
_dx, _dy = np.gradient(TX, S), np.gradient(TY, S)
_n = np.hypot(_dx, _dy); _dx, _dy = _dx / _n, _dy / _n
HUONG = np.unwrap(np.arctan2(_dx, -_dy))
CONG = np.gradient(HUONG, S)
_cay = cKDTree(np.c_[TX, TY])

def duong(s):
    p = Vector((float(np.interp(s, S, TX)), float(np.interp(s, S, TY)), float(np.interp(s, S, TZ)) + .05))
    return p, float(np.interp(s, S, HUONG))

def lech(s, u):
    """Điểm lệch u mét khỏi tim (u > 0: bên trái hướng chạy, phía +X)."""
    dx, dy = np.interp(s, S, _dx), np.interp(s, S, _dy)
    return np.interp(s, S, TX) - dy * u, np.interp(s, S, TY) + dx * u

def _truc(s):
    x, y = lech(s, 0.); return float(x), float(y), float(np.interp(s, S, TZ)), float(np.interp(s, S, _dx)), float(np.interp(s, S, _dy))
OT, QC = _truc(S_THUNG), _truc(S_CAU)
HO_T, HO_Z = 205., OT[2] - 33.6                      # hồ dưới thung lũng

def vung(x, y, i):
    """Toạ độ riêng của các địa danh: thung lũng (t, c, g), suối (a dọc, b ngang), vách đá, bãi trống."""
    t, c = -(x - OT[0]), y - OT[1]
    g = np.exp(-(c / (42 + .24 * np.maximum(t, 0)))**4) * muot(t, 5, 24)
    a, b = -(x - QC[0]) * QC[4] + (y - QC[1]) * QC[3], (x - QC[0]) * QC[3] + (y - QC[1]) * QC[4]
    b = b - 4 * np.sin(a / 13) * muot(abs(a), 9, 30)
    muc = QC[2] - 2.7 + .05 * np.maximum(a, 0) + .03 * np.minimum(a, 0)
    u = -(x - TX[i]) * _dy[i] + (y - TY[i]) * _dx[i]
    v = muot(S[i], S_DA[0] - 4, S_DA[0] + 24) * (1 - muot(S[i], S_DA[1] - 24, S_DA[1] + 4)) * (u < 0)
    return dict(t=t, c=c, g=g, a=a, b=abs(b), muc=muc, vach=v, trang=np.exp(-((x - OT[0]) / 34)**4 - (c / 46)**4))

def do_cao(x, y, them=False):
    x, y = np.asarray(x, float), np.asarray(y, float)
    d, i = _cay.query(np.c_[x.ravel(), y.ravel()])
    d, i = d.reshape(x.shape), i.reshape(x.shape)
    zd = TZ[i]; V = vung(x, y, i); V['s'] = S[i]
    w = muot(d, 10, 70)
    z = zd * (1 - w) + np.interp(-y, -TY, TZ) * w
    z = z + (.5 + .9 * on(x, y, 26, 1)) * muot(d, 9, 20)                      # đồng cỏ lượn sóng
    z += (4 + 8 * on(x, y, 80, 3)) * muot(d, 14, 85) * (1 - V['trang'])
    z += (14 + 34 * on(x, y, 230, 4)) * muot(d, 80, 420) + 40 * on(x, y, 520, 5) * muot(d, 350, 1000)
    z += V['vach'] * (9.5 + 2.5 * on(x, y, 16, 31)) * muot(d, 11.4, 15.6) * (1 - muot(d, 30, 80))
    zv = OT[2] - 1.2 - 30 * muot(V['t'], 8, 165) + 1.6 * on(x, y, 40, 32) * muot(d, 9, 40) - 5 * np.exp(-((V['t'] - HO_T) / 58)**2 - (V['c'] / 38)**2)
    zv = zv + (6 + 20 * on(x, y, 190, 6)) * muot(V['t'], 290, 700)
    q = V['g'] * muot(d, 7.5, 18); z = z * (1 - q) + zv * q
    z = z - .65 * (1 - muot(d, 5.6, 8.2))                                     # chìm dưới mặt đường và lề
    day = V['muc'] - .5 + .95 * muot(V['b'], 1.5, 3.3)                        # lòng suối
    z = np.minimum(z, day + .85 * np.maximum(V['b'] - 3, 0) + np.maximum(abs(V['a']) - 125, 0) * 1.5)
    z = np.where((V['b'] < 9) & (abs(V['a']) < 125), np.maximum(z, day), z)
    return (z, d, V) if them else (z, d)

# ───────────────────────── gom hình ─────────────────────────
class Khoi:
    """Gom nhiều mảnh thành một mesh; 'sac' 0..1 mỗi đỉnh là độ sáng giữa hai màu của vật liệu."""
    def __init__(s): s.v, s.f, s.m, s.a, s.n = [], [], [], [], 0
    def them(s, v, f, m=0, a=.5):
        v = np.asarray(v, 'f').reshape(-1, 3); f = np.asarray(f, 'i')
        s.v.append(v); s.f.append(f + s.n); s.m.append(np.broadcast_to(np.asarray(m, 'i'), (len(f),)))
        s.a.append(np.broadcast_to(np.asarray(a, 'f'), (len(v),))); s.n += len(v)
    def hop(s, M, co, m=0, a=.5):
        """Hộp kích thước co đặt theo ma trận 4x4 M; cạnh sắc."""
        q = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]) * np.asarray(co) / 2
        q = q @ np.array(M)[:3, :3].T + np.array(M)[:3, 3]
        k = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        s.them(q[k].reshape(-1, 3), np.arange(24).reshape(6, 4), m, a)
    def coc(s, p, q, R, n=9, m=0, a=.5, R2=None):
        """Khúc gỗ tròn từ p tới q, có mặt đầu."""
        v, f = ong(np.asarray(p) + (np.asarray(q) - p) * np.linspace(0, 1, 3)[:, None], np.linspace(R, R2 or R, 3), n); s.them(v, f, m, a)
        j = np.arange(n)
        for w, e in ((v[:n], 0), (v[-n:], 1)):
            f = np.stack([j, (j + 1) % n, np.full(n, n)], 1); s.them(np.r_[w, w.mean(0)[None]], f if e else f[:, ::-1], m, min(a + .3, 1))
    def mesh(s, ten, vl, phang=False):
        v = np.concatenate(s.v); k = np.concatenate([np.full(len(f), f.shape[1]) for f in s.f])
        l = np.concatenate([f.ravel() for f in s.f])
        m = bpy.data.meshes.new(ten)
        m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel())
        m.loops.add(len(l)); m.loops.foreach_set('vertex_index', l.astype('i'))
        m.polygons.add(len(k)); m.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(k)[:-1]].astype('i'))
        for x in vl: m.materials.append(x)
        m.polygons.foreach_set('material_index', np.concatenate(s.m))
        m.attributes.new('sac', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(s.a))
        m.update(calc_edges=True)
        m.polygons.foreach_set('use_smooth', np.full(len(k), not phang))
        return m

def ong(p, r, n=7):
    """Ống quanh đường gấp khúc p (Kx3), bán kính r (K)."""
    p = np.asarray(p, float); r = np.broadcast_to(np.asarray(r, float), (len(p),))
    t = dv(np.gradient(p, axis=0))
    ref = np.array([1., 0, 0]) if abs(t[0, 0]) < .8 else np.array([0, 1., 0])
    u = dv(np.cross(t, ref)); w = np.cross(t, u)
    a = np.arange(n) * 2 * np.pi / n
    v = p[:, None] + (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]) * r[:, None, None]
    i = np.arange(len(p) - 1)[:, None] * n; j = np.arange(n); jj = (j + 1) % n
    return v.reshape(-1, 3), np.stack([i + j, i + jj, i + n + jj, i + n + j], -1).reshape(-1, 4)

_ico = {}
def _qua_cau(n):
    if n not in _ico:
        import bmesh
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=n, radius=1)
        _ico[n] = np.array([x.co for x in b.verts]), np.array([[x.index for x in g.verts] for g in b.faces]); b.free()
    return _ico[n]

# ───────────────────────── vật liệu ─────────────────────────
class _Nut:
    """Viết node cho gọn."""
    def __init__(s, cay): s.t, s.n, s.l = cay, cay.nodes, cay.links
    def _v(s, o, i):
        if isinstance(i, bpy.types.NodeSocket): s.l.new(i, o)
        elif isinstance(i, (tuple, list)): o.default_value = (*i, 1) if len(i) == 3 and len(o.default_value) == 4 else i
        else: o.default_value = i
    def toan(s, op, a, b=0.):
        k = s.n.new('ShaderNodeMath'); k.operation = op; s._v(k.inputs[0], a); s._v(k.inputs[1], b); return k.outputs[0]
    def tron(s, f, a, b):
        k = s.n.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.clamp_factor = True
        s._v(k.inputs[0], f); s._v(k.inputs[6], a); s._v(k.inputs[7], b); return k.outputs[2]
    def buoc(s, x, a, b, c=0., d=1.):
        k = s.n.new('ShaderNodeMapRange'); k.interpolation_type = 'SMOOTHSTEP'
        for i, v in enumerate((x, a, b, c, d)): s._v(k.inputs[i], v)
        return k.outputs[0]
    def mang(s, vec, buoc, meo=0.):
        """Nhiễu một tầng, dùng để chia mảng màu lớn."""
        k = s.n.new('ShaderNodeTexNoise'); k.inputs['Scale'].default_value = 1 / buoc; k.inputs['Detail'].default_value = 0
        k.inputs['Distortion'].default_value = meo; s.l.new(vec, k.inputs['Vector']); return k.outputs[0]
    def thuoc(s, ten):
        k = s.n.new('ShaderNodeAttribute'); k.attribute_name = ten; return k.outputs['Fac']
    def dia(s):
        k = s.n.new('ShaderNodeNewGeometry'); z = s.n.new('ShaderNodeSeparateXYZ'); s.l.new(k.outputs['Normal'], z.inputs[0])
        return k.outputs['Position'], z.outputs[2]

def _vl(ten, nham=.85, bong=.15):
    m = bpy.data.materials.new(ten); m.use_nodes = True
    N = _Nut(m.node_tree); b = N.n['Principled BSDF']
    b.inputs['Roughness'].default_value = nham; b.inputs['Specular IOR Level'].default_value = bong
    return m, N, b

BONG_RUNG = (('LaThong', .35), ('La', .45), ('Hoa', .5), ('Nhuy', .4), ('Go', .25), ('Than', .2), ('Son', .8), ('MocKinh', 1.), ('MocMai', .35))      # lớp bóng kiểu đồ chơi cho lá, hoa, gỗ sơn
def vl_hai(ten, toi, sang, nham=.85, bien=0., bong=.15):
    """Hai màu trộn theo 'sac'; bien = độ lệch sắc giữa các bản sao."""
    m, N, b = _vl(ten, nham, bong); b.inputs['Coat Weight'].default_value = next((p for t, p in BONG_RUNG if ten.startswith(t)), 0.); c = N.tron(N.thuoc('sac'), toi, sang); m.diffuse_color = (*sang, 1)
    if bien:
        o = N.n.new('ShaderNodeObjectInfo').outputs['Random']; h = N.n.new('ShaderNodeHueSaturation'); N.l.new(c, h.inputs['Color'])
        N._v(h.inputs['Hue'], N.buoc(o, 0, 1, .5 - bien, .5 + bien))
        N._v(h.inputs['Value'], N.buoc(N.toan('FRACT', N.toan('MULTIPLY', o, 7.13)), 0, 1, .86, 1.14)); c = h.outputs[0]
    N.l.new(c, b.inputs['Base Color']); return m

CAT = (.56, .42, .23)
def _mau_co(N, P):
    """Đồng cỏ vàng xanh chia mảng màu lớn, mép mảng gọn."""
    c = N.tron(N.buoc(N.mang(P, 38, .6), .38, .60), (.235, .43, .045), (.40, .53, .065))
    c = N.tron(N.buoc(N.mang(P, 23, .4), .52, .73), c, (.62, .59, .11))
    return N.tron(N.buoc(N.mang(P, 11, .3), .59, .77), c, (.155, .34, .04))

def _mau_da(N, P):
    z = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(P, z.inputs[0])
    lop = N.toan('FRACT', N.toan('ADD', N.toan('MULTIPLY', z.outputs[2], .34), N.toan('MULTIPLY', N.mang(P, 9), 1.1)))
    return N.tron(N.buoc(lop, .52, .58), (.47, .36, .25), (.60, .49, .35))

def vl_dat():
    m, N, b = _vl('RungCo', .95, .05); P, nz = N.dia()
    c = N.tron(N.buoc(nz, .60, .72, 1, 0), _mau_co(N, P), _mau_da(N, P))
    N.l.new(N.tron(N.buoc(N.toan('ADD', N.thuoc('sac'), N.buoc(N.mang(P, 2.4), .3, .7, -.2, .2)), .38, .62), c, CAT), b.inputs['Base Color']); return m

def vl_duong():
    """Mặt đường: UV = (mét lệch tim, mét dọc đường). Xám mịn, vạch sạch, lề cát rồi tới cỏ."""
    m, N, b = _vl('RungDuong', .8, .2); P, _ = N.dia()
    uv = N.n.new('ShaderNodeUVMap'); uv.uv_map = 'UV'; xy = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(uv.outputs[0], xy.inputs[0])
    au, s = N.toan('ABSOLUTE', xy.outputs[0]), xy.outputs[1]
    c = N.tron(N.buoc(N.toan('ABSOLUTE', N.toan('SUBTRACT', au, 2.2)), .9, 1.6), (.155, .165, .185), (.185, .195, .215))
    c = N.tron(N.buoc(N.toan('ABSOLUTE', N.toan('SUBTRACT', au, 4.08)), .085, .095, 1, 0), c, (.84, .84, .80))
    net = N.buoc(N.toan('ABSOLUTE', N.toan('SUBTRACT', N.toan('MODULO', N.toan('ADD', s, 900), 7.5), 3.75)), 1.75, 1.77, 1, 0)
    c = N.tron(N.toan('MULTIPLY', N.buoc(au, .10, .11, 1, 0), net), c, (.93, .56, .03))
    c = N.tron(N.buoc(au, 4.49, 4.51), c, CAT)
    mep = N.toan('ADD', au, N.buoc(N.mang(P, 2.4), .3, .7, -.4, .4))
    N.l.new(N.tron(N.buoc(mep, 5.30, 5.85), c, _mau_co(N, P)), b.inputs['Base Color']); return m

def vl_da(ten, co=False):
    m, N, b = _vl(ten, .9, .1); P, nz = N.dia()
    if co: c = N.tron(N.buoc(nz, .74, .80), _mau_da(N, P), (.30, .47, .055))
    else: c = N.tron(N.buoc(nz, -.2, .9), (.36, .36, .38), (.62, .61, .58))
    N.l.new(c, b.inputs['Base Color']); return m

# ───────────────────────── cây cối ─────────────────────────
def _thong(B, r, goc, cao, rong, n, tang, sau=1.2):
    """Thông hình tháp: mỗi tầng một chóp viền răng cưa, mặt dưới tối."""
    goc = np.asarray(goc, float); R0 = .020 * cao + .06
    v, f = ong(goc + [[0, 0, -sau], [0, 0, .25], [0, 0, cao * .5]], [R0 * 1.35, R0, R0 * .6], 7); B.them(v, f, 0, .5)
    lo = cao * .14; buoc = (cao - lo) / (tang + .75)
    for k in range(tang):
        q = k / (tang - 1); R = rong * (1 - .74 * q) * r.uniform(.93, 1.07); zb = lo + buoc * k; zt = cao if k == tang - 1 else zb + buoc * 1.75
        m = 2 * n; a = np.arange(m) * np.pi / n + r.uniform(0, 6); rang = np.arange(m) % 2 == 0; ng = r.uniform(-.10, .10, m)
        vien = R * np.where(rang, 1 + ng, .74 + ng * .5); c, s = np.cos(a), np.sin(a); H = zt - zb
        giua = R * (.50 + .05 * rang)
        V = np.concatenate([[[0, 0, zt]], np.c_[c * giua, s * giua, np.full(m, zb + H * .40)], np.c_[c * vien, s * vien, zb - .06 * H * rang + .05 * H * ~rang]])
        j = np.arange(m); jj = (j + 1) % m; sg = .12 * q
        B.them(V + goc, np.stack([np.zeros(m, int), 1 + j, 1 + jj], 1), 1, np.r_[.35 + sg, np.full(m, .38 + sg), np.where(rang, .92, .62) + sg * .5][:len(V)])
        B.them(V + goc, np.stack([1 + j, 1 + m + j, 1 + m + jj, 1 + jj], 1), 1, np.r_[.35 + sg, np.full(m, .38 + sg), np.where(rang, .92, .62) + sg * .5])
        D = np.concatenate([V[1 + m:], [[0, 0, zb + H * .22]]]); B.them(D + goc, np.stack([jj, j, np.full(m, m)], 1), 1, 0.)

def cay_thong(ten, hat, cao, rong, n, tang, vl):
    B = Khoi(); _thong(B, np.random.default_rng(hat), (0, 0, 0), cao, rong, n, tang); return B.mesh(ten, vl)

def _cum(B, r, tam, bk, min_=3, m=1, nen=.5, det=.85, so=20):
    """Cụm lá: khối cầu nổi các múi tròn to."""
    v, f = _qua_cau(min_); i = np.arange(so) + .5; ph = np.arccos(1 - 2 * i / so); th = i * 2.39996 + r.uniform(0, 6)
    k = dv(np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)] + r.normal(0, .12, (so, 3)))
    g = np.arccos(np.clip(v @ k.T, -1, 1)); h = np.sqrt(np.maximum(.56**2 - g**2, 0)).max(1) / .56
    B.them(v * (bk * (.74 + .30 * h))[:, None] * [1, 1, det] + tam, f, m, np.clip(nen - .30 + .42 * h + .24 * v[:, 2], 0, 1))

def _tan_tron(B, r, goc, cao, rong, cum, min_=3):
    goc = np.asarray(goc, float); zt = cao * .62; R0 = .034 * cao
    v, f = ong(goc + [[0, 0, -1.2], [0, 0, 0], [.02 * cao, 0, cao * .22], [0, 0, zt]], [R0 * 1.8, R0 * 1.35, R0, R0 * .7], 9); B.them(v, f, 0, .5)
    if min_ > 2:
        for i in range(3):
            a = i * 2.1 + r.uniform(0, .6); d = np.array([math.cos(a) * rong * .5, math.sin(a) * rong * .5, cao * .52])
            v, f = ong(goc + np.array([[0, 0, cao * .24], d * [.45, .45, .75], d]), [R0 * .6, R0 * .45, R0 * .3], 6); B.them(v, f, 0, .6)
    _cum(B, r, goc + [0, 0, zt], rong * .72, min_, nen=.5)
    a0 = r.uniform(0, 6)
    for i in range(cum):
        a = a0 + i * 6.283 / cum; q = r.uniform(-.10, .10)
        _cum(B, r, goc + [math.cos(a) * rong * .60, math.sin(a) * rong * .60, zt - cao * (.05 + q * .5)], rong * r.uniform(.40, .52), min_, nen=.42 + q)
    for i in range(3):
        a = a0 + 1 + i * 2.1; _cum(B, r, goc + [math.cos(a) * rong * .28, math.sin(a) * rong * .28, zt + cao * .17], rong * r.uniform(.42, .50), min_, nen=.62)

def cay_tron(ten, hat, cao, rong, cum, vl):
    B = Khoi(); _tan_tron(B, np.random.default_rng(hat), (0, 0, 0), cao, rong, cum); return B.mesh(ten, vl)

def lum_cay(ten, hat, vl, n=9, R=9., tron=.3):
    """Lùm cây ít đa giác cho rừng xa: nhiều cây trong một mesh. vl: thân, lá thông, lá tròn."""
    r = np.random.default_rng(hat); B = Khoi(); i = np.arange(n) + .5
    for x, y in np.c_[np.cos(i * 2.4), np.sin(i * 2.4)] * (R * np.sqrt(i / n))[:, None] + r.normal(0, .8, (n, 2)):
        g = (x, y, 0)
        if r.uniform() < tron:
            h = r.uniform(7, 10); v, f = ong(np.array([[x, y, -7.], [x, y, h * .6]]), .3, 5); B.them(v, f, 0)
            for a in range(3): _cum(B, r, np.array([x + math.cos(a * 2.1) * h * .17, y + math.sin(a * 2.1) * h * .17, h * (.58 + .10 * a)]), h * .28, 2, 2, .5, .85, 9)
        else: _thong(B, r, g, r.uniform(9, 15), r.uniform(2.4, 3.3), 5, 4, 7.)
    return B.mesh(ten, vl)

def bui_cay(ten, hat, vl, n=4, R=.62):
    r = np.random.default_rng(hat); B = Khoi()
    for i in range(n):
        a = i * 6.283 / max(n - 1, 1); q = 0 if i == 0 else R * .95
        _cum(B, r, np.array([math.cos(a) * q, math.sin(a) * q, R * (.62 if i == 0 else .38)]), R * (1.1 if i == 0 else r.uniform(.62, .85)), 3, 0, .5, .85, 14)
    return B.mesh(ten, vl)

def bui_co(ten, hat, vl, n=13, cao=.62, hoa=0):
    """Búi cỏ lá to bản, gập sống; hoa > 0 thêm bông hoa cánh tròn."""
    r = np.random.default_rng(hat); B = Khoi(); Z = np.array([0, 0, 1.])
    for i in range(n):
        a = i * 2.4 + r.uniform(-.3, .3); d = np.array([math.cos(a), math.sin(a), 0]); b = np.array([-d[1], d[0], 0])
        h = cao * r.uniform(.65, 1.15); ng = r.uniform(.25, .75); w = r.uniform(.045, .065); g = d * r.uniform(.02, .16) - Z * .08
        t = np.array([0, .4, .75]); P = g + h * (t[:, None] * Z * 1.02 + (ng * t**1.8)[:, None] * d); W = w * np.array([.8, 1., .7])[:, None]
        V = np.concatenate([P - b * W, P - d * W * .5, P + b * W, [g + h * (Z + d * ng)]]); f4 = [[k + c * 3, k + c * 3 + 3, k + c * 3 + 4, k + c * 3 + 1] for k in (0, 1) for c in (0, 1)]
        s = np.r_[[.05, .5, .8] * 3, 1.]; B.them(V, f4, 0, s); B.them(V, [[2, 5, 9], [5, 8, 9]], 0, s)
    for i in range(hoa):
        a = i * 2.4 + 1; q = .12 + .10 * i; g = np.array([math.cos(a) * q, math.sin(a) * q, -.05]); e = g + [.05 * math.cos(a), .05 * math.sin(a), cao * r.uniform(.95, 1.35)]
        v, f = ong(np.array([g, (g + e) / 2, e]), .014, 4); B.them(v, f, 0, .3); v, f = _qua_cau(1)
        for k in range(5):
            t = k * 1.2566; B.them(v * [.066, .066, .036] + e + [math.cos(t) * .072, math.sin(t) * .072, .01], f, 1, .6)
        B.them(v * [.045, .045, .035] + e + [0, 0, .02], f, 2, .8)
    return B.mesh(ten, vl)

def tang_da(ten, hat, vl, ti=(1, .85, .7), got=16):
    """Đá: cầu gọt mặt phẳng, để cạnh sắc."""
    r = np.random.default_rng(hat); v = _qua_cau(3)[0].copy(); f = _qua_cau(3)[1]
    for _ in range(got):
        n = dv(r.normal(size=3)); d = r.uniform(.60, .86); v = v - np.outer(np.maximum(v @ n - d, 0), n)
    B = Khoi(); B.them(v * ti, f); return B.mesh(ten, vl, True)

def khoi_vach(ten, hat, vl):
    """Trụ đá vách: lăng trụ vát đỉnh, đáy ở z = 0, cao 1, nửa rộng khoảng 1."""
    r = np.random.default_rng(hat); n = 7; a = np.sort(np.arange(n) * 6.283 / n + r.uniform(-.25, .25, n)); R = r.uniform(.85, 1.1, n); B = Khoi()
    muc = [(-.35, 1.08), (.45, 1.), (.52, .90), (.90, .84), (1., .62)]; ng = r.uniform(-.05, .05, n)
    V = [np.c_[np.cos(a) * R * k, np.sin(a) * R * k, np.full(n, z) + (ng if z > .4 else 0)] for z, k in muc]; j = np.arange(n); jj = (j + 1) % n
    V = np.concatenate(V + [[[0, 0, 1.02]]]); i = np.arange(4)[:, None] * n
    B.them(V, np.stack([i + j, i + jj, i + n + jj, i + n + j], -1).reshape(-1, 4)); B.them(V, np.stack([4 * n + j, 4 * n + jj, np.full(n, 5 * n)], 1))
    return B.mesh(ten, vl, True)

# ───────────────────────── trời, đất, núi ─────────────────────────
def _the_gioi():
    w = bpy.data.worlds.new('RungTroi'); bpy.context.scene.world = w; w.use_nodes = True
    N = _Nut(w.node_tree); bg = N.n['Background']
    x = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(N.n.new('ShaderNodeTexCoord').outputs['Generated'], x.inputs[0]); z = x.outputs[2]
    c = N.tron(N.buoc(z, -.02, .30), (.50, .78, .97), (.17, .49, .93)); c = N.tron(N.buoc(z, .25, .95), c, (.07, .29, .80))
    N.l.new(c, bg.inputs[0]); bg.inputs[1].default_value = 1.
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 128

def _may(col):
    """Mây khối tròn đáy phẳng, rất xa, không đổ bóng."""
    r = np.random.default_rng(77); m, N, b = _vl('RungMay', 1., 0.); b.inputs['Base Color'].default_value = (.72, .74, .78, 1)
    b.inputs['Emission Color'].default_value = (.80, .90, 1, 1); b.inputs['Emission Strength'].default_value = .40
    me = []
    for k in range(4):
        B = Khoi(); n = 6 + k; v, f = _qua_cau(3)
        for i in range(n):
            q = (i + .5) / n * 2 - 1; R = (.42 - .26 * abs(q)**1.5) * r.uniform(.8, 1.2)
            p = v * R + [q * 1.25, r.uniform(-.18, .18), R * .55]; p[:, 2] = np.maximum(p[:, 2], .02 * v[:, 2]); B.them(p, f)
        me.append(bc_chung.gio(B.mesh(f'May{k}', [m]), 'troi', 1.5))
    for i in range(24):
        a = i * 6.283 / 24 * 5 + r.uniform(-.12, .12); R = r.uniform(1150, 2300); t = R * r.uniform(.055, .125)
        o = C.vat_the('May', me[i % 4], col, vi_tri=(math.cos(a) * R, math.sin(a) * R, R * r.uniform(.20, .42)), xoay=(0, 0, a + math.pi / 2), ti_le=(t, t, t * .8)); o.visible_shadow = False

def _dia_hinh(col, vl):
    def truc(a, b, xa):
        v, k = [a], b
        while v[-1] < xa: k = min(k * 1.09, 55); v.append(v[-1] + k)
        return np.r_[-np.array(v[::-1]), np.arange(-a + b, a - .01, b), v]
    x, y = truc(72., 1.5, 2500), truc(486., 1.5, 2500)
    X, Y = np.meshgrid(x, y); Z, d, V = do_cao(X, Y, True); h, w = X.shape
    i = np.arange(h - 1)[:, None] * w + np.arange(w - 1); f = np.stack([i, i + 1, i + w + 1, i + w], -1).reshape(-1, 4)
    sac = np.where(abs(V['a']) < 125, 1 - muot(V['b'], 3.2, 5.2), 0)
    sac = np.maximum(sac, (1 - muot(Z, HO_Z + .5, HO_Z + 1.3)) * (V['t'] > 90) * (V['t'] < 330) * (abs(V['c']) < 110))    # bờ cát quanh hồ
    B = Khoi(); B.them(np.stack([X, Y, Z], -1), f, 0, sac.ravel()); C.vat_the('DiaHinh', B.mesh('DiaHinh', [vl]), col)
    return RegularGridInterpolator((y, x), Z, bounds_error=False, fill_value=None)

def ds_nui():
    """[(góc độ, xa, cao, rộng, lớp gần 0 hay xa 1)] và bộ số ngẫu nhiên dùng tiếp cho dáng núi."""
    r = np.random.default_rng(15); ds = [(183, 1800, 600, 640, 0), (165, 1900, 420, 560, 0), (199, 1880, 480, 580, 0)]      # cụm chính sau thung lũng
    ds += [(a + r.uniform(-5, 5), r.uniform(1500, 1850), r.uniform(230, 430), r.uniform(430, 640), 0) for a in range(-150, 150, 21)]
    return ds + [(a + r.uniform(-5, 5), r.uniform(2200, 2400), r.uniform(420, 700), r.uniform(560, 800), 1) for a in range(-180, 180, 17)], r

def luoi_nui(lop, kieu='goc', chua=None):
    """Dãy núi vòng quanh chân trời. lop: vật liệu đá, đỉnh, chân của lớp gần rồi lớp xa. chua(góc độ) đúng thì bỏ ngọn đó."""
    ds, r = ds_nui(); B = Khoi()
    for a, R, H, W, k in ds:
        if chua and chua(a): continue
        cx, cy = math.cos(math.radians(a)) * R, math.sin(math.radians(a)) * R; tam = np.array([cx, cy, 0.])
        if kieu == 'goc':
            n = 26; q = np.array([0, .10, .22, .38, .56, .78, 1.]); t = np.arange(n) * 6.283 / n
            song = 1 + .20 * np.where(np.arange(n) % 2, 1, -1) * r.uniform(.5, 1, n) + .22 * np.sin(t * 2 + r.uniform(0, 6)) + .12 * np.sin(t * 5 + r.uniform(0, 6))
            rr = q[:, None] * W * (1 + (song - 1) * np.minimum(q[:, None] * 5, 1) + r.uniform(-.13, .13, (7, n))); z = H * (1 - q)[:, None]**1.25 * (1 + .17 * r.uniform(-1, 1, (7, n)) * np.minimum(q[:, None] * 4, 1)) - 70 * q[:, None]
            # lưới mịn đi qua đúng các đỉnh gốc: sống núi còn đó mà mặt căng mịn, không gãy phẳng
            vong = lambda M: CubicSpline(np.r_[t, 6.283], np.c_[M, M[:, :1]], axis=1, bc_type='periodic')(np.arange(104) * 6.283 / 104); doc = np.r_[np.linspace(0, .22, 9)[:-1], np.linspace(.22, 1, 44)]; rr, z = (np.maximum(PchipInterpolator(q, vong(M), axis=0)(doc), lo) for M, lo in ((rr, 0.), (z, -90.))); h_, n = rr.shape; t = np.arange(n) * 6.283 / n
            V = np.stack([cx + np.cos(t) * rr, cy + np.sin(t) * rr, z], -1).reshape(-1, 3); j = np.arange(n); i = np.arange(h_ - 1)[:, None] * n
            f = np.stack([i + j, i + n + j, i + n + (j + 1) % n, i + (j + 1) % n], -1).reshape(-1, 4)
            zf = V[f][:, :, 2].mean(1) / H; vien = .56 + np.tile(.07 * np.sin(t * 9 + a) + .05 * np.sin(t * 17 + 2 * a), h_ - 1)
            B.them(V, f, k * 3 + np.where(zf > vien, 1, np.where(zf < .10, 2, 0)), .5); continue
        if kieu == 'mat_ban':        # mặt bàn: vách dựng nhiều vỉa, chân xoải; thỉnh thoảng thêm một cột đá
            for (dx, w, h) in ((0, W * .62, H * .62), (W * .78 * (1 if a % 2 > 1 else -1), W * .16, H * .74)):
                n = 28; t = np.arange(n) * 6.283 / n; meo = 1 + .16 * np.sin(t * 2 + r.uniform(0, 6)) + .10 * np.sin(t * 5 + r.uniform(0, 6)) + r.uniform(-.05, .05, n)
                muc = [(.0, 1.), (.86, 1.), (.92, .95), (.93, .80), (.99, .78), (1., .62), (1.06, .60), (1.08, .40), (1.30, .34), (1.75, .10), (2.3, -.12)]; to = (1, 1, 0, 1, 0, 1, 0, 0, 2, 2)
                c = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0]) * dx
                V = np.concatenate([np.stack([np.cos(t) * w * p * (1 + (meo - 1) * (p > 0)), np.sin(t) * w * p * (1 + (meo - 1) * (p > 0)), np.full(n, h * z)], 1) for p, z in muc]) + tam + c; j = np.arange(n)
                for i, m in enumerate(to): B.them(V[i * n:(i + 2) * n], np.stack([j, j + n, (j + 1) % n + n, (j + 1) % n], 1), k * 3 + m, .5)
        elif kieu == 'kem':          # kem tươi: tầng tròn thu nhỏ, xoắn dần
            n = 24; t = np.arange(n) * 6.283 / n; g = r.uniform(0, 6); tang = 4; z0 = -.12 * H; w = W * .47
            for i in range(tang):
                Rt = w * (1 - i * .235); ht = H * (.62 - .07 * i); lx = np.array([math.cos(g + i * 1.9), math.sin(g + i * 1.9), 0]) * w * .07 * i; u = np.linspace(0, math.pi * .98, 8); vien = 1 + .07 * np.sin(t * 7 + i)
                V = np.concatenate([np.stack([np.cos(t) * Rt * (.45 * math.sin(x)**.8 + .55 * (1 if x > 1.6 else math.sin(x))) * vien, np.sin(t) * Rt * (.45 * math.sin(x)**.8 + .55 * (1 if x > 1.6 else math.sin(x))) * vien, np.full(n, z0 + ht * (.5 + .5 * math.cos(x))) + .03 * H * np.sin(t + g) * i], 1) for x in u]) + tam + lx; j = np.arange(n)
                for q in range(7): B.them(V[q * n:(q + 2) * n], np.stack([j, j + n, (j + 1) % n + n, (j + 1) % n], 1), k * 3 + (1 if i % 2 or i == tang - 1 else 0), .5 + .4 * np.r_[np.full(n, 1 - q / 7), np.full(n, 1 - (q + 1) / 7)])
                z0 += ht * .60
            v, f = _qua_cau(2); B.them(v * w * .1 + tam + lx + [0, 0, z0 + ht * .44], f, k * 3 + 1, 1.)
        elif kieu == 'doi_tron':     # đồi tròn chồng lớp
            v, f = _qua_cau(3)
            for i in range(3): B.them(v * [W * (.8 - .15 * i), W * (.8 - .15 * i), H * (.52 - .12 * i)] + tam + [(i % 2 * 2 - 1) * W * .5 * (i > 0), W * .4 * (i == 2), -10], f, k * 3 + (2, 0, 2)[i], np.clip(.5 + .5 * v[:, 2], 0, 1))
        else:                        # tinh thể: chùm lăng trụ sáu cạnh nghiêng ra ngoài
            for i in range(6):
                g = i * 1.257 + a; h = H * (1.15 if i == 0 else r.uniform(.45, .85)); w = W * (.17 if i == 0 else r.uniform(.09, .14)); ng = 0 if i == 0 else r.uniform(.18, .42); t = np.arange(6) * math.pi / 3 + g; d = np.array([math.cos(g), math.sin(g), 0])
                tr = np.array([0, 0, 1.]) * math.cos(ng) + d * math.sin(ng); e1 = dv(np.cross(tr, [.3, 1, 0])); e2 = np.cross(tr, e1); goc = tam + d * W * (.24 if i else 0) - tr * 60
                V = np.concatenate([goc + (np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2) * w * p + tr * h * z for p, z in ((.8, 0), (1., .55), (1., .78))] + [[goc + tr * (h * 1.08 + 60)]]); j = np.arange(6); jj = (j + 1) % 6
                for q, m in ((0, 0), (1, 0)): B.them(V[q * 6:(q + 2) * 6], np.stack([j, jj, jj + 6, j + 6], 1), k * 3 + m, .5)
                B.them(V[12:], np.stack([j, jj, np.full(6, 6)], 1), k * 3 + 1, .5)
    return B.mesh('Nui', lop, kieu not in ('kem', 'doi_tron', 'goc'))

def _nui(col):
    """Núi khối đỉnh tuyết: chóp nhiều sống, mặt phẳng; màu nhạt dần theo khoảng cách."""
    lop = []
    for k, (da, tuyet, chan) in enumerate((((.27, .37, .50), (.86, .90, .96), (.25, .45, .24)), ((.40, .53, .70), (.84, .90, .98), (.36, .57, .50)))):
        lop += [vl_hai(f'Nui{t}{k}', tuple(np.array(c) * .88), c, .95) for t, c in (('Da', da), ('Tuyet', tuyet), ('Chan', chan))]
    C.vat_the('Nui', luoi_nui(lop), col)

# ───────────────────────── đường, cầu, rào ─────────────────────────
def _mat_duong(col, vl):
    s = np.unique(np.r_[np.arange(VAO, RA, 1.), S_CAU - CAU_NUA, S_CAU + CAU_NUA])
    u = np.array([-8.6, -7., -5.6, -4.7, -4.5, -3, -1.5, 0, 1.5, 3, 4.5, 4.7, 5.6, 7., 8.6])
    z = np.interp(abs(u), [0, 1.5, 3, 4.5, 4.7, 5.6, 7., 8.6], [.05, .045, .028, 0, -.03, -.05, -.12, -.95])
    X, Y = lech(s[:, None], u[None]); Z = np.interp(s, S, TZ)[:, None] + z
    giua = (s[:-1] + s[1:]) / 2; i = np.arange(len(s) - 1)[abs(giua - S_CAU) > CAU_NUA]      # chừa chỗ cho mặt cầu gỗ
    n = len(u); i = i[:, None] * n + np.arange(n - 1); f = np.stack([i + 1, i + n + 1, i + n, i], -1).reshape(-1, 4)
    B = Khoi(); V = np.stack([X, Y, Z], -1); uv = np.stack(np.broadcast_arrays(u[None], s[:, None]), -1).reshape(-1, 2)[f.ravel()]; B.them(V, f)
    for e in (-1, 1):                              # tường đất bịt đầu đường ở hai mố cầu
        w = V[np.argmin(abs(s - S_CAU - e * CAU_NUA))]; j = np.arange(n - 1); q = np.stack([j, j + 1, j + 1 + n, j + n], 1)
        B.them(np.r_[w, w - [0, 0, 2.6]], q if e < 0 else q[:, ::-1]); uv = np.r_[uv, np.tile([5., 0], (4 * len(q), 1))]
    m = B.mesh('MatDuong', [vl])
    m.uv_layers.new(name='UV').data.foreach_set('uv', uv.astype('f').ravel()); C.vat_the('MatDuong', m, col)
    q = np.arange(0, DAI + .1, 2); cu = bpy.data.curves.new('DUONG', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(q) - 1)
    for p, k in zip(sp.points, q): p.co = (*duong(k)[0], 1)
    C.vat_the('DUONG', cu, col)

def P3(s, u, z):
    x, y = lech(s, u); return np.array([float(x), float(y), float(np.interp(s, S, TZ)) + z])

def _nuoc(col):
    nuoc = vl_hai('RungNuoc', (.50, .86, .86), (.035, .40, .58), .12, 0, .5); B = Khoi()
    a = np.linspace(-122, 122, 160); b = np.array([-3.4, -2.3, -1.7, 1.7, 2.3, 3.4]); n = np.array([-QC[4], QC[3]]); tt = np.array(QC[3:])
    bb = b[None] + (4 * np.sin(a / 13) * muot(abs(a), 9, 30))[:, None]
    xy = np.array(QC[:2]) + a[:, None, None] * n + bb[..., None] * tt; z = QC[2] - 2.7 + .05 * np.maximum(a, 0) + .03 * np.minimum(a, 0)
    i = np.arange(159)[:, None] * 6 + np.arange(5); f = np.stack([i, i + 1, i + 7, i + 6], -1).reshape(-1, 4)
    v = np.concatenate([xy, np.repeat(z[:, None, None], 6, 1)], -1); huong = np.cross(v[0, 1] - v[0, 0], v[1, 0] - v[0, 0])[2]
    B.them(v, f if huong > 0 else f[:, ::-1], 0, np.tile([0, 0, 1, 1, 0, 0], 160))
    q = np.arange(48) * 2 * np.pi / 48; v = np.r_[np.c_[OT[0] - HO_T + 92 * np.cos(q), OT[1] + 64 * np.sin(q), np.full(48, HO_Z)], [[OT[0] - HO_T, OT[1], HO_Z]]]
    B.them(v, np.array([[j, (j + 1) % 48, 48] for j in range(48)]), 0, 1.); C.vat_the('Nuoc', B.mesh('Nuoc', [nuoc]), col)

def _cau(col, go, da):
    B = Khoi(); r = np.random.default_rng(6); H = CAU_NUA; _, h = duong(S_CAU)
    for s in np.arange(S_CAU - H, S_CAU + H - .01, .55):          # ván sàn: mặt trên bằng tim đường
        p, h = duong(s + .275); B.hop(Matrix.Translation(p - Vector((0, 0, .08))) @ Matrix.Rotation(h, 4, 'Z'), (10.6 + r.uniform(-.15, .15), .50, .16), 0, r.uniform(.45, 1.))
    for u in (-4.7, -1.6, 1.6, 4.7): B.coc(P3(S_CAU - H - .5, u, -.36), P3(S_CAU + H + .5, u, -.36), .30, 10, 0, .25)
    for e in (-1, 1):
        B.coc(P3(S_CAU - H, e * 4.75, .16), P3(S_CAU + H, e * 4.75, .16), .13, 8, 0, .4)
        ss = np.linspace(S_CAU - H + .2, S_CAU + H - .2, 6)
        for s in ss: B.coc(P3(s, e * 5.12, -.7), P3(s, e * 5.12, 1.22), .15, 9, 0, .5)
        for z, R in ((1.08, .12), (.62, .09)): B.coc(P3(S_CAU - H - .3, e * 4.98, z), P3(S_CAU + H + .3, e * 4.98, z), R, 9, 0, .75)
    C.vat_the('CauGo', B.mesh('CauGo', [go], True), col)
    for e in (-1, 1):                              # mố đá xếp
        for k in range(3):
            for u in np.arange(-5.1, 5.2, 1.27):
                p = P3(S_CAU + e * (H + .15 - .40 * k), u + .6 * (k % 2) - .3, -1.0 - .72 * k)
                C.vat_the('MoDa', da[r.integers(len(da))], col, vi_tri=p, xoay=(0, 0, r.uniform(0, 6)), ti_le=(.85, .85, .75))

def _rao(col, luoi_z, go, do, trang):
    """Hàng rào gỗ ở bãi trống và phía ngoài khúc cua, cọc tiêu đỏ trắng, biển mũi tên ở khúc cua vách đá."""
    r = np.random.default_rng(5); B = Khoi(); T = Khoi(); U = 7.4
    def dat(s, u): x, y = lech(s, u); return np.array([float(x), float(y), float(luoi_z((y, x)))])
    def cam(s, b):   # chỗ không dựng rào
        return abs(s - S_CAU) < 12 or (b < 0 and S_DA[0] + 2 < s < S_DA[1] - 2)
    buoc = 3.; ss = np.arange(VAO + 6, RA - 6, buoc); k = np.interp(ss, S, np.convolve(CONG, np.ones(81) / 81, 'same')); truoc = {-1: None, 1: None}
    for s, c in zip(ss, k):
        for b in (-1, 1):
            co = (abs(c) > .021 and b == -np.sign(c) or b < 0 and 158 < s < 252) and not cam(s, b)
            if not co: truoc[b] = None; continue
            p = dat(s, b * U); B.coc(p - [0, 0, .6], p + [0, 0, 1.12], .13, 8, 0, r.uniform(.3, .7), .115); q0 = truoc[b]; truoc[b] = p
            if q0 is not None:
                e = dv(p - q0); ng = b * np.array([e[1], -e[0], 0]) * .02
                for z in (.45, .86): B.coc(q0 + [0, 0, z] + ng - e * .15, p + [0, 0, z + r.normal(0, .02)] + ng + e * .15, .078, 7, 0, r.uniform(.5, 1.))
    C.vat_the('HangRao', B.mesh('HangRao', [go], True), col)
    for i, s in enumerate(np.arange(VAO + 10, RA - 10, 18)):
        if abs(s - S_CAU) < 8.5: continue
        for b in (-1, 1):
            p = P3(s, b * 5.35, -.05)
            for z0, z1, m in ((-.3, .55, 1), (.55, .82, 0), (.82, 1.0, 1)): T.coc(p + [0, 0, z0], p + [0, 0, z1], .085, 10, m, .7)
    for s in np.linspace(S_DA[0] + 8, S_DA[1] - 10, 6):          # biển mũi tên, mặt quay về xe đang tới
        p, h = duong(s); M = Matrix.Translation(P3(s, -6.75, 1.25).tolist()) @ Matrix.Rotation(h - .45, 4, 'Z')
        T.hop(M @ Matrix.Translation((0, 0, 0)), (1.25, .10, .85), 1, .8)
        for x in (-.42, .42): T.hop(M @ Matrix.Translation((x, -.07, -.75)), (.10, .06, 1.6), 1, .2)
        for x in (-.28, .22):
            for e in (-1, 1): T.hop(M @ Matrix.Translation((x, .055, e * .155)) @ Matrix.Rotation(-e * .75, 4, 'Y'), (.13, .03, .46), 0, .7)
    C.vat_the('CocTieu', T.mesh('CocTieu', [do, trang]), col)

# ───────────────────────── dựng cảnh ─────────────────────────
def dung(col):
    r = np.random.default_rng(2024)
    than = vl_hai('Than', (.17, .085, .035), (.36, .20, .09)); go = vl_hai('Go', (.30, .155, .055), (.62, .37, .15))
    la1 = vl_hai('LaThong', (.012, .10, .045), (.085, .36, .085), .85, .012); la2 = vl_hai('LaTron', (.05, .19, .015), (.31, .56, .05), .85, .018)
    la3 = vl_hai('LaVang', (.24, .22, .012), (.74, .60, .06), .85, .012); la4 = vl_hai('LaBui', (.035, .17, .025), (.20, .47, .06), .85, .02)
    co = vl_hai('Co', (.14, .30, .025), (.52, .66, .09), .85, .015); vang = vl_hai('NhuyHoa', (.80, .45, .02), (.95, .62, .04))
    hoa = [vl_hai('Hoa' + t, c, c) for t, c in (('Trang', (.86, .86, .84)), ('Hong', (.88, .20, .38)), ('Tim', (.40, .24, .82)))]
    do, trang = vl_hai('SonDo', (.62, .02, .015), (.84, .04, .025), .5), vl_hai('SonTrang', (.55, .55, .54), (.86, .86, .84), .5)
    da, da_vach = vl_da('Da'), vl_da('DaVach', True)
    _the_gioi(); C.mat_troi(NANG_CAO, NANG_HUONG, 4.1, (1, .95, .84), .7, col)
    nen, ct, xa = (C.bo_suu_tap('Rung_' + k, col) for k in ('Nen', 'CayCo', 'Xa'))
    luoi_z = _dia_hinh(nen, vl_dat()); _mat_duong(nen, vl_duong()); _nuoc(nen); _nui(xa); _may(xa)
    DA = [tang_da(f'Da{i}', 70 + i, [da]) for i in range(4)]
    _cau(nen, go, DA); _rao(nen, luoi_z, go, do, trang)

    TH = [cay_thong(f'Thong{i}', i, h, w, n, t, [than, la1]) for i, (h, w, n, t) in enumerate(((13, 3.1, 9, 6), (15.5, 3.3, 10, 7), (10.5, 2.9, 8, 5), (12, 2.5, 8, 6)))]
    TR = [cay_tron(f'Tron{i}', 20 + i, h, w, n, [than, la2]) for i, (h, w, n) in enumerate(((9.5, 3.9, 6), (8, 3.5, 5), (11, 3.8, 6)))]
    TV = [cay_tron('TronVang', 25, 8.6, 3.3, 5, [than, la3])]
    BU = [bui_cay('Bui0', 31, [la4]), bui_cay('Bui1', 32, [la4], 5, .5), bui_cay('Bui2', 33, [la2], 3, .55)]
    CO = [bui_co('Co0', 51, [co]), bui_co('Co1', 52, [co], 17, .8), bui_co('Co2', 53, [co], 9, .45)]
    HO = [bui_co(f'Hoa{i}', 60 + i, [co, h, vang], 8, .42, 5) for i, h in enumerate(hoa)]
    for m in TH + TR + TV: z = max(v.co.z for v in m.vertices); bc_chung.gio(m, 'la', .055, z * .15, z)
    for m in BU: bc_chung.gio(m, 'la', .02, .1, 1.2, giay=2.)
    for m in CO + HO: bc_chung.gio(m, 'co', .05, 0., .7, giay=1.7)
    LU = [lum_cay(f'Lum{i}', 100 + i, [than, la1, la2], n, R, t) for i, (n, R, t) in enumerate(((9, 9, .25), (11, 9.5, .1), (7, 8, .6), (9, 9, .4)))]
    VA = [khoi_vach(f'Vach{i}', 120 + i, [da_vach]) for i in range(4)]

    def rai(kho, me, x, y, ti, lun=0., cao=(.92, 1.1)):
        """Rải bản sao dùng chung mesh, chân chìm lun mét x tỉ lệ dưới mặt đất."""
        if not len(x): return
        xa_moc = np.min([np.hypot(x - a, y - b) - c for a, b, c in VUNG_MOC], 0) - (2.6 if me[0].name[:4] in ('Thon', 'Tron') else 9. if me[0].name[:3] == 'Lum' else .4)
        z = luoi_z(np.c_[y, x]); ti = np.broadcast_to(ti, len(x))
        for i in range(len(x)):
            m = me[r.integers(len(me))]; k = float(ti[i]); g_, c_ = r.uniform(0, 6.283), r.uniform(*cao)
            if xa_moc[i] < 0: continue      # chừa chỗ cho các mốc dọc đường
            o = bpy.data.objects.new(m.name, m); kho.objects.link(o)
            o.location = x[i], y[i], z[i] - lun * k; o.rotation_euler = 0, 0, g_; o.scale = k, k, k * c_
    def luoi(b, gx, gy, lac=.40):
        X, Y = np.meshgrid(np.arange(-gx, gx, b), np.arange(-gy, gy, b)); X, Y = X.ravel(), Y.ravel()
        X, Y = X + r.uniform(-lac, lac, len(X)) * b, Y + r.uniform(-lac, lac, len(Y)) * b
        z, d, V = do_cao(X, Y, True)
        return X, Y, z, d, V, r.uniform(size=len(X))
    def trong(z, d, V, u):
        """Chỗ không có cây: bãi trống, thung lũng, hồ, suối, mặt vách."""
        k = (V['trang'] > .25) & (d < 45) | (V['g'] > .3) & (V['t'] < 340) & (u > .04)
        k |= (V['b'] < 6.5) & (abs(V['a']) < 128) | (V['t'] > 90) & (V['t'] < 340) & (z < HO_Z + 1.5)
        return k | (V['vach'] > .05) & (d < 17.5)

    # rừng: lùi 6-10 m khỏi mép đường, đoạn 0-150 và 552+ dày, đoạn giữa xen đồng cỏ
    X, Y, z, d, V, u = luoi(5.0, 125, 480)
    day = (V['s'] < 150) | (V['s'] > 440); dc = on(X, Y, 30, 7); lui = 12.6 + 2.0 * on(X, Y, 14, 9) + 1.6 * muot(-abs(np.interp(V['s'], S, CONG)), -.03, 0)
    g = (d > lui) & (d < 62) & ~trong(z, d, V, u) & (dc > np.where(day, -.62, -.02)) & (u < .9)
    X, Y, d, u, day = X[g], Y[g], d[g], u[g], day[g]; loai = on(X, Y, 22, 8) + r.normal(0, .25, len(X)) - .25 * (d < 18)
    k = r.uniform(.78, 1.2, len(X)); a, b = loai > .22, loai < -.95
    rai(ct, TH, X[~a & ~b], Y[~a & ~b], k[~a & ~b], .1); rai(ct, TR, X[a], Y[a], k[a], .05); rai(ct, TV, X[b], Y[b], k[b], .05); goc = cKDTree(np.c_[X, Y])
    for bu, d0, d1, gx, gy, p in ((13, 62, 190, 260, 560, .88), (24, 190, 520, 620, 860, .72), (46, 520, 1400, 1450, 1450, .62)):     # rừng xa: từng lùm
        X, Y, z, d, V, u = luoi(bu, gx, gy); g = (d > d0) & (d <= d1) & ~trong(z - 3, d, V, u) & (u < p) & (on(X, Y, 75 if d1 < 600 else 190, 10) > (-.25 if d1 < 200 else 0))
        X, Y = X[g], Y[g]; k = r.uniform(.85, 1.2, len(X)) * (1 if d1 < 200 else 1.25 if d1 < 600 else 1.9)
        thap_nhat = np.min([luoi_z(np.c_[Y + math.sin(a) * 10 * k, X + math.cos(a) * 10 * k]) for a in np.arange(8) * math.pi / 4], 0)
        g = luoi_z(np.c_[Y, X]) - thap_nhat < 3.2 * k                # bỏ chỗ dốc đứng để cây rìa lùm không hở chân
        rai(xa, LU, X[g], Y[g], k[g], .3)
    # cây lẻ trên đồng cỏ và sườn thung lũng
    X, Y, z, d, V, u = luoi(26, 230, 420); g = (d > 17) & (u < .42) & (V['b'] > 9) & ((V['g'] > .3) & (V['t'] > 45) & (V['t'] < 330) & (z > HO_Z + 2) | (d < 60) & (V['trang'] > .2) & (V['g'] < .1))
    rai(ct, TR + TV, X[g], Y[g], r.uniform(.8, 1.15, g.sum()), .05)
    def thap(me, b, d0, d1, p, ti, lun=0., nhom=None, tranh=.9):
        X, Y, z, d, V, u = luoi(b, 100, 400, .48)
        g = (d > d0) & (d < d1) & (u < p) & ~((V['b'] < 4.6) & (abs(V['a']) < 125)) & ~((V['vach'] > .05) & (d > 7.5) & (d < 17)) & (abs(d - 7.4) > .45) & (z > HO_Z + 1.5)
        if nhom: g &= on(X, Y, nhom[0], nhom[1]) > nhom[2]
        g &= goc.query(np.c_[X, Y])[0] > tranh; rai(ct, me, X[g], Y[g], r.uniform(*ti, g.sum()), lun)
    thap(BU, 4.2, 9.6, 34, .42, (.8, 1.7), .08, (13, 21, -.1), 1.6); thap(CO, 2.3, 6.3, 26, .62, (.75, 1.35), .12, (8, 22, -.25)); thap(CO, 5., 26, 60, .6, (1.1, 1.8), .12)
    thap(HO, 1.9, 6.4, 24, .6, (.9, 1.4), .05, (9, 23, .32)); thap(DA, 7.5, 8.6, 45, .30, (.35, 1.15), .05, None, 2.2)
    # vách đá: ba hàng trụ cao dần, chân có đá lăn
    for u0, bu, h0, h1, k0, k1 in ((-10.6, 2.9, 3., 5.2, 1.5, 1.95), (-13.4, 3.1, 7.2, 9.6, 1.8, 2.3), (-16.6, 3.4, 10.5, 13.5, 2.0, 2.6)):
        for s in np.arange(S_DA[0] + 5, S_DA[1] - 4, bu):
            t = float(muot(s, S_DA[0] + 2, S_DA[0] + 18) * (1 - muot(s, S_DA[1] - 18, S_DA[1] - 2))); u = u0 + r.uniform(-.4, .4); x, y = lech(s, u); k = r.uniform(k0, k1); h = r.uniform(h0, h1) * (.35 + .65 * t)
            C.vat_the('Vach', VA[r.integers(4)], ct, vi_tri=(x, y, float(np.interp(s, S, TZ)) - .2), xoay=(0, 0, r.uniform(0, 6)), ti_le=(k, k, h))
    s = r.uniform(S_DA[0] + 4, S_DA[1] - 4, 26); x, y = lech(s, r.uniform(-9.2, -8.0, 26)); rai(ct, DA, x, y, r.uniform(.3, .75, 26), 0)
    # đá ven suối
    X, Y, z, d, V, u = luoi(1.7, 100, 480, .45); g = (abs(V['a']) < 105) & (abs(V['a']) > 7) & (V['b'] < 4.6) & (V['b'] > 2.2) & (u < .62)
    rai(ct, DA, X[g], Y[g], .28 + .7 * r.uniform(size=g.sum())**2, .38)
    kinh, mai = vl_hai('MocKinh', (.10, .36, .66), (.38, .74, .95), .15, 0, .5), vl_hai('MocMai', (.60, .13, .06), (.86, .25, .12), .7)
    _moc(ct, luoi_z, than, go, do, trang, la2, kinh, mai); _ve_duong(nen, trang)
    bc_chung.phu_suong((.52, .83, 1.), **bc_chung.SUONG_NHE)
    return {'duong': duong, 'dai': DAI}

# ───────────────────────── mốc dọc đường ─────────────────────────
# tên: (s, lệch u, bán kính chừa trống)
MOC = {'CoiXay': (60., 14.5, 4.2), 'NhaGo': (120., -14.5, 5.2), 'BienGo': (160., -9.6, 2.2), 'NhaCay': (300., 13.8, 4.4), 'ThapCanh': (345., -14.2, 3.4)}
VUNG_MOC = [(*(float(q) for q in lech(s, u)), r) for s, u, r in MOC.values()]

def _moc(col, luoi_z, than, go, do, trang, la, kinh, mai):
    """Cối xay gió, nhà gỗ, biển gỗ, nhà trên cây, tháp canh. Mỗi mốc một lưới, mặt trước nhìn -Y rồi quay ra đường."""
    VL = [go, trang, do, than, la, kinh, mai]; GO, TR, DO, TH, LA, KI, MA = range(7); T = lambda *p: Matrix.Translation(p); X = lambda g, t='X': Matrix.Rotation(g, 4, t)
    def trong(B, c, z0, z1, r0, r1, m, a=.5, n=8, ng=0.):
        t = (np.arange(n) + ng) * 2 * np.pi / n; j = np.arange(n); V = np.r_[np.c_[c[0] + np.cos(t) * r0, c[1] + np.sin(t) * r0, np.full(n, z0)], np.c_[c[0] + np.cos(t) * r1, c[1] + np.sin(t) * r1, np.full(n, z1)], [[c[0], c[1], z1]]]
        B.them(V, np.stack([j, (j + 1) % n, (j + 1) % n + n, j + n], 1), m, a)
        if r1 > .02: B.them(V, np.stack([j + n, (j + 1) % n + n, np.full(n, 2 * n)], 1), m, min(1, a + .2))
    def mai_doc(B, w, d, z, h, m, e=.45):
        g = math.atan2(h, w / 2); L = math.hypot(h, w / 2) + e
        for s in (-1, 1):
            for i in range(4): B.hop(T(0, 0, z + h) @ X(s * g, 'Y') @ T(s * L * (i + .5) / 4, 0, -.03 * i + .04), (L / 4 + .08, d + 2 * e, .16), m, (.45, .9)[i % 2])
        B.hop(T(0, 0, z + h + .1), (.3, d + 2 * e + .1, .22), m, .2)
    def cua(B, x, y, z, w, h):
        B.hop(T(x, y, z), (w + .28, .16, h + .28), TR, .9); B.hop(T(x, y - .05, z), (w, .16, h), KI, .7); B.hop(T(x, y - .09, z), (.09, .16, h), TR, .9); B.hop(T(x, y - .09, z), (w, .16, .09), TR, .9)
    def dat(ten, B, s, u, them=0.):
        x, y = (float(q) for q in lech(s, u)); r = MOC[ten][2] * .55; z = min(float(luoi_z((y + r * math.sin(a), x + r * math.cos(a)))) for a in np.arange(8) * math.pi / 4); b = 1 if u > 0 else -1
        return C.vat_the('Moc_' + ten, B.mesh('Moc_' + ten, VL, True), col, vi_tri=(x, y, z), xoay=(0, 0, duong(s)[1] - b * (math.pi / 2 + .45) + them))
    # cối xay: thân thuôn tám cạnh, mũ đỏ, bốn cánh nan
    B = Khoi(); trong(B, (0, 0), -1.4, .7, 2.5, 2.45, TH, .8); trong(B, (0, 0), .7, 6.4, 2.2, 1.45, TR, .8)
    for z, r in ((2.4, 2.02), (4.5, 1.76)): trong(B, (0, 0), z, z + .22, r + .06, r + .03, GO, .7)
    trong(B, (0, 0), 6.3, 6.65, 1.8, 1.85, GO, .5); trong(B, (0, 0), 6.65, 8.5, 1.72, .02, MA, .7); B.hop(T(0, -2.14, 1.5) @ X(-.13), (1.05, .2, 1.95), GO, .3); cua(B, 0, -1.78, 3.65, .7, .8); B.coc((0, -1., 6.55), (0, -2.25, 6.55), .2, 8, GO, .2)
    s, u, _ = MOC['CoiXay']; o = dat('CoiXay', B, s, u); B = Khoi()
    for i in range(4):
        M = X(i * math.pi / 2 + .5, 'Y'); B.hop(M @ T(0, 0, 1.9), (.15, .13, 3.8), GO, .4); B.hop(M @ T(.42, -.03, 2.25), (.72, .05, 2.7), TR, 1.)
        for z in np.linspace(1., 3.5, 6): B.hop(M @ T(.4, -.07, z), (.8, .06, .07), GO, .8)
        B.hop(M @ T(.8, -.07, 2.25), (.07, .06, 2.7), GO, .8)
    B.coc((0, -.18, 0), (0, .16, 0), .3, 10, DO, .8); me = B.mesh('Moc_CoiXayCanh', VL, True); bc_chung.gio(me, 'quay', .7); C.vat_the('Moc_CoiXayCanh', me, col, vi_tri=o.matrix_basis @ Vector((0, -2.3, 6.55)), xoay=o.rotation_euler)
    # nhà gỗ: thân gỗ tròn chồng, hiên, ống khói
    B = Khoi(); B.hop(T(0, 0, -.45), (6.1, 5.2, 1.7), TH, .9)
    for i in range(8): z = .55 + i * .34; [B.coc((-2.95, y, z), (2.95, y, z), .19, 8, GO, (.45, .8)[i % 2]) for y in (-2.1, 2.1)]; [B.coc((x, -2.4, z + .1), (x, 2.4, z + .1), .19, 8, GO, (.8, .45)[i % 2]) for x in (-2.6, 2.6)]
    B.them(np.array([(x, y, z) for y in (-2.08, 2.08) for x, z in ((-2.6, 3.2), (2.6, 3.2), (0, 5.1))]), [[0, 1, 2], [4, 3, 5]], GO, .75); mai_doc(B, 5.6, 4.6, 3.1, 2.1, MA)
    B.hop(T(-.9, -2.26, 1.5), (1.25, .2, 2.2), TR, .9); B.hop(T(-.9, -2.32, 1.45), (.98, .2, 2.05), DO, .7); cua(B, 1.2, -2.28, 1.9, 1.2, 1.1); B.hop(T(1.2, -2.5, 1.12), (1.5, .36, .3), GO, .3)
    for x in (.75, 1.05, 1.35, 1.65): v, f = _qua_cau(2); B.them(v * .2 + [x, -2.52, 1.4], f, LA, .8)
    for x in (-2.75, 2.75): cua_x = x; M = T(x, .2, 1.95) @ X(math.pi / 2, 'Z'); B.hop(M, (1.3, .14, 1.2), TR, .9); B.hop(M @ T(0, 0, 0), (1.05, .2, .95), KI, .7)
    B.hop(T(1.5, .9, 5.), (.8, .8, 2.2), TH, .95); B.hop(T(1.5, .9, 6.15), (1., 1., .25), TR, .8); B.hop(T(-.9, -3., .28), (2.2, 1.3, .2), GO, .9); B.hop(T(-.9, -3.8, .05), (1.8, .5, .2), GO, .7)
    s, u, _ = MOC['NhaGo']; dat('NhaGo', B, s, u)
    # biển gỗ ở bãi ngắm cảnh
    B = Khoi(); [B.coc((x, 0, -1.2), (x, 0, 2.75), .13, 8, GO, .3) for x in (-1.35, 1.35)]
    for i, z in enumerate((1.45, 1.93, 2.41)): B.hop(T(0, -.12, z) @ X((.012, -.01, .008)[i], 'Y'), (3.5, .14, .45), GO, (.95, .75, 1.)[i])
    q, f = bc_chung.chu_phang('VIEWPOINT', .6, 2.9); B.them(np.c_[q[:, 0], np.full(len(q), -.205), q[:, 1] + 1.95], f, TR, 1.); mai_doc(B, 3.6, .5, 2.72, .42, MA, .2); s, u, _ = MOC['BienGo']; dat('BienGo', B, s, u, .15)
    # nhà trên cây
    B = Khoi(); v, f = ong(np.array([[0, .3, -1.5], [0, .3, 0], [.1, .3, 2.], [0, .3, 4.], [0, .3, 7.4]]), [1.25, .95, .7, .62, .4], 10); B.them(v, f, TH, .7)
    for a in range(5): g = a * 1.257 + .4; B.coc((.5 * math.cos(g), .3 + .5 * math.sin(g), 2.2), (1.9 * math.cos(g), .3 + 1.9 * math.sin(g), 3.75), .15, 7, TH, .5)
    for i in range(9): B.hop(T(-2.05 + i * .51, 0, 3.85), (.47, 4.4, .16), GO, (.6, .95)[i % 2])
    for x, y in ((-2.1, -2.1), (2.1, -2.1), (-2.1, 2.1), (2.1, 2.1), (.75, -2.1)): B.coc((x, y, 3.8), (x, y, 4.85), .09, 7, GO, .4)
    for z in (4.35, 4.8): B.coc((-2.1, -2.1, z), (.75, -2.1, z), .06, 6, GO, .8); [B.coc((x, -2.1, z), (x, 2.1, z), .06, 6, GO, .8) for x in (-2.1, 2.1)]
    B.hop(T(-.1, .35, 5.05), (2.9, 2.5, 2.3), GO, .75); B.hop(T(.55, -.95, 4.85), (.85, .14, 1.75), DO, .7); cua(B, -.75, -.94, 5.2, .85, .8); B.them(np.array([(x - .1, y, z) for y in (-.88, 1.58) for x, z in ((-1.42, 6.15), (1.42, 6.15), (0, 7.42))]), [[0, 1, 2], [4, 3, 5]], GO, .95); mai_doc(B, 3.1, 2.6, 6.2, 1.3, MA, .4)
    for x in (1.15, 1.75): B.coc((x, -3.3, -.8), (x, -2.2, 4.2), .07, 7, GO, .4)
    for i in range(9): t = (i + 1.4) / 10; B.coc((1.1, -3.3 + 1.1 * t, -.8 + 5. * t), (1.8, -3.3 + 1.1 * t, -.8 + 5. * t), .055, 6, GO, .9)
    rr = np.random.default_rng(3)
    for x, y, z, R in ((-2.1, 1.5, 7.6, 1.6), (1.9, 1.7, 7.9, 1.7), (0, 2.2, 9., 1.8), (-.4, .5, 9.5, 1.5)): _cum(B, rr, np.array([x, y, z]), R, 3, LA, .5)
    s, u, _ = MOC['NhaCay']; o = dat('NhaCay', B, s, u); bc_chung.gio(o.data, 'la', .03, 7., 11.)
    # tháp canh rừng
    B = Khoi(); g = [(x, y) for x in (-1, 1) for y in (-1, 1)]
    for x, y in g: B.coc((x * 1.75, y * 1.75, -1.4), (x * 1.15, y * 1.15, 6.2), .15, 8, GO, .4)
    for z0, z1 in ((.3, 3.), (3., 5.9)):
        w0, w1 = (1.75 - .6 * (z + 1.4) / 7.6 for z in (z0, z1))
        for k in range(4):
            M = X(k * math.pi / 2, 'Z').to_3x3(); P = lambda x, y, z: np.array(M @ Vector((x, y, z))); B.coc(P(-w0, -w0, z0), P(w1, -w1, z1), .075, 6, GO, .7); B.coc(P(w0, -w0, z0), P(-w1, -w1, z1), .075, 6, GO, .7); B.coc(P(-w1, -w1, z1), P(w1, -w1, z1), .09, 6, GO, .8)
    for i in range(7): B.hop(T(-1.65 + i * .55, 0, 6.25), (.5, 3.8, .16), GO, (.6, .95)[i % 2])
    for x, y in g: B.coc((x * 1.75, y * 1.75, 6.2), (x * 1.6, y * 1.6, 8.7), .09, 7, GO, .5)
    for k in range(4): M = X(k * math.pi / 2, 'Z'); B.hop(M @ T(0, -1.75, 6.8), (3.5, .08, .85), GO, .85); B.hop(M @ T(0, -1.77, 7.3), (3.6, .16, .12), TR, .8)
    trong(B, (0, 0), 8.6, 8.8, 2.85, 2.8, GO, .5, 4, .5); trong(B, (0, 0), 8.8, 10.3, 2.75, .02, MA, .75, 4, .5); B.coc((0, 0, 10.1), (0, 0, 11.7), .045, 6, TR, .9)
    s, u, _ = MOC['ThapCanh']; o = dat('ThapCanh', B, s, u); B = Khoi(); n = 7; x = np.linspace(0, 1.25, n); w = .05 * np.sin(x * 5); V = np.r_[np.c_[x, w, .75 - .22 * x], np.c_[x, w, .22 * x]]; j = np.arange(n - 1); F = np.stack([j, j + n, j + n + 1, j + 1], 1); B.them(V, F, DO, .9)
    me = B.mesh('Moc_Co', VL); bc_chung.gio(me, 'co_bay', .12, 0., 1.25, giay=1.1); C.vat_the('Moc_Co', me, col, vi_tri=o.matrix_basis @ Vector((0, 0, 10.9)), xoay=(0, 0, o.rotation_euler.z + .6))

def _ve_duong(col, trang):
    """Mũi tên và chữ SLOW sơn trên đường, trước cầu và trước khúc cua vách đá."""
    B = Khoi(); cong = lambda u: np.interp(np.abs(u), [0, 1.5, 3, 4.5], [.05, .045, .028, 0]) + .014
    def ve(sq, uq, F):
        sq, uq = np.asarray(sq, float), np.asarray(uq, float); x, y = lech(sq, uq); V = np.c_[x, y, np.interp(sq, S, TZ) + cong(uq)]; F = np.asarray(F); a = V[F[0]]; B.them(V, F if np.cross(a[1] - a[0], a[2] - a[0])[2] > 0 else F[:, ::-1], 0, .9)
    q, f = bc_chung.chu_phang('SLOW', 3.2, 2.6)
    for s, g in ((362, 1), (404, -1), (452, 1), (566, -1)): ve(s + g * q[:, 1], -g * 2.25 - g * q[:, 0], f)
    for s, g in ((92, 1), (140, -1), (252, 1), (318, -1), (446, 1), (574, -1)):
        u = -g * 2.25; ve(s + g * np.array([-1.6, .3, .3, -1.6]), u + np.array([-.12, -.12, .12, .12]), [[0, 1, 2, 3]]); ve(s + g * np.array([.3, 1.6, .3]), u + np.array([-.42, 0, .42]), [[0, 1, 2]])
    C.vat_the('VeDuong', B.mesh('VeDuong', [trang]), col)

def kiem_tra():
    """Quét mọi đỉnh của mọi vật: báo vật lọt vào lòng đường và vật có chân hở khỏi mặt đất."""
    dg = bpy.context.evaluated_depsgraph_get(); dat = bpy.data.objects['DiaHinh'].evaluated_get(dg); lot, ho, n = [], [], 0; sau = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.name.split('.')[0] in ('DiaHinh', 'MatDuong', 'Nuoc', 'May', 'Nui'): continue
        n += 1; v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        d, i = _cay.query(v[:, :2]); cao = v[:, 2] - TZ[i]; dinh = (d < 4.4) & (cao > .08) & (cao < 7)
        if dinh.any(): lot.append((o.name, round(float(S[i[dinh][0]])), round(float(d[dinh].min()), 1)))
        if o.name.split('.')[0] in ('CauGo', 'MoDa', 'HangRao', 'CocTieu', 'VeDuong', 'Moc_CoiXayCanh', 'Moc_Co'): continue
        chan = v[v[:, 2] < v[:, 2].min() + .02]; chan = chan[::5] if 'Lum' in o.name else [chan.mean(0)]; h = -99      # lùm cây: xét từng gốc
        for w in chan:
            co, p, _, _ = dat.ray_cast(Vector((*map(float, w[:2]), 500)), Vector((0, 0, -1))); h = max(h, float(w[2] - p.z) if co else 99)
        t = o.name.split('.')[0]; sau[t] = max(sau.get(t, -99), round(h, 2))
        if h > .02: ho.append((o.name, round(h, 2)))
    print('kiem', n, 'vat; lot long duong:', lot[:9], len(lot), '; ho chan:', ho[:9], len(ho)); print('chan cao nhat so voi dat:', sau)

# góc máy thử: tên -> (vị trí, đích, tiêu cự); (s, lệch u, cao so với tim đường)
def _goc(s, u, cao, s2, u2, cao2, f): return tuple(P3(s, u, cao)), tuple(P3(s2, u2, cao2)), f
def _suoi(a, b, cao):   # điểm trong lòng suối: a dọc suối, b ngang, cao so với mặt cầu
    b += 4 * math.sin(a / 13) * float(muot(abs(a), 9, 30)); return QC[0] - a * QC[4] + b * QC[3], QC[1] + a * QC[3] + b * QC[4], QC[2] + cao
GOC_MAY = {
    'thap': _goc(62, -1.6, 1.1, 96, 0, 2.6, 26),
    'cao': _goc(288, 9, 30, 372, -6, 0, 24),
    'thung': _goc(172, 6., 4.2, 214, -30, -3, 22),
    'thung2': _goc(205, 3, 7, 205, -80, -9, 24),
    'cau': (_suoi(21, 1.5, 1.1), _suoi(0, 0, -.7), 26), 'cau3': (_suoi(-19, -1, .4), _suoi(0, 0, -.3), 24),
    'cau2': _goc(362, 1.5, 2.4, 384, 0, .6, 28),
    'da': _goc(474, 2.6, 1.5, 512, -5, 3.6, 24),
    'da2': _goc(560, 1.5, 9, 512, -6, 3, 26),
    'canh': _goc(130, 30, 60, 230, -90, -14, 22),
    'xen': _goc(318, 2, 1.8, 350, 0, 2, 28),
    'dau': _goc(0, 0, 3, 40, 0, 2, 28), 'cuoi': _goc(585, 0, 3, 630, 0, 2, 28),
}

if __name__ == '__main__':
    ts = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); ten = [a for a in sys.argv[1:] if '=' not in a]
    t = time.time(); sc = C.canh_moi(); dung(sc.collection)
    print('dung', round(time.time() - t, 1), 's; vat the', len(sc.objects), '; mat goc', sum(len(m.polygons) for m in bpy.data.meshes), flush=True)
    if 'luu' in ts: C.luu(ts['luu']); print('blend', round(os.path.getsize(ts['luu']) / 1e6, 1), 'MB')
    if 'kiem' in ten: bpy.context.view_layer.update(); kiem_tra(); ten.remove('kiem')
    W = int(ts.get('rong', 640))
    for a in ten:
        p, q, f = GOC_MAY[a]; print(a, *(tuple(round(v, 1) for v in w) for w in (p, q)), f); C.may_quay(p, q, f)
        t = time.time(); C.render(os.path.join(ts.get('ra', '/tmp'), a + '.png'), W, W * 9 // 16, int(ts.get('mau', 12))); print('render', a, round(time.time() - t, 1), 's', flush=True)
