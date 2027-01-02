"""Thành phố hoạt hình: phố nhà ống, đại lộ, quảng trường đài phun nước, cầu qua sông, khu tháp kính.
dung(col) -> {'duong': fn(s) -> (Vector, góc), 'dai': 600}. Hoàn toàn dựng bằng mã, màu nằm trong đỉnh.

    s    0-170  phố nhà ống, ngã tư tại s = 90 (gốc toạ độ)
    s  170-290  đại lộ, dải cây giữa ở lệch +6..+12, chiều ngược lại ở +12..+22
    s  290-345  vòng quanh quảng trường (tâm ở lệch +38)
    s  412-500  cầu vòm qua sông
    s  500-600  khu tháp kính
Lệch dương = bên tay trái người lái (cos góc, sin góc)."""
import bpy, math, os, sys, random, contextlib
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import canh_moi, bo_suu_tap, vat_the, may_quay, mat_troi, render, luu
import json, bc_chung

pi = math.pi
R = random.Random(11)
DAI = 600
S_NGA_TU = 90.
CAO_VIA = .15
CAU0, CAU1, CAO_CAU = 412., 500., 3.     # hai mố cầu, độ vồng
BK_QT = 38.                              # bán kính tim đường vòng quảng trường
NUOC = -3.6


def hex_(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


MAU = {k: hex_(v) for k, v in dict(
    trang='#FBFAF4', kem='#FFE9C2', san_ho='#FF7F6B', vang='#FFC53A', bac_ha='#5FD0B8', troi='#5DB9F5', hong='#FF94B8', tim='#A98BEF',
    la='#86D35F', cam='#FF9238', do='#F0453F', xanh='#2F7FE0', xanh_dam='#28559E', la_dam='#2FA35B', nau='#A8683F', nau_dam='#74452B',
    xam='#A9B4C4', xam_dam='#58637A', den='#2E3447', ngoi='#EE6A45', ngoi_xanh='#3C8EDB', bong_toi='#4A3B52', kinh_duoi='#2E86CF', kinh_tren='#A6E3FF',
    inox='#C9D6E6', nuoc='#25B4E8', bot='#DDF7FF', nhua='#5E6B84', via='#F1DDBB', be_via='#FFF7E6', co='#74CC4B', co_dam='#4DAE3F',
    la1='#2F9E44', la1s='#8BDD4F', la2='#1F8F5C', la2s='#6FD67A', la3='#5BA62C', la3s='#C4E84F', phuong='#E03A2B', phuongs='#FF8A3D', bl='#8A5BD6', bls='#D9A6FF',
    da='#D8CDBB', go='#D9965A').items()}
def _nhat(c, k=.2): x = .3 * c[0] + .6 * c[1] + .1 * c[2]; return tuple(v + (x - v) * k for v in c)      # tường bớt đậm để nhân vật nổi lên
TUONG = [_nhat(MAU[k]) for k in ('san_ho', 'vang', 'bac_ha', 'troi', 'hong', 'tim', 'kem', 'la', 'cam', 'trang')]
# mỗi đoạn phố 60 m một bộ: ba màu cùng họ, màu cuối là màu nhấn hiếm gặp (số thứ tự trong TUONG)
HO_MAU = [(6, 0, 4, 2), (3, 9, 5, 1), (2, 6, 7, 0), (9, 3, 2, 4), (4, 6, 5, 3), (6, 9, 1, 3)]
NHAN = [MAU[k] for k in ('do', 'xanh', 'la_dam', 'cam', 'xanh_dam', 'hong')]
THAN = -1            # màu "thân": lấy theo màu riêng của từng vật thể


# ───────────────────────── tim đường ─────────────────────────
def _tich_phan():
    ds = .25
    s = np.arange(-120, 760 + ds, ds)
    h = np.interp(s, (150, 212, 292, 339, 385, 522, 560, 585, 622), (0, -18, -18, 52, 30, 30, 42, 42, 30))
    for _ in range(2): h = np.convolve(np.pad(h, 28, 'edge'), np.full(57, 1 / 57), 'valid')
    h = np.radians(h)
    x = np.concatenate([[0], np.cumsum((np.sin(h[1:]) + np.sin(h[:-1])) * .5 * ds)])
    y = np.concatenate([[0], np.cumsum(-(np.cos(h[1:]) + np.cos(h[:-1])) * .5 * ds)])
    i = int(round((S_NGA_TU + 120) / ds))
    z = np.where((s > CAU0) & (s < CAU1), CAO_CAU * np.sin(pi * np.clip((s - CAU0) / (CAU1 - CAU0), 0, 1)) ** 2, 0)
    return s, x - x[i], y - y[i], z, h


_S, _X, _Y, _Z, _H = _tich_phan()


def duong(s):
    return (Vector((float(np.interp(s, _S, _X)), float(np.interp(s, _S, _Y)), float(np.interp(s, _S, _Z)))), float(np.interp(s, _S, _H)))


def P(s, t=0., z=0.):
    p, h = duong(s)
    return Vector((p.x + t * math.cos(h), p.y + t * math.sin(h), p.z + z))


TAM = P(315.5, BK_QT)                    # tâm quảng trường
_hc = duong(456)[1]
CX = np.array([math.cos(_hc), math.sin(_hc)])      # dọc sông
CY = np.array([math.sin(_hc), -math.cos(_hc)])     # qua sông (chiều s tăng)
GS = np.array(P(456)[:2])


def tim_song(u):
    a = np.maximum(np.abs(u) - 70, 0); a1 = np.minimum(a, 380)
    return np.sign(u) * -(.0007 * a1 ** 2 + .53 * (a - a1))


def nua_song(u): return 44 + .22 * np.maximum(np.abs(u) - 230, 0)


def uv_song(x, y):
    dx, dy = np.asarray(x) - GS[0], np.asarray(y) - GS[1]
    return dx * CX[0] + dy * CX[1], dx * CY[0] + dy * CY[1]


def bo(x, y):
    """(khoảng cách tới bờ, âm trong lòng sông; True nếu bờ bên kia)"""
    u, v = uv_song(x, y); w = v - tim_song(u)
    return np.abs(w) - nua_song(u), w > 0


def huong_mat(f): return math.atan2(f[0], -f[1])


# ───────────────────────── vật liệu ─────────────────────────
def _vl(ten, nham=.55, bong=.3, thuoc_tinh=True, mau=(1, 1, 1), kieu=None, phu=0.):
    if ten in bpy.data.materials: return bpy.data.materials[ten]
    m = bpy.data.materials.new(ten); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = nham; b.inputs['Specular IOR Level'].default_value = bong; b.inputs['Coat Weight'].default_value = phu      # phu: lớp sơn bóng kiểu đồ chơi
    b.inputs['Base Color'].default_value = (*mau, 1); m.diffuse_color = (*mau, 1)
    if thuoc_tinh:
        a = n.new('ShaderNodeAttribute'); a.attribute_name = 'Mau'; oi = n.new('ShaderNodeObjectInfo')
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'
        l.new(a.outputs['Alpha'], x.inputs[0]); l.new(oi.outputs['Color'], x.inputs[6]); l.new(a.outputs['Color'], x.inputs[7]); l.new(x.outputs[2], b.inputs['Base Color'])
        if kieu == 'may':        # mây tự sáng một phần cho mặt dưới không xám
            l.new(x.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .5
    if kieu == 'gach':           # vỉa hè lát ô lớn hai tông rất gần nhau
        g = n.new('ShaderNodeNewGeometry'); c = n.new('ShaderNodeTexChecker'); c.inputs['Scale'].default_value = .5
        c.inputs['Color1'].default_value = (*MAU['via'], 1); c.inputs['Color2'].default_value = (*[v * .9 for v in MAU['via']], 1)
        ad = n.new('ShaderNodeVectorMath'); ad.inputs[1].default_value = (.01, .01, 1.)
        l.new(g.outputs['Position'], ad.inputs[0]); l.new(ad.outputs[0], c.inputs['Vector']); l.new(c.outputs[0], b.inputs['Base Color'])
    return m


def cac_vl():
    return [_vl('PHO_mau', .5, .3, phu=.4), _vl('PHO_kinh', .10, .5, phu=1.), _vl('PHO_via', .7, .2, False, MAU['via'], 'gach'), _vl('PHO_nuoc', .18, .4), _vl('PHO_may', .9, 0, kieu='may'), _vl('PHO_nuoc_tia', .15, .5)]


KINH, VIA_, NUOC_, MAY_, TIA_ = 1, 2, 3, 4, 5      # TIA_: tia nước đài phun, máy vẽ cho vân chạy dọc tia


# ───────────────────────── bộ dựng khối ─────────────────────────
def _mau_hop():
    """Hộp bo cạnh 24 đỉnh: đỉnh giữ pháp tuyến mặt chính nên cạnh vát trông tròn mượt."""
    vs, ns, ins, key = [], [], [], {}
    for a in range(3):
        for s in (-1, 1):
            for i in (-1, 1):
                for j in (-1, 1):
                    c = [0, 0, 0]; c[a] = s; c[(a + 1) % 3] = i; c[(a + 2) % 3] = j
                    n = [0, 0, 0]; n[a] = s; key[(a, tuple(c))] = len(vs)
                    vs.append(c); ns.append(n); ins.append([0 if q == a else 1 for q in range(3)])
    V, N, I = np.array(vs, float), np.array(ns, float), np.array(ins, float); T = V * (1 - I * .2); f4, f3 = [], []

    def dinh_huong(f):
        p = T[f]; n = np.cross(p[1] - p[0], p[2] - p[0]); return f if n @ p.mean(0) > 0 else f[::-1]
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            q = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[a], k[b], k[c] = s, i, j; q.append(key[(a, tuple(k))])
            f4.append(dinh_huong(q))
            for t in (-1, 1):    # cạnh chung của mặt a=s và mặt b=t
                q = []
                for ax, w in ((a, -1), (a, 1), (b, 1), (b, -1)): k = [0, 0, 0]; k[a], k[b], k[c] = s, t, w; q.append(key[(ax, tuple(k))])
                f4.append(dinh_huong(q))
    for s in (-1, 1):
        for t in (-1, 1):
            for w in (-1, 1): f3.append(dinh_huong([key[(ax, (s, t, w))] for ax in range(3)]))
    return V, N, I, np.array(f4), np.array(f3)


_HV, _HN, _HI, _H4, _H3 = _mau_hop()


class K:
    def __init__(s): s.V, s.N, s.C, s.F, s.n = [], [], [], [], 0; s.M = np.eye(3); s.T = np.zeros(3); s.hop_bao = []

    @contextlib.contextmanager
    def tai(s, x=0, y=0, z=0, rz=0., ti=1., rx=0., ry=0.):
        M, T = s.M, s.T; c, d = math.cos(rz), math.sin(rz); A = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]])
        if rx: c, d = math.cos(rx), math.sin(rx); A = A @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]])
        if ry: c, d = math.cos(ry), math.sin(ry); A = A @ np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]])
        s.T = T + M @ np.array([x, y, z], float); s.M = M @ A * ti
        yield s
        s.M, s.T = M, T

    def them(s, V, N, F, mau, m=0, mau2=None):
        """F: danh sách mảng (n, số đỉnh mặt)."""
        V, N = np.asarray(V, float), np.asarray(N, float); k = len(V)
        if mau is THAN: C = np.tile((1., 1., 1., 0.), (k, 1))
        else:
            C = np.ones((k, 4)); C[:, :3] = mau
            if mau2 is not None: z = V[:, 2]; t = ((z - z.min()) / max(np.ptp(z), 1e-6))[:, None]; C[:, :3] = np.array(mau) * (1 - t) + np.array(mau2) * t
        W = V @ s.M.T + s.T; n = N @ s.M.T; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        s.V.append(W); s.N.append(n); s.C.append(C); s.hop_bao.append((W.min(0), W.max(0)))
        for f in F:
            if len(f): s.F.append((np.asarray(f) + s.n, m))
        s.n += k

    def ghep(s, k):
        """Chép nội dung một K khác vào theo phép đặt hiện tại."""
        for V, N, C in zip(k.V, k.N, k.C): W = V @ s.M.T + s.T; s.V.append(W); n = N @ s.M.T; s.N.append(n / np.linalg.norm(n, axis=1, keepdims=True)); s.C.append(C); s.hop_bao.append((W.min(0), W.max(0)))
        for f, m in k.F: s.F.append((f + s.n, m))
        s.n += k.n

    def hop(s, x0, x1, y0, y1, z0, z1, mau, r=.08, m=0, mau2=None):
        a, b = np.array([x0, y0, z0], float), np.array([x1, y1, z1], float); h = (b - a) / 2; r = min(r, h.min() * .95)
        s.them((a + b) / 2 + _HV * (h - _HI * r), _HN, (_H4, _H3), mau, m, mau2)

    def tien(s, ho_so, mau, n=16, m=0, mau2=None, truc='z', c=(0, 0, 0), lech=0.):
        """Tiện tròn: ho_so = [(r, z, nr, nz)] đi từ trên xuống."""
        a = np.arange(n) * 2 * pi / n + lech; h = np.asarray(ho_so, float); ca, sa = np.cos(a), np.sin(a)
        V = np.stack([np.outer(h[:, 0], ca), np.outer(h[:, 0], sa), np.repeat(h[:, 1:2], n, 1)], -1).reshape(-1, 3)
        N = np.stack([np.outer(h[:, 2], ca), np.outer(h[:, 2], sa), np.repeat(h[:, 3:4], n, 1)], -1).reshape(-1, 3)
        i = np.arange(n); j = (i + 1) % n; F = [np.stack([k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j], 1) for k in range(len(h) - 1)]
        if truc == 'x': V, N = V[:, [2, 0, 1]], N[:, [2, 0, 1]]
        if truc == 'y': V, N = V[:, [1, 2, 0]], N[:, [1, 2, 0]]
        s.them(V + np.array(c), N, [np.concatenate(F)], mau, m, mau2)

    def tru(s, c, z0, z1, r, mau, b=.06, n=16, r1=None, truc='z', m=0, mau2=None):
        """Trụ bo mép. r bán kính đáy, r1 bán kính đỉnh."""
        if not getattr(s, 'xa', False) and r > .12 and n > 8 and mau2 is None: n = max(n, 22)
        r1 = r if r1 is None else r1; b = min(b, r * .9, max(r1 * .9, .001), (z1 - z0) * .45)
        s.tien([(1e-4, z1, 0, 1), (max(r1 - b, 1e-4), z1, 0, 1), (r1, z1 - b, 1, 0), (r, z0 + b, 1, 0), (r - b, z0, 0, -1), (1e-4, z0, 0, -1)], mau, n, m, mau2, truc, c)

    def bi(s, x, y, z, r, mau, mau2=None, rz=None, n=12, k=7, day=None, m=0):
        if not getattr(s, 'xa', False) and r > .2: a = 26 if r > .8 else 18 if r > .4 else 14; n, k = max(n, a), max(k, a // 2 + 1)      # tán cây, bụi, quả ở gần: viền tròn đều ở 1080p; bản xa giữ thưa
        rz = rz or r; t = np.linspace(.02, pi - .02, k); h = np.stack([np.sin(t) * r, np.cos(t) * rz, np.sin(t) / r, np.cos(t) / rz], 1)
        h[:, 2:] /= np.linalg.norm(h[:, 2:], axis=1, keepdims=True)
        if day is not None: h[:, 1] = np.maximum(h[:, 1], day)
        s.tien(h, mau, n, m, mau2, c=(x, y, z))

    def ong(s, q, r, mau, n=8, m=0):
        q = np.asarray(q, float); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); r = np.broadcast_to(r, len(q))
        g = np.array([0, 0, 1.]) if abs(t[:, 2]).max() < .9 else np.array([1, 0, 0.]) if abs(t[:, 0]).max() < .8 else np.array([0, 1., 0])
        a = np.cross(t, g); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; b = np.cross(a, t)
        w = np.arange(n) * 2 * pi / n; N = a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]; V = q[:, None] + N * r[:, None, None]
        i = np.arange(n); j = (i + 1) % n; L = len(q); F = [np.stack([k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i], 1)[:, ::-1] for k in range(L - 1)]
        s.them(V.reshape(-1, 3), N.reshape(-1, 3), [np.concatenate(F), i[::-1][None, :], ((L - 1) * n + i)[None, :]], mau, m)

    def quet(s, tim, ngang, mc, mau, m=0):
        """Quét mặt cắt mc = [(t, z, nt, nz)] dọc đường tim (Nx3) với vectơ ngang (Nx2)."""
        mc = np.asarray(mc, float); L, q = len(tim), len(mc); ngang = np.c_[ngang, np.zeros(L)]; Z = np.array([0, 0, 1.])
        V = tim[:, None] + ngang[:, None] * mc[None, :, 0:1] + Z * mc[None, :, 1:2]; N = ngang[:, None] * mc[None, :, 2:3] + Z * mc[None, :, 3:4]
        i = np.arange(q - 1); F = np.concatenate([np.stack([k * q + i, k * q + i + 1, (k + 1) * q + i + 1, (k + 1) * q + i], 1) for k in range(L - 1)])
        f0 = V.reshape(-1, 3)[F[0]]; n0 = N.reshape(-1, 3)[F[0]].mean(0)
        if np.cross(f0[1] - f0[0], f0[2] - f0[0]) @ n0 < 0: F = F[:, ::-1]
        s.them(V.reshape(-1, 3), N.reshape(-1, 3), [F], mau, m)

    def dai(s, ss, t0, t1, dz, mau, m=0):
        """Dải phẳng theo đường chính."""
        a = np.array([P(q)[:] for q in ss]); h = np.array([duong(q)[1] for q in ss])
        s.quet(a, np.c_[np.cos(h), np.sin(h)], [(t0, dz, 0, 1), (t1, dz, 0, 1)], mau, m)

    def tam(s, pts, mau, m=0):
        s.them(pts, [(0, 0, 1)] * len(pts), [np.arange(len(pts))[None, :]], mau, m)

    def luoi(s, ten):
        V, N, C = map(np.concatenate, (s.V, s.N, s.C)); me = bpy.data.meshes.new(ten)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel())
        sz = np.concatenate([np.full(len(f), f.shape[1]) for f, _ in s.F]); L = np.concatenate([f.ravel() for f, _ in s.F])
        me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i')); me.polygons.add(len(sz))
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sz)[:-1]]).astype('i'))
        for v in cac_vl(): me.materials.append(v)
        me.polygons.foreach_set('material_index', np.concatenate([np.full(len(f), m) for f, m in s.F]).astype('i'))
        me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(sz), bool))
        a = me.color_attributes.new('Mau', 'BYTE_COLOR', 'POINT'); a.data.foreach_set('color', C.astype('f').ravel())
        a = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', N.astype('f').ravel()); me.update()
        me['bao'] = [float(q) for q in (*V.min(0), *V.max(0))]; HOP_BAO[ten] = s.hop_bao
        return me


HOP_BAO = {}


def chu(k, text, cao, x, y, z, mau, day=.07, rong=None):
    """Chữ nổi nhìn về -Y, tâm (x, z). Dùng phông có sẵn trong Blender (đủ dấu tiếng Việt), làm đậm bằng offset."""
    c = bpy.data.curves.new('chu', 'FONT'); c.body = text; c.size = 1; c.resolution_u = 3; c.offset = .028; c.extrude = .05; c.space_character = 1.09; c.align_x = 'CENTER'
    o = bpy.data.objects.new('chu', c); me = bpy.data.meshes.new_from_object(o); q = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3)
    nl = np.empty(len(me.loops) * 3, 'f'); me.corner_normals.foreach_get('vector', nl); nl = nl.reshape(-1, 3); vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi)
    st = [p.loop_start for p in me.polygons]; tt = [p.loop_total for p in me.polygons]
    r = np.ptp(q[:, 0]); ti = min(cao / .73, (rong or 1e9) / r); q = q * (ti, ti, 1) - (0, .365 * ti, 0); q[:, 2] *= day / .05
    V = q[vi]; V = np.c_[V[:, 0] + x, y - V[:, 2], V[:, 1] + z]; N = np.c_[nl[:, 0], -nl[:, 2], nl[:, 1]]; F = {}
    for a, b in zip(st, tt): F.setdefault(b, []).append(np.arange(a, a + b))
    k.them(V, N, [np.array(f) for f in F.values()], mau); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me)


