"""Bối cảnh ĐƯỜNG RỪNG: đường nhựa hai làn uốn chữ S qua rừng già, nắng cuối buổi sáng.

dung(col) -> {'duong': fn, 'dai': 600}; fn(s) -> (Vector tim đường, góc hướng), s = 0..600 m, xe hướng -Y.
Các đoạn: 0-150 rừng rậm · 150-260 trảng nắng nhìn xuống thung lũng (phía -X) · 270-370 rừng ·
383 cầu gỗ qua suối · 470-550 khúc cua vách đá · 550-600 rừng.
"""
import bpy, math, sys, os, time
import numpy as np
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chung as C

NUA = 4.5            # nửa bề rộng mặt nhựa
LE = 1.5             # lề trống
NANG_CAO, NANG_HUONG = 47, 48
DAI = 600
VAO, RA = -78., 678.  # đường kéo dài quá đoạn 0..600 để che hai đầu
S_THUNG, S_CAU, S_DA = 205., 383., (468., 552.)

# ───────────────────────── toán nền ─────────────────────────
_o = {}
def on(x, y, buoc, hat=0, tang=3):
    """fBm mượt, khoảng -1..1."""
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

def _tim_duong():
    y = np.arange(375, -375, -.05)
    x = 15 * np.sin(2 * np.pi * y / 135 + .4) * (1 + .15 * np.sin(y / 90)) + 2.2 * np.sin(2 * np.pi * y / 88 + 1) + 16 * np.sin(2 * np.pi * y / 430 + .8)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    s -= np.interp(-262, -y, s)
    q = np.arange(VAO, RA + .01, .25)
    X, Y = np.interp(q, s, x), np.interp(q, s, y)
    Z = .012 * q + 1.7 * np.sin(q / 43.)
    return q, X, Y, Z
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
    """Điểm lệch u mét khỏi tim (u>0: bên trái hướng chạy)."""
    dx, dy = np.interp(s, S, _dx), np.interp(s, S, _dy)
    return np.interp(s, S, TX) - dy * u, np.interp(s, S, TY) + dx * u

def _truc(s, u=0.):
    x, y = lech(s, u); return float(x), float(y), float(np.interp(s, S, TZ)), float(np.interp(s, S, _dx)), float(np.interp(s, S, _dy))
OT, QC = _truc(S_THUNG), _truc(S_CAU)
HO_T, HO_Z = 205., OT[2] - 33.6                      # hồ dưới thung lũng

def vung(x, y, d, i):
    """Toạ độ riêng của các địa danh: thung lũng, suối, vách đá."""
    t, c = -(x - OT[0]), y - OT[1]
    g = np.exp(-(c / (42 + .24 * np.maximum(t, 0)))**4) * muot(t, 5, 24)
    a, b = -(x - QC[0]) * QC[4] + (y - QC[1]) * QC[3], (x - QC[0]) * QC[3] + (y - QC[1]) * QC[4]
    b = b - 4 * np.sin(a / 13) * muot(abs(a), 9, 30)
    muc = QC[2] - 2.7 + .05 * np.maximum(a, 0) + .03 * np.minimum(a, 0)
    u = -(x - TX[i]) * _dy[i] + (y - TY[i]) * _dx[i]
    v = muot(S[i], S_DA[0], S_DA[0] + 14) * (1 - muot(S[i], S_DA[1] - 14, S_DA[1])) * (u < 0)
    return dict(t=t, c=c, g=g, a=a, b=abs(b), muc=muc, vach=v, trang=np.exp(-((x - OT[0]) / 27)**4 - (c / 38)**4))

def do_cao(x, y, them=False):
    x, y = np.asarray(x, float), np.asarray(y, float)
    d, i = _cay.query(np.c_[x.ravel(), y.ravel()])
    d, i = d.reshape(x.shape), i.reshape(x.shape)
    zd = TZ[i]; V = vung(x, y, d, i)
    nen = np.interp(-y, -TY, TZ)
    w = muot(d, 10, 70)
    z = zd * (1 - w) + nen * w
    z += -.42 * np.exp(-((d - 7.9) / 1.) ** 2)                      # rãnh thoát nước
    z += (1.0 + 1.5 * on(x, y, 34, 1)) * muot(d, 8.3, 14)           # ta luy
    z += .28 * on(x, y, 5, 2) * muot(d, 7.5, 13)
    z += (7 + 11 * on(x, y, 75, 3, 2)) * muot(d, 12, 75) * (1 - V['trang'])
    z += (26 + 46 * on(x, y, 210, 4, 2)) * muot(d, 70, 420) + 45 * muot(d, 300, 800)
    # vách đá phía ngoài khúc cua
    z += V['vach'] * (10.5 + 4 * on(x, y, 13, 31)) * muot(d, 8.8, 13.2) * (1 - muot(d, 28, 75))
    # thung lũng mở ra hướng -X, có hồ
    zv = OT[2] - 1.2 - 30 * muot(V['t'], 8, 165) + 1.6 * on(x, y, 40, 32) * muot(d, 9, 40) - 5 * np.exp(-((V['t'] - HO_T) / 58)**2 - (V['c'] / 38)**2)
    q = V['g'] * muot(d, 7.5, 18); z = z * (1 - q) + zv * q
    ep = muot(d, 5.0, 6.5)
    z = np.where(d < 6.5, (zd - .4) * (1 - ep) + (zd - .07) * ep + (z - zd) * muot(d, 5.9, 6.5), z)
    # lòng suối
    day = V['muc'] - .5 + .95 * muot(V['b'], 1.5, 3.3)
    z = np.minimum(z, day + .85 * np.maximum(V['b'] - 3, 0) + np.maximum(abs(V['a']) - 125, 0) * 1.5)
    z = np.where((V['b'] < 9) & (abs(V['a']) < 125), np.maximum(z, day), z)
    return (z, d, V) if them else (z, d)

# ───────────────────────── gom hình ─────────────────────────
class Khoi:
    def __init__(s): s.v, s.f, s.m, s.a, s.n = [], [], [], [], 0
    def them(s, v, f, m=0, a=.5):
        v = np.asarray(v, 'f').reshape(-1, 3); f = np.asarray(f, 'i')
        s.v.append(v); s.f.append(f + s.n); s.m.append(np.full(len(f), m, 'i'))
        s.a.append(np.broadcast_to(np.asarray(a, 'f'), (len(v),))); s.n += len(v)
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

def ong(p, r, n=7, nhieu=None):
    """Ống quanh đường gấp khúc p (Kx3), bán kính r (K)."""
    p = np.asarray(p, float); r = np.broadcast_to(np.asarray(r, float), (len(p),))
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    ref = np.array([1., 0, 0]) if abs(t[0, 0]) < .8 else np.array([0, 1., 0])
    u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
    w = np.cross(t, u)
    a = np.arange(n) * 2 * np.pi / n
    R = r[:, None] * (1 if nhieu is None else nhieu)
    v = p[:, None] + (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]) * np.broadcast_to(R, (len(p), n))[..., None]
    i = np.arange(len(p) - 1)[:, None] * n; j = np.arange(n); jj = (j + 1) % n
    f = np.stack([i + j, i + jj, i + n + jj, i + n + j], -1).reshape(-1, 4)
    return v.reshape(-1, 3), f

def dv(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)

def la(goc, huong, phap, dai, rong, gap=.25):
    """Lá hình thoi gập sống (2 tam giác). Mọi tham số Nx3 / N."""
    huong = dv(huong); ben = dv(np.cross(huong, phap)); ph = np.cross(ben, huong)
    dai, rong = np.broadcast_to(dai, len(goc))[:, None], np.broadcast_to(rong, len(goc))[:, None]
    giua = goc + huong * dai * .42 + ph * rong * gap
    v = np.stack([goc, giua + ben * rong * .5, goc + huong * dai - ph * dai * .12, giua - ben * rong * .5], 1)
    i = np.arange(len(goc))[:, None] * 4
    f = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]])
    return v.reshape(-1, 3), f

# ───────────────────────── vật liệu ─────────────────────────
def _nang():
    e, a = math.radians(NANG_CAO), math.radians(NANG_HUONG)
    return (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))

def nhom_suong():
    """Sương theo khoảng cách camera, trộn ngay trong vật liệu: không nhiễu, gần như miễn phí."""
    if 'Suong' in bpy.data.node_groups: return bpy.data.node_groups['Suong']
    g = bpy.data.node_groups.new('Suong', 'ShaderNodeTree')
    g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    N = _Nut(g)
    vao, ra = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    cam = g.nodes.new('ShaderNodeCameraData'); lp = g.nodes.new('ShaderNodeLightPath')
    geo = g.nodes.new('ShaderNodeNewGeometry')
    d = N.toan('SUBTRACT', cam.outputs['View Distance'], 24, kep=False)
    d = N.toan('MAXIMUM', d, 0)
    f = N.toan('SUBTRACT', .95, N.toan('ADD', N.toan('MULTIPLY', N.toan('EXPONENT', N.toan('DIVIDE', d, -270)), .40),
                                           N.toan('MULTIPLY', N.toan('EXPONENT', N.toan('DIVIDE', d, -1500)), .55)))
    # về phía mặt trời sương sáng và ấm hơn
    vt = g.nodes.new('ShaderNodeVectorMath'); vt.operation = 'DOT_PRODUCT'
    g.links.new(geo.outputs['Incoming'], vt.inputs[0]); nx, ny, nz = _nang(); vt.inputs[1].default_value = (-nx, -ny, -nz)
    am = N.toan('POWER', N.toan('MAXIMUM', vt.outputs['Value'], 0), 3)
    mau = N.tron(am, (.66, .92, .80), (1.95, 1.68, 1.0))
    f = N.toan('MULTIPLY', N.toan('MULTIPLY', f, N.toan('ADD', .86, N.toan('MULTIPLY', am, .5))), lp.outputs['Is Camera Ray'])
    f = N.toan('MINIMUM', f, .93)
    em = g.nodes.new('ShaderNodeEmission'); g.links.new(mau, em.inputs[0]); em.inputs[1].default_value = 1.
    mx = g.nodes.new('ShaderNodeMixShader')
    g.links.new(f, mx.inputs[0]); g.links.new(vao.outputs[0], mx.inputs[1]); g.links.new(em.outputs[0], mx.inputs[2])
    g.links.new(mx.outputs[0], ra.inputs[0])
    return g