# ───────────────────────── món trên mái, cây, đồ phố ─────────────────────────
def tan(k, ds, m1, m2):
    lo, hi = min(z - r for _, _, z, r in ds), max(z + r for _, _, z, r in ds); f = lambda z: tuple(a + (b - a) * np.clip((z - lo) / (hi - lo), 0, 1) for a, b in zip(m1, m2))
    for x, y, z, r in ds: k.bi(x, y, z, r, f(z - r), f(z + r), n=14, k=8)


def cay(loai, hat):
    q = random.Random(hat); k = K(); a, b = {'xanh': ('la1', 'la1s'), 'ngoc': ('la2', 'la2s'), 'chanh': ('la3', 'la3s'), 'phuong': ('phuong', 'phuongs'), 'bang_lang': ('bl', 'bls')}[loai]; a, b = MAU[a], MAU[b]
    k.tru((0, 0, 0), -.2, 3.1, .30, MAU['nau'], n=10, r1=.2); g = q.uniform(0, 6)
    for i in range(2): w = g + i * 2.6; k.ong([(0, 0, 2.1), (.5 * math.cos(w), .5 * math.sin(w), 2.8), (.9 * math.cos(w), .9 * math.sin(w), 3.6)], (.15, .13, .1), MAU['nau'], 7)
    ds = [(0, 0, 4.75, 1.75)]
    for i in range(4): w = g + i * pi / 2 + q.uniform(-.2, .2); ds.append((1.12 * math.cos(w), 1.12 * math.sin(w), 4.0 + q.uniform(-.15, .35), q.uniform(1.0, 1.22)))
    ds.append((.45 * math.cos(g), .45 * math.sin(g), 5.9, 1.05)); tan(k, ds, a, b); return k


def cay_xa(loai, hat):
    q = random.Random(hat); k = K(); k.xa = True; a, b = {'xanh': ('la1', 'la1s'), 'ngoc': ('la2', 'la2s'), 'chanh': ('la3', 'la3s'), 'phuong': ('phuong', 'phuongs')}[loai]
    k.tru((0, 0, 0), -.2, 2.6, .28, MAU['nau'], n=6); k.bi(0, 0, 4., 2., MAU[a], MAU[b], 1.9, 9, 6); k.bi(q.uniform(.6, 1), .3, 5.2, 1.3, MAU[a], MAU[b], None, 9, 6); k.bi(-.9, -.4, 3.6, 1.3, MAU[a], MAU[b], None, 9, 6); return k


def dua():
    k = K(); z = np.linspace(-.2, 7, 7); k.ong(np.c_[.012 * z ** 2, 0 * z, z], np.linspace(.32, .19, 7), MAU['go'], 9); x0 = .012 * 49
    for i in range(6): k.tru((.012 * (i + 1) ** 2, 0, 0), i + .9, i + 1.02, .32 - .018 * i, MAU['nau'], .04, 10)
    for i in range(9):
        w = i * 2 * pi / 9; u = np.linspace(0, 1, 7); r = 2.9 * u; zz = 7 + 1.1 * np.sin(u * 2.2) - 1.75 * u ** 2.2 + (i % 2) * .15; rg = .52 * np.sin(np.clip(u * .93 + .07, 0, 1) * pi) ** .6 + .03
        c, d = math.cos(w), math.sin(w); T = np.c_[x0 + r * c, r * d, zz]; n = np.array([-d, c, 0])
        for dz, s in ((.0, 1), (-.09, -1)):
            V = np.concatenate([T + n * rg[:, None] - (0, 0, .16) + (0, 0, dz), T + (0, 0, dz), T - n * rg[:, None] - (0, 0, .16) + (0, 0, dz)]); j = np.arange(6)
            F = np.concatenate([np.stack([j + 7 * e, j + 1 + 7 * e, j + 8 + 7 * e, j + 7 + 7 * e], 1) for e in (0, 1)]); p = V[F[0]]
            if np.cross(p[1] - p[0], p[2] - p[0])[2] * s < 0: F = F[:, ::-1]
            k.them(V, np.tile((0, 0, s), (21, 1)), [F], MAU['la1' if s < 0 else 'la1s'] if i % 2 else MAU['la2s'])
    for i in range(3): k.bi(x0 + .3 * math.cos(i * 2.1), .3 * math.sin(i * 2.1), 6.75, .24, MAU['nau_dam'], MAU['cam'], n=9, k=6)
    return k


def bon_nuoc(k, x, y, z, loai=0, s=1.):
    with k.tai(x, y, z, ti=s):
        if loai == 0:        # bồn inox nằm trên giá
            for a in (-.75, .75): k.hop(a - .1, a + .1, -.75, .75, 0, .75, MAU['xanh_dam'], .05)
            k.tru((0, 0, 1.45), -1.4, 1.4, .85, MAU['inox'], .3, 18, truc='x', m=KINH)
            for a in (-.8, 0, .8): k.tru((a, 0, 1.45), -.06, .06, .9, MAU['trang'], .03, 18, truc='x')
            k.tru((0, 0, 0), 2.2, 2.45, .25, MAU['xam'], n=10)
        else:                # bồn đứng màu
            k.hop(-1, 1, -1, 1, 0, .5, MAU['trang']); c = MAU[('xanh', 'cam', 'la_dam')[loai % 3]]
            k.tien([(1e-3, 2.95, 0, 1), (.35, 2.95, 0, 1), (.4, 2.75, .7, .7), (.95, 2.35, .5, .8), (1., 2.2, 1, 0), (1., .5, 1, 0)], c, 18)
            for a in (.95, 1.45, 1.95): k.tru((0, 0, 0), a, a + .12, 1.05, c, .05, 18)


def chau_dai(k, x0, x1, y, z, hoa=None, r=.28):
    k.hop(x0, x1, y - .2, y + .2, z, z + .32, MAU['ngoi'], .06); n = max(2, int((x1 - x0) / (r * 1.5)))
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n; k.bi(x, y, z + .42, r * (1.1 if i % 2 else .9), MAU['la1'], MAU['la1s'], n=9, k=6)
        if hoa and i % 2: k.bi(x, y - r * .75, z + .56, .11, MAU[hoa], n=7, k=5)


def cua_so(k, x, z, w, h, y=0., vien=MAU['trang'], ngang=0, doc=1, be=True, vom=False):
    """Cửa sổ khung dày; z là mép dưới, mặt tường ở y."""
    a, b, t = x - w / 2, x + w / 2, .17
    if vom:
        n = 14; w_ = np.linspace(0, pi, n); r = w / 2; zc = z + h - r; V = np.array([(x, y - .06, zc)] + [(x + r * math.cos(q), y - .06, zc + r * math.sin(q)) for q in w_] + [(a, y - .06, z), (b, y - .06, z)])
        F = [np.array([[0, i + 1, i + 2] for i in range(n - 1)]), np.array([[1, 0, n, n + 1, n + 2]])]
        k.them(V, [(0, -1, 0)] * len(V), F, MAU['kinh_duoi'], KINH, MAU['kinh_tren'])
        k.ong([(a, y - .06, z), (a, y - .06, z + (h - r) * .5)] + [(x - r * math.cos(q), y - .06, zc + r * math.sin(q)) for q in w_] + [(b, y - .06, z + (h - r) * .5), (b, y - .06, z)], .13, vien, 8)
    else:
        k.hop(a, b, y - .07, y + .1, z, z + h, MAU['kinh_duoi'], .02, KINH, MAU['kinh_tren'])
        k.hop(a - t, a, y - .2, y + .05, z - t, z + h + t, vien, .05); k.hop(b, b + t, y - .2, y + .05, z - t, z + h + t, vien, .05); k.hop(a - t, b + t, y - .2, y + .05, z + h, z + h + t, vien, .05)
        for i in range(1, ngang + 1): q = z + h * i / (ngang + 1); k.hop(a, b, y - .14, y, q - .05, q + .05, vien, .03)
    for i in range(1, doc + 1): q = a + w * i / (doc + 1); k.hop(q - .055, q + .055, y - .15, y, z, z + h, vien, .03)
    if be: k.hop(a - .32, b + .32, y - .36, y + .05, z - .24, z - .04, vien, .06)


def mai_hien(k, x0, x1, z, dua_, m1, m2=MAU['trang'], y=0., doc=.62):
    n = max(3, int(round((x1 - x0) / .72)) | 1); b = (x1 - x0) / n; g = math.atan2(doc, dua_); L = math.hypot(doc, dua_)
    for i in range(n):
        c = m1 if i % 2 == 0 else m2
        with k.tai(x0 + (i + .5) * b, y, z, rx=g): k.hop(-b / 2, b / 2, -L, .04, -.06, .06, c, .03)
        k.tru((x0 + (i + .5) * b, y - dua_ + .03, z - doc - .2), -.05, .05, b / 2, c, .02, 12, truc='y'); k.hop(x0 + i * b, x0 + (i + 1) * b, y - dua_ - .02, y - dua_ + .08, z - doc - .2, z - doc + .06, c, .02)


# biểu tượng to đặt trên biển (tâm ở 0,0, cao cỡ 1.8, nhìn -Y)
def bieu_tuong(k, loai):
    M = MAU
    if loai == 'NOODLES':
        k.tien([(.86, .5, 0, 1), (.95, .5, 0, 1), (.98, .42, 1, 0), (.8, -.1, .8, -.6), (.45, -.45, .4, -.9), (.42, -.62, 1, 0), (1e-3, -.62, 0, -1)], M['trang'], 22, mau2=M['trang'])
        k.tru((0, 0, 0), .36, .46, .88, M['cam'], .02, 20); k.tien([(.99, .32, 1, 0), (.93, .16, 1, 0)], M['xanh'], 22)
        for i in range(5): a = i * 1.3; k.bi(.5 * math.cos(a), .5 * math.sin(a), .5, .22, M[('la1s', 'san_ho', 'trang', 'la1', 'nau')[i]], rz=.13, n=9, k=6)
        for d in (0, .2): k.ong([(-.1 + d, 0, .5), (.9 + d, .1, 1.5)], .045, M['nau_dam'], 6)
    elif loai in ('COFFEE', 'BUBBLE TEA'):
        c, n_ = ('nau', 'kem') if loai == 'COFFEE' else ('hong', 'trang'); k.tru((0, 0, 0), -.8, .55, .48, M[n_], .06, 18, r1=.64); k.tru((0, 0, 0), .5, .72, .72, M[c], .07, 18); k.tien([(.6, .2, 1, .0), (.535, -.4, 1, 0)], M[c], 22); k.ong([(.1, 0, .6), (.3, 0, 1.5)], .07, M['do'], 8)
    elif loai == 'GARAGE':
        k.tru((0, 0, 0), -.25, .25, .9, M['den'], .14, 22, truc='y'); k.tru((0, 0, 0), -.3, .3, .55, M['vang'], .06, 18, truc='y'); k.tru((0, 0, 0), -.36, .36, .18, M['den'], .04, 12, truc='y')
        for i in range(12):
            with k.tai(ry=i * pi / 6): k.hop(-.12, .12, -.22, .22, .85, 1., M['den'], .04)
    elif loai == 'BAKERY':
        with k.tai(ry=-.35):
            k.tien([(1e-3, 1.15, 0, 1), (.25, 1.02, .7, .7), (.42, .7, 1, .3), (.48, 0, 1, 0), (.42, -.7, 1, -.3), (.25, -1.02, .7, -.7), (1e-3, -1.15, 0, -1)], M['cam'], 16, truc='x')
            for x in (-.6, -.2, .2, .6):
                with k.tai(x, -.4, .1, ry=.5): k.hop(-.07, .07, -.08, .1, -.25, .25, M['kem'], .05)
            k.hop(-.95, .95, -.5, -.1, -.24, -.12, M['la1s'], .05); k.hop(-.9, .9, -.52, -.1, -.34, -.25, M['do'], .04)
    elif loai == 'ICE CREAM':
        k.tru((0, 0, 0), -.95, .1, .06, M['go'], .02, 14, r1=.5); k.bi(-.25, 0, .3, .42, M['hong']); k.bi(.27, 0, .3, .42, M['bac_ha']); k.bi(0, 0, .72, .42, M['trang'], M['kem']); k.bi(0, 0, 1.18, .13, M['do'])
    elif loai == 'FLOWERS':
        for i in range(6): a = i * pi / 3; k.bi(.55 * math.cos(a), 0, .55 * math.sin(a), .36, M['hong'], n=10, k=6)
        k.bi(0, -.12, 0, .36, M['vang'])
    elif loai == 'BOOKS':
        for i, c in enumerate(('do', 'vang', 'xanh')): z = -.65 + i * .42; k.hop(-.85 + i * .08, .8 - i * .05, -.4, .4, z, z + .38, M[c], .06); k.hop(-.7, .86 - i * .05, -.36, .36, z + .07, z + .31, M['trang'], .03)
    else:                 # giỏ hàng
        k.tru((0, 0, 0), -.7, .1, .6, M['cam'], .08, 16, r1=.82); k.ong([(.75 * math.cos(a), 0, .1 + .75 * math.sin(a)) for a in np.linspace(0, pi, 10)], .08, M['nau'], 8)
        for x, c in ((-.4, 'do'), (0, 'la1s'), (.4, 'vang')): k.bi(x, -.1, .2, .32, M[c], n=10, k=7)


HANG = {'NOODLES': ('do', 'kem'), 'COFFEE': ('nau', 'trang'), 'GARAGE': ('xanh', 'vang'), 'BAKERY': ('nau_dam', 'kem'), 'GROCERY': ('la_dam', 'trang'), 'ICE CREAM': ('hong', 'trang'), 'FLOWERS': ('la_dam', 'trang'),
        'BOOKS': ('xanh_dam', 'trang'), 'BUBBLE TEA': ('bac_ha', 'trang'), 'GRILL': ('xanh', 'trang')}


def mai(k, w, d, H, kieu, q, nho=False):
    """Mái: mỗi kiểu một màu, một món lớn để nhìn từ trên cao không lặp."""
    M = MAU; a, b = -w / 2, w / 2
    if kieu in ('ngoi_do', 'ngoi_xanh', 'ngoi_la'):
        c = M[{'ngoi_do': 'ngoi', 'ngoi_xanh': 'ngoi_xanh', 'ngoi_la': 'la_dam'}[kieu]]; c2 = tuple(v * .82 for v in c); h = 2.1; e = .35; g = math.atan2(h, w / 2 + e); L = math.hypot(h, w / 2 + e)
        V = [(a, .02, H), (b, .02, H), (0, .02, H + h * .9), (a, d - .02, H), (b, d - .02, H), (0, d - .02, H + h * .9)]
        k.them(V, [(0, -1, 0)] * 3 + [(0, 1, 0)] * 3, [np.array([[0, 1, 2], [4, 3, 5]])], THAN)
        for s in (-1, 1):
            with k.tai(0, 0, H + h, ry=s * g):
                x0, x1 = (0, L) if s > 0 else (-L, 0); k.hop(x0, x1, -e, d + e, -.12, .1, c, .05); n = max(3, int(d / 1.1))
                if not nho:
                    for i in range(n + 1): y = -e + .15 + i * (d + 2 * e - .3) / n; k.hop(x0 + .02, x1 - .02, y - .12, y + .12, .06, .2, c2, .06)
        k.tru((0, d / 2, H + h + .08), -d / 2 - e - .1, d / 2 + e + .1, .2, c2, .06, 10, truc='y')
        if not nho: k.tru((0, 0, H + 1), -.1, .1, .5, M['trang'], .04, 16, truc='y'); k.tru((0, 0, H + 1), -.13, .1, .36, M['kinh_duoi'], .02, 16, truc='y', m=KINH)
        return
    c = {'vuon': M['co'], 'ho': M['via'], 'pin': M['xam'], 'san': M['ngoi'], 'bon': M['bac_ha'], 'bon2': M['kem'], 'gian': M['go'], 'tum': M['san_ho']}[kieu]; t = .28; p = .85
    k.hop(a, b, 0, d, H - .1, H + .12, c, .02)
    for x0, x1, y0, y1 in ((a - .08, b + .08, -.12, t), (a - .08, b + .08, d - t, d), (a - .08, a + t, 0, d), (b - t, b + .08, 0, d)): k.hop(x0, x1, y0, y1, H - .25, H + p, M['trang'], .08)
    z = H + .12
    def tum(y0, y1, cm=THAN): k.hop(a + t, b - .9, y0, y1, z, z + 2.5, cm, .1); k.hop(a + t - .1, b - .7, y0 - .3, y1 + .1, z + 2.4, z + 2.65, M['trang'], .08); k.hop(-.9, .1, y0 - .06, y0 + .1, z + .05, z + 2., M['xanh_dam'], .04)
    if kieu == 'vuon':
        for x, y, r in ((-w * .24, d * .3, 1.), (w * .2, d * .5, 1.25), (-w * .2, d * .75, 1.1)): k.tru((x, y, 0), z, z + .5, .55, M['ngoi'], .06, 12, r1=.7); k.bi(x, y, z + 1.3, r, M['la1'], M['la1s'], n=11, k=7)
        k.hop(-w * .1, w * .3, d * .12, d * .22, z, z + .4, M['go'], .08)
    elif kieu == 'ho':
        k.hop(a + .8, b - .8, d * .3, d * .72, z - .02, z + .3, M['trang'], .1); k.hop(a + 1.1, b - 1.1, d * .3 + .3, d * .72 - .3, z + .2, z + .34, M['nuoc'], .03, KINH)
        k.tru((0, d * .16, 0), z, z + 2.1, .07, M['trang'], n=8); k.tru((0, d * .16, 0), z + 1.9, z + 2.5, 1.45, M['do'], .02, 12, r1=.05); tum(d * .8, d - t)
    elif kieu == 'pin':
        for i in range(3):
            with k.tai(0, d * (.2 + .2 * i), z + .75, rx=.45): k.hop(a + .8, b - .8, -.95, .95, -.06, .06, M['xanh_dam'], .04, KINH); [k.hop(x - .03, x + .03, -.95, .95, .03, .09, M['trang'], .02) for x in np.linspace(a + .8, b - .8, 4)]
            for x in (a + 1.2, b - 1.2): k.hop(x - .08, x + .08, d * (.2 + .2 * i) + .5, d * (.2 + .2 * i) + .66, z, z + .98, M['xam_dam'], .03)
        bon_nuoc(k, 0, d * .85, z, 1, .8)
    elif kieu == 'san':
        tum(d * .62, d - t); bon_nuoc(k, w * .02, d * .8, z + 2.6, 0, .9)
        for x in (-w * .22, w * .22): k.tru((x, d * .25, 0), z, z + 2.1, .07, M['trang'], n=8); k.tru((x, d * .25, 0), z + 1.8, z + 2.4, 1.15, M['vang' if x < 0 else 'xanh'], .02, 10, r1=.05); k.tru((x, d * .25, 0), z, z + .75, .4, M['trang'], .05, 12)
    elif kieu == 'bon': bon_nuoc(k, 0, d * .28, z, 0, 1.25); tum(d * .5, d * .8); k.hop(a + 1, b - 1, d * .85, d * .93, z, z + .5, M['ngoi'], .08); [k.bi(x, d * .89, z + .7, .5, M['la2'], M['la2s'], n=9, k=6) for x in np.linspace(a + 1.4, b - 1.4, 4)]
    elif kieu == 'bon2': bon_nuoc(k, -w * .2, d * .3, z, 1 + q.randint(0, 2), 1.15); bon_nuoc(k, w * .2, d * .55, z, 3 + q.randint(0, 2), 1.15); tum(d * .72, d - t, M['troi'])
    elif kieu == 'gian':       # giàn hoa giấy
        for x in (a + .9, b - .9):
            for y in (d * .18, d * .6): k.hop(x - .12, x + .12, y - .12, y + .12, z, z + 2.3, M['trang'], .05)
        for x in (a + .9, b - .9): k.hop(x - .1, x + .1, d * .12, d * .66, z + 2.15, z + 2.35, M['trang'], .05)
        for i in range(6): y = d * .15 + i * d * .096; k.hop(a + .6, b - .6, y - .1, y + .1, z + 2.25, z + 2.45, M['go'], .05)
        for i in range(7): k.bi(q.uniform(a + 1, b - 1), q.uniform(d * .18, d * .58), z + 2.55, q.uniform(.55, .85), M['do'] if i % 3 else M['la1'], M['hong'] if i % 3 else M['la1s'], rz=.42, n=10, k=6)
        bon_nuoc(k, 0, d * .8, z, 0, 1.05)
    else: tum(d * .3, d * .75, M['trang']); bon_nuoc(k, 0, d * .52, z + 2.6, 2, 1.); k.hop(a + .8, b - .8, d * .1, d * .2, z, z + .45, M['go'], .08)


def tranh(k, loai, a, b, z0, z1, q):
    """Tranh tường gốc trong khung a..b, z0..z1, mặt nhìn -Y ở y = 0."""
    M = MAU; w, h, xc = b - a, z1 - z0, (a + b) / 2; lop = [0]
    def hinh(P, c, moi=True): lop[0] += moi; y = -.09 - .004 * lop[0]; P = [(min(max(x, a), b), y, min(max(z, z0), z1)) for x, z in P]; k.them(P, [(0, -1, 0)] * len(P), [np.arange(len(P))[None]], c)
    def tron_(x, z, r, c, r2=None, n=18): hinh([(x + r * math.cos(i * 2 * pi / n), z + (r2 or r) * math.sin(i * 2 * pi / n)) for i in range(n)], c)
    def song(z, cao, buoc, c, lech=0.):
        lop[0] += 1
        for i in range(12): x0, x1 = a + w * i / 12, a + w * (i + 1) / 12; f = lambda x: z + cao * math.sin((x - a) * buoc + lech); hinh([(x0, z0), (x1, z0), (x1, f(x1)), ((x0 + x1) / 2, f((x0 + x1) / 2)), (x0, f(x0))], c, False)
    k.hop(a - .16, b + .16, -.09, .05, z0 - .16, z1 + .16, M['trang'], .05)
    if loai == 0:            # nắng trên đồi
        hinh([(a, z0), (b, z0), (b, z1), (a, z1)], M['kinh_tren']); tron_(a + w * .72, z0 + h * .66, h * .27, M['kem']); tron_(a + w * .72, z0 + h * .66, h * .2, M['vang'])
        for x, z in ((.18, .8), (.44, .68)): [tron_(a + w * x + dx * h, z0 + h * z, r * h, M['trang'], r * h * .7) for dx, r in ((-.13, .08), (0, .12), (.14, .09))]
        song(z0 + h * .36, h * .1, 5.2 / w, M['la1s'], .6); song(z0 + h * .2, h * .09, 6.6 / w, M['la_dam'], 2.6)
        for i in range(5): x = a + w * (.1 + .19 * i); z = z0 + h * (.12 + .05 * (i % 2)); [tron_(x + .11 * math.cos(j * 1.257), z + .11 * math.sin(j * 1.257), .085, M[('hong', 'trang')[i % 2]], n=8) for j in range(5)]; tron_(x, z, .07, M['vang'], n=8)
    elif loai == 1:          # đàn cá
        hinh([(a, z0), (b, z0), (b, z1), (a, z1)], M['xanh']); song(z0 + h * .3, h * .06, 9 / w, M['troi']); song(z0 + h * .14, h * .05, 11 / w, M['bac_ha'], 2)
        for x, z, r, c in ((.3, .6, .24, 'san_ho'), (.72, .72, .15, 'vang'), (.75, .42, .17, 'hong')):
            x, z, r = a + w * x, z0 + h * z, r * h; hinh([(x + r * 1.1, z), (x + r * 2., z + r * .75), (x + r * 1.75, z), (x + r * 2., z - r * .75)], M[c]); tron_(x, z, r * 1.35, M[c], r * .85); tron_(x + r * .15, z, r * .32, M['trang'], r * .7, 12); tron_(x - r * .7, z + r * .2, r * .24, M['trang'], n=12); tron_(x - r * .75, z + r * .2, r * .13, M['den'], n=10)
        for i in range(7): tron_(a + w * (.1 + .13 * i), z0 + h * (.86 - .11 * (i % 3)), h * .025 * (1 + i % 2), M['bot'], n=9)
    else:                    # diều bay
        hinh([(a, z0), (b, z0), (b, z1), (a, z1)], M['kem']); song(z0 + h * .16, h * .05, 7 / w, M['bac_ha'], 1)
        for x, z, r, c, c2 in ((.22, .6, .27, 'san_ho', 'vang'), (.55, .74, .19, 'troi', 'trang'), (.82, .54, .25, 'tim', 'hong')):
            x, z, r = a + w * x, z0 + h * z, r * h; hinh([(x - r * .8, z), (x, z - r), (x, z + r)], M[c]); hinh([(x, z - r), (x + r * .8, z), (x, z + r)], M[c2])
            for i in range(4): u, v = x + r * .16 * math.sin(i * 1.9), z - r * (1.12 + .2 * i); hinh([(u - r * .13, v), (u, v - .05), (u + r * .13, v), (u, v + .05)], M[c2 if i % 2 else c])


def chan_hong(k, d, m1):
    """Chân tường gạch và dải màu ở hông mọi nhà ống."""
    e = d / 2 - .06; k.hop(-e, e, -.1, .05, -.2, 1.1, hex_('#c98468'), .03); k.hop(-e - .02, e + .02, -.17, .05, 1.06, 1.2, MAU['trang'], .04); k.hop(-e, e, -.12, .05, 4.36, 4.62, m1, .05)


def hong_tret(loai, d=14.):
    """Đồ trang trí tường hông tầng trệt: gạch lẻ, rồi giàn cây leo hoặc tranh tường. Lưới riêng, chỉ đặt ở hông không bị nhà bên che (xem dung).
    Hệ toạ độ: tường ở y = 0 nhìn -Y, x dọc chiều sâu nhà."""
    k, q, M = K(), random.Random(loai * 7 + 3), MAU; e = d / 2 - .06; g2, g3 = hex_('#dda088'), hex_('#b4705a')
    for j in range(3):
        for i in range(int(d / 1.5)):
            if q.random() < .45: x = -e + .3 + i * 1.5 + .75 * (j % 2); x1 = min(x + .62, e - .1); z = .5 + j * .19; k.them([(x, -.112, z), (x1, -.112, z), (x1, -.112, z + .14), (x, -.112, z + .14)], [(0, -1, 0)] * 4, [np.arange(4)[None]], g2 if q.random() < .6 else g3)
    if loai < 3: tranh(k, loai, -d * .33, d * .33, 1.62, 3.98, q); return k
    k.hop(-d * .34, d * .34, -.62, 0, 0, .62, M['trang'], .08)        # bồn và giàn cây leo
    for x in np.linspace(-d * .31, d * .31, 7): k.hop(x - .04, x + .04, -.16, -.06, .5, 4.1, M['go'], .02)
    for z in (1.7, 2.5, 3.3, 4.05): k.hop(-d * .32, d * .32, -.18, -.08, z - .04, z + .04, M['go'], .02)
    for i in range(17):
        u = (i + .5) / 17; x = -d * .31 + d * .62 * u; cao = 1.5 + 2.4 * (.5 + .5 * math.sin(u * 7 + loai)) ; k.bi(x, -.3, .82, .42, M['la1'], M['la1s'], n=7, k=4)
        for j in range(int((cao - .8) / .55)): k.bi(x + q.uniform(-.2, .2), -.2, 1.35 + j * .55, q.uniform(.3, .42), M['la1'], M['la1s'], rz=q.uniform(.3, .42), n=7, k=4)
        if i % 2: k.bi(x, -.52, .95 + q.uniform(.1, max(cao - 1.2, .3)), .13, M['hong' if loai % 2 else 'vang'], n=6, k=4)
    return k


def nha(w, tang, hang, kieu, nmai, d=14., goc=False, hat=0, sat=False):
    """Nhà ống: mặt tiền ở y = 0 nhìn -Y, đáy z = 0. kieu: mỗi tầng một kiểu a..f. goc: có cửa sổ hai bên hông."""
    k, q, M = K(), random.Random(hat), MAU; a, b = -w / 2, w / 2; H1, HT = 4.7, 3.5; H = H1 + HT * tang; tr = M['trang']; m1, m2 = HANG[hang]; m1, m2 = M[m1], M[m2]; rong = w - 1.
    k.hop(a, b, 0, d, -.3, H, THAN, .12)
    k.hop(a - .05, b + .05, -.1, d, -.2, .45, M['xam_dam'], .06)
    # tầng trệt: cửa hàng
    cua = q.choice((-1, 1)); xc = cua * (w / 2 - 1.25)
    if hang == 'GARAGE':
        k.hop(a + .55, b - .55, -.05, .1, .1, 3.35, M['bong_toi'], .03)
        for i in range(3): k.tru((a + 1.1 + .05 * i, -.45, 0), .02 + i * .34, .34 + i * .34, .5, M['den'], .12, 14)
        k.hop(b - 2.2, b - .8, -.75, -.1, 0, 1., M['do'], .08); [k.hop(b - 2.05, b - .95, -.8, -.7, z, z + .08, M['trang'], .02) for z in (.3, .6)]
    else:
        x0, x1 = (a + .6, xc - .75) if cua > 0 else (xc + .75, b - .6); cua_so(k, (x0 + x1) / 2, .95, x1 - x0 - .3, 2.2, doc=1, vien=tr)
        k.hop(x0, x1, -.16, .02, .1, .75, m1, .05); k.hop(xc - .68, xc + .68, -.16, .05, 0, 3.2, tr, .06); k.hop(xc - .5, xc + .5, -.22, .02, .05, 3.0, m1, .05); k.hop(xc - .32, xc + .32, -.26, 0, 1.2, 2.75, M['kinh_duoi'], .04, KINH, M['kinh_tren']); k.bi(xc - .36 * cua, -.3, 1., .09, M['vang'], n=8, k=5)
        if hang in ('FLOWERS', 'GROCERY', 'ICE CREAM'):
            for i in range(3): x = x0 + .5 + i * (x1 - x0 - 1) / 2; k.hop(x - .42, x + .42, -1.1, -.25, 0, .55 + .0 * i, M['go'], .06); [k.bi(x + dx, -.68, .62, .27, M[('hong', 'vang', 'do', 'la1s', 'cam', 'tim')[(i * 2 + j) % 6]], n=9, k=6) for j, dx in enumerate((-.2, .2))]
        elif hang != 'BOOKS':
            x = (x0 + x1) / 2; k.tru((x, -.95, 0), .68, .8, .5, m2 if m2 != tr else M['go'], .04, 14); k.tru((x, -.95, 0), 0, .7, .1, M['xam_dam'], .02, 8); [k.tru((x + dx, -.95, 0), 0, .46, .24, m1, .05, 12) for dx in (-.85, .85)]
    mai_hien(k, a + .2, b - .2, 3.75, 1.65, m1)
    # biển hiệu
    k.hop(a + .12, b - .12, -.42, .05, 3.75, 5.15, tr, .1); k.hop(a + .27, b - .27, -.5, -.2, 3.9, 5.0, m1, .08); chu(k, hang, .72, .62, -.52, 4.45, m2, .06, w - 2.5)
    k.tru((a + 1.02, -.62, 4.55), 0, .25, .95, tr, .06, 22, truc='y')
    with k.tai(a + 1.02, -.86, 4.5, ti=.72, rx=.12): bieu_tuong(k, hang)
    # các tầng
    for t in range(tang):
        z = H1 + HT * t + (.62 if t == 0 else 0); f = kieu[t % len(kieu)]; hh = HT - (.62 if t == 0 else 0); hoa = q.choice(('hong', 'vang', 'do'))
        if t: k.hop(a - .06, b + .06, -.16, .3, z - .14, z + .14, tr, .06)
        if f == 'a': cua_so(k, 0, z + .75, w * .62, hh - 1.35, doc=2); chau_dai(k, -w * .31, w * .31, -.42, z + .42, hoa)
        elif f == 'b':
            k.hop(a + .15, b - .15, -1.25, .1, z - .12, z + .16, tr, .08); cua_so(k, -.0, z + .2, w * .5, hh - .85, doc=1, be=False)
            for x in np.linspace(a + .32, b - .32, int(w / .6)): k.tru((x, -1.1, 0), z + .1, z + .95, .09, tr, .03, 8)
            k.hop(a + .1, b - .1, -1.24, -.96, z + .9, z + 1.1, m1, .07); [k.hop(x - .1, x + .1, -1.2, 0, z + .9, z + 1.1, m1, .06) for x in (a + .2, b - .2)]; k.tru((b - .75, -.6, 0), z + .15, z + .6, .28, M['ngoi'], .05, 10); k.bi(b - .75, -.6, z + 1., .48, M['la1'], M['la1s'], n=10, k=6)
        elif f == 'c': [cua_so(k, x, z + .65, w * .25, hh - 1.05, doc=1, vom=True) for x in (-w * .23, w * .23)]
        elif f == 'd':
            for x in (-w * .23, w * .23):
                cua_so(k, x, z + .75, w * .2, hh - 1.4, doc=0)
                for s in (-1, 1): k.hop(x + s * w * .152 - w * .043, x + s * w * .152 + w * .043, -.26, -.02, z + .65, z + hh - .55, m1, .04)
        elif f == 'e':
            k.hop(a + .7, b - .7, -.06, .05, z + .55, z + hh - .4, M['bong_toi'], .02); n = int((w - 1.4) / .8); g = (w - 1.4) / n; mz = int((hh - .95) / .8); gz = (hh - .95) / mz
            for i in range(n + 1): x = a + .7 + i * g; k.hop(x - .08, x + .08, -.22, 0, z + .47, z + hh - .32, tr, .04)
            for j in range(mz + 1): y = z + .55 + j * gz; k.hop(a + .62, b - .62, -.22, 0, y - .08, y + .08, tr, .04)
            for i in range(n):
                for j in range(mz): k.tru((a + .7 + (i + .5) * g, 0, z + .55 + (j + .5) * gz), -.2, 0, .24, m1 if (i + j) % 2 else tr, .04, 10, truc='y')
        else:
            k.hop(a + .3, b - .3, -.85, .1, z + .1, z + hh - .15, tr, .12); cua_so(k, 0, z + .75, w * .66, hh - 1.45, y=-.85, doc=2, vien=m1, be=False)
        for s in (-1, 1):
            for y in ((d * .2, d * .5, d * .8) if goc else (d * .35, d * .7)):
                with k.tai(s * w / 2, y, 0, rz=s * pi / 2): cua_so(k, 0, z + .8, 1.5, hh - 1.6, doc=1)
    if not goc:
        for s in (-1, 1):
            with k.tai(s * w / 2, d / 2, 0, rz=s * pi / 2): chan_hong(k, d, m1)
    if goc:
        for s in (-1, 1):
            with k.tai(s * w / 2, d * .45, 0, rz=s * pi / 2): cua_so(k, 0, 1., d * .55, 2.1, doc=3); mai_hien(k, -d * .3, d * .3, 3.75, 1.3, m1); k.hop(-d * .3, d * .3, -.3, .05, 3.85, 5., m1, .08); chu(k, hang, .66, 0, -.32, 4.42, m2, .06, d * .55)
    with k.tai(0, d, 0, rz=pi):
        for t in range(tang): cua_so(k, 0, H1 + HT * t + .9, 1.8, 1.7, doc=1)
    mai(k, w, d, H, nmai, q); return k


def nha_xa(k, w, d, tang, than, nmai, q, hong=0):
    """Nhà đơn giản cho khu xa: khối, dải cửa sổ, mái."""
    H = 3.6 * tang + .8; k.hop(-w / 2, w / 2, 0, d, -.3, H, than, .1); tr = MAU['trang']; c = q.choice(NHAN)
    k.hop(-w / 2 + .3, w / 2 - .3, -1.1, .05, 2.9, 3.3, c, .08); k.hop(-w / 2 + .6, w / 2 - .6, -.08, .1, .3, 2.7, MAU['kinh_duoi'], .02, KINH)
    for t in range(1, tang):
        z = 3.6 * t + .9; k.hop(-w * .34, w * .34, -.18, .1, z - .15, z + 1.95, tr, .05); k.hop(-w * .3, w * .3, -.22, .1, z, z + 1.8, MAU['kinh_duoi'], .02, KINH, MAU['kinh_tren'])
        if hong:             # căn đầu dãy có cửa sổ bên hông
            for y in (d * .25, d * .6): k.hop(*sorted((hong * w / 2 - hong * .1, hong * w / 2 + hong * .16)), y - .85, y + .85, z - .1, z + 1.7, tr, .05); k.hop(*sorted((hong * w / 2, hong * w / 2 + hong * .2)), y - .7, y + .7, z + .05, z + 1.55, MAU['kinh_duoi'], .02, KINH, MAU['kinh_tren'])
        if t % 2: k.hop(-w * .42, w * .42, -.7, .05, z - .75, z - .2, c if q.random() < .4 else tr, .07)
    mai(k, w, d, H, nmai, q, True)


NMAI = ('ngoi_do', 'bon', 'vuon', 'san', 'pin', 'ngoi_xanh', 'bon2', 'ho', 'gian', 'tum', 'ngoi_la')


def khoi_nha(hat, dai=64.):
    """Một ô phố: hai dãy nhà đâu lưng, mặt quay ra ±X."""
    k, q = K(), random.Random(hat); q_mai = list(NMAI) * 3; q.shuffle(q_mai)
    for s in (-1, 1):
        y = -dai / 2; cuoi = None
        while y < dai / 2 - 5:
            w = q.uniform(5.4, 9.); w = dai / 2 - y if dai / 2 - y - w < 5.4 else w; w = min(w, 11)
            than = q.choice([t for t in TUONG if t != cuoi]); cuoi = than
            with k.tai(s * 16.2, y + w / 2, 0, rz=s * pi / 2): nha_xa(k, w - .1, q.uniform(11.5, 14.5), q.choice((2, 3, 3, 4, 4, 5)), than, q_mai.pop(), q, (-s if y == -dai / 2 else s if y + w > dai / 2 - 5 else 0))
            y += w
    for i in range(5): k.bi(q.uniform(-.6, .6), -26 + i * 12.5, 1.8, 1.7, MAU['la1'], MAU['la1s'], n=9, k=6)
    return k