class _Nut:
    """Viết node cho gọn."""
    def __init__(s, cay): s.t, s.n, s.l = cay, cay.nodes, cay.links
    def _v(s, o, i):
        if isinstance(i, bpy.types.NodeSocket): s.l.new(i, o)
        elif isinstance(i, (tuple, list)): o.default_value = (*i, 1) if len(i) == 3 and len(o.default_value) == 4 else i
        else: o.default_value = i
    def toan(s, op, a, b=0., kep=False):
        k = s.n.new('ShaderNodeMath'); k.operation = op; k.use_clamp = kep
        s._v(k.inputs[0], a); s._v(k.inputs[1], b); return k.outputs[0]
    def tron(s, f, a, b, kieu='MIX'):
        k = s.n.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = kieu; k.clamp_factor = True
        s._v(k.inputs[0], f); s._v(k.inputs[6], a); s._v(k.inputs[7], b); return k.outputs[2]
    def buoc(s, x, a, b, c=0., d=1.):
        k = s.n.new('ShaderNodeMapRange'); k.interpolation_type = 'SMOOTHSTEP'
        for i, v in enumerate((x, a, b, c, d)): s._v(k.inputs[i], v)
        return k.outputs[0]
    def nhieu(s, vec, ti, chi=3., meo=0.):
        k = s.n.new('ShaderNodeTexNoise'); k.inputs['Scale'].default_value = ti; k.inputs['Detail'].default_value = chi
        k.inputs['Distortion'].default_value = meo; s.l.new(vec, k.inputs['Vector']); return k.outputs[0]
    def gian(s, vec, ti):
        k = s.n.new('ShaderNodeVectorMath'); k.operation = 'MULTIPLY'; s.l.new(vec, k.inputs[0]); k.inputs[1].default_value = ti
        return k.outputs[0]
    def thuoc(s, ten):
        k = s.n.new('ShaderNodeAttribute'); k.attribute_name = ten; return k.outputs['Fac']
    def go(s, h, manh, xa):
        k = s.n.new('ShaderNodeBump'); k.inputs['Strength'].default_value = manh; k.inputs['Distance'].default_value = xa
        s.l.new(h, k.inputs['Height']); return k.outputs[0]

def _vl(ten):
    m = bpy.data.materials.new(ten); m.use_nodes = True
    N = _Nut(m.node_tree); b = N.n['Principled BSDF']; ra = N.n['Material Output']
    g = N.n.new('ShaderNodeGroup'); g.node_tree = nhom_suong()
    N.l.new(b.outputs[0], g.inputs[0]); N.l.new(g.outputs[0], ra.inputs[0])
    b.inputs['Specular IOR Level'].default_value = .3
    return m, N, b, g

def vl_la(ten, toi, sang, xuyen=.38, bien=.06, bong=.05):
    """Tán lá: khuếch tán + xuyên sáng + ánh bóng nhẹ; màu theo 'sac' và ngẫu nhiên từng cây."""
    m, N, b, g = _vl(ten); N.n.remove(b)
    oi = N.n.new('ShaderNodeObjectInfo').outputs['Random']
    c = N.tron(N.thuoc('sac'), toi, sang)
    h = N.n.new('ShaderNodeHueSaturation'); N.l.new(c, h.inputs['Color'])
    N._v(h.inputs['Hue'], N.toan('ADD', .5 - bien / 2, N.toan('MULTIPLY', oi, bien)))
    N._v(h.inputs['Value'], N.toan('ADD', .82, N.toan('MULTIPLY', N.toan('FRACT', N.toan('MULTIPLY', oi, 7.13)), .4)))
    df, tr, gl = N.n.new('ShaderNodeBsdfDiffuse'), N.n.new('ShaderNodeBsdfTranslucent'), N.n.new('ShaderNodeBsdfAnisotropic')
    N.l.new(h.outputs[0], df.inputs[0])
    N.l.new(N.tron(1., h.outputs[0], (1.35, 1.25, .55), 'MULTIPLY'), tr.inputs[0])
    gl.inputs['Roughness'].default_value = .42; gl.inputs[0].default_value = (.9, .95, 1, 1)
    a, e = N.n.new('ShaderNodeMixShader'), N.n.new('ShaderNodeMixShader')
    a.inputs[0].default_value, e.inputs[0].default_value = xuyen, bong
    N.l.new(df.outputs[0], a.inputs[1]); N.l.new(tr.outputs[0], a.inputs[2])
    N.l.new(a.outputs[0], e.inputs[1]); N.l.new(gl.outputs[0], e.inputs[2]); N.l.new(e.outputs[0], g.inputs[0])
    return m

def vl_vo(ten, toi, sang, reu=.5, soc=(7, 7, 1.1), vet=None):
    m, N, b, g = _vl(ten)
    tc = N.n.new('ShaderNodeTexCoord').outputs['Object']; geo = N.n.new('ShaderNodeNewGeometry')
    h = N.nhieu(N.gian(tc, soc), 1.6, 4, .4)
    c = N.tron(N.buoc(h, .36, .64), toi, sang)
    if vet:   # vết ngang kiểu bạch dương
        k = N.nhieu(N.gian(tc, (1.6, 1.6, 11)), 1.3, 3)
        c = N.tron(N.buoc(k, .60, .66), c, vet)
    z = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(tc, z.inputs[0])
    r = N.toan('MULTIPLY', N.buoc(N.nhieu(tc, 1.7, 3), .42, .6), N.buoc(z.outputs[2], 3.4, .2, 0, reu))
    c = N.tron(r, c, (.075, .13, .018))
    N.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .88
    N.l.new(N.go(h, .9, .05), b.inputs['Normal'])
    return m

def _mau_dat(N, P, dat):
    """Màu nền rừng theo toạ độ thế giới; dat=1 là đất lề đường."""
    a, k = N.nhieu(P, .22, 4), N.nhieu(P, 2.6, 5)
    la_muc = N.tron(N.buoc(k, .38, .62), (.060, .032, .014), (.17, .095, .038))
    reu = N.tron(N.buoc(k, .35, .65), (.030, .060, .010), (.095, .165, .026))
    rung = N.tron(N.buoc(a, .40, .56), la_muc, reu)
    v = N.n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 9; N.l.new(P, v.inputs['Vector'])
    soi = N.buoc(v.outputs['Distance'], .12, .34, 1, 0)
    le = N.tron(N.buoc(k, .33, .66), (.13, .083, .045), (.27, .185, .105))
    le = N.tron(N.toan('MULTIPLY', soi, N.buoc(N.nhieu(P, 1.3, 2), .45, .6, 0, .75)), le, (.36, .31, .25))
    f = N.buoc(N.toan('ADD', dat, N.toan('MULTIPLY', N.toan('SUBTRACT', k, .5), 1.5)), .3, .7)
    return N.tron(f, rung, le), N.toan('ADD', k, N.toan('MULTIPLY', soi, .25))

def vl_dat():
    m, N, b, g = _vl('RungDat')
    P = N.n.new('ShaderNodeNewGeometry').outputs['Position']
    c, h = _mau_dat(N, P, N.thuoc('sac'))
    geo = N.n.new('ShaderNodeNewGeometry'); z = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(geo.outputs['True Normal'], z.inputs[0])
    k = N.nhieu(N.gian(P, (.5, .5, 1.6)), 1.1, 5, .6); da = N.tron(N.buoc(k, .36, .64), (.105, .10, .092), (.30, .28, .245))
    c = N.tron(N.buoc(N.toan('ADD', z.outputs[2], N.toan('MULTIPLY', N.toan('SUBTRACT', k, .5), .5)), .60, .72, 1, 0), c, da)
    N.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95
    N.l.new(N.go(h, .8, .12), b.inputs['Normal'])
    return m