# ───────────────────────── khu tháp ─────────────────────────
def thap(loai, hat):
    """Tháp kính tâm ở gốc, chân đế 24 x 24, mặt -Y có sảnh."""
    k, q, M = K(), random.Random(hat), MAU; tr = M['trang']; g1, g2 = [('#1E78C8', '#9BE4FF'), ('#12958F', '#9CF5DC'), ('#4B62D8', '#B8D2FF'), ('#E0705A', '#FFD9A8'), ('#1590B8', '#A8F2F0'), ('#7C5BD0', '#E3C8FF')][loai % 6]; g1, g2 = hex_(g1), hex_(g2)
    k.hop(-12, 12, -12, 12, -.3, 6, tr, .5); k.hop(-10.5, 10.5, -12.15, -11.8, .6, 4.9, M['kinh_duoi'], .05, KINH, M['kinh_tren'])
    for s in (-1, 1): k.hop(s * 12 - .15, s * 12 + .15, -10.5, 10.5, .6, 4.9, M['kinh_duoi'], .05, KINH, M['kinh_tren']); k.hop(-10.5, 10.5, 11.85, 12.15, .6, 4.9, M['kinh_duoi'], .05, KINH, M['kinh_tren'])
    for x in np.arange(-9, 9.1, 3): k.hop(x - .18, x + .18, -12.3, -11.9, .3, 5.1, tr, .06)
    k.hop(-4.2, 4.2, -14.6, -11.8, 4.2, 4.8, q.choice(NHAN), .2); [k.tru((x, -14.1, 0), -.2, 4.3, .22, tr, .04, 10) for x in (-3.6, 3.6)]
    for x in (-9.5, 9.5): k.hop(x - 1.6, x + 1.6, -10.5, -7.6, 5.9, 6.5, M['ngoi'], .1); k.bi(x, -9, 7.4, 1.6, M['la1'], M['la1s'], rz=1.2)
    f = 4.

    def bang_hop(w, d, z0, z1, buoc=f, vay=3.2, cx=0, cy=0):
        n = max(1, int(round((z1 - z0) / 24)))      # chuyển màu theo cụm tầng
        for i in range(n):
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n; m = lambda t: tuple(u + (v - u) * t for u, v in zip(g1, g2)); k.hop(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, a - .02, b, m(.75 * i / n), .02, KINH, m(.25 + .75 * (i + 1) / n))
        for z in np.arange(z0 + buoc, z1 - .5, buoc): k.hop(cx - w / 2 - .16, cx + w / 2 + .16, cy - d / 2 - .16, cy + d / 2 + .16, z - .22, z + .22, tr, .1)
        if vay:
            for x in np.linspace(-w / 2, w / 2, int(w / vay) + 1): [k.hop(cx + x - .14, cx + x + .14, cy + s * d / 2 - .28, cy + s * d / 2 + .28, z0, z1 + .1, tr, .08) for s in (-1, 1)]
            for y in np.linspace(-d / 2, d / 2, int(d / vay) + 1): [k.hop(cx + s * w / 2 - .28, cx + s * w / 2 + .28, cy + y - .14, cy + y + .14, z0, z1 + .1, tr, .08) for s in (-1, 1)]
        k.hop(cx - w / 2 - .4, cx + w / 2 + .4, cy - d / 2 - .4, cy + d / 2 + .4, z1, z1 + .9, tr, .2)
    if loai == 0:            # giật cấp, vườn trên từng bậc
        for w, z0, z1 in ((19, 6, 34), (14.5, 34.9, 62), (10, 62.9, 86)): bang_hop(w, w, z0, z1, 8)
        for w, z in ((8.4, 34.9), (6.2, 62.9)): [k.bi(sx * w, sy * w, z + .8, 1.2, M['la1'], M['la1s'], n=9, k=6) for sx in (-1, 1) for sy in (-1, 1)]
        k.tru((0, 0, 0), 86.5, 100, .5, tr, n=10, r1=.12)
    elif loai == 1:          # tháp tròn
        H = 78; z = np.linspace(H, 6, 10); m = np.interp(z, (6, H), (0, 1))
        k.tien([(9.5, a, 1, 0) for a in z], g1, 32, KINH, g2)
        for a in np.arange(12, H, 6): k.tru((0, 0, 0), a - .35, a + .35, 9.85, tr, .2, 32)
        k.tru((0, 0, 0), H, H + 1.2, 10.4, tr, .4, 32); k.tru((0, 0, 0), H + 1.1, H + 1.3, 8.8, M['la_dam'], .05, 32); k.tru((0, 0, 0), H + 1.2, H + 1.4, 7, tr, .05, 32); k.tru((0, 0, 0), H + 1.25, H + 1.5, 6.2, M['la_dam'], .05, 32); [k.hop(x0, x1, y0, y1, H + 1.4, H + 1.6, tr, .05) for x0, x1, y0, y1 in ((-2.6, -1.5, -3, 3), (1.5, 2.6, -3, 3), (-2, 2, -.5, .5))]
    elif loai == 2:          # tháp xoắn
        H, n = 96, 24
        for i in range(n):
            z = 6 + i * (H - 6) / n; dz = (H - 6) / n; w = 17 - 5 * i / n; t = i / n
            with k.tai(0, 0, 0, rz=i * math.radians(3.6)): k.hop(-w / 2, w / 2, -w / 2, w / 2, z - .1, z + dz, tuple(u + (v - u) * t for u, v in zip(g1, g2)), .5, KINH, tuple(u + (v - u) * min(1, t + .25) for u, v in zip(g1, g2))); k.hop(-w / 2 - .4, w / 2 + .4, -w / 2 - .4, w / 2 + .4, z + dz - .7, z + dz, tr, .25)
        k.tru((0, 0, 0), H, H + 4, 4, M['vang'], .3, 20, r1=2.6); k.bi(0, 0, H + 6, 2.6, M['vang'])
    elif loai == 3:          # hai khối ghép, cầu vườn ở giữa
        bang_hop(9, 19, 6, 58, 4, 0, -5.6); bang_hop(9, 19, 6, 44, 4, 0, 5.6); k.hop(-1.6, 1.6, -4, 4, 22, 27, M['vang'], .3); k.hop(-1.6, 1.6, -4, 4, 36, 41, M['vang'], .3); bon_nuoc(k, -5.6, 0, 58.8, 3, 2.); k.hop(2.4, 8.8, -7, 7, 44.8, 45.3, M['nuoc'], .1, KINH)
    elif loai == 4:          # khung ô lớn màu
        H = 52; bang_hop(20, 20, 6, H, 5.1, 0)
        for x in np.linspace(-10, 10, 5):
            for s in (-1, 1): k.hop(x - .4, x + .4, s * 10 - .7, s * 10 + .7, 6, H + .8, tr, .2); k.hop(s * 10 - .7, s * 10 + .7, x - .4, x + .4, 6, H + .8, tr, .2)
        [k.hop(-8 + i * 5.6, -3.2 + i * 5.6, -7, 7, H + .8, H + 1.4, M['co'], .1) for i in range(3)]; [k.bi(-5.6 + i * 5.6, -4 + 4 * i, H + 2.3, 1.7, M['la1'], M['la1s'], n=10, k=6) for i in range(3)]
    else:                    # đỉnh vát
        bang_hop(16, 16, 6, 68, 6.2, 4); V = [(-8, -8, 68.9), (8, -8, 68.9), (8, 8, 68.9), (-8, 8, 68.9), (8, 8, 82), (-8, 8, 82)]
        for f_ in ((0, 1, 4, 5), (1, 2, 4), (3, 0, 5), (2, 3, 5, 4)):
            p = np.array([V[i] for i in f_], float); n = np.cross(p[1] - p[0], p[2] - p[0]); k.them(p, [n / np.linalg.norm(n)] * len(p), [np.arange(len(p))[None]], g1, KINH, g2)
        k.ong([(-8, -8, 69), (-8, 8, 82.1), (8, 8, 82.1), (8, -8, 69)], .4, tr, 8)
    return k


def nha_van_phong(hat):
    """Khối nhà tầm trung 24 x 24 lấp khu bên kia sông."""
    k, q, M = K(), random.Random(hat), MAU; H = q.choice((19, 24, 29, 34)); d = q.choice((20, 23)); than = q.choice(TUONG); k.hop(-11.5, 11.5, -d / 2, d / 2, -.3, H, than, .3)
    for z in np.arange(1.2, H - 2, 4.6):
        k.hop(-10.6, 10.6, -d / 2 - .1, d / 2 + .1, z, z + 2.7, M['kinh_duoi'], .03, KINH, M['kinh_tren']); k.hop(-11.6, 11.6, -d / 2 + .9, d / 2 - .9, z, z + 2.7, M['kinh_duoi'], .03, KINH, M['kinh_tren'])
        for x in (-5.3, 0, 5.3): k.hop(x - .35, x + .35, -d / 2 - .25, d / 2 + .25, z - .1, z + 2.8, than, .08)
        for y in (-d / 5, d / 5): k.hop(-11.75, 11.75, y - .35, y + .35, z - .1, z + 2.8, than, .08)
    k.hop(-11.8, 11.8, -d / 2 - .3, d / 2 + .3, H - .6, H + .5, M['trang'], .2); k.hop(-10.8, 10.8, -d / 2 + .8, d / 2 - .8, H + .3, H + .62, M[q.choice(('co', 'ngoi', 'xam', 'bac_ha', 'kem'))], .05)
    c = q.randint(0, 3)
    if c == 0: [k.bi(q.uniform(-8, 8), q.uniform(-7, 7), H + 1.5, 1.6, M['la1'], M['la1s'], n=10, k=6) for _ in range(6)]
    elif c == 1: k.hop(-5, 5, -4, 4, H + .5, H + 4, M['trang'], .2); bon_nuoc(k, -7.5, 5, H + .6, 1, 1.4); bon_nuoc(k, 7.5, -5, H + .6, 0, 1.4)
    elif c == 2: k.hop(-7, 7, -4, 4, H + .5, H + .9, M['trang'], .15); k.hop(-6.3, 6.3, -3.3, 3.3, H + .6, H + .98, M['nuoc'], .05, KINH); [k.tru((x, 6.5, 0), H + .6, H + 3.4, 1.7, M['do' if x else 'vang'], .02, 10, r1=.05) for x in (-6, 0, 6)]
    else:
        for i in range(4): k.hop(-8, 8, -7 + i * 3.8, -4.4 + i * 3.8, H + .5, H + 1.3, M['xanh_dam'], .1, KINH)
    return k


# ───────────────────────── đồ phố ─────────────────────────
def cot_den():
    """Cột đèn; cần đèn vươn về -Y nhưng không ra tới làn chạy."""
    k, M = K(), MAU; k.tru((0, 0, 0), -.2, .7, .3, M['xanh_dam'], .08, 12, r1=.24); k.ong([(0, 0, .5), (0, 0, 5.4), (0, -.12, 6.1), (0, -.5, 6.6), (0, -1.1, 6.75)], .12, M['xanh_dam'], 10)
    k.tru((0, -1.1, 0), 6.45, 6.85, .5, M['xanh_dam'], .08, 14, r1=.22); k.bi(0, -1.1, 6.45, .36, M['kem'], M['trang'], n=12, k=7); k.tru((0, 0, 0), 3.9, 4.05, .2, M['vang'], .04, 12); return k


def den_giao_thong(bat):
    k, M = K(), MAU; k.tru((0, 0, 0), -.2, .5, .32, M['xam_dam'], .08, 12); k.tru((0, 0, 0), .3, 3.9, .13, M['xam_dam'], n=10); k.hop(-.45, .45, -.32, .3, 3.3, 5.7, M['vang'], .16)
    for i, c in enumerate(('do', 'vang', 'la_dam')): z = 5.25 - i * .74; k.tru((0, -.3, z), -.12, .05, .33, M['den'], .04, 16, truc='y'); k.tru((0, -.38, z), -.08, 0, .26, M[c] if i == bat else tuple(v * .25 for v in M[c]), .05, 16, truc='y')
    return k


def bon_hoa(hoa='hong'):
    k, M = K(), MAU; k.hop(-1.5, 1.5, -.55, .55, -.05, .5, M['trang'], .12)
    for i in range(5): k.bi(-1.15 + i * .575, .06 * (-1) ** i, .66, .42, M['la1'], M['la1s'], n=10, k=6); k.bi(-1.15 + i * .575, -.25 + .3 * (i % 2), .98, .2, M[hoa], n=8, k=5)
    return k


def ghe():
    k, M = K(), MAU; [k.hop(x - .12, x + .12, -.35, .35, -.05, .5, M['xam_dam'], .05) for x in (-.9, .9)]; [k.hop(-1.25, 1.25, y - .13, y + .13, .48, .6, M['cam'], .05) for y in (-.28, .02)]; [k.hop(-1.25, 1.25, .28, .4, z, z + .24, M['cam'], .05) for z in (.72, 1.02)]; [k.hop(x - .08, x + .08, .3, .42, .3, 1.25, M['xam_dam'], .04) for x in (-.9, .9)]; return k


def xe_do(loai):
    """Xe đỗ khối tròn, đầu về -Y, thân lấy màu vật thể."""
    k, M = K(), MAU
    if loai == 0: k.hop(-.95, .95, -2, 2, .38, 1.15, THAN, .28); k.hop(-.82, .82, -.95, 1.6, 1.0, 1.85, M['kinh_duoi'], .3, KINH, M['kinh_tren']); k.hop(-.78, .78, -.65, 1.35, 1.72, 1.98, THAN, .12); zb = 1.05
    else: k.hop(-1.05, 1.05, -2.3, 2.4, .45, 2.35, THAN, .3); k.hop(-.95, .95, -2.36, -1.8, 1.3, 2.05, M['kinh_duoi'], .1, KINH, M['kinh_tren']); k.hop(-1.09, 1.09, -1.5, 2., 1.35, 2., M['kinh_duoi'], .08, KINH, M['kinh_tren']); k.hop(-1.08, 1.08, -2.34, 2.43, .85, 1.1, M['trang'], .08); zb = 1.45
    for x in (-.92, .92):
        for y in (-1.25, 1.3): k.tru((x, y, .4), -.15, .15, .4, M['den'], .08, 14, truc='x'); k.tru((x, y, .4), -.18, .18, .2, M['trang'], .03, 12, truc='x')
    for x in (-.62, .62): k.tru((x, -zb - 1 if loai == 0 else -2.33, .82 if loai == 0 else .72), -.05, .05, .17, M['kem'], .03, 12, truc='y')
    return k


def xe_tai():
    """Xe tải nhỏ khối tròn, đầu về -Y; thùng trắng, đầu xe lấy màu vật thể."""
    k, M = K(), MAU; k.hop(-1.05, 1.05, -2.6, -1., .45, 2.15, THAN, .3); k.hop(-.9, .9, -2.68, -2.1, 1.3, 1.95, M['kinh_duoi'], .12, KINH, M['kinh_tren']); k.hop(-1.09, 1.09, -2.2, -1.35, 1.35, 1.92, M['kinh_duoi'], .06, KINH, M['kinh_tren'])
    k.hop(-1., 1., -1.1, 2.7, .5, .8, M['xam_dam'], .06); k.hop(-1.18, 1.18, -.9, 2.8, .8, 2.9, M['trang'], .12)
    for z in (1.35, 2.25): k.hop(-1.21, 1.21, -.93, 2.83, z, z + .16, THAN, .04)
    for x in (-.95, .95):
        for y in (-1.75, 1.75): k.tru((x, y, .42), -.16, .16, .42, M['den'], .08, 14, truc='x'); k.tru((x, y, .42), -.19, .19, .2, M['trang'], .03, 12, truc='x')
    for x in (-.65, .65): k.tru((x, -2.62, .8), -.05, .05, .16, M['kem'], .03, 12, truc='y'); k.hop(x - .15, x + .15, 2.68, 2.75, .56, .72, M['do'], .02)
    return k


def nguoi(i):
    """Dân phố khối tròn cao 1,1 đến 1,7 m, nhìn -Y, áo lấy màu vật thể. Sáu dáng: bà nón lá, chú bán hàng, cô xách túi, bé cầm bóng, ông chống gậy, anh giao hàng."""
    k, M = K(), MAU; da = hex_(('#f2bd95', '#e2a478', '#f7caa6', '#f4c098', '#eab48e', '#dc9c70')[i]); quan = [M[c] for c in ('den', 'xanh_dam', 'trang', 'xanh', 'nau', 'xam_dam')][i]; toc = [M['den'], hex_('#3a2a26'), hex_('#5b3524'), hex_('#2f2622'), hex_('#eef0f4'), M['den']][i]; ti = (1., 1.06, 1.02, .72, .97, 1.08)[i]
    with k.tai(ti=ti):
        for s in (-1, 1):
            if i != 2: k.ong([(s * .13, 0, .05), (s * .13, 0, .72)], (.115, .14), quan, 6)
            else: k.ong([(s * .1, 0, .05), (s * .1, 0, .6)], .06, da, 6)
            k.bi(s * .13, -.05, .07, .13, M['trang'] if i in (2, 3) else M['nau_dam'], rz=.08, n=7, k=4)
        if i == 2: k.tien([(.13, 1.2, .5, .6), (.2, 1.02, 1, .1), (.19, .85, 1, .1), (.36, .42, 1, .3), (.3, .4, 0, -1)], THAN, 11)
        else: k.tien([(1e-3, 1.24, 0, 1), (.15, 1.21, .6, .8), (.235, 1.05, 1, .2), (.27, .8, 1, 0), (.245, .62, 1, -.3), (.1, .56, 0, -1)], THAN, 10)
        z = 1.46; k.bi(0, 0, z, .25, da, n=11, k=7, rz=.26); k.bi(0, -.25, z - .035, .036, tuple(v * .9 for v in da), n=5, k=3)
        def ap(x, h, ra): y = -.25 * math.sqrt(max(0, 1 - (x / .25) ** 2 - (h / .26) ** 2)); n_ = np.array([x / .0625, y / .0625, h / .0676]); n_ /= np.linalg.norm(n_); return np.array([x, y, z + h]) + n_ * ra, n_
        def dia(x, h, rx, rh, c, ra, n=10):      # miếng tròn dán ôm mặt: mắt, má
            q = [ap(x, h, ra + .006), *(ap(x + rx * math.cos(j * 2 * pi / n), h + rh * math.sin(j * 2 * pi / n), ra) for j in range(n))]; k.them([v for v, _ in q], [v for _, v in q], [np.array([(0, j + 1, (j + 1) % n + 1) for j in range(n)])], c)
        for s in (-1, 1): dia(s * .088, .038, .036, .05, M['den'], .010); dia(s * .088 + .011, .058, .013, .015, M['trang'], .019, 6); dia(s * .152, -.045, .038, .026, M['hong'], .008, 8)
        q = [ap(u * .075, -.105 + .034 * u * u + e * .0125 * (1.15 - u * u), .011) for u in np.linspace(-1, 1, 8) for e in (-1, 1)]; k.them([v for v, _ in q], [v for _, v in q], [np.array([(j * 2, j * 2 + 2, j * 2 + 3, j * 2 + 1) for j in range(7)])], hex_('#a8453f'))      # miệng cười
        if i != 0: k.tien([(1e-3, z + .3, 0, 1), (.17, z + .25, .7, .7), (.27, z + .1, 1, .1), (.265, z + .06, 1, -.2)] if i != 3 else [(1e-3, z + .29, 0, 1), (.2, z + .22, .7, .7), (.272, z + .1, 1, .1)], toc, 10); k.bi(0, .09, z + .02, .235, toc, n=8, k=5, rz=.24)
        tay = lambda s, P: (k.ong([(s * .2, 0, 1.12), *P], (.085, .075, .06), THAN, 5), k.bi(*P[-1], .075, da, n=5, k=4))
        if i == 0:           # nón lá, giỏ rau
            k.tien([(1e-3, z + .42, .5, 1), (.46, z + .1, .5, 1), (.44, z + .07, 0, -1), (.05, z + .3, 0, -1)], hex_('#e9cf94'), 16, mau2=hex_('#fbeec6')); tay(-1, [(-.36, -.06, .93), (-.34, -.24, .76)]); tay(1, [(.36, -.03, .92), (.36, -.12, .72)])
            k.tru((-.34, -.27, 0), .44, .64, .15, M['go'], .03, 10, r1=.2); [k.bi(-.34 + .09 * math.cos(j * 2.1), -.27 + .09 * math.sin(j * 2.1), .68, .09, M[c], n=7, k=5) for j, c in enumerate(('la1s', 'do', 'la_dam'))]; k.ong([(-.52, -.27, .62), (-.34, -.27, .86), (-.16, -.27, .62)], .018, M['nau'], 5)
        elif i == 1:         # tạp dề, giơ tay chào
            k.them([(math.sin(a) * r_, -math.cos(a) * r_, h) for h, r in ((1.08, .218), (.94, .262), (.80, .278), (.66, .262), (.56, .225)) for a in np.linspace(-1, 1, 7) * (.62 if h > 1 else .95) for r_ in [r + (.018 if abs(a) < .6 else .010)]], [(math.sin(a), -math.cos(a), 0) for _ in range(5) for a in np.linspace(-.95, .95, 7)], [np.array([(i_ * 7 + j, i_ * 7 + 7 + j, i_ * 7 + 8 + j, i_ * 7 + 1 + j) for i_ in range(4) for j in range(6)])], M['trang'])      # tạp dề mỏng ôm bụng
            k.hop(-.1, .1, -.302, -.285, .66, .76, M['bac_ha'], .008); tay(1, [(.42, -.04, 1.26), (.44, -.08, 1.56)]); tay(-1, [(-.36, -.02, .92), (-.3, -.16, .78)])
        elif i == 2:         # tóc dài, túi xách
            k.bi(0, .16, z - .16, .17, toc, n=10, k=7, rz=.3); k.bi(.2, .1, z + .2, .07, M['vang'], n=7, k=5); tay(-1, [(-.33, -.03, .92), (-.35, -.1, .72)]); tay(1, [(.33, -.08, .95), (.2, -.26, .92)]); k.hop(-.47, -.23, -.17, -.03, .38, .62, M['vang'], .05); k.ong([(-.43, -.1, .6), (-.35, -.1, .74), (-.27, -.1, .6)], .015, M['nau'], 5)
        elif i == 3:         # mũ lưỡi trai, bóng bay
            k.hop(-.17, .17, -.43, -.16, z + .1, z + .14, M['do'], .02); k.tien([(1e-3, z + .33, 0, 1), (.2, z + .25, .7, .7), (.285, z + .1, 1, 0)], M['do'], 12); tay(1, [(.38, -.06, 1.24), (.4, -.12, 1.5)]); tay(-1, [(-.36, 0, .94), (-.36, -.08, .76)]); k.ong([(.4, -.12, 1.5), (.46, -.1, 2.1), (.42, -.1, 2.62)], .01, M['trang'], 4); k.bi(.42, -.1, 2.95, .3, M['san_ho'], M['hong'], rz=.35, n=12, k=8); k.hop(-.18, .18, .16, .36, .72, 1.12, M['xanh'], .07)
        elif i == 4:         # râu trắng, gậy
            k.bi(0, -.19, z - .14, .1, toc, n=8, k=5, rz=.09); tay(1, [(.36, -.1, .95), (.36, -.27, .86)]); tay(-1, [(-.34, 0, .9), (-.33, -.03, .72)]); k.ong([(.36, -.3, .0), (.36, -.3, .88), (.36, -.24, .95), (.36, -.14, .93)], .028, M['nau'], 6)
        else:                # mũ bảo hiểm, thùng hàng sau lưng
            k.tien([(1e-3, z + .34, 0, 1), (.2, z + .28, .7, .7), (.295, z + .1, 1, 0), (.3, z, 1, 0)], M['vang'], 13); k.hop(-.28, .28, .2, .68, .72, 1.28, M['la_dam'], .06); k.hop(-.29, .29, .19, .69, .96, 1.04, M['trang'], .02); tay(1, [(.37, -.06, .96), (.24, -.27, .98)]); tay(-1, [(-.37, -.06, .96), (-.22, -.27, .98)]); k.hop(-.1, .1, -.31, -.24, .94, 1.12, M['den'], .015)
    return k