def vl_nhua():
    """Mặt đường: UV = (mét lệch tim, mét dọc đường)."""
    m, N, b, g = _vl('RungNhua')
    P = N.n.new('ShaderNodeNewGeometry').outputs['Position']
    uv = N.n.new('ShaderNodeUVMap'); uv.uv_map = 'UV'
    xy = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(uv.outputs[0], xy.inputs[0]); u, s = xy.outputs[0], xy.outputs[1]
    au = N.toan('ABSOLUTE', u)
    hat, mang, vua = N.nhieu(uv.outputs[0], 34, 3), N.nhieu(uv.outputs[0], .35, 4), N.nhieu(uv.outputs[0], 3.2, 4)
    c = N.tron(N.buoc(mang, .36, .64), (.036, .037, .042), (.074, .072, .070))
    c = N.tron(N.buoc(hat, .42, .70, 0, .45), c, (.17, .163, .155))
    # hai vệt bánh xe mỗi làn: nhẵn và sẫm hơn
    vb = N.toan('ABSOLUTE', N.toan('SUBTRACT', N.toan('ABSOLUTE', N.toan('SUBTRACT', au, 2.25)), .95))
    vet = N.buoc(vb, .12, .55, .42, 0)
    c = N.tron(vet, c, (.026, .027, .031))
    # nứt: Voronoi méo, chỉ hiện từng mảng
    meo = N.n.new('ShaderNodeVectorMath'); meo.operation = 'ADD'
    nz = N.n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.4; nz.inputs['Detail'].default_value = 4; N.l.new(uv.outputs[0], nz.inputs['Vector'])
    N.l.new(uv.outputs[0], meo.inputs[0]); N.l.new(nz.outputs['Color'], meo.inputs[1])
    vo = N.n.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .55; N.l.new(meo.outputs[0], vo.inputs['Vector'])
    nut = N.toan('MULTIPLY', N.buoc(vo.outputs['Distance'], .004, .018, 1, 0), N.buoc(mang, .47, .56))
    c = N.tron(N.toan('MULTIPLY', nut, .85), c, (.018, .017, .016))
    # sơn
    mon = N.buoc(N.toan('ADD', N.toan('MULTIPLY', vua, .65), N.toan('MULTIPLY', hat, .35)), .36, .47, .12, .95)
    mon = N.toan('MULTIPLY', mon, N.toan('SUBTRACT', 1, N.toan('MULTIPLY', nut, .8)))
    bien = N.buoc(N.toan('ABSOLUTE', N.toan('SUBTRACT', au, 4.12)), .062, .078, 1, 0)
    net = N.buoc(N.toan('ABSOLUTE', N.toan('SUBTRACT', N.toan('MODULO', N.toan('ADD', s, 900), 7.5), 3.75)), 1.5, 1.53, 1, 0)
    giua = N.toan('MULTIPLY', N.buoc(au, .075, .09, 1, 0), net)
    c = N.tron(N.toan('MULTIPLY', bien, mon), c, (.66, .65, .60))
    c = N.tron(N.toan('MULTIPLY', giua, mon), c, (.78, .45, .035))
    # mép nhựa lở, bụi đất lấn vào
    bui = N.toan('MULTIPLY', N.buoc(au, 3.4, 4.6), N.buoc(vua, .40, .62, 0, .6))
    c = N.tron(bui, c, (.20, .145, .09))
    dat, hd = _mau_dat(N, P, N.buoc(au, 5.3, 6.5, 1.1, .45))
    mep = N.buoc(N.toan('ADD', au, N.toan('MULTIPLY', N.toan('SUBTRACT', vua, .5), .55)), 4.50, 4.60)
    c = N.tron(mep, c, dat)
    N.l.new(c, b.inputs['Base Color'])
    N._v(b.inputs['Roughness'], N.toan('SUBTRACT', N.toan('ADD', .84, N.toan('MULTIPLY', mep, .12)), N.toan('MULTIPLY', vet, .3)))
    b.inputs['Specular IOR Level'].default_value = .2
    N.l.new(N.go(N.toan('SUBTRACT', N.toan('ADD', N.toan('MULTIPLY', hat, .22), N.toan('MULTIPLY', N.toan('MULTIPLY', hd, mep), 2.)), nut), .55, .025), b.inputs['Normal'])
    return m