def thuyen():
    k, M = K(), MAU; u = np.linspace(-1, 1, 11); rg = 1.7 * (1 - np.abs(u) ** 2.6) + .04; tim = np.c_[0 * u, u * 5.5, .28 * u ** 4 * 3]; V, N = [], []
    for i in range(11): V += [(-rg[i], tim[i, 1], .95 + tim[i, 2]), (-rg[i] * .6, tim[i, 1] * .93, -.4), (rg[i] * .6, tim[i, 1] * .93, -.4), (rg[i], tim[i, 1], .95 + tim[i, 2])]; N += [(-1, u[i], .2), (-.8, u[i], -.6), (.8, u[i], -.6), (1, u[i], .2)]
    F = [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(10) for j in range(3)]; k.them(V, N, [np.array(F)[:, ::-1]], THAN); k.them([v for i in range(11) for v in ((-rg[i], tim[i, 1], .9 + tim[i, 2]), (rg[i], tim[i, 1], .9 + tim[i, 2]))], [(0, 0, 1)] * 22, [np.array([(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(10)])], M['go'])
    for s in (-1, 1): k.ong(np.c_[s * rg, tim[:, 1], .97 + tim[:, 2]], .13, M['trang'], 8)
    k.hop(-1.1, 1.1, -1.2, 2.6, .85, 2.5, M['trang'], .15); k.hop(-1.15, 1.15, -.7, 2.1, 1.45, 2.1, M['kinh_duoi'], .04, KINH, M['kinh_tren']); k.hop(-1.4, 1.4, -1.6, 3, 2.45, 2.7, M['do'], .1); return k


def dai_phun():
    """Đài phun nước hoa sen ba tầng, bán kính 9."""
    k, M = K(), MAU; tr = M['trang']

    def tia(q, r0, r1):
        """Một tia nước thuôn dần, vân sáng tối xen nhau dọc tia; ô vật liệu riêng để máy vẽ cho vân chạy."""
        t = np.linspace(0, len(q) - 1, 25); q = np.stack([np.interp(t, np.arange(len(q)), x) for x in np.asarray(q, float).T], 1); n = 8; k.ong(q, np.linspace(r0, r1, 25) * (1 + .13 * np.sin(np.arange(25) * 2.1)), M['bot'], n, TIA_)
        v = np.repeat((np.arange(25) % 3 == 1)[:, None], n, 1).ravel(); k.C[-1][v, :3] = np.array(M['bot']) * .62 + np.array(M['nuoc']) * .38

    def be(r, z, cao, day=.55): k.tien([(r - day, z + cao - .25, -1, 0), (r - day, z + cao, 0, 1), (r - .12, z + cao, 0, 1), (r, z + cao - .12, 1, 0), (r, z, 1, 0)], tr, 40); k.tru((0, 0, 0), z, z + cao - .22, r - day + .05, M['nuoc'], .01, 40, m=NUOC_)
    k.tru((0, 0, 0), -.1, .3, 10.4, M['da'], .1, 40); be(9, .2, 1.1, .7); k.tru((0, 0, 0), .3, 3., 1.5, tr, .2, 24, r1=1.); k.tien([(4.2, 3.35, 0, 1), (4.45, 3.35, 0, 1), (4.5, 3.2, 1, 0), (3.2, 2.5, .6, -.8), (1, 2.2, .3, -1)], tr, 36); k.tru((0, 0, 0), 2.8, 3.2, 4.22, M['nuoc'], .01, 36, m=NUOC_); k.tru((0, 0, 0), 3., 5., .8, tr, .1, 20, r1=.6)
    for vong, (n, r, z, g, s, c) in enumerate(((10, 1.35, 5.3, 1.05, 1.55, 'hong'), (8, .85, 5.6, .6, 1.5, 'trang'), (6, .4, 5.9, .25, 1.3, 'hong'))):       # hoa sen
        for i in range(n):
            with k.tai(0, 0, 0, rz=i * 2 * pi / n + vong * .3):
                with k.tai(r, 0, z, ry=g): k.tien([(1e-3, s, .2, 1), (.28, s * .75, 1, .5), (.5, s * .3, 1, 0), (.42, -.1, 1, -.4), (1e-3, -.5, 0, -1)], M['hong'] if c == 'trang' else tuple(v * .85 for v in M['hong']), 10, mau2=M['trang'] if c == 'trang' else M['hong'])
    k.tru((0, 0, 0), 4.9, 6.1, .5, M['vang'], .15, 14, r1=.7)
    for i in range(12):      # tia nước
        a = i * pi / 6; u = np.linspace(0, 1, 9); r = 7.4 - 3.6 * u if i % 2 else 7.4 - 5.2 * u * .55; z = 1.05 + 4 * (4.4 if i % 2 else 2.4) * u * (1 - u) * (1.25 - .25 * u); z[-1] = 1.05 if i % 2 == 0 else 1.05
        if i % 2: r = 7.4 - 2.4 * u
        tia(np.c_[r * math.cos(a), r * math.sin(a), z], .16, .05)
        for j in range(5): e = .46 + .1 * j; q_ = 7.4 - 2.4 * e if i % 2 else 7.4 - 2.86 * e; k.bi(q_ * math.cos(a) + .12 * math.sin(j * 9 + i), q_ * math.sin(a) + .12 * math.cos(j * 7 + i), 1.05 + 4 * (4.4 if i % 2 else 2.4) * e * (1 - e) * (1.25 - .25 * e) + .1 + .08 * (j % 2), .05 + .02 * (j % 3), M['bot'], n=6, k=4)
        k.bi(7.4 * math.cos(a), 7.4 * math.sin(a), 1.1, .42, M['bot'], rz=.22, n=9, k=5); k.bi(r[-1] * math.cos(a), r[-1] * math.sin(a), 1.1, .5, M['bot'], rz=.2, n=9, k=5)
    for i in range(8):       # rèm nước từ bát trên
        a = i * pi / 4; u = np.linspace(0, 1, 6); r = 4.35 + 1.1 * u; tia(np.c_[r * math.cos(a), r * math.sin(a), 3.3 - 2.25 * u ** 2], .16, .07); k.bi(5.45 * math.cos(a), 5.45 * math.sin(a), 1.1, .5, M['bot'], rz=.22, n=9, k=5)
    return k


def may(hat):
    k, q = K(), random.Random(hat); n = q.randint(5, 7)
    for i in range(n): x = (i - (n - 1) / 2) * 13; r = (17 - 1.9 * abs(i - (n - 1) / 2) * 1.6) * q.uniform(.85, 1.1); k.bi(x, q.uniform(-6, 6), 0, max(r, 7), MAU['trang'], (1, 1, 1), rz=max(r, 7) * .8, n=18, k=11, day=-3., m=MAY_)
    return k


# ───────────────────────── mặt bằng: trường khoảng cách ─────────────────────────
class MatBang:
    """Trường khoảng cách tới lòng đường trên lưới 2 m. Mép vỉa, bó vỉa và chỗ đặt nhà đều lấy từ đây."""
    O = 2.

    def __init__(s):
        s.bang = {}      # bản list của các trường, dùng khi đã tính xong
        x0, x1, y0, y1 = _X.min() - 300, _X.max() + 280, _Y.min() - 220, _Y.max() + 150
        s.x = np.arange(x0 // 2 * 2, x1, s.O); s.y = np.arange(y0 // 2 * 2, y1, s.O); s.x0, s.y0, s.nx, s.ny = float(s.x[0]), float(s.y[0]), len(s.x) - 1.001, len(s.y) - 1.001; s.X, s.Y = np.meshgrid(s.x, s.y); X, Y = s.X, s.Y
        i = np.arange(0, len(_S), 16); px, py, ph, ps = _X[i], _Y[i], _H[i], _S[i]; d2 = np.full(X.shape, 1e12); J = np.zeros(X.shape, 'i')
        for a in range(0, len(i)): d = (X - px[a]) ** 2 + (Y - py[a]) ** 2; w = d < d2; d2[w] = d[w]; J[w] = a
        # tinh chỉnh theo tiếp tuyến tại mẫu gần nhất
        dx, dy = X - px[J], Y - py[J]; doc = dx * np.sin(ph[J]) - dy * np.cos(ph[J]); s.s = np.clip(ps[J] + doc, _S[0], _S[-1])
        h = np.interp(s.s, _S, _H); qx, qy = X - np.interp(s.s, _S, _X), Y - np.interp(s.s, _S, _Y); s.t = qx * np.cos(h) + qy * np.sin(h); s.tim = np.sqrt(d2)
        s.bo, s.ben = bo(X, Y); r = np.hypot(X - TAM.x, Y - TAM.y); s.r = r
        ngoai = np.maximum(0, np.maximum(-96 - s.s, s.s - 715)) + np.where((s.s <= _S[0] + 1) | (s.s >= _S[-1] - 1), 99, 0)
        chinh = np.abs(s.t) - 6 + ngoai; dl = np.maximum(np.abs(s.t - 17) - 5, np.maximum(168 - s.s, s.s - 300)); dl = np.where(np.abs(s.t) < 40, dl, 99)
        vong = np.abs(r - BK_QT) - 6; s.duong_phu = []
        s.thanh_pho = 235 - s.tim     # dương trong phạm vi thành phố
        s.V = np.full(X.shape, 99.); s.NG = np.full(X.shape, 99.)
        s._luoi(); ven = np.abs(s.bo - 16) - 4.5; ven = np.where(s.thanh_pho > 6, ven, 99)
        def sm(a, b, k=5.): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
        phu = sm(sm(s.V, s.NG), ven); phu = np.where(s.bo < 11.4, np.maximum(phu, 11.5 - s.bo), phu)
        s.duong = sm(np.minimum(chinh, dl), phu); s.duong = np.where(r < 60, np.minimum(s.duong, vong), s.duong); s.duong = np.where(r < 32.5, np.maximum(s.duong, vong), s.duong)
        # đầu cầu: chừa đúng lòng đường tới mố
        gan = (np.abs(s.t) < 14) & (s.bo < 12) & (np.abs(s.s - 456) < 70); s.duong = np.where(gan, np.minimum(s.duong, chinh), s.duong)
        s.chiem = np.zeros(((len(s.y) - 1) * 2, (len(s.x) - 1) * 2), bool); a = s.chiem; J, I = np.mgrid[:a.shape[0], :a.shape[1]]; a |= np.hypot(I + s.x0 - TAM.x, J + s.y0 - TAM.y) < 34

    def _luoi(s):
        """Đường phụ hai khu: khu A theo trục toạ độ, khu B xoay theo cầu."""
        sB = P(560)
        for khu, (gx, gy, cx, cy, xs, ys) in {
            'A': (0., 0., 1., 0., [m for i in range(9) for m in (45.5 + 46 * i, -45.5 - 46 * i)], [80. * i for i in (1, 0, -1, -2)] + [TAM.y] + [160., 240.] + [TAM.y - 80 * i for i in range(1, 9)]),
            'B': (P(500).x, P(500).y, CX[0], CX[1], [m for i in range(7) for m in (68 + 66 * i, -60 - 66 * i)], [-(69. * i) for i in range(-6, 9)])}.items():
            ex, ey = np.array([cx, cy]), np.array([-cy, cx]); xs, ys = sorted(xs), sorted(ys); nua = 4.5
            if khu == 'B': ys = [y - 28 for y in ys]
            s.luoi_ = getattr(s, 'luoi_', {}); s.luoi_[khu] = (np.array([gx, gy]), ex, ey, xs, ys)
            doan = [('d', x, a, b) for x in xs for a, b in zip(ys, ys[1:])] + [('n', y, a, b) for y in ys for a, b in zip(xs, xs[1:])]
            for l, c, a, b in doan:
                u = np.linspace(a, b, 21); q = np.array([gx, gy]) + (np.outer(np.full(21, c), ex) + np.outer(u, ey) if l == 'd' else np.outer(u, ex) + np.outer(np.full(21, c), ey))
                g = s.lay(q[:, 0], q[:, 1], 'tim'); ss, bo_, rr, tp = (s.lay(q[:, 0], q[:, 1], z) for z in ('s', 'bo', 'r', 'thanh_pho')); ben = bo(q[:, 0], q[:, 1])[1]
                ok = (ben == (khu == 'B')) & (bo_ > 8) & (tp > -10)
                if ok.sum() < 5 or tp.max() < 30: continue
                if l == 'd' and g.min() < 34: continue
                if l == 'n' and g.min() < 30 and ((ss[g.argmin()] > 300 if khu == 'A' else False)) and abs(c - TAM.y) > 1: continue
                if rr.min() < 62 and not (l == 'n' and abs(c - TAM.y) < 1 and khu == 'A'): continue
                if l == 'n' and khu == 'A' and abs(c - TAM.y) < 1 and rr.min() < 40 and q[:, 0].min() < TAM.x < q[:, 0].max(): pass
                xa, xb = (c - nua, c + nua) if l == 'd' else (a, b); ya, yb = (a, b) if l == 'd' else (c - nua, c + nua); mg = 12
                gc = np.array([gx, gy]) + np.array([[X_, Y_] for X_ in (xa - mg, xb + mg) for Y_ in (ya - mg, yb + mg)]) @ np.array([ex, ey]); i0, i1 = np.searchsorted(s.x, (gc[:, 0].min(), gc[:, 0].max())); j0, j1 = np.searchsorted(s.y, (gc[:, 1].min(), gc[:, 1].max()))
                if i1 <= i0 or j1 <= j0: continue
                sl = (slice(j0, j1), slice(i0, i1)); dx, dy = s.X[sl] - gx, s.Y[sl] - gy; lx, ly = dx * ex[0] + dy * ex[1], dx * ey[0] + dy * ey[1]
                mx, my = np.maximum(xa - lx, lx - xb), np.maximum(ya - ly, ly - yb)
                if l == 'd': my = my - nua
                else: mx = mx - nua
                d = np.where((mx > 0) & (my > 0), np.hypot(np.maximum(mx, 0), np.maximum(my, 0)), np.maximum(mx, my)); d = np.where(s.ben[sl] == (khu == 'B'), d, 99); T = s.V if l == 'd' else s.NG; T[sl] = np.minimum(T[sl], d); s.duong_phu.append((l, khu, q))

    def lay(s, x, y, ten='duong'):
        if isinstance(x, (float, int)):      # gọi hàng trăm nghìn lần cho từng điểm: đọc list nhanh hơn mảng nhiều
            T = s.bang.get(ten) or s.bang.setdefault(ten, getattr(s, ten).tolist())
            fx = min(max((float(x) - s.x0) / s.O, 0), s.nx); fy = min(max((float(y) - s.y0) / s.O, 0), s.ny); i, j = int(fx), int(fy); u, v = fx - i, fy - j; A, B = T[j], T[j + 1]
            return (A[i] * (1 - u) + A[i + 1] * u) * (1 - v) + (B[i] * (1 - u) + B[i + 1] * u) * v
        T = getattr(s, ten); fx = np.clip((np.asarray(x) - s.x[0]) / s.O, 0, len(s.x) - 1.001); fy = np.clip((np.asarray(y) - s.y[0]) / s.O, 0, len(s.y) - 1.001); i, j = fx.astype(int), fy.astype(int); u, v = fx - i, fy - j
        return (T[j, i] * (1 - u) + T[j, i + 1] * u) * (1 - v) + (T[j + 1, i] * (1 - u) + T[j + 1, i + 1] * u) * v

    def _o(s, tam, f, w, d, lui=0.):
        """Các ô 1 m nằm trong hình chữ nhật: tam = giữa mặt tiền, f = hướng nhìn, w rộng, d sâu."""
        f = np.array(f[:2]); r = np.array([-f[1], f[0]]); c = np.array(tam[:2]) - f * d / 2; R_ = math.hypot(w, d) / 2; i0, i1 = int(c[0] - R_ - s.x[0]), int(c[0] + R_ - s.x[0]) + 2; j0, j1 = int(c[1] - R_ - s.y[0]), int(c[1] + R_ - s.y[0]) + 2
        i0, j0 = max(i0, 0), max(j0, 0); T = s.chiem[j0:j1, i0:i1]; J, I = np.mgrid[j0:j0 + T.shape[0], i0:i0 + T.shape[1]]; dx, dy = I + .5 + s.x[0] - c[0], J + .5 + s.y[0] - c[1]
        return T, (np.abs(dx * r[0] + dy * r[1]) < w / 2 - lui) & (np.abs(dx * f[0] + dy * f[1]) < d / 2 - lui)

    def trong(s, tam, f, w, d, le=2.4, lui=.55):
        fx, fy = float(f[0]), float(f[1]); tam = (float(tam[0]), float(tam[1])); ba = [(s.bang.get(k) or s.bang.setdefault(k, getattr(s, k).tolist()), n) for k, n in (('duong', le), ('bo', 3), ('thanh_pho', 4))]
        for a, b in ((0, 0), (-w / 2, 0), (w / 2, 0), (0, -d), (0, -d / 2), (-w / 2, -d), (w / 2, -d)):
            x, y = tam[0] - a * fy + b * fx, tam[1] + a * fx + b * fy
            # như lay() cho cả ba trường, tính ô một lần
            gx = min(max((x - s.x0) / s.O, 0), s.nx); gy = min(max((y - s.y0) / s.O, 0), s.ny); i, j = int(gx), int(gy); u, v = gx - i, gy - j
            for T, nguong in ba:
                A, B = T[j], T[j + 1]
                if (A[i] * (1 - u) + A[i + 1] * u) * (1 - v) + (B[i] * (1 - u) + B[i + 1] * u) * v < nguong: return False
        if s.chiem[int(tam[1] - fy * d / 2 - s.y0), int(tam[0] - fx * d / 2 - s.x0)]: return False
        f = np.array(f[:2]); r = np.array([-f[1], f[0]]); a, b = np.meshgrid(np.linspace(-w / 2, w / 2, 4), np.linspace(0, -d, 5)); x = tam[0] + a * r[0] + b * f[0]; y = tam[1] + a * r[1] + b * f[1]
        if s.lay(x, y).min() < le or s.lay(x, y, 'bo').min() < 3 or s.lay(x, y, 'thanh_pho').min() < 4: return False
        T, m = s._o(tam, f, w, d, lui); return not (T & m).any()

    def giu(s, tam, f, w, d): T, m = s._o(tam, f, w, d, 0.); T |= m


def cat_muc(F, x, y, gop=True):
    """Cắt vùng F > 0 trên lưới: trả về (đỉnh, {số đỉnh: mặt}, đoạn biên [p, q] vùng dương nằm bên trái)."""
    A = F > 0; c = A[:-1, :-1] * 1 + A[:-1, 1:] * 2 + A[1:, 1:] * 4 + A[1:, :-1] * 8; V, mat, bien, n = [], {}, [], 0; goc = ((0, 0), (0, 1), (1, 1), (1, 0))     # (dj, di)
    J, I = np.nonzero(c == 15)           # ô đầy: gộp theo hàng
    if len(J):
        moi = np.r_[True, (J[1:] != J[:-1]) | (I[1:] != I[:-1] + 1) | (not gop)]; d = np.nonzero(moi)[0]; e = np.r_[d[1:], len(J)] - 1; j, a, b = J[d], I[d], I[e] + 1
        V.append(np.stack([np.stack([x[a], y[j]], 1), np.stack([x[b], y[j]], 1), np.stack([x[b], y[j + 1]], 1), np.stack([x[a], y[j + 1]], 1)], 1).reshape(-1, 2)); mat[4] = [np.arange(len(d) * 4).reshape(-1, 4)]; n = len(d) * 4
    for k in range(1, 15):
        J, I = np.nonzero(c == k)
        if not len(J): continue
        ds = []
        for q in range(4):
            a, b = goc[q], goc[(q + 1) % 4]; ia, ib = k >> q & 1, k >> (q + 1) % 4 & 1; pa, pb = (np.stack([x[I + g[1]], y[J + g[0]]], 1) for g in (a, b))
            if ia: ds.append((pa, 0))
            if ia != ib: fa, fb = F[J + a[0], I + a[1]], F[J + b[0], I + b[1]]; t = (fa / (fa - fb))[:, None]; ds.append((pa + (pb - pa) * t, 1 if ia else 2))
        m = len(ds); V.append(np.stack([p for p, _ in ds], 1).reshape(-1, 2)); mat.setdefault(m, []).append(np.arange(len(J) * m).reshape(-1, m) + n); n += len(J) * m
        for q in range(m):
            if ds[q][1] == 1 and ds[(q + 1) % m][1] == 2: bien.append(np.stack([ds[q][0], ds[(q + 1) % m][0]], 1))
    return np.concatenate(V), [np.concatenate(f) for f in mat.values()], np.concatenate(bien) if bien else np.zeros((0, 2, 2))


def mat_dat(mb, col):
    M = MAU; tp = np.minimum(mb.thanh_pho, mb.bo - .4); X, Y = mb.x, mb.y; k = K(); up = lambda V: np.tile((0., 0, 1), (len(V), 1)); z = lambda V, h: np.c_[V, np.full(len(V), h)]
    V, F, _ = cat_muc(np.minimum(tp, 1.5 - mb.duong), X, Y); k.them(z(V, 0.), up(V), F, M['nhua'])
    f = np.minimum(tp, mb.duong); V, F, B = cat_muc(f, X, Y); k.them(z(V, CAO_VIA), up(V), F, M['via'], VIA_)
    # bó vỉa: dải bo tròn chạy theo biên
    gy, gx = np.gradient(f, 2.); mb.gx, mb.gy = gx, gy; p = B.reshape(-1, 2); g = np.c_[mb.lay(p[:, 0], p[:, 1], 'gx'), mb.lay(p[:, 0], p[:, 1], 'gy')]; g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
    mc = [(-.02, -.12, -1, 0), (-.02, .13, -1, 0), (.06, CAO_VIA+.005, 0, 1), (.42, CAO_VIA+.005, 0, 1), (.46, .14, 0, 1)]; q = len(mc); n = len(p); V = np.concatenate([np.c_[p + g * a, np.full(n, b)] for a, b, _, _ in mc]); N = np.concatenate([np.c_[g * c, np.full(n, d)] for _, _, c, d in mc])
    i = np.arange(0, n, 2); k.them(V, N, [np.concatenate([np.stack([i + a * n, i + 1 + a * n, i + 1 + (a + 1) * n, i + (a + 1) * n], 1) for a in range(q - 1)])], M['be_via'])
    # cỏ phía trong ô phố
    lat = np.where((mb.r < 33) | ((mb.s > 500) & (mb.tim < 45)), -1, 9); f = np.minimum(np.minimum(tp - 1, mb.duong - 4.7), lat); V, F, _ = cat_muc(f, X, Y); k.them(z(V, CAO_VIA + .03), up(V), F, M['co'])
    dl = (mb.t > 4) & (mb.t < 14) & (mb.s > 160) & (mb.s < 300) & (mb.r > 40); f = np.where(dl, mb.duong - .75, -1.); V, F, _ = cat_muc(f, X, Y); k.them(z(V, CAO_VIA + .05), up(V), F, M['co'])
    # đất ngoài thành phố và bờ kè (theo toạ độ dọc sông)
    u = np.r_[-2600, -1800, -1200, np.arange(-800, 801, 10), 1200, 1800, 2600.].astype(float); vt, w = tim_song(u), nua_song(u)
    for s in (-1, 1):
        a = GS + np.outer(u, CX) + np.outer(vt + s * w, CY); xa = GS + np.outer(u, CX) + np.outer(s * 2600 + 0 * u, CY); m = len(u); i = np.arange(m - 1); F = np.stack([i, i + 1, i + 1 + m, i + m], 1); F = F if s > 0 else F[:, ::-1]
        V = np.r_[a, xa]; T = z(V, -.06); p = T[F[0]]; F = F if np.cross(p[1] - p[0], p[2] - p[0])[2] > 0 else F[:, ::-1]; k.them(T, up(V), [F], M['co'])
        t = np.gradient(a, axis=0); ng = np.c_[-t[:, 1], t[:, 0]]; ng /= np.linalg.norm(ng, axis=1, keepdims=True); ng *= np.sign((ng @ CY) * s)[:, None]; T = np.c_[a, 0 * u]
        k.quet(T, ng, [(-.3, -6, -1, 0), (-.3, -.1, -1, 0)], M['be_via'])
        for gh in (u <= -20, u >= 20):       # gờ kè, chừa đầu cầu
            u2 = np.r_[u[gh], -11.2] if u[gh][0] < 0 else np.r_[11.2, u[gh]]; e = GS + np.outer(u2, CX) + np.outer(tim_song(u2) + s * nua_song(u2), CY); n2 = np.array([np.interp(u2, u, ng[:, j]) for j in (0, 1)]).T
            k.quet(np.c_[e, 0 * u2], n2, [(-.3, -.2, -1, 0), (-.3, .2, -1, 0), (-.15, .35, 0, 1), (.8, .35, 0, 1), (.95, .2, 1, 0), (.95, -.2, 1, 0)], M['be_via'])
        k.quet(T, ng, [(-.5, NUOC - 1, -1, 0), (-.5, NUOC + .45, -1, 0), (-.32, NUOC + .55, 0, 1)], M['bac_ha'])
        # lan can bờ sông, hở chỗ cầu
        for gh in (u < -13) & (u > -330), (u > 13) & (u < 330):
            uu = np.arange(u[gh].min(), u[gh].max() + .1, 5.) if u[gh].min() < 0 else np.arange(u[gh].min(), u[gh].max() + .1, 5.); e = GS + np.outer(uu, CX) + np.outer(tim_song(uu) + s * (nua_song(uu) + .35), CY); k.ong(np.c_[e, np.full(len(e), 1.35)], .1, M['xanh_dam'], 6); k.ong(np.c_[e, np.full(len(e), .85)], .07, M['xanh_dam'], 6)
            for q_ in e: k.tru((*q_, 0), .3, 1.5, .14, M['trang'], .04, 8)
    V = [(-2600, -2600), (2600, -2600), (2600, 2600), (-2600, 2600)]; V = np.array([GS + a * CX + b * -CY for a, b in V]); k.them(z(V, NUOC), up(V), [np.array([[0, 1, 2, 3]])], M['nuoc'], NUOC_)
    q = random.Random(3)
    for _ in range(100):     # gợn nước to, sạch
        a = q.uniform(-420, 420); b = tim_song(np.array(a)) + q.uniform(-.85, .85) * nua_song(np.array(a)); L = q.uniform(3, 8); p = GS + a * CX + b * CY; e = CX * L; n_ = CY * q.uniform(.22, .4); t = np.linspace(-1, 1, 7); r = 1 - t ** 2; top = [p + e * i + n_ * j for i, j in zip(t, r)]; bot = [p + e * i - n_ * j for i, j in zip(t[1:-1], r[1:-1])][::-1]; W = np.array(top + bot)
        F = np.arange(len(W))[None, ::-1]; k.them(z(W, NUOC + .03), up(W), [F if np.cross(np.r_[W[F[0][3]] - W[F[0][0]], 0], np.r_[W[F[0][6]] - W[F[0][0]], 0])[2] > 0 else F[:, ::-1]], M['bot'])
    vat_the('PHO_Dat', k.luoi('PHO_Dat'), col)


def vach_ke(mb, col):
    k, tr = K(), MAU['trang']; giao = [s for s in range(-90, 715) if mb.V_NG(s)]
    def gan(s, d): return any(abs(s - g) < d for g in giao)
    for s in np.arange(-88, 712, 6.):
        if 288 < s < 346: continue
        if not gan(s + 1.5, 9): k.dai(np.linspace(s, s + 3, 4), -.13, .13, .025, tr)
        if 172 < s < 286: k.dai(np.linspace(s, s + 3, 3), 16.87, 17.13, .025, tr)
    for s in np.arange(289, 346, 3.): k.dai(np.linspace(s, s + 1.5, 3), -.13, .13, .025, tr)
    for t in (-5.45, 5.45):
        r = []; a = -90.
        for s in np.arange(-90, 712, 2.):
            if gan(s, 8) or 284 < s < 352:
                if s - a > 6: r.append((a, s - 2))
                a = s + 2
        r.append((a, 710.))
        for a, b in r: k.dai(np.arange(a, b + .1, 2.), t - .09, t + .09, .025, MAU['vang'])
    def ngua(s, t0=-5.2, t1=5.2):
        for t in np.arange(t0, t1, 1.15): k.dai((s - 1.6, s + 1.6), t, t + .62, .03, tr)
    for s in (0, 80, 100, 160.5, 180, 278, 356, 384, 520, 600): ngua(s)
    for s in (180, 278): ngua(s, 12.6, 21.6)
    for x in (-10.5, 10.5):
        for y in np.arange(-3.9, 3.6, 1.15): k.tam([(x - 1.6, y, .03), (x + 1.6, y, .03), (x + 1.6, y + .62, .03), (x - 1.6, y + .62, .03)], tr)
    for l, khu, q in mb.duong_phu:       # vạch đứt đường phụ
        for a, b in ((q[i] + (q[i + 1] - q[i]) * .1, q[i] + (q[i + 1] - q[i]) * .8) for i in range(2, 19)):
            c = (a + b) / 2
            if mb.lay(c[0], c[1], 'tim') < 13 or mb.lay(c[0], c[1], 'thanh_pho') < 3 or mb.lay(c[0], c[1], 'bo') < 24 or mb.lay(c[0], c[1], 'r') < 48 or mb.lay(c[0], c[1]) > -3.5: continue
            d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * .12; k.tam([(*(a - n), .025), (*(b - n), .025), (*(b + n), .025), (*(a + n), .025)], tr)
    # chi tiết lòng đường, tất cả là sơn phẳng: nắp cống, mũi tên, chữ CHẬM, gờ giảm tốc
    toi, sang_ = tuple(v * .62 for v in MAU['nhua']), hex_('#8f9bb2')
    def ve(P, c, z=.032):
        P = [P_[:] for P_ in (np.array(_xyz(s, t, z)) for s, t in P)]; a = np.cross(np.r_[P[1][:2] - P[0][:2], 0], np.r_[P[2][:2] - P[0][:2], 0])[2]; k.tam([tuple(p) for p in (P if a > 0 else P[::-1])], c)
    def _xyz(s, t, z): p = P(s, t, z); return p.x, p.y, p.z
    for i, s in enumerate((24, 47, 71, 121, 139, 197, 224, 251, 372, 398, 512, 534, 556, 583)):
        t = (2.9, -3.1, 3.6, -2.6)[i % 4]
        for r, c, z in ((.52, sang_, .018), (.44, toi, .021)): ve([(s + r * math.cos(a), t + r * math.sin(a)) for a in np.arange(18) * pi / 9], c, z)
        for j in (-.24, 0, .24): b = math.sqrt(.36 ** 2 - j * j); ve([(s + j - .035, t - b), (s + j + .035, t - b), (s + j + .035, t + b), (s + j - .035, t + b)], sang_, .024)
    def mui_ten(s, t, g): ve([(s - g * 1.7, t - .13), (s + g * .3, t - .13), (s + g * .3, t + .13), (s - g * 1.7, t + .13)], tr); ve([(s + g * .3, t - .48), (s + g * 1.7, t), (s + g * .3, t + .48)], tr)
    for s, t, g in ((62, -2.9, 1), (118, 2.9, -1), (146, -2.9, 1), (204, -2.9, 1), (238, 2.9, -1), (374, 2.9, -1), (394, -2.9, 1), (540, -2.9, 1), (566, 2.9, -1)): mui_ten(s, t, g)
    q, F = bc_chung.chu_phang('SLOW', 3.4, 3.1)
    for s, t, g in ((72, -2.8, 1), (110, 2.8, -1), (262, -2.8, 1), (366, 2.8, -1)):
        V = np.array([_xyz(s + g * v, t - g * u, .032) for u, v in q]); a = V[F[0]]; k.them(V, [(0, 0, 1)] * len(V), [F if np.cross(a[1] - a[0], a[2] - a[0])[2] > 0 else F[:, ::-1]], tr)
    for s in (150, 271, 351.5, 506):
        for i in range(4): k.dai((s + i * .75, s + i * .75 + .32), -5.2, 5.2, .036, MAU['vang'] if i % 2 == 0 else tr)
    vat_the('PHO_VachKe', k.luoi('PHO_VachKe'), col)


def cau(col):
    """Cầu vòm đôi màu san hô; lòng cầu rộng 12, vỉa bộ hành hai bên."""
    k, M = K(), MAU; tr = M['trang']; ss = np.linspace(CAU0 - 1.2, CAU1 + 1.2, 48); tim = np.array([P(s)[:] for s in ss]); h = np.array([duong(s)[1] for s in ss]); ng = np.c_[np.cos(h), np.sin(h)]; q = lambda mc, mau: k.quet(tim, ng, mc, mau)
    q([(-6.3, 0.004, 0, 1), (6.3, 0.004, 0, 1)], M['nhua'])
    for s in (-1, 1):
        q([(s * a, z, s * n, nz) for a, z, n, nz in ((6, -.1, -1, 0), (6, .17, -1, 0), (6.08, .25, 0, 1), (6.45, .25, 0, 1), (6.5, .2, 0, 1))], M['be_via']); q([(s * a, .2, 0, 1) for a in (6.5, 10.4)], M['via'])
        q([(s * a, z, s * n, nz) for a, z, n, nz in ((10.3, .55, 0, 1), (10.75, .55, 0, 1), (10.9, .4, 1, 0), (10.9, -1.2, 1, 0), (10.6, -1.5, 0, -1), (0, -1.9, 0, -1))], tr); q([(s * 10.3, .2, -s, 0), (s * 10.3, .55, -s, 0)], tr)
        q([(s * 10.93, -.2, s, 0), (s * 10.93, -.75, s, 0)], M['san_ho'])
        e = np.arange(CAU0, CAU1 + .1, 2.2); k.ong(np.array([P(a, s * 10.5, 1.45)[:] for a in e]), .13, M['xanh_dam'], 8); k.ong(np.array([P(a, s * 10.5, 1.)[:] for a in e]), .08, M['xanh_dam'], 6)
        for a in e: p = P(a, s * 10.5); k.tru((p.x, p.y, 0), p.z + .5, p.z + 1.6, .13, tr, .04, 8)
        # vòm: hai nhịp nối nhau, thấp để còn thấy chân trời
        for a, b, cao in ((CAU0 + 3, CAU0 + 44, 9.), (CAU0 + 44, CAU1 - 3, 9.)):
            u = np.linspace(0, 1, 25); z = cao * 4 * u * (1 - u); T = np.array([P(a + (b - a) * v, s * 9.6, .1 + zz)[:] for v, zz in zip(u, z)]); k.ong(T, .5, M['san_ho'], 12)
            for v in np.linspace(.14, .86, 7): zz = cao * 4 * v * (1 - v); p = P(a + (b - a) * v, s * 9.6); k.tru((p.x, p.y, 0), p.z + .15, p.z + zz, .11, tr, .02, 8)
        for a in (CAU0 + 1, CAU0 + 44, CAU1 - 1): p = P(a, s * 9.6); k.tru((p.x, p.y, 0), p.z + .1, p.z + 2.4, .75, tr, .15, 16, r1=.62); k.bi(p.x, p.y, p.z + 2.95, .62, M['vang'], M['kem'], n=14, k=9)
    for a in (CAU0 + 22, CAU0 + 44, CAU1 - 22):
        p, g = duong(a)
        with k.tai(p.x, p.y, 0, rz=g): k.hop(-9.5, 9.5, -1.3, 1.3, NUOC - 2, p.z - 1.5, tr, .5); k.hop(-10.6, 10.6, -2, 2, NUOC - 2, NUOC + .7, M['be_via'], .4)
    vat_the('PHO_Cau', k.luoi('PHO_Cau'), col)


def troi(col):
    w = bpy.data.worlds.new('PHO_Troi'); bpy.context.scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; n.clear(); g = n.new('ShaderNodeTexCoord'); sp = n.new('ShaderNodeSeparateXYZ'); cr = n.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    for (p, c), i in zip(((0., '#BFEBFF'), (.5, '#1E86E8')), (0, 1)): e[i].position = p; e[i].color = (*hex_(c), 1)
    x = e.new(.14); x.color = (*hex_('#6CC5FB'), 1); l.new(g.outputs['Generated'], sp.inputs[0]); l.new(sp.outputs[2], cr.inputs[0])
    a, b, m, o, lp = (n.new(t) for t in ('ShaderNodeBackground', 'ShaderNodeBackground', 'ShaderNodeMixShader', 'ShaderNodeOutputWorld', 'ShaderNodeLightPath')); a.inputs[0].default_value = (*hex_('#C4E2FF'), 1); a.inputs[1].default_value = .78
    l.new(cr.outputs[0], b.inputs[0]); mx = n.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; l.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); l.new(lp.outputs['Is Glossy Ray'], mx.inputs[1]); l.new(mx.outputs[0], m.inputs[0]); l.new(a.outputs[0], m.inputs[1]); l.new(b.outputs[0], m.inputs[2]); l.new(m.outputs[0], o.inputs[0])
    mat_troi(50, 38, 3.3, (1, .95, .84), .8, col)


def dan_pho(mb, col, dat, xd):
    """Người đứng thành nhóm trên vỉa hè sát mặt nhà, xe trên phố phụ và chiều ngược lại của đại lộ. Hiện đứng yên;
    mesh['NTV_DONG'] và world['NTV_XE_CHAY'] cho máy vẽ biết vật nào đi lại, theo đường nào."""
    q = random.Random(41); ng = [nguoi(i).luoi(f'Nguoi{i}') for i in range(6)]; xe = [*xd, xe_tai().luoi('XeTai')]; ao = [MAU[c] for c in ('san_ho', 'troi', 'bac_ha', 'vang', 'hong', 'trang', 'tim', 'la')]; dem = 0
    for m in ng: m['NTV_DONG'] = 'nguoi'
    def mot(p, z, rz):
        nonlocal dem
        i = (dem * 5 + dem // 6) % 6; dem += 1; dat(ng[i], (p[0], p[1], z), rz, ao[(dem * 3 + dem // 8) % 8], q.uniform(.96, 1.08))
    def nhom(p, z, h, n, ra):
        """n người quanh p; ra: góc nhìn ra đường. Một mình thì nhìn ra đường, đông thì quay vào nhau."""
        d = np.array([math.sin(h), -math.cos(h)])
        if n == 1: mot(p, z, ra + q.uniform(-.6, .6)); return
        for i in range(n):
            e = (i - (n - 1) / 2) * (.95 if n == 2 else .8); lui = -.2 if n == 3 and i == 1 else 0; huong = huong_mat(-d * np.sign(e)) if e else ra
            r = math.remainder(ra - huong, 2 * pi); mot((p[0] + d[0] * e + lui * math.sin(ra + pi), p[1] + d[1] * e - lui * math.cos(ra + pi)), z, huong + r * .42)
    cot = np.array([o.location[:2] for o in col.all_objects if o.name.startswith(('PHO_CotDen', 'PHO_BonHoa', 'PHO_Cay', 'PHO_DenGT', 'PHO_Dua', 'PHO_Ghe')) and not o.name.startswith(('PHO_CayXa', 'PHO_CayLum'))])
    trong = lambda p, r: np.hypot(cot[:, 0] - p[0], cot[:, 1] - p[1]).min() > r
    for g in (-1, 1):
        s = 7. if g > 0 else 13.
        while s < 594:
            if CAU0 - 8 < s < CAU1 + 8 or 78 < s < 102 or 163 < s < 176 or 284 < s < 352 or (g > 0 and 164 < s < 352): s += 4; continue
            t = g * (8.28 if s < 405 else 9.2); p = P(s, t); h = duong(s)[1]; n = (1, 2, 1, 3, 2)[dem % 5]
            if mb.lay(p.x, p.y) < 2. or min(mb.lay(*P(s + a, t)[:2]) for a in (-2, 2)) < 1.6 or not trong(p, 1.35 if n < 3 else 1.6): s += .8; continue
            nhom((p.x, p.y), CAO_VIA, h, n, h - g * pi / 2); s += q.uniform(13, 21)
    for i in range(9):       # dạo quanh đài phun
        a = i * 2 * pi / 9 + .3; r = 15.2 + 2.2 * (i % 2); nhom((TAM.x + r * math.cos(a), TAM.y + r * math.sin(a)), .21, a + pi, 1 + (i % 3 == 0), a - pi / 2 if i % 2 else a + pi / 2)
    ds = []                  # xe: (vật, đường đi, tốc độ)
    def xe_chay(me, D, u, mau, v):
        """Đặt xe tại phần u của đường gấp khúc D, đầu xe theo chiều đi."""
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; x = u * L[-1]; p, p2 = (np.array([np.interp(w, L, D[:, j]) for j in (0, 1)]) for w in (x, min(x + .5, L[-1])))
        if np.linalg.norm(p2 - p) < 1e-3: p2 = p + D[-1] - D[-2]
        o = dat(me, (*p, 0.), huong_mat((p2 - p) / np.linalg.norm(p2 - p)), mau); ds.append(dict(ten=o.name, v=v, diem=[[round(float(a), 2) for a in w] for w in D]))
    xc = [m.copy() for m in xe]
    for m, k in zip(xc, (0, 1, 2)): m.name = f'XeChay{k}'; m['NTV_DONG'] = 'xe'
    dl = np.array([P(s, 14.6)[:2] for s in np.arange(264, 177, -3.)])
    for i, (u, m) in enumerate(((.2, 'vang'), (.52, 'bac_ha'), (.82, 'san_ho'))): xe_chay(xc[i], dl, u, MAU[m], 7.5)
    n = 0
    for l, khu, D in mb.duong_phu:      # nhánh phố phụ sát đường chính, đi bên phải tim đường
        tim = mb.lay(D[:, 0], D[:, 1], 'tim'); g = (tim > 17) & (mb.lay(D[:, 0], D[:, 1], 'bo') > 26) & (mb.lay(D[:, 0], D[:, 1], 'r') > 62)
        if n >= 3 or tim.min() > 30 or g.sum() < 9 or khu != 'A' or l != 'n': continue
        i = np.nonzero(g)[0]; i = max(np.split(i, np.nonzero(np.diff(i) > 1)[0] + 1), key=len)      # chỉ lấy một phía, không băng qua đường chính
        if len(i) < 6: continue
        D = D[i]; D = D if n % 2 == 0 else D[::-1]; d = (D[-1] - D[0]) / np.linalg.norm(D[-1] - D[0]); D = D + np.array([d[1], -d[0]]) * .85; xe_chay(xc[(n + 1) % 3], D, (.3, .75, .5)[n], MAU[('troi', 'hong', 'la')[n]], 6.); n += 1
    bpy.context.scene.world['NTV_XE_CHAY'] = json.dumps(ds)


def dung(col):
    HOP_BAO.clear(); R.seed(11); M = MAU; mb = MatBang(); troi(col)
    mb.V_NG = lambda s: (lambda p: min(mb.lay(p.x, p.y, 'V'), mb.lay(p.x, p.y, 'NG'), abs(mb.lay(p.x, p.y, 'bo') - 16) - 4.5) < -4.2)(P(s))
    c = bpy.data.curves.new('DUONG', 'CURVE'); c.dimensions = '3D'; ss = np.arange(0, DAI + .1, 2); sp = c.splines.new('POLY'); sp.points.add(len(ss) - 1); sp.points.foreach_set('co', np.array([(*P(s), 1) for s in ss]).ravel()); vat_the('DUONG', c, col).hide_render = True
    mat_dat(mb, col); vach_ke(mb, col); cau(col); dem = [0]

    def dat(me, p, rz=0., mau=None, ti=1.):
        dem[0] += 1; o = bpy.data.objects.new(f'PHO_{me.name}.{dem[0]:04d}', me); o.location = p; o.rotation_euler = (0, 0, rz); o.scale = (ti,) * 3 if isinstance(ti, (int, float)) else ti; o.color = (*(mau or (1, 1, 1)), 1); col.objects.link(o); return o

    # ── kho nhà
    hang = ['NOODLES', 'COFFEE', 'GARAGE', 'BAKERY', 'GROCERY', 'ICE CREAM', 'FLOWERS', 'BOOKS', 'BUBBLE TEA', 'GRILL']; tkb = ('ba', 'cb', 'fad', 'dcb', 'eb', 'ac', 'bd', 'fb', 'ce', 'da'); kho, kgoc = [], []
    for i in range(20): w = (6.4, 7.2, 5.8, 6.8, 7.8)[i % 5]; kho.append((nha(w, (2, 3, 4, 3, 2, 4, 3)[i % 7], hang[i % 10], tkb[(i * 3) % 10], NMAI[i % 11], hat=i).luoi(f'Nha{i:02d}'), w, hang[i % 10]))
    for i in range(5): kgoc.append((nha(8, (3, 4, 3, 4, 3)[i], ('COFFEE', 'NOODLES', 'GROCERY', 'BAKERY', 'BUBBLE TEA')[i], ('ba', 'cb', 'fa', 'dc', 'bb')[i], ('vuon', 'san', 'gian', 'bon', 'ho')[i], goc=True, hat=50 + i).luoi(f'NhaGoc{i}'), 8., ''))
    cay_ = [cay(l, i).luoi(f'Cay{i}') for i, l in enumerate(('xanh', 'ngoc', 'chanh', 'xanh', 'phuong', 'bang_lang'))]; cayx = [cay_xa(l, i).luoi(f'CayXa{i}') for i, l in enumerate(('xanh', 'ngoc', 'chanh', 'xanh', 'phuong'))]; dua_ = dua().luoi('Dua')
    den, hoa1, hoa2, ghe_, xd = cot_den().luoi('CotDen'), bon_hoa().luoi('BonHoa1'), bon_hoa('vang').luoi('BonHoa2'), ghe().luoi('Ghe'), [xe_do(i).luoi(f'XeDo{i}') for i in (0, 1)]
    truoc, tmau, tgoc = [], [], [0]; o_nha, nha_ong = [], []      # ô đất mọi khối nhà (giữa mặt tiền, hướng, rộng, sâu); nhà ống có thể trang trí hông
    for m in cay_: bc_chung.gio(m, 'la', .05, 2.6, 6.8)
    for m in cayx: bc_chung.gio(m, 'la', .05, 2., 6.2)
    bc_chung.gio(dua_, 'la', .11, 3.5, 8., giay=3.4)
    for m in (hoa1, hoa2): bc_chung.gio(m, 'co', .03, .5, 1.2, giay=1.9)

    def mau_doan(q):
        """Màu tường theo đoạn phố 60 m và theo bên đường."""
        x, y = float(q[0]), float(q[1]); d, n = (mb.lay(x, y, t) for t in ('s', 't')); h = HO_MAU[(int(d // 60) * 2 + (n > 0) * 3 + (abs(n) > 60)) % 6]
        return TUONG[R.choice([i for i in h[:3] * 3 + h[3:] if TUONG[i] not in tmau[-1:]])]

    def mot_nha(p, f, goc, le, cho=None):
        """Thử đặt một căn có mặt tiền giữa tại p, nhìn hướng f. Trả bề rộng nếu đặt được."""
        ds = [kgoc[(tgoc[0] + i) % 5] for i in range(2)] if goc else R.sample([x for x in kho if x[2] not in truoc and x[0].name not in truoc], 5)
        hong = set()
        for me, w, h in ds:
            if w in hong: continue       # cùng bề rộng thì cùng chỗ, vừa thử không vừa
            q = cho(w) if cho else p
            if not mb.trong(q, f, w, 14, le): hong.add(w)
            else:
                mb.giu(q, f, w, 14); c_ = mau_doan(q); tmau.append(c_); truoc.append(h); truoc.append(me.name); del truoc[:-8]; tgoc[0] += bool(goc); o = dat(me, (q[0], q[1], CAO_VIA), huong_mat(f), c_, (1, 1, R.choice((1, 1, 1.05, .96)))); o_nha.append((*q[:2], *f[:2], w, 14.)); goc or nha_ong.append((o, w)); return w
        return 0

    def doc_duong(s0, s1, t, le=3.2):
        """Dãy nhà dọc đường chính, mặt tiền ở lệch t."""
        s, g = s0, 1 if t > 0 else -1; vua = False
        while s < s1:
            p, h = duong(s); f = (-g * math.cos(h), -g * math.sin(h)); tr = (math.sin(h), -math.cos(h)); truoc_ = P(s + 11, t - g * 1.); sau_ = P(s - 3.5, t - g * 1.)
            goc = min(mb.lay(truoc_.x, truoc_.y), mb.lay(sau_.x, sau_.y)) < 1.2
            w = mot_nha(None, f, goc, le, lambda w: P(s + w / 2 * (1 + .0), t)) or (goc and mot_nha(None, f, False, le, lambda w: P(s + w / 2, t)))
            s += (w + .06) if w else .5

    for a, b, t in ((-100, 172, 10), (-100, 172, -10), (170, 296, -10), (176, 290, 26.2), (344, 400, 10), (344, 400, -10)): doc_duong(a, b, t)
    # cung nhà ôm quảng trường
    r0, a = 49., 0.
    while a < 2 * pi:
        f = lambda w: (TAM.x + r0 * math.cos(a + w / 2 / r0), TAM.y + r0 * math.sin(a + w / 2 / r0)); m = a + 3.4 / r0; w = mot_nha(None, (-math.cos(m), -math.sin(m)), False, 3., f); a += (w + .4) / r0 if w else .01

    # ── khu tháp dọc đường chính
    tm = [thap(i, i).luoi(f'Thap{i}') for i in range(6)]; vp = [nha_van_phong(i).luoi(f'VanPhong{i}') for i in range(8)]
    def khoi_lon(me, tam, f, ti=1., le=2., w=25.):
        q = np.array(tam[:2]) + np.array(f) * w / 2
        if not mb.trong(q, f, w, w, le, .3): return False
        mb.giu(q, f, w, w); o_nha.append((*q, *f, w, w)); dat(me, (tam[0], tam[1], CAO_VIA), huong_mat(f), None, (1, 1, ti)); return True
    i = 0
    for g in (-1, 1):
        s = 506. if g < 0 else 510.
        while s < 715:
            p, h = duong(s); f = (-g * math.cos(h), -g * math.sin(h))
            if khoi_lon(tm[(0, 2, 4, 1, 5, 3, 2, 0, 1)[i % 9]] if g < 0 else tm[(1, 5, 3, 0, 4, 2, 5, 1, 3)[i % 9]], P(s, g * 26.5), f, (1, .82, 1.12, .9)[i % 4], 2.): i += 1; s += 29
            else: s += 1
        i = 0
    p, h = duong(745); khoi_lon(tm[2], p, (-math.sin(h), math.cos(h)), 1.35)

    # ── các ô phố
    khoi = {}; n_kh = 0          # khối nhà dựng sẵn: chỉ tạo khi có ô phố dùng tới
    for khu, (g0, ex, ey, xs, ys) in mb.luoi_.items():
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                c_ = g0 + ex * (x0 + x1) / 2 + ey * (y0 + y1) / 2; tp = mb.lay(c_[0], c_[1], 'thanh_pho')
                if tp < -20 or bo(*c_)[1] != (khu == 'B') and mb.lay(c_[0], c_[1], 'bo') > 40: continue
                if khu == 'A':
                    if x1 - x0 < 60 and mb.trong(c_ + ex * 16.5, ex, 65, 33, 2., 0) and mb.lay(c_[0], c_[1], 'tim') > 70:
                        mb.giu(c_ + ex * 16.5, ex, 65, 33); o_nha.append((*(c_ + ex * 16.5), *ex, 65, 33)); n_kh += 1; j = (n_kh * 3) % 7; khoi[j] = khoi.get(j) or khoi_nha(100 + j).luoi(f'KhoiPho{j}'); dat(khoi[j], (*c_, CAO_VIA), pi * R.randint(0, 1), None, (1, 1, R.uniform(.9, 1.2))); continue
                    for s, x in ((1, x1 - 7), (-1, x0 + 7)):
                        y = y0 + 7
                        while y < y1 - 5:
                            w = mot_nha(None, ex * s, False, 2.3, lambda w: g0 + ex * x + ey * (y + w / 2)); y += w + .05 if w else 1.
                    for s, y in ((1, y1 - 7), (-1, y0 + 7)):
                        x = x0 + 7
                        while x < x1 - 5:
                            w = mot_nha(None, ey * s, False, 2.3, lambda w: g0 + ex * (x + w / 2) + ey * y); x += w + .05 if w else 1.
                else:
                    for a in (-12.7, 12.7):
                        for b in (-13.6, 13.6):
                            q = c_ + ex * a + ey * b; f = ex * np.sign(a)
                            if R.random() < .1: continue
                            khoi_lon(tm[R.randrange(6)] if R.random() < .3 else vp[R.randrange(8)], q, f, R.uniform(.7, 1.15), 1.3, 24.)
    # lấp chỗ trống: khối nhà lẻ rồi tới cây
    xs, ys = np.arange(mb.x[0] + 10, mb.x[-1] - 10, 6.), np.arange(mb.y[0] + 10, mb.y[-1] - 10, 6.); X, Y = np.meshgrid(xs, ys, indexing='ij'); duoc = (mb.lay(X, Y, 'thanh_pho') >= 6) & (mb.lay(X, Y, 'bo') >= 24) & (mb.lay(X, Y) >= 4) & (mb.lay(X, Y, 'r') >= 46)
    for x, ok in zip(xs, duoc):
        for y in ys[ok]:
            j, i_ = int(y - mb.y[0]), int(x - mb.x[0])
            if mb.chiem[j - 4:j + 5, i_ - 4:i_ + 5].any(): continue
            gx, gy = mb.lay(x, y, 'gx'), mb.lay(x, y, 'gy'); n = math.hypot(gx, gy)
            if n > .5 and mb.ben[int((y - mb.y[0]) / 2), int((x - mb.x[0]) / 2)] == False and R.random() < .75:
                f = (-gx / n, -gy / n); d = mb.lay(x, y); e = min(d - 3., 9); p = (x + f[0] * e, y + f[1] * e)
                if mot_nha(p, f, False, 2.4): continue
    # hông lộ ra khoảng trống, gần đường chính: thêm giàn cây hoặc tranh tường. Nhà giữa dãy thì không, vì nhà bên che kín
    hg = [hong_tret(i).luoi(f'HongTret{i}') for i in range(5)]; O_ = np.array(o_nha, float); n = 0
    for o, w in nha_ong:
        x, y = o.location[:2]; h = o.rotation_euler.z; r = np.array([math.cos(h), math.sin(h)]); f = np.array([math.sin(h), -math.cos(h)])
        if mb.lay(x, y, 'tim') > 75: continue
        for s in (-1, 1):
            p = np.array([x, y]) + r * s * (w / 2 + 1.3) - f * np.array([1.5, 5, 9, 12.5])[:, None]; dx, dy = p[:, 0, None] - O_[:, 0], p[:, 1, None] - O_[:, 1]
            if ((np.abs(dx * -O_[:, 3] + dy * O_[:, 2]) < O_[:, 4] / 2) & (np.abs(dx * O_[:, 2] + dy * O_[:, 3] + O_[:, 5] / 2) < O_[:, 5] / 2)).any(1).sum() > 1: continue
            v = np.array([x, y]) + r * s * w / 2 - f * 7; dat(hg[(n * 3 + n // 5) % 5], (*v, CAO_VIA), h + s * pi / 2); n += 1

    def trong_cay(x, y, r=2.2, le=1.5):
        if mb.lay(x, y) < le or mb.lay(x, y, 'bo') < 3: return False
        j, i_ = int(y - mb.y[0]), int(x - mb.x[0]); r = int(math.ceil(r)); T = mb.chiem[max(j - r, 0):j + r + 1, max(i_ - r, 0):i_ + r + 1]
        return T.size > 0 and not T.any()
    def ghi_cay(x, y, r=2): j, i_ = int(y - mb.y[0]), int(x - mb.x[0]); mb.chiem[max(j - r, 0):j + r + 1, max(i_ - r, 0):i_ + r + 1] = True

    # ── quảng trường
    k = K(); T3 = (TAM.x, TAM.y, 0)
    for r, m in ((31.2, 'be_via'), (29.6, 'san_ho'), (28.8, 'kem'), (20.5, 'bac_ha'), (19.3, 'trang'), (13.2, 'vang'), (12.2, 'kem')): k.tien([(1e-3, CAO_VIA + .03 + (31.2 - r) * .003, 0, 1), (r, CAO_VIA + .03 + (31.2 - r) * .003, 0, 1)], M[m], 64, c=T3)
    for i in range(16):
        a = i * pi / 8 + pi / 16; ca, sa = math.cos(a), math.sin(a); b, e = 13.6, 19.; n_ = np.array([-sa, ca]) * .8; z = .27; V = [TAM.x + ca * b, TAM.y + sa * b, z], [*(np.array(TAM[:2]) + np.array([ca, sa]) * 16.3 - n_), z], [TAM.x + ca * e, TAM.y + sa * e, z], [*(np.array(TAM[:2]) + np.array([ca, sa]) * 16.3 + n_), z]; k.tam(V, M['san_ho' if i % 2 else 'troi'])
    for i in range(6):       # bồn cỏ cung tròn, có hoa
        a = np.linspace(i * pi / 3 + .2, (i + 1) * pi / 3 - .2, 12); tim = np.c_[TAM.x + 24.8 * np.cos(a), TAM.y + 24.8 * np.sin(a), 0 * a + CAO_VIA]; ng = np.c_[np.cos(a), np.sin(a)]
        k.quet(tim, ng, [(-2.3, 0, -1, 0), (-2.3, .5, -1, 0), (-2.2, .6, 0, 1), (2.2, .6, 0, 1), (2.3, .5, 1, 0), (2.3, 0, 1, 0)], M['trang']); k.quet(tim, ng, [(-1.9, .66, 0, 1), (1.9, .66, 0, 1)], M['co'])
        for a_, tt in ((a[0], -1), (a[-1], 1)):
            with k.tai(TAM.x + 24.8 * math.cos(a_), TAM.y + 24.8 * math.sin(a_), CAO_VIA, rz=a_): k.hop(-2.3, 2.3, -.2, .2, 0, .72, M['trang'], .1)
        for j, b in enumerate(np.linspace(a[0] + .06, a[-1] - .06, 9)): k.bi(TAM.x + 23.6 * math.cos(b), TAM.y + 23.6 * math.sin(b), .98, .55, M['la1'], M['la1s'], n=10, k=6); k.bi(TAM.x + 23.4 * math.cos(b), TAM.y + 23.4 * math.sin(b), 1.45, .27, M[('hong', 'vang')[i % 2]], n=8, k=6)
        am = (a[0] + a[-1]) / 2
        for da in (-.26, .02, .28): b = am + da; dat(dua_, (TAM.x + 25.4 * math.cos(b), TAM.y + 25.4 * math.sin(b), .8), R.uniform(0, 6), None, R.uniform(.92, 1.1))
        b = i * pi / 3; dat(den, (TAM.x + 28.6 * math.cos(b + .12), TAM.y + 28.6 * math.sin(b + .12), CAO_VIA), b + pi * .5 + .12 + pi)
        for da in (-.2, .2): dat(ghe_, (TAM.x + 21.2 * math.cos(am + da), TAM.y + 21.2 * math.sin(am + da), CAO_VIA), am + da - pi / 2)
    vat_the('PHO_QuangTruong', k.luoi('PHO_QuangTruong'), col); dat(dai_phun().luoi('DaiPhun'), (TAM.x, TAM.y, .25), ti=1.18); ghi_cay(TAM.x, TAM.y, 31)

    # ── cây, đèn, bồn hoa dọc đường chính
    def via(s, t): p = P(s, t); return p.x, p.y
    def quang(s): return CAU0 - 6 < s < CAU1 + 6
    for g in (-1, 1):
        for i, s in enumerate(np.arange(-90, 712, 6.5)):
            if quang(s) or (g > 0 and (164 < s < 350)): continue
            t = g * 7.7; x, y = via(s, t); d = mb.lay(x, y)
            if not (1.2 < d < 3.) or min(mb.lay(*via(s - 3, t)), mb.lay(*via(s + 3, t))) < 1.: continue
            h = duong(s)[1]
            if abs(s - S_NGA_TU) < 14: continue
            if i % 4 == 0: dat(den, (x, y, CAO_VIA), h - g * pi / 2)
            elif i % 4 == 2: dat(R.choice(cay_), (x, y, CAO_VIA), R.uniform(0, 6), None, R.uniform(.78, .9))
            else: dat(R.choice((hoa1, hoa2)), (x + math.cos(h) * -g * .35, y + math.sin(h) * -g * .35, CAO_VIA), h - g * pi / 2)
    for i, s in enumerate(np.arange(180, 284, 5.2)):       # dải giữa đại lộ
        x, y = via(s, 9.4); h = duong(s)[1]
        if mb.lay(x, y) < 1.9 or mb.lay(x, y, 'r') < 47: continue
        if i % 3 == 0: dat(dua_, (x, y, CAO_VIA), R.uniform(0, 6), None, 1.05)
        elif i % 3 == 1: dat(cay_[(4, 5, 0)[i // 3 % 3]], (x, y, CAO_VIA), R.uniform(0, 6), None, .85)
        else: dat(R.choice((hoa1, hoa2)), (x, y, CAO_VIA + .04), h + pi / 2)
    for i, s in enumerate(np.arange(178, 288, 6.5)):       # vỉa bên kia đại lộ
        x, y = via(s, 23.6); h = duong(s)[1]
        if mb.lay(x, y) > 1.1 and mb.lay(x, y, 'r') > 46: dat(den if i % 3 == 0 else R.choice(cay_), (x, y, CAO_VIA), h - pi / 2, None, 1 if i % 3 == 0 else .75)
    for i in range(40):      # quanh vòng ngoài quảng trường
        a = i * pi / 20; x, y = TAM.x + 45.7 * math.cos(a), TAM.y + 45.7 * math.sin(a)
        if 1.2 < mb.lay(x, y) < 3 and trong_cay(x, y, 1, 1.2): dat(cay_[i // 2 % 6] if i % 2 else (hoa1 if i % 4 else den), (x, y, CAO_VIA), a - pi / 2, None, .78 if i % 2 else 1)
    for g in (-1, 1):        # khu tháp: hàng cọ trước sảnh và ghế
        for i, s in enumerate(np.arange(508, 712, 7.3)):
            x, y = via(s, g * 10.4)
            if mb.lay(x, y) > 3.6: dat(dua_ if i % 2 else (hoa1 if i % 4 else ghe_), (x, y, CAO_VIA), duong(s)[1] + (pi if g < 0 else 0) + (pi / 2 if i % 2 == 0 else R.random()), None, .95)
    # đèn tín hiệu ở ngã tư
    gt = den_giao_thong(2).luoi('DenGT2')
    for s in (90, 170):
        for ds, t, r in ((-7.6, -7.3, pi), (7.6, 7.3, 0)):
            x, y = via(s + ds, t); j = 0
            while mb.lay(x, y) < .9 and j < 12: j += 1; x, y = via(s + ds + (.4 * j if ds > 0 else -.4 * j), t)
            dat(gt, (x, y, CAO_VIA), duong(s)[1] + r)
    # hai bên đường phụ: cây và xe đỗ
    for l, khu, q in mb.duong_phu:
        d = q[-1] - q[0]; L = np.linalg.norm(d); d = d / L; n = np.array([-d[1], d[0]]); gan_ = mb.lay(q[10][0], q[10][1], 'tim') < 110
        for i, a in enumerate(np.arange(8, L - 6, 9. if gan_ else 14.)):
            for g in (-1, 1):
                p = q[0] + d * a + n * g * 5.75
                if i % 3 != 2 and 1.0 < mb.lay(*p) < 2 and mb.lay(*p, 'thanh_pho') > 4 and mb.lay(*p, 'bo') > 14 and mb.lay(*p, 'tim') > 13 and mb.lay(*p, 'r') > 47: dat(R.choice(cay_ if gan_ and mb.lay(*p, 'tim') < 60 else cayx), (*p, CAO_VIA), R.uniform(0, 6), None, R.uniform(.62, .78))
                p = q[0] + d * (a + 4) + n * g * 3.3
                if R.random() < (.35 if gan_ else .22) and mb.lay(*p, 'tim') > 17 and mb.lay(*p, 'bo') > 24 and mb.lay(*p, 'r') > 64 and max(mb.lay(*(p + d * 6)), mb.lay(*(p - d * 6))) < -.9 and -1.5 < mb.lay(*p) < -.9 and mb.lay(*p, 'thanh_pho') > 5: dat(R.choice(xd), (*p, .0), huong_mat(d * g), R.choice(TUONG + NHAN))
    for s in np.arange(186, 262, 11.):       # xe đỗ sát lề chiều ngược lại của đại lộ
        x, y = via(s, 20.6)
        if R.random() < .7 and mb.lay(x, y) < -.9: dat(R.choice(xd), (x, y, 0), duong(s)[1] + pi, R.choice(TUONG + NHAN))
    # công viên ven sông
    for u in np.arange(-330, 331, 6.):
        for g in (-1, 1):
            p = GS + CX * u + CY * (float(tim_song(np.array(u))) + g * (float(nua_song(np.array(u))) + 6.3))
            if abs(u) > 15 and mb.lay(*p, 'thanh_pho') > 3 and mb.lay(*p) > 1: i = int(u // 6) % 4; me = (R.choice(cay_), ghe_, dua_, R.choice(cay_))[i]; dat(me, (*p, CAO_VIA), huong_mat(-CY * g), None, .9)
    # cây lấp mọi khoảng trống trong ô phố và rìa thành phố
    for x in np.arange(mb.x[0] + 4, mb.x[-1] - 4, 5.2):
        for y in np.arange(mb.y[0] + 4, mb.y[-1] - 4, 5.2):
            x_, y_ = x + R.uniform(-1.4, 1.4), y + R.uniform(-1.4, 1.4); tp = mb.lay(x_, y_, 'thanh_pho')
            if tp < 3 or R.random() < .15: continue
            if (mb.lay(x_, y_) > 4.8 and trong_cay(x_, y_, 2.) and mb.lay(x_, y_, 'bo') > 5): dat(R.choice(cayx), (x_, y_, CAO_VIA), R.uniform(0, 6), None, R.uniform(.75, 1.15))
    lum = []
    for i in range(3):       # lùm cây gộp cho rìa thành phố
        k = K(); q = random.Random(i)
        for a in range(-2, 3):
            for b in range(-2, 3):
                if q.random() < .7:
                    with k.tai(a * 5.6 + q.uniform(-1.5, 1.5), b * 5.6 + q.uniform(-1.5, 1.5), 0, ti=q.uniform(.75, 1.2)): k.ghep(cay_xa(q.choice(('xanh', 'ngoc', 'chanh', 'xanh')), q.randint(0, 9)))
        lum.append(bc_chung.gio(k.luoi(f'CayLum{i}'), 'la', .05, 2., 6.5))
    for x in np.arange(mb.x[0] + 16, mb.x[-1] - 16, 28.):
        for y in np.arange(mb.y[0] + 16, mb.y[-1] - 16, 28.):
            if -110 < mb.lay(x, y, 'thanh_pho') < -17 and mb.lay(x, y, 'bo') > 24 and R.random() < .85: dat(R.choice(lum), (x, y, -.06), pi / 2 * R.randint(0, 3))
    # ── sông, đồi, mây
    tb = bc_chung.gio(thuyen().luoi('Thuyen'), 'nhap_nho', .09, giay=3.2)
    for u, v, r, m in ((38, 8, 1.4, 'vang'), (-55, -12, 1.9, 'troi'), (105, -20, 1.2, 'san_ho'), (180, -50, 1.7, 'la'), (-150, 25, 1.3, 'hong')): p = GS + CX * u + CY * v; dat(tb, (*p, NUOC), _hc + r, MAU[m], 1.3)
    k = K(); q = random.Random(5); g0 = np.array([_X.mean(), _Y.mean()])
    for i in range(46):
        a = i * 2 * pi / 46 + q.uniform(-.05, .05); r = q.uniform(760, 1150); p = g0 + r * np.array([math.cos(a), math.sin(a)]); u, v = uv_song(*p); R0 = q.uniform(110, 210)
        if abs(v - tim_song(u)) < nua_song(u) + R0 + 15: continue
        f = np.clip((r - 760) / 390, 0, 1); c1, c2 = (tuple(x * (1 - f * .5) + y * f * .5 for x, y in zip(M[m], M['troi'])) for m in ('la1', 'la1s')); k.bi(*p, -12, R0, c1, c2, rz=q.uniform(45, 105), n=28, k=14)
    vat_the('PHO_Doi', k.luoi('PHO_Doi'), col); my = [bc_chung.gio(may(i).luoi(f'May{i}'), 'troi', 1.5) for i in range(4)]
    for i in range(20):
        a = i * 2 * pi / 20 + q.uniform(-.1, .1); r = q.uniform(700, 1300); o = dat(my[i % 4], (g0[0] + r * math.cos(a), g0[1] + r * math.sin(a), q.uniform(170, 380)), a + pi / 2, None, q.uniform(1.3, 2.4)); o.visible_shadow = False
    dan_pho(mb, col, dat, xd)
    bc_chung.phu_suong(hex_('#BFEBFF'), **bc_chung.SUONG_NHE)
    bpy.context.view_layer.update()
    return {'duong': duong, 'dai': DAI}


def _goc(s, t, z, s2, t2, z2, f): a, b = P(s, t, z), P(s2, t2, z2); return tuple(a), tuple(b), f


GOC_MAY = {'pho': _goc(22, -2.2, 1.5, 62, .8, 4.6, 26), 'cao': _goc(20, 14, 34, 130, 0, 0, 28), 'nga_tu': _goc(79.5, 8.9, 1.8, 104, -7, 4.4, 24), 'quang_truong': _goc(302.6, 5.2, 2.8, 315.5, 38, 5.4, 28),
           'cau': _goc(408, -3, 2.6, 452, 5, 4.2, 24), 'thap': _goc(504, 1.5, 1.6, 560, 0, 20, 22), 'dai_lo': _goc(190, 2, 2.2, 240, 5, 5, 26), 'cao_qt': _goc(262, -20, 48, 322, 34, 0, 28),
           'bay': _goc(330, -160, 170, 330, 40, 0, 26), 'bay2': _goc(380, 60, 70, 520, 0, 20, 26), 'cao2': _goc(170, 30, 45, 60, 0, 0, 28), 'song': _goc(440, -9, 5, 456, 60, 2, 24), 'thap2': _goc(560, -4, 2, 610, 3, 22, 20), 'ngang': _goc(60, 3, 1.4, 48, -10, 5, 22), 'lui': _goc(150, 2, 2, 100, -1, 5, 28),
           'cau2': _goc(396, 34, 13, 462, -2, 3, 26)}


def kiem_tra():
    """Lòng đường trống suốt 600 m; mọi vật chạm đất; mọi mảnh trong mesh nối liền nhau."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); loi = 0; xuong, tren = Vector((0, 0, -1)), Vector((0, 0, 1))
    for s in np.arange(0, 600.1, 1.):
        for t in np.arange(-5.5, 5.6, .5):
            p = P(s, t); ok, h, *_ , ob, _m = sc.ray_cast(dg, p + Vector((0, 0, 60)), xuong)
            if not ok or abs(h.z - p.z) > .06: loi += 1; print('VƯỚNG', s, t, ob and ob.name, round(h.z - p.z, 2)) if loi < 25 else 0
    print('điểm vướng trong lòng đường (cao tới 60 m):', loi); dat_ = bpy.data.objects['PHO_Dat']; bay = 0
    for o in sc.objects:
        if o.type != 'MESH' or o.name.startswith(('PHO_Dat', 'PHO_VachKe', 'PHO_Cau', 'PHO_Doi', 'PHO_May', 'PHO_Thuyen', 'PHO_QuangTruong', 'PHO_HongTret')): continue
        ok, h, *_ = dat_.ray_cast(o.location + Vector((0, 0, 2)), xuong); d = o.location.z + o.data['bao'][2] * o.scale.z - h.z if ok else 9
        if o.name.startswith(('PHO_Dua', 'PHO_Cay')) and .7 < o.location.z < .9: d -= .75       # trồng trong bồn cao
        if d > .06: bay += 1; print('BAY', o.name, tuple(round(c, 1) for c in o.location), round(d, 2)) if bay < 25 else 0
    print('vật bay lơ lửng:', bay)
    for ten, hb in HOP_BAO.items():
        if ten.startswith(('PHO_Dat', 'PHO_VachKe', 'May', 'PHO_Doi', 'PHO_QuangTruong', 'HongTret')): continue
        A, B = np.array([a for a, _ in hb]), np.array([b for _, b in hb]); day = A[:, 2].min(); da = A[:, 2] < day + .5; cho = list(np.nonzero(da)[0])
        while cho: i = cho.pop(); c = (~da) & (A <= B[i] + .03).all(1) & (B >= A[i] - .03).all(1); da |= c; cho += list(np.nonzero(c)[0])
        if not da.all(): print('MẢNH RỜI', ten, [(tuple(np.round(A[i], 1)), tuple(np.round(B[i], 1))) for i in np.nonzero(~da)[0][:3]], (~da).sum())


if __name__ == '__main__':
    import time
    ra = os.environ.get('PHO_RA', '/tmp/pho'); os.makedirs(ra, exist_ok=True); t0 = time.time(); s = canh_moi(); dung(bo_suu_tap('PHO')); print('dựng', round(time.time() - t0, 1), 's; vật thể', len(s.objects), 'mặt', sum(len(m.polygons) for m in bpy.data.meshes))
    for a in sys.argv[1:]:
        if a == 'luu': luu(ra + '/pho.blend'); print('blend MB', round(os.path.getsize(ra + '/pho.blend') / 1e6, 1)); continue
        if a == 'kiem': kiem_tra(); continue
        ten, *q = a.split(':'); mau = int(q[0]) if q else 12; rong = int(q[1]) if len(q) > 1 else 640; may_quay(*GOC_MAY[ten]); t0 = time.time(); render(f'{ra}/{ten}.png', rong, rong * 9 // 16, mau); print(ten, round(time.time() - t0, 1), 's')