def vl_nuoc():
    m, N, b, g = _vl('RungNuoc')
    P = N.n.new('ShaderNodeNewGeometry').outputs['Position']; k = N.nhieu(P, .9, 4, .8)
    N.l.new(N.tron(N.buoc(k, .4, .7), (.010, .040, .034), (.030, .085, .062)), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .07; b.inputs['Specular IOR Level'].default_value = .6
    N.l.new(N.go(N.toan('ADD', k, N.toan('MULTIPLY', N.nhieu(P, 4., 3, .5), .3)), .35, .10), b.inputs['Normal'])
    return m

def vl_da():
    m, N, b, g = _vl('RungDa')
    geo = N.n.new('ShaderNodeNewGeometry'); P = geo.outputs['Position']
    a, k = N.nhieu(P, .9, 5, .5), N.nhieu(P, 7, 4)
    c = N.tron(N.buoc(a, .35, .65), (.115, .112, .105), (.30, .285, .255))
    c = N.tron(N.buoc(k, .55, .72, 0, .5), c, (.42, .41, .36))
    z = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(geo.outputs['Normal'], z.inputs[0])
    r = N.buoc(N.toan('ADD', z.outputs[2], N.toan('MULTIPLY', N.toan('SUBTRACT', a, .5), 2.6)), .42, .72)
    c = N.tron(r, c, N.tron(k, (.045, .085, .010), (.15, .24, .030)))
    N.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9
    N.l.new(N.go(N.toan('ADD', N.toan('MULTIPLY', a, 2), k), .7, .06), b.inputs['Normal'])
    return m

def vl_don(ten, toi, sang, nham=.7):
    m, N, b, g = _vl(ten)
    N.l.new(N.tron(N.thuoc('sac'), toi, sang), b.inputs['Base Color']); b.inputs['Roughness'].default_value = nham
    return m

# ───────────────────────── cây cối ─────────────────────────
def _nhanh_thong(L, r):
    """Một cành thông dọc +X dài L: thân cành, nhánh con hai bên, kim dạng phiến nhọn. -> (dỉnh, mặt, sắc, thân)"""
    k = 8; t = np.linspace(0, 1, k)
    cong = lambda t: np.stack([L * t, .05 * L * np.sin(t * 3 + r.uniform(0, 6)) * t, L * (-.34 * t**1.25 + .13 * t**4)], -1)
    truc = cong(t)
    B = Khoi()
    n = max(5, int(L / .125)); tt = np.linspace(.12, .985, n)
    goc, hu, dai, sac = [], [], [], []
    for j, q in enumerate(tt):
        o = np.array([np.interp(q, t, truc[:, i]) for i in range(3)])
        ben = 1 if j % 2 else -1
        lt = (.16 + .30 * L * (1 - q)**.75 * min(1, q * 4)) * r.uniform(.75, 1.2)
        lt = min(lt, .95); a = math.radians(r.uniform(48, 66)) * (1 - .5 * q)
        h = np.array([math.cos(a), ben * math.sin(a), -.30 + r.uniform(-.14, .1)])
        m = max(4, int(lt / .052)); w = np.linspace(.06, 1, m)[:, None]
        p = o + h * lt * w + np.array([0, 0, -.22]) * lt * w**2
        for e in (-1, 1):
            f = dv(h + e * .75 * np.array([-h[1], h[0], 0]) + np.c_[np.zeros(m), np.zeros(m), r.uniform(-.45, .30, m)])
            goc.append(p); hu.append(f); dai.append((.215 - .08 * w[:, 0]) * r.uniform(.8, 1.25, m))
            sac.append(np.clip(.18 + .42 * w[:, 0] + .28 * q + r.uniform(-.12, .12, m), 0, 1))
        goc.append(p[-1:]); hu.append(dv(h[None])); dai.append(np.array([.2])); sac.append(np.array([.95]))
    goc, hu, dai, sac = map(np.concatenate, (goc, hu, dai, sac))
    nb = dv(np.cross(hu, dv(np.array([[0, 0, 1.]]) + r.normal(0, .45, (len(goc), 3)))))
    rong = dai[:, None] * .125
    v = np.stack([goc - nb * rong, goc + nb * rong, goc + hu * dai[:, None]], 1).reshape(-1, 3)
    f = np.arange(len(v)).reshape(-1, 3)
    return v, f, np.repeat(sac, 3), truc

def cay_thong(ten, hat, cao, rmax, goc_tan, vl, thua=1.):
    r = np.random.default_rng(hat); B = Khoi()
    mau = {L: [_nhanh_thong(L, r) for _ in range(3)] for L in (.5, 1., 1.7, 2.5, 3.3)}; Ls = np.array(list(mau))
    z = np.linspace(-.5, cao, 16); lx, ly = r.uniform(0, 6, 2)
    than = np.c_[.12 * np.sin(z / 6 + lx), .12 * np.sin(z / 5 + ly), z]
    bk = .013 * cao * (1 - np.clip(z, 0, cao) / cao)**.85 + .015; bk[0] *= 1.75; bk[1] *= 1.12
    v, f = ong(than, bk, 12, 1 + .10 * np.sin(np.arange(12) * 2.1 + hat)[None]); B.them(v, f, 0)
    h = goc_tan
    while h < cao - .25:
        q = (h - goc_tan) / (cao - goc_tan)
        R = rmax * (1 - q)**.82 * min(1, .55 + q * 4) + .22
        n = r.integers(5, 8) if q < .85 else 4
        a0 = r.uniform(0, 6.28)
        for i in range(n):
            a = a0 + i * 6.283 / n + r.normal(0, .16); L = R * r.uniform(.72, 1.14)
            V, F, A, tr = mau[Ls[np.argmin(abs(Ls - L))]][r.integers(3)]
            k = L / Ls[np.argmin(abs(Ls - L))]
            e = math.radians(-14 + 52 * q**1.4 + r.normal(0, 5))
            M = np.array(Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(-e, 3, 'Y') @ Matrix.Rotation(r.normal(0, .15), 3, 'X'))
            o = np.array([np.interp(h, z, than[:, 0]), np.interp(h, z, than[:, 1]), h + r.uniform(-.12, .12)])
            B.them(V * k @ M.T + o, F, 1, np.clip(A * (.72 + .42 * q) + r.uniform(-.08, .08), 0, 1))
            tv, tf = ong(tr * k @ M.T + o, np.linspace(.012 + .013 * L, .004, len(tr)), 4); B.them(tv, tf, 0)
        h += (.36 + .20 * (1 - q)) * r.uniform(.8, 1.2) * thua
    for _ in range(int(goc_tan * 3)):          # cành khô dưới tán
        a, h = r.uniform(0, 6.28), r.uniform(goc_tan * .35, goc_tan); L = r.uniform(.4, 1.3)
        d = np.array([math.cos(a), math.sin(a), -.15])
        p = np.array([0, 0, h]) + d * np.linspace(0, L, 4)[:, None] + r.normal(0, .035, (4, 3))
        p[0, :2] = 0; v, f = ong(p, np.linspace(.024, .005, 4), 4); B.them(v, f, 0)
    # đọt ngọn
    return B.mesh(ten, vl)

def _cum_la(r, tam, bk, n, dai, B, m=1, det=.75, nen=.5):
    """Cụm lá: lá xoè ra ngoài mặt cầu dẹt, hơi rủ."""
    d = dv(r.normal(size=(n, 3))); rr = bk * r.uniform(.35, 1., n)**.6
    p = tam + d * rr[:, None] * [1, 1, det]
    h = dv(d * .8 + r.normal(0, .55, (n, 3)) + [0, 0, -.28]); ph = dv(d * .7 + [0, 0, .8] + r.normal(0, .35, (n, 3)))
    v, f = la(p, h, ph, dai * r.uniform(.7, 1.25, n), dai * .62 * r.uniform(.8, 1.2, n))
    s = np.clip(nen + .30 * d[:, 2] + .22 * (rr / bk - .7) + r.normal(0, .11, n), 0, 1)
    B.them(v, f, m, np.repeat(s, 4))

def cay_la_rong(ten, hat, cao, tan, chia, vl, dai_la=.21, nghieng=.75, day=95, dung_=.35):
    r = np.random.default_rng(hat); B = Khoi(); ngon = []
    def moc(p, h, L, bk, cap):
        k = 6; P = [p]; hh = h.copy()
        for _ in range(k):
            hh = dv(hh + r.normal(0, .13, 3) + np.array([0, 0, .05])); P.append(P[-1] + hh * L / k)
        P = np.array(P); R = np.linspace(bk, bk * .58, k + 1)
        if cap == 0:
            R[0] *= 1.6; P[0, 2] -= .5
        v, f = ong(P, R, [12, 7, 5, 4][cap], 1 + .12 * np.sin(np.arange([12, 7, 5, 4][cap]) * 2.3 + hat)[None]); B.them(v, f, 0)
        if cap >= 1: ngon.append((P[-1], cap))
        if cap >= 2: ngon.append((P[k // 2], cap))
        if cap == 3: return
        n = [chia + 1, 5, 3][cap]; a0 = r.uniform(0, 6.28)
        for i in range(n):
            t = 1. if i == 0 else r.uniform(.40 if cap else .60, 1.)
            q = t * k; j = min(int(q), k - 1); o = P[j] + (P[j + 1] - P[j]) * (q - j)
            a = a0 + i * 2.4 + r.normal(0, .25); sp = nghieng * r.uniform(.75, 1.25) * (.45 if i == 0 else 1)
            d = dv(hh + sp * np.array([math.cos(a), math.sin(a), 0]) * 1.25 + [0, 0, dung_ * r.uniform(-.2, 1.5)])
            moc(o, d, L * [tan, .66, .62][cap] * r.uniform(.8, 1.15), bk * [.55, .55, .5][cap] * (1 if i else 1.12), cap + 1)
    moc(np.zeros(3), np.array([.04, .03, 1.]), cao * .44, cao * .0185, 0)
    zc = np.array([p[2] for p, _ in ngon]); lo, hi = zc.min(), zc.max()
    for p, cap in ngon:
        _cum_la(r, p, r.uniform(.66, 1.02) * cao / 13, day, dai_la, B, nen=.26 + .36 * (p[2] - lo) / (hi - lo))
    return B.mesh(ten, vl)

def thong_xa(ten, hat, cao, rmax, vl):
    """Thông ít đa giác cho rừng xa (~500 mặt)."""
    r = np.random.default_rng(hat); B = Khoi()
    v, f = ong(np.array([[0, 0, -2.], [0, 0, cao * .5], [0, 0, cao]]), [.32, .17, .02], 5); B.them(v, f, 0)
    n = 24; q = np.repeat(np.linspace(.0, .985, n), 9); m = len(q); a = np.arange(m) * 2.399 + r.normal(0, .2, m)
    L = (rmax * (1 - q)**.85 + .25) * r.uniform(.75, 1.2, m); h = np.c_[np.cos(a), np.sin(a), -.42 + .6 * q**2 + r.normal(0, .06, m)]
    o = np.c_[np.zeros((m, 2)), cao * (.14 + .86 * q) + r.uniform(-.2, .2, m)]
    v, f = la(o, h, np.tile([0, 0, 1.], (m, 1)) + r.normal(0, .25, (m, 3)), L, L * .62, .16); B.them(v, f, 1, np.clip(np.repeat(.22 + .4 * q, 4) + np.tile([-.15, .15, .3, .15], m), 0, 1))
    return B.mesh(ten, vl)

def soi_xa(ten, hat, cao, vl):
    r = np.random.default_rng(hat); B = Khoi()
    v, f = ong(np.array([[0, 0, -2.], [.1, 0, cao * .3], [0, .1, cao * .7]]), [.30, .2, .06], 5); B.them(v, f, 0)
    for _ in range(11):
        d = r.normal(0, 1, 3) * [cao * .16, cao * .16, cao * .12]; p = d + [0, 0, cao * .66]
        _cum_la(r, p, cao * .17, 42, cao * .062, B, nen=.4 + .5 * d[2] / cao * 2)
    return B.mesh(ten, vl)

def bui_cay(ten, hat, vl, R=.85, n=11, dai=.13):
    r = np.random.default_rng(hat); B = Khoi()
    for i in range(n):
        a = r.uniform(0, 6.28); q = R * r.uniform(.1, .8); p = np.array([math.cos(a) * q, math.sin(a) * q, R * r.uniform(.42, 1.05) * (1.15 - .5 * q / R)])
        k = np.linspace(0, 1, 4)[:, None]; v, f = ong(np.array([p[0] * .15, p[1] * .15, -.1]) * (1 - k) + p * k, np.linspace(.022, .008, 4), 4); B.them(v, f, 0)
        _cum_la(r, p, R * r.uniform(.36, .5), 85, dai, B, nen=.32 + .3 * p[2] / R)
        _cum_la(r, p * [1.1, 1.1, .45], R * .36, 40, dai, B, nen=.15)
    return B.mesh(ten, vl)

def duong_xi(ten, hat, vl, n=10, L=.95):
    r = np.random.default_rng(hat); B = Khoi()
    for i in range(3 * n):
        tam = [[0, 0, 0], [1.15, .35, 0], [-.25, 1.2, 0]][i // n]
        a = i * 6.283 / n + r.normal(0, .2); l = L * r.uniform(.7, 1.15); d = np.array([math.cos(a), math.sin(a), 0])
        t = np.linspace(0, 1, 9)[:, None]; cong = r.uniform(.75, 1.1)
        P = d * l * (.12 * t + .80 * t**1.35) + np.array([0, 0, 1]) * l * cong * (1.25 * t - 1.05 * t**2.1)
        P[0, 2] = -.04; P = P * [1, .82, .7][i // n] + tam
        v, f = ong(P, np.linspace(.009, .003, 9), 3); B.them(v, f, 0, .35)
        m = 19; q = np.linspace(.14, .98, m); o = np.stack([np.interp(q, t[:, 0], P[:, k]) for k in range(3)], 1)
        T = dv(np.gradient(o, axis=0)); ben = np.array([-d[1], d[0], 0])
        rl = l * .30 * np.sin(np.clip(q * 1.02 + .12, 0, 1) * np.pi)**.8 * (1.12 - .55 * q) + .015
        for e in (-1, 1):
            h = ben * e + T * .45 + np.array([0, 0, -.18]) + r.normal(0, .05, (m, 3))
            v, f = la(o, h, np.cross(T, ben) * 1., rl, .058 * l * 1.05, .12); B.them(v, f, 0, np.repeat(np.clip(.35 + .5 * q + r.normal(0, .07, m), 0, 1), 4))
    return B.mesh(ten, vl)

def tham_co(ten, hat, vl, n=230, R=.95, cao=.34, hoa=0):
    r = np.random.default_rng(hat); B = Khoi()
    tam = r.normal(0, R * .42, (max(5, n // 22), 2)); g = tam[r.integers(len(tam), size=n)] + r.normal(0, .10, (n, 2))
    a = r.uniform(0, 6.28, n); d = np.c_[np.cos(a), np.sin(a), np.zeros(n)]; b = np.c_[-d[:, 1], d[:, 0], np.zeros(n)]
    H = cao * r.uniform(.45, 1.25, n)[:, None] * np.exp(-(np.linalg.norm(g, axis=1) / R)**2 * .5)[:, None]; nga = r.uniform(.15, .75, n)[:, None]
    o = np.c_[g, np.full(n, -.05)]; w = .0085 * r.uniform(.8, 1.6, n)[:, None]; Z = np.array([0, 0, 1.])
    m1, m2 = o + H * (.5 * Z + d * nga * .18), o + H * (.86 * Z + d * nga * .5); t = o + H * (1.02 * Z + d * nga * .95)
    V = np.stack([o - b * w, o + b * w, m1 + b * w, m1 - b * w, m2 + b * w * .7, m2 - b * w * .7, t], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 7
    s = np.tile([.05, .05, .42, .42, .75, .75, 1.], n) * np.repeat(r.uniform(.6, 1.0, n), 7)
    B.them(V, np.concatenate([i + [0, 1, 2, 3], i + [3, 2, 4, 5]]), 0, s); B.them(V, i + [5, 4, 6], 0, s)
    for _ in range(hoa):
        p = np.r_[r.normal(0, R * .4, 2), 0]; hh = cao * r.uniform(.9, 1.45); e = p + [r.normal(0, .05), r.normal(0, .05), hh]
        v, f = ong(np.array([p - [0, 0, .05], (p + e) / 2 + [.01, 0, 0], e]), .004, 3); B.them(v, f, 0, .4)
        k = 7; q = np.arange(k) * 6.283 / k; h = np.c_[np.cos(q), np.sin(q), np.full(k, .28)]
        v, f = la(np.repeat(e[None], k, 0), h, np.tile(Z, (k, 1)), .042, .026, .1); B.them(v, f, 1, r.uniform(.4, 1))
        v, f = la(np.repeat(e[None] + [0, 0, .004], 4, 0), np.c_[np.cos(q[:4] * 1.75), np.sin(q[:4] * 1.75), np.full(4, .5)], np.tile(Z, (4, 1)), .014, .014, .1); B.them(v, f, 2)
    return B.mesh(ten, vl)

def _cau(n=3):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=n, radius=1)
    v = np.array([x.co for x in b.verts]); f = np.array([[x.index for x in g.verts] for g in b.faces]); b.free(); return v, f

def tang_da(ten, hat, vl, dung_=1.):
    r = np.random.default_rng(hat); v, f = _cau(4)
    for _ in range(13):           # gọt mặt phẳng cho góc cạnh, rồi thêm gợn
        n = dv(r.normal(size=3)); d = r.uniform(.62, .92); q = v @ n; v = v - np.outer(np.maximum(q - d, 0) * .88, n)
    v = v * (1 + .05 * on(v[:, 0] * 3 + hat, v[:, 1] * 3 + v[:, 2] * 2.3, 1., 5))[:, None] * [1, r.uniform(.7, .95), r.uniform(.55, .8) * dung_]
    B = Khoi(); B.them(v, f); return B.mesh(ten, vl)

def khuc_go(ten, hat, vl, L=5., R=.30):
    r = np.random.default_rng(hat); k, n = 22, 18
    x = np.linspace(-L / 2, L / 2, k); P = np.c_[x, .10 * np.sin(x * .8 + hat), .05 * np.sin(x * 1.1)]
    nh = 1 + .07 * on(np.arange(n)[None] * 1.7 + np.zeros((k, 1)), x[:, None] * 1.3 + np.zeros((1, n)), 2., 6)
    v, f = ong(P, R * np.linspace(1.05, .82, k), n, nh); v = v.reshape(k, n, 3)
    v[0, :, 0] -= r.uniform(0, .22, n); v[-1, :, 0] += r.uniform(0, .22, n); B = Khoi(); B.them(v.reshape(-1, 3), f, 0)
    for e, c in ((0, -1), (k - 1, 1)):          # đầu gãy, lõi lõm
        w = v[e]; o = w.mean(0); tr = o + (w - o) * .62 - [c * .10, 0, 0]; o = o - [c * .22, 0, 0]
        j = np.arange(n); jj = (j + 1) % n; q = np.concatenate([w, tr, o[None]])
        B.them(q, np.stack([j, jj, jj + n, j + n], 1), 1, r.uniform(.1, .9, len(q))); B.them(q, np.stack([j + n, jj + n, np.full(n, 2 * n)], 1), 1, .15)
    for _ in range(4):
        a, xx = r.uniform(.3, 2.8), r.uniform(-L * .35, L * .4); d = np.array([.4, math.cos(a), math.sin(a)]); p = np.array([xx, 0, 0])
        q, g = ong(p + d * np.linspace(.1, R + r.uniform(.15, .6), 4)[:, None], np.linspace(.07, .03, 4), 6); B.them(q, g, 0)
    return B.mesh(ten, vl)

def nam(ten, hat, vl, n=6):
    r = np.random.default_rng(hat); B = Khoi()
    for i in range(n):
        p = np.r_[r.normal(0, .13, 2), -.04]; h = r.uniform(.07, .20); w = h * r.uniform(.42, .62); ng = np.r_[r.normal(0, .02, 2), 0]
        q = np.array([p, p + [0, 0, h * .5] + ng * .3, p + [0, 0, h + .02] + ng]); v, f = ong(q, [w * .26, w * .18, w * .17], 8); B.them(v, f, 0, .8)
        t = np.array([0.02, .35, .7, .93, 1., .9, .3]); z = np.array([.62, .55, .34, .1, -.04, -.03, .06]); m = 14; a = np.arange(m) * 6.283 / m
        v = np.stack([np.cos(a)[None] * t[:, None] * w, np.sin(a)[None] * t[:, None] * w, np.repeat(z[:, None] * w, m, 1)], -1) + q[-1]
        ii = np.arange(6)[:, None] * m; j = np.arange(m); jj = (j + 1) % m
        f = np.stack([ii + j, ii + m + j, ii + m + jj, ii + jj], -1)
        B.them(v.reshape(-1, 3), f.reshape(-1, 4), 1, np.repeat([1, .8, .55, .3, .25, .9, .9], m) * r.uniform(.8, 1))
    return B.mesh(ten, vl)

# ───────────────────────── dựng cảnh ─────────────────────────
def _the_gioi():
    w = bpy.data.worlds.new('RungTroi'); bpy.context.scene.world = w; w.use_nodes = True
    N = _Nut(w.node_tree); bg = N.n['Background']
    g = N.n.new('ShaderNodeTexCoord').outputs['Generated']; x = N.n.new('ShaderNodeSeparateXYZ'); N.l.new(g, x.inputs[0]); z = x.outputs[2]
    c = N.tron(N.buoc(z, .0, .22), (.74, .80, .78), (.36, .60, .86)); c = N.tron(N.buoc(z, .2, .85), c, (.12, .30, .68))
    may = N.nhieu(N.gian(g, (1.6, 1.6, 5.5)), 1.5, 5, .3)
    c = N.tron(N.toan('MULTIPLY', N.buoc(may, .50, .68), N.buoc(z, .03, .2, 0, .85)), c, (1.05, 1.0, .93))
    vt = N.n.new('ShaderNodeVectorMath'); vt.operation = 'DOT_PRODUCT'; N.l.new(g, vt.inputs[0]); vt.inputs[1].default_value = _nang()
    c = N.tron(N.toan('MULTIPLY', N.toan('POWER', N.toan('MAXIMUM', vt.outputs['Value'], 0), 6), .6), c, (1.5, 1.2, .75))
    N.l.new(c, bg.inputs[0]); bg.inputs[1].default_value = 2.1
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 256

def _dia_hinh(col, vl):
    def truc(a, n, b): return np.r_[np.arange(-n, -a, 11.), np.arange(-a, a, b), np.arange(a, n + 1, 11.)]
    x, y = truc(118, 640, 1.05), truc(325, 890, 1.05)
    X, Y = np.meshgrid(x, y); Z, d, V = do_cao(X, Y, True); h, w = X.shape
    i = np.arange(h - 1)[:, None] * w + np.arange(w - 1); f = np.stack([i, i + 1, i + w + 1, i + w], -1).reshape(-1, 4)
    sac = np.maximum(1 - muot(d, 5.4, 7.6), np.where(abs(V['a']) < 125, 1 - muot(V['b'], 3, 6), 0))
    B = Khoi(); B.them(np.stack([X, Y, Z], -1), f, 0, sac.ravel()); C.vat_the('DiaHinh', B.mesh('DiaHinh', [vl]), col)
    from scipy.interpolate import RegularGridInterpolator
    return RegularGridInterpolator((y, x), Z, bounds_error=False, fill_value=None)

def _cau_suoi(col, nuoc, go, da):
    """Suối, hồ và cầu gỗ mố đá."""
    a = np.linspace(-122, 122, 160); b = np.array([-3.2, -1.2, 1.2, 3.2]); n = np.array([-QC[4], QC[3]]); tt = np.array(QC[3:])
    bb = b[None] + (4 * np.sin(a / 13) * muot(abs(a), 9, 30))[:, None]
    xy = np.array(QC[:2]) + a[:, None, None] * n + bb[..., None] * tt; z = QC[2] - 2.7 + .05 * np.maximum(a, 0) + .03 * np.minimum(a, 0)
    i = np.arange(159)[:, None] * 4 + np.arange(3); f = np.stack([i, i + 4, i + 5, i + 1], -1).reshape(-1, 4)
    B = Khoi(); B.them(np.concatenate([xy, np.repeat(z[:, None, None], 4, 1)], -1), f[:, ::-1])
    q = np.arange(48) * 2 * np.pi / 48; B.them(np.r_[np.c_[OT[0] - HO_T + 84 * np.cos(q), OT[1] + 56 * np.sin(q), np.full(48, HO_Z)], [[OT[0] - HO_T, OT[1], HO_Z]]], np.array([[j, (j + 1) % 48, 48] for j in range(48)]))
    C.vat_the('Nuoc', B.mesh('Nuoc', [nuoc]), col)
    B = Khoi(); r = np.random.default_rng(6); H = 6.6
    def P(s, u, z): x, y = lech(s, u); return np.array([float(x), float(y), float(np.interp(s, S, TZ)) + z])
    def cay(p, q, R, nn=9):
        v, f = ong(p + (q - p) * np.linspace(0, 1, 3)[:, None], np.array([1, 1.04, .97]) * R, nn); B.them(v, f, 0, r.uniform(.2, .8))
        for m in (v[:nn], v[-nn:]): B.them(np.r_[m, m.mean(0)[None]], np.array([[j, (j + 1) % nn, nn] for j in range(nn)]), 0, 1.)
    def hop(s0, s1, u0, u1, z0, z1, m=0, sac=.5):
        v = np.array([P(s, u, z) for z in (z0, z1) for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))])
        B.them(v[np.array([[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])].reshape(-1, 3), np.arange(24).reshape(6, 4), m, sac)
    for s in np.arange(S_CAU - H, S_CAU + H - .01, .33): hop(s + .012, s + .318, -5.25 - r.uniform(0, .1), 5.25 + r.uniform(0, .1), -.24, -.09, 0, r.uniform(.2, .8))   # ván sàn ló hai bên
    for u in (-4.9, -3, -1, 1, 3, 4.9): cay(P(S_CAU - H - .6, u, -.50), P(S_CAU + H + .6, u, -.50), .26, 11)
    for e in (-1, 1):
        cay(P(S_CAU - H - .3, e * 4.86, .06), P(S_CAU + H + .3, e * 4.86, .06), .13)
        ss = np.linspace(S_CAU - H, S_CAU + H, 6)
        for k, s in enumerate(ss):
            cay(P(s, e * 5.12, -.75), P(s, e * 5.12, 1.18), .115)
            if k < 5: cay(P(s, e * 5.12, .12), P(ss[k + 1], e * 5.12, .98) , .05, 7)
        for zz, R in ((1.08, .095), (.60, .065)): cay(P(S_CAU - H - .5, e * (5.12 - .13), zz), P(S_CAU + H + .5, e * (5.12 - .13), zz), R)
    C.vat_the('CauGo', B.mesh('CauGo', [go]), col)
    for e in (-1, 1):                              # mố đá xếp
        for u in np.arange(-5.2, 5.3, .95):
            for k in range(3):
                o = C.vat_the('MoDa', da[r.integers(len(da))], col, vi_tri=P(S_CAU + e * (H - .55 - .35 * k + r.uniform(-.1, .1)), u + .45 * (k % 2) - .2, -.95 - .72 * k), xoay=r.uniform(0, 6, 3)); o.scale = (.72, .72, .72)

def _mat_duong(col, vl):
    s = np.arange(VAO, RA, .75)
    u = np.array([-7., -6.2, -5.4, -4.7, -4.5, -3, -1.5, 0, 1.5, 3, 4.5, 4.7, 5.4, 6.2, 7.])
    a = abs(u); z = np.where(a <= 4.5, .05 * (1 - (a / 4.5)**2), np.interp(a, [4.5, 4.7, 5.4, 6.2, 7], [0, -.035, -.05, -.09, -.5]))
    cau = abs(s - S_CAU)[:, None] < 6.7; u = np.where(cau, np.clip(u, -4.95, 4.95), u[None]); z = np.where(cau, np.maximum(z, -.04), z[None])
    X, Y = lech(s[:, None], u); Z = np.interp(s, S, TZ)[:, None] + z
    n = u.shape[1]; i = np.arange(len(s) - 1)[:, None] * n + np.arange(n - 1); f = np.stack([i, i + n, i + n + 1, i + 1], -1).reshape(-1, 4)
    B = Khoi(); B.them(np.stack([X, Y, Z], -1), f[:, ::-1]); m = B.mesh('MatDuong', [vl])
    uv = np.stack(np.broadcast_arrays(u, s[:, None]), -1).reshape(-1, 2)
    li = np.empty(len(m.loops), 'i'); m.loops.foreach_get('vertex_index', li)
    m.uv_layers.new(name='UV').data.foreach_set('uv', uv[li].astype('f').ravel()); C.vat_the('MatDuong', m, col)
    q = np.arange(0, DAI + .1, 2); cu = bpy.data.curves.new('DUONG', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(q) - 1)
    for p, k in zip(sp.points, q): p.co = (*duong(k)[0], 1)
    C.vat_the('DUONG', cu, col)

def _lan_can(col, go, dau):
    """Cọc gỗ + hai thanh gỗ tròn ở phía ngoài khúc cua; cọc tiêu ở đoạn thẳng."""
    r = np.random.default_rng(5); B = Khoi(); U = 6.25
    def coc(x, y, z, h, R=.11, tieu=False):
        v, f = ong(np.array([[x, y, z - .5], [x + r.normal(0, .012), y + r.normal(0, .012), z + h - .05], [x, y, z + h]]), [R, R * .96, R * .72], 10); B.them(v, f, 0, r.uniform(.3, .9))
        m = v[-10:]; B.them(np.r_[m, m.mean(0)[None] + [[0, 0, .012]]], np.array([[j, (j + 1) % 10, 10] for j in range(10)]), 0, .95)
        if tieu:
            v, f = ong(np.array([[x, y, z + h * .70], [x, y, z + h * .84]]), R * 1.07, 10); B.them(v, f, 1, .9)
    s = VAO + 4; bat = []
    while s < RA - 4:
        k = float(np.interp(s, S, CONG)); bat.append((s, 0 if abs(k) < .017 else -np.sign(k)))
        if abs(s - S_CAU) < 9.5 or (S_DA[0] + 4 < s < S_DA[1] - 4 and bat[-1][1] < 0): bat[-1] = (s, None)
        s += 2.6
    for i, (s, b) in enumerate(bat):
        if b:
            x, y = lech(s, b * U); z = float(do_cao(np.array([x]), np.array([y]))[0][0]); coc(x, y, z, 1.0, tieu=i % 3 == 0)
            if i + 1 < len(bat) and bat[i + 1][1] == b:
                x2, y2 = lech(bat[i + 1][0], b * U); z2 = float(do_cao(np.array([x2]), np.array([y2]))[0][0])
                e = np.array([x2 - x, y2 - y, z2 - z]); e /= np.linalg.norm(e); tr = -b * np.array([-e[1], e[0], 0]) * .13
                for hh in (.42, .80):
                    p0, p1 = np.array([x, y, z + hh]) + tr - e * .12, np.array([x2, y2, z2 + hh + r.normal(0, .012)]) + tr + e * .12
                    v, f = ong(p0 + (p1 - p0) * np.linspace(0, 1, 4)[:, None] + r.normal(0, .008, (4, 3)), [.068, .075, .072, .066], 9); B.them(v, f, 0, r.uniform(.2, .9))
                    for m in (v[:9], v[-9:]): B.them(np.r_[m, m.mean(0)[None]], np.array([[j, (j + 1) % 9, 9] for j in range(9)]), 0, 1.)
        elif b == 0 and i % 6 == 0:
            for c in (-1, 1): x, y = lech(s, c * U); coc(x, y, float(do_cao(np.array([x]), np.array([y]))[0][0]), .85, .085, True)
    C.vat_the('LanCan', B.mesh('LanCan', [go, dau]), col)

def _nui_xa(col, vl):
    """Ba lớp dải núi có viền ngọn cây, càng xa càng chìm trong sương."""
    for k, (R, cao, hat) in enumerate(((1120, 150, 11), (1500, 235, 12), (1950, 350, 13), (2450, 500, 14))):
        n = 3400 - 300 * k; a = np.arange(n) * 2 * np.pi / n; x, y = np.cos(a) * (.76 + .06 * k), np.sin(a)
        h = cao * (.62 + .50 * on(x * 9 + 20, y * 9 + 20, 4, hat, 4)); r = np.random.default_rng(hat)
        rang = np.abs(((np.arange(n) * .5 + .2 * r.uniform(-1, 1, n)) % 1) - .5) * 2 * r.uniform(5, 15, n) * (1 + .3 * k)
        w = np.array([(-60, -60), (25, .35), (70, .72), (110, .95), (120, 1.)])
        V = np.stack([np.c_[x * (R + e), y * (R + e), (np.full(n, q) if q < 0 else h * q + (rang if q == 1 else r.uniform(-3, 3, n)))] for e, q in w])
        i = np.arange(4)[:, None] * n; j = np.arange(n); f = np.stack([i + j, i + (j + 1) % n, i + n + (j + 1) % n, i + n + j], -1).reshape(-1, 4)
        B = Khoi(); B.them(V, f, 0, r.uniform(0, 1, 5 * n)); C.vat_the(f'NuiXa{k}', B.mesh(f'NuiXa{k}', [vl], True), col)

def dung(col):
    r = np.random.default_rng(2024)
    thong = vl_la('LaThong', (.016, .058, .014), (.120, .265, .042), .30, .05, .03)
    non = vl_la('LaSoi', (.030, .095, .008), (.200, .370, .028), .45, .07, .03)
    bach = vl_la('LaBachDuong', (.050, .105, .010), (.340, .450, .040), .47, .06, .03)
    xi = vl_la('LaDuongXi', (.025, .080, .010), (.200, .400, .035), .42, .05, .03)
    co = vl_la('LaCo', (.040, .085, .010), (.260, .410, .045), .42, .06, .03)
    vo = vl_vo('VoThong', (.050, .030, .020), (.175, .108, .070)); vo2 = vl_vo('VoSoi', (.052, .042, .032), (.170, .138, .100), .8)
    vo3 = vl_vo('VoBachDuong', (.42, .39, .33), (.68, .65, .58), .5, vet=(.035, .03, .027)); vo4 = vl_vo('VoMuc', (.050, .032, .020), (.15, .10, .062), 1.)
    da, dat, nhua = vl_da(), vl_dat(), vl_nhua()
    hoa = [vl_don('HoaTrang', (.62, .62, .55), (.85, .84, .78)), vl_don('HoaTim', (.20, .10, .42), (.42, .24, .70)), vl_don('HoaVang', (.75, .42, .03), (.90, .62, .06))]
    than_nam, mu = vl_don('NamThan', (.40, .33, .22), (.70, .62, .47)), vl_don('NamMu', (.33, .10, .02), (.80, .38, .09), .4)
    loi, go = vl_don('LoiGo', (.10, .055, .025), (.42, .26, .12), .9), vl_don('GoLanCan', (.15, .092, .050), (.34, .225, .130), .85)
    dau, la_kho = vl_don('CocTieu', (.6, .12, .03), (.80, .74, .62), .5), vl_don('LaKho', (.16, .065, .015), (.52, .27, .05), .8)
    _the_gioi()
    C.mat_troi(NANG_CAO, NANG_HUONG, 11.5, (1, .85, .62), 1.1, col)
    luoi_z = _dia_hinh(col, dat); _mat_duong(col, nhua); _lan_can(col, go, dau); _nui_xa(col, thong)

    T = [cay_thong('Thong0', 1, 22, 3.2, 3.2, [vo, thong]), cay_thong('Thong1', 2, 26, 3.4, 6.0, [vo, thong], 1.1),
         cay_thong('Thong2', 3, 18, 2.9, 1.6, [vo, thong]), cay_thong('Thong3', 4, 24, 2.7, 4.2, [vo, thong], 1.2)]
    Lr = [cay_la_rong('Soi0', 21, 15, .62, 5, [vo2, non], .23), cay_la_rong('Soi1', 22, 13, .70, 5, [vo2, non], .21, .95),
          cay_la_rong('BachDuong', 23, 17, .42, 5, [vo3, bach], .17, .50, 80, .6), cay_la_rong('Soi2', 24, 17, .55, 6, [vo2, non], .23, .7)]
    con = cay_thong('ThongCon', 9, 5.2, 1.35, .25, [vo, thong], .75)
    BU = [bui_cay('Bui0', 31, [vo2, non]), bui_cay('Bui1', 32, [vo2, bach], .7, 9, .11), bui_cay('Bui2', 33, [vo2, non], 1.05, 14, .15)]
    X_ = [duong_xi('Xi0', 41, [xi]), duong_xi('Xi1', 42, [xi], 13, 1.15), duong_xi('Xi2', 43, [xi], 8, .7)]
    CO = [tham_co('Co0', 51, [co]), tham_co('Co1', 52, [co], 300, 1., .48), tham_co('Co2', 53, [co], 260, 1.05, .24)]
    HO = [tham_co(f'Hoa{i}', 60 + i, [co, h, hoa[2]], 170, .9, .32, 15) for i, h in enumerate(hoa)]
    DA = [tang_da(f'Da{i}', 70 + i, [da]) for i in range(4)]
    KG = [khuc_go('Go0', 81, [vo4, loi]), khuc_go('Go1', 82, [vo4, loi], 3.4, .24), khuc_go('Go2', 83, [vo4, loi], 7., .36)]
    NA = [nam('Nam0', 91, [than_nam, mu]), nam('Nam1', 92, [than_nam, mu], 9), nam('Nam2', 93, [than_nam, mu], 4)]

    TX_ = [thong_xa(f'ThongXa{i}', 100 + i, h, w, [vo, thong]) for i, (h, w) in enumerate(((21, 3.6), (25, 3.8), (17, 3.3)))]
    LX = [soi_xa('SoiXa0', 110, 15, [vo2, non]), soi_xa('SoiXa1', 111, 13, [vo2, bach])]
    DV = [tang_da(f'DaVach{i}', 120 + i, [da], 1.75) for i in range(3)]
    _cau_suoi(col, vl_nuoc(), go, DA)
    c = {k: C.bo_suu_tap('Rung_' + k, col) for k in ('Cay', 'BuiThap', 'DaGo')}
    def phap(x, y):
        e = .4; hx = (do_cao(x + e, y)[0] - do_cao(x - e, y)[0]) / (2 * e); hy = (do_cao(x, y + e)[0] - do_cao(x, y - e)[0]) / (2 * e)
        return dv(np.stack([-hx, -hy, np.ones_like(hx)], -1))
    def rai(kho, me, x, y, ti, lun=0., bam=0., nghieng=0., xa=False):
        """Rải bản sao dùng chung mesh. bam: mức nghiêng theo mặt đất."""
        x, y = np.asarray(x), np.asarray(y); z = luoi_z(np.c_[y, x]) if xa else do_cao(x, y)[0]; P = phap(x, y) if bam else None
        for i in range(len(x)):
            m = me[i] if isinstance(me[0], bpy.types.Mesh) and len(me) == len(x) else me[r.integers(len(me))]
            q = Matrix.Rotation(r.uniform(0, 6.283), 4, 'Z')
            if nghieng: q = Matrix.Rotation(r.normal(0, nghieng), 4, 'X') @ q
            if bam: q = Vector((0, 0, 1)).lerp(Vector(P[i]), bam).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ q
            o = bpy.data.objects.new(m.name, m); kho.objects.link(o)
            k = float(ti[i]) if np.ndim(ti) else ti
            o.matrix_basis = Matrix.Translation((x[i], y[i], z[i] - lun * k)) @ q @ Matrix.Diagonal((k, k, k * r.uniform(.93, 1.08), 1))
    def luoi(b, gx, gy, lac=.38):
        X, Y = np.meshgrid(np.arange(-gx, gx, b), np.arange(-gy, gy, b)); X, Y = X.ravel(), Y.ravel()
        X, Y = X + r.uniform(-lac, lac, len(X)) * b, Y + r.uniform(-lac, lac, len(Y)) * b
        return X, Y, _cay.query(np.c_[X, Y])[0]

    def cam_cay(x, y):
        """Chỗ không có cây lớn: trảng nắng, lòng suối, hồ, mặt vách."""
        z, d, V = do_cao(x, y, True); rr = r.uniform(size=len(x))
        k = (V['g'] > .35) & (V['t'] < 330) & (rr > .05 + .25 * muot(V['t'], 60, 330)) | (V['trang'] > .35) & (d < 32)
        k |= (V['b'] < 4.6) & (abs(V['a']) < 125) | (V['g'] > .5) & (z < HO_Z + .7) & (V['t'] > 100)
        return k | (V['vach'] > .1) & (d < 15)
    # cây lớn: dày gần đường, thưa dần
    X, Y, d = luoi(4.3, 100, 372); u = r.uniform(size=len(X))
    giu = (d > 9.3) & (d < 42) & (u < np.where(d < 30, .93, .8)) & ~cam_cay(X, Y) & (on(X, Y, 21, 7, 2) > -.62)
    # tỉa bớt cây đổ bóng lên mặt đường để nắng lọt thành vệt
    L = 21 / math.tan(math.radians(NANG_CAO)); n = _nang(); m = np.hypot(n[0], n[1]); che = np.zeros(len(X))
    for q in np.linspace(.3, .95, 8): che += _cay.query(np.c_[X - n[0] / m * L * q, Y - n[1] / m * L * q])[0] < 5.5
    giu &= (che < 1) | (r.uniform(size=len(X)) < .40)
    X, Y, d, u = X[giu], Y[giu], d[giu], u[giu]
    la_r = (on(X, Y, 26, 8, 2) + r.normal(0, .35, len(X))) > .24
    k = np.where(la_r, r.uniform(.78, 1.18, len(X)), r.uniform(.68, 1.22, len(X)))
    xa = d > 10.2
    rai(c['Cay'], T, X[~la_r & xa], Y[~la_r & xa], k[~la_r & xa], .15, 0, .018); rai(c['Cay'], Lr, X[la_r & xa], Y[la_r & xa], k[la_r & xa], .15, 0, .03)
    goc = np.c_[X, Y]
    for b, d0, d1 in ((6.4, 42, 120), (10.5, 120, 5000)):       # rừng xa: bản ít đa giác
        X, Y, d = luoi(b, *((250, 460) if d1 < 999 else (625, 875)))
        g = (d > d0) & (d <= d1) & (r.uniform(size=len(X)) < (.85 if d1 < 999 else np.clip(190 / d, .42, .9))); X, Y, d = X[g], Y[g], d[g]
        g = ~cam_cay(X, Y); X, Y, d = X[g], Y[g], d[g]; q = on(X, Y, 30, 8, 2) + r.normal(0, .35, len(X)) > .30
        k = r.uniform(.75, 1.25, len(X)) * (1 + .45 * muot(d, 150, 500))
        for me, h in ((TX_, ~q), (LX, q)): rai(c['Cay'], me, X[h], Y[h], k[h], .35, xa=True)
    # cây con, bụi, dương xỉ, cỏ, hoa
    def thap(me, b, trong, ngoai, p, ti, lun=.02, bam=.7, nhom=None):
        X, Y, d = luoi(b, 85, 345, .48); V = do_cao(X, Y, True)[2]; g = (d > trong) & (d < ngoai) & (r.uniform(size=len(X)) < p * np.clip(1.25 - (d - trong) / (ngoai - trong), .25, 1))
        if nhom: g &= on(X, Y, nhom[0], nhom[1], 2) > nhom[2]
        g &= ~((V['b'] < 3.3) & (abs(V['a']) < 125)) & ~((V['vach'] > .1) & (d < 14.5))
        if me is not CO and me is not HO: g &= ~((V['trang'] > .3) | (V['g'] > .3) & (V['t'] < 70)) | (r.uniform(size=len(X)) < .12)
        g &= cKDTree(goc).query(np.c_[X, Y])[0] > .55
        rai(c['BuiThap'], me, X[g], Y[g], r.uniform(*ti, g.sum()), lun, bam); return X[g], Y[g]
    thap([con], 4.6, 9.4, 45, .42, (.35, 1.15), .05, 0)
    thap(BU, 2.7, 7.9, 36, .55, (.65, 1.35), .05, .4, (12, 21, -.15))
    thap(X_, 2.5, 7.4, 34, .62, (.6, 1.3), .02, .6, (9, 22, -.25))
    thap(CO, 1.42, 6.6, 18, 1., (.8, 1.2), .0, 1.); thap(CO, 2.7, 15, 42, .7, (.9, 1.4), .0, 1.)
    thap(HO, 2.0, 6.9, 15, .55, (.75, 1.15), .0, 1., (10, 23, .12))
    X, Y, d = luoi(1.9, 100, 350, .48); V = do_cao(X, Y, True)[2]; q = r.uniform(size=len(X))     # đồng cỏ hoa ở trảng
    g = (d > 7) & (((V['trang'] > .25) & (d < 30)) | ((V['g'] > .15) & (V['t'] < 85) & (q < 1.1 - V['t'] / 110)))
    h = on(X, Y, 9, 24, 2) + r.normal(0, .2, len(X)) > .15
    rai(c['BuiThap'], CO, X[g & ~h], Y[g & ~h], r.uniform(.9, 1.4, (g & ~h).sum()), 0, 1.); rai(c['BuiThap'], HO, X[g & h], Y[g & h], r.uniform(.9, 1.35, (g & h).sum()), 0, 1.)
    # đá, khúc gỗ, nấm
    thap(DA, 5.2, 7.7, 48, .42, (.22, .75), .22, .5); X, Y, d = luoi(15, 85, 340, .45); g = (d > 10.5) & (do_cao(X, Y, True)[2]['vach'] < .1) & (d < 50) & (r.uniform(size=len(X)) < .5)
    rai(c['DaGo'], DA, X[g], Y[g], r.uniform(1.0, 2.1, g.sum()), .28, .5)
    # khối đá vách + đá lăn ở khúc cua, đá ven suối
    X, Y, d = luoi(2.1, 85, 340, .45); V = do_cao(X, Y, True)[2]; k = r.uniform(1.3, 3.0, len(X)); g = (V['vach'] > .35) & (d > 7.4 + k) & (d < 15) & (r.uniform(size=len(X)) < .85)
    rai(c['DaGo'], DV, X[g], Y[g], k[g], .30, .35)
    k = .35 + 1.3 * r.uniform(size=len(X))**2; i = _cay.query(np.c_[X, Y])[1]; g = (S[i] > S_DA[0]) & (S[i] < S_DA[1]) & (d > 6.6 + k) & (d < 26) & (V['vach'] < .1) & (r.uniform(size=len(X)) < .22)
    rai(c['DaGo'], DA, X[g], Y[g], k[g], .25, .4)
    X, Y, d = luoi(1.15, 85, 125, .48); X, Y = X + QC[0], Y + QC[1]; V = do_cao(X, Y, True)[2]; k = .22 + .75 * r.uniform(size=len(X))**2.5
    g = (abs(V['a']) < 90) & (V['b'] < 5) & (r.uniform(size=len(X)) < np.where(V['b'] < 1.6, .13, .5)); g &= ~((abs(V['a']) < 7) & (V['b'] > 3.5)); rai(c['DaGo'], DA, X[g], Y[g], k[g], .12, .4)
    X, Y, d = luoi(14, 80, 335, .48); g = (d > 11) & ~cam_cay(X, Y) & (d < 40) & (r.uniform(size=len(X)) < .62); X, Y = X[g], Y[g]
    rai(c['DaGo'], KG, X, Y, r.uniform(.8, 1.2, len(X)), -.20, 1.)
    gx, gy = np.repeat(X, 4) + r.normal(0, .8, 4 * len(X)), np.repeat(Y, 4) + r.normal(0, .8, 4 * len(X))
    rai(c['DaGo'], NA, gx, gy, r.uniform(.8, 1.7, len(gx)), 0, .5); X, Y, d = luoi(3.6, 70, 330, .48); g = (d > 6.8) & (d < 20) & (r.uniform(size=len(X)) < .2) & (do_cao(X, Y, True)[2]['b'] > 4)
    rai(c['DaGo'], NA, X[g], Y[g], r.uniform(.8, 1.5, g.sum()), 0, .5)
    # lá rụng trên lề và mép đường
    n = 15000; s = r.uniform(VAO + 2, RA - 2, n); e = r.choice([-1, 1], n) * np.where(r.uniform(size=n) < .86, r.normal(5.4, .75, n), r.uniform(0, 4.5, n))
    X, Y = lech(s, e); a = abs(e); g = (a < 6.6) & ((a < 4.4) | (abs(s - S_CAU) > 8)); X, Y, s, a = X[g], Y[g], s[g], a[g]; n = len(X)
    Z = np.interp(s, S, TZ) + np.where(a < 4.5, .05 * (1 - (a / 4.5)**2), np.interp(a, [4.5, 4.7, 5.4, 6.2, 6.6], [0, -.035, -.05, -.07, -.07])) + .012
    q = r.uniform(0, 6.283, n); v, f = la(np.c_[X, Y, Z], np.c_[np.cos(q), np.sin(q), r.uniform(0, .25, n)], np.c_[r.normal(0, .2, (n, 2)), np.ones(n)], r.uniform(.05, .11, n), r.uniform(.03, .065, n), .2)
    B = Khoi(); B.them(v, f, 0, np.repeat(r.uniform(0, 1, n), 4)); C.vat_the('LaRung', B.mesh('LaRung', [la_kho]), col)
    return {'duong': duong, 'dai': DAI}

# góc máy thử: tên -> (hàm trả vị trí, đích, tiêu cự)
def _goc(s, u, cao, s2, u2, cao2, f):
    x, y = lech(s, u); x2, y2 = lech(s2, u2)
    z = max(float(np.interp(s, S, TZ)) + cao, float(do_cao(np.array([x]), np.array([y]))[0][0]) + .35)
    return (float(x), float(y), z), (float(x2), float(y2), float(np.interp(s2, S, TZ)) + cao2), f
GOC_MAY = {
    'thap': _goc(118, 1.2, .9, 88, 0, 2.2, 28),
    'cao': _goc(330, 0, 26, 280, 0, 0, 26),
    'thung': _goc(240, 5.5, 3.2, 196, -14, -.6, 24),
    'cau': _goc(396, -13, 1.2, 382, -1, -.6, 28),
    'da': _goc(545, 2.0, 1.5, 512, -3, 3., 26),
    'cua': _goc(300, 6.6, 1.5, 272, -1, 1.2, 32),
    'canh': _goc(255, 16, 42, 190, -110, -24, 22),
    'caucao': _goc(405, 2, 9, 381, 0, 0, 26),
}

if __name__ == '__main__':
    t = time.time(); sc = C.canh_moi(); dung(sc.collection)
    print('dung', round(time.time() - t, 1), 's; vat the', len(sc.objects), '; tam giac goc', sum(len(m.polygons) for m in bpy.data.meshes))
    ra = '/tmp/claude-0/s/922162243784/scratchpad/rung/'
    for a in sys.argv[1:]:
        if a.startswith('luu='): C.luu(a[4:]); continue
        p, q, f = GOC_MAY[a]; print(a, p, q, f)
        C.may_quay(p, q, f); sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
        t = time.time(); C.render(f'{ra}{a}.png', 640, 360, 12); print('render', a, round(time.time() - t, 1), 's', flush=True)
