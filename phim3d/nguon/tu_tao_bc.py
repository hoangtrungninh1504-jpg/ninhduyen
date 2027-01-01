"""Bối cảnh người dùng tự tạo: lấy đường rừng hoặc thành phố có sẵn rồi đổi màu, cây, trời, nắng và đặt thêm đồ.

    g = dung(cong_thuc, col)      # như duong_rung.dung(col), thanh_pho.dung(col); công thức xem TU_TAO.md
    python tu_tao_bc.py kiem      # dựng mọi mẫu sẵn, báo vật lọt vào lòng đường hoặc vùng máy quay

Đường và địa hình giữ nguyên. Trường để đúng màu mặc định thì giữ màu gốc, nên công thức toàn mặc định ra đúng cảnh gốc.
Vật đặt thêm dùng chung mesh, chỉ hai vật liệu (PHO_mau và TT_sang) với màu nằm trong đỉnh, nên máy vẽ nhanh đọc được.
Lệch ngang dưới 6 m, cao dưới 5 m không có vật nào ngoài những thứ cảnh gốc đã có (cọc tiêu, rào cầu).
"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chung as C, kho_dem, thanh_pho as T, bc_chung, bien as B
from thanh_pho import K, hex_

pi = math.pi
SANG = 6                 # ô vật liệu phát sáng, nối sau sáu vật liệu của thanh_pho.cac_vl
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuy_chon_bc.json'), encoding='utf-8') as _f: BANG = json.load(_f)['loai']
MAC = {l: {t['ma']: t['mac_dinh'] for t in b['truong']} for l, b in BANG.items()}
TRANG, KEM, NAU, DEN = hex_('#fbfaf4'), hex_('#ffe9c2'), hex_('#8a5a3c'), hex_('#2e3447')


# ───────────────────────── màu ─────────────────────────
def tron(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def sang(c, k): return tuple(min(1., x * k) for x in c)
def diu(c, m=.74): return sang(c, min(1., m / max(max(c), 1e-3)))      # nền sáng quá thì cháy trắng dưới nắng
def bong(c, k=.42):
    """Màu phía khuất: tối đi mà vẫn đậm, không xám."""
    m = max(max(c), 1e-3); return tuple(x * k * (x / m) ** .5 for x in c)


class Doc:
    """Đọc công thức, thiếu trường nào thì lấy mặc định. g('mau_co') là màu tuyến tính; g.goc('mau_co'): người dùng không đổi."""
    def __init__(s, ct):
        s.loai = ct.get('loai') if ct.get('loai') in MAC else 'rung'; s.mac = MAC[s.loai]; v = ct.get('gia_tri') or {}
        s.v = {k: v.get(k, m) for k, m in s.mac.items()}
    def __call__(s, k): v = s.v[k]; return hex_(v) if isinstance(v, str) and v[:1] == '#' else v
    def goc(s, *k): return all(str(s.v[q]).lower() == str(s.mac[q]).lower() for q in k)


# ───────────────────────── vật liệu ─────────────────────────
def _nut(m, kieu): return [n for n in m.node_tree.nodes if n.bl_idname == kieu] if m and m.node_tree else []


def _hang(ten, cap):
    """Đổi hằng số màu trong các nút trộn của vật liệu ten: cap = [(màu cũ, màu mới)]."""
    m = bpy.data.materials.get(ten)
    for n in _nut(m, 'ShaderNodeMix'):
        for o in (n.inputs[6], n.inputs[7]):
            if o.is_linked: continue
            c = o.default_value[:3]
            for cu, moi in cap:
                if max(abs(a - b) for a, b in zip(c, cu)) < 2e-3: o.default_value = (*moi, 1); break


def _hai(ten, toi, sang_):
    """Vật liệu hai màu trộn theo 'sac' của duong_rung."""
    m = bpy.data.materials.get(ten)
    for n in _nut(m, 'ShaderNodeMix'):
        if n.inputs[0].is_linked and n.inputs[0].links[0].from_node.bl_idname == 'ShaderNodeAttribute': n.inputs[6].default_value, n.inputs[7].default_value = (*toi, 1), (*sang_, 1)


def _nguong(s): return 1.05 - .75 * s


def _tuyet_vl(ten, s, mau):
    """Mặt ngửa lên trời thì phủ tuyết."""
    m = bpy.data.materials.get(ten)
    if not m: return
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF'].inputs['Base Color']; g = n.new('ShaderNodeNewGeometry'); z = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeMapRange'); x = n.new('ShaderNodeMix')
    l.new(g.outputs['Normal'], z.inputs[0]); l.new(z.outputs[2], r.inputs[0]); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value, r.inputs[2].default_value = _nguong(s), _nguong(s) + .25
    x.data_type = 'RGBA'; l.new(r.outputs[0], x.inputs[0]); x.inputs[7].default_value = (*mau, 1)
    if b.is_linked: l.new(b.links[0].from_socket, x.inputs[6])
    else: x.inputs[6].default_value = b.default_value[:]
    l.new(x.outputs[2], b)


def _vl_sang(ten, manh, mau=None):
    """Vật liệu tự sáng; mau=None thì theo màu đỉnh."""
    m = bpy.data.materials.get(ten)
    if m: return m
    m = bpy.data.materials.new(ten); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .5; b.inputs['Emission Strength'].default_value = manh
    if mau: b.inputs['Base Color'].default_value = b.inputs['Emission Color'].default_value = (*mau, 1)
    else: a = n.new('ShaderNodeAttribute'); a.attribute_name = 'Mau'; l.new(a.outputs['Color'], b.inputs['Base Color']); l.new(a.outputs['Color'], b.inputs['Emission Color'])
    m.cycles.emission_sampling = 'NONE'; return m      # chỉ để nhìn thấy sáng, khỏi làm nhiễu hình


def _noi(k):
    """Buộc mọi mảnh của khối vào nhau bằng tam giác diện tích 0 (không nhìn thấy). Bộ giảm lưới xa của xuat_nhanh tính độ lệch
    theo từng mảnh rời, nên chấm nhỏ trên mũ nấm sẽ làm cả cây nấm bị giản lược ngay ở khoảng cách gần."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    if not k.V: return
    V = np.concatenate(k.V); v = np.unique(np.round(V * 2e3).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    a = np.concatenate([np.repeat(v[f[:, 0]], f.shape[1] - 1) for f, _ in k.F]); b = np.concatenate([v[f[:, 1:]].ravel() for f, _ in k.F]); m = connected_components(coo_matrix((np.ones(len(a), 'i1'), (a, b)), (v.max() + 1,) * 2), directed=False)[1][v]
    i = np.unique(m, return_index=True)[1]; n = len(i)
    if n < 2: return
    P = V[np.stack([i[:-1], i[1:], i[1:]], 1).ravel()]; N = np.tile([(0, 0, 1.), (0, 0, 1.), (.02, 0, 1.)], (n - 1, 1)); C_ = np.concatenate(k.C)[np.repeat(i[1:], 3)]
    k.V.append(P); k.N.append(N); k.C.append(C_); k.F.append((np.arange(len(P)).reshape(-1, 3) + k.n, 0)); k.n += len(P)


def _luoi(k, ten, tuyet=0.):
    _noi(k)
    me = k.luoi(ten); me.materials.append(_vl_sang('TT_sang', .5))
    if tuyet: _doi_dinh(me, (), tuyet)
    return me


# ───────────────────────── màu theo đỉnh (thành phố và đồ thêm) ─────────────────────────
TUYET = hex_('#eaf1fb')


def _doi_dinh(me, cap, tuyet=0., tru=()):
    """cap: [(a, b, a2, b2)] đổi cả dải màu a..b sang a2..b2, b=None là đúng một màu; cặp sau thắng cặp trước.
    tuyet > 0: đỉnh có pháp tuyến ngửa lên thì ngả trắng. tru: các màu gốc không phủ tuyết (lòng đường, nước)."""
    a = me.color_attributes.get('Mau')
    if a is None: return
    C0 = np.empty(len(a.data) * 4, 'f'); a.data.foreach_get('color', C0); C0 = C0.reshape(-1, 4); R = C0.copy(); rgb = C0[:, :3]; mau = C0[:, 3] > .5; doi = False
    for p, q, p2, q2 in cap:
        p = np.array(p, 'f')
        if q is None: g = mau & (np.abs(rgb - p).max(1) < .006); v = np.array(p2, 'f')
        else: d = np.array(q, 'f') - p; t = np.clip((rgb - p) @ d / (d @ d), 0, 1)[:, None]; g = mau & (np.abs(rgb - p - d * t).max(1) < .010); v = (np.array(p2, 'f') * (1 - t) + np.array(q2, 'f') * t)[g]
        if g.any(): R[g, :3] = v; doi = True
    n = me.attributes.get('custom_normal')
    if tuyet and n is not None:
        N = np.empty(len(n.data) * 3, 'f'); n.data.foreach_get('vector', N); w = np.clip((N.reshape(-1, 3)[:, 2] - _nguong(tuyet)) / .25, 0, 1); w = w * w * (3 - 2 * w) * .95
        for c in tru: w[mau & (np.abs(rgb - np.array(c, 'f')).max(1) < .006)] = 0
        than = ~mau & (w > .5); R[than] = (*TUYET, 1); w[~mau] = 0; R[:, :3] += (np.array(TUYET, 'f') - R[:, :3]) * w[:, None]; doi = True
    if doi: a.data.foreach_set('color', R.ravel()); me.update()


def _manh_roi(me, o):
    """Số thứ tự khối rời của từng mặt mang vật liệu o: trả về (chỉ số mặt, khối, tâm khối)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(me.polygons); mi, bd, so = (np.empty(n, 'i') for _ in range(3)); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('loop_start', bd); me.polygons.foreach_get('loop_total', so)
    f = np.nonzero(mi == o)[0]
    if not len(f): return f, f, np.zeros((0, 3))
    v = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', v); P = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    a = np.concatenate([np.full(so[i] - 1, v[bd[i]]) for i in f]); b = np.concatenate([v[bd[i] + 1:bd[i] + so[i]] for i in f]); k = connected_components(coo_matrix((np.ones(len(a), 'i1'), (a, b)), (len(P),) * 2), directed=False)[1][v[bd[f]]]
    _, k = np.unique(k, return_inverse=True); T_ = np.zeros((k.max() + 1, 3)); c = np.zeros((len(f), 3))
    for j, i in enumerate(f): c[j] = P[v[bd[i]:bd[i] + so[i]]].mean(0)
    for j in range(3): T_[:, j] = np.bincount(k, c[:, j]) / np.bincount(k)
    return f, k, T_


# ───────────────────────── trời, nắng, sương ─────────────────────────
# trời: trên cao, lưng chừng, chân trời; nắng: cao, hướng (độ), mạnh, màu; nền: màu, mạnh; mây: màu, tự sáng
GIO = {'sang': dict(troi=('#4a9cf0', '#a4d8fa', '#ffeccb'), nang=(33, 34, 3.7, '#ffe6bd'), nen=('#cfdfff', .70), may=('#fff3e2', .42)),
       'trua': dict(troi=('#1e86e8', '#6cc5fb', '#bfebff'), nang=(53, 44, 3.8, '#fff8ec'), nen=('#c4e2ff', .75), may=('#e8f3ff', .42)),
       'chieu': dict(troi=('#5a5fd0', '#f58fa0', '#ffc978'), nang=(25, 32, 4.1, '#ffc388'), nen=('#d9c4ee', .82), may=('#ffb59a', .40)),
       'dem': dict(troi=('#0a1240', '#1d2f7c', '#4a6cc4'), nang=(47, 34, 2.4, '#b9ccff'), nen=('#7690ea', .66), may=('#5a78c8', .10))}


def _troi(g, col):
    """Đổi trời, nắng, mây, sương. Không đổi gì so với mặc định thì để nguyên trời gốc."""
    gio = GIO.get(g('gio'), GIO['trua']); dem = g('gio') == 'dem'; s = g('suong') / 100; tren, giua, chan = map(hex_, gio['troi']); nen, nm = hex_(gio['nen'][0]), gio['nen'][1]
    if g('troi_rieng'): tren, chan = g('mau_troi'), g('mau_chan_troi'); giua = hex_('#' + ''.join(f'{(int(g.v["mau_troi"][i:i+2], 16) + int(g.v["mau_chan_troi"][i:i+2], 16)) // 2:02x}' for i in (1, 3, 5))); m = max(giua); nen = tron(nen, tuple(x / max(m, .05) * max(nen) for x in giua), .35)
    if not g.goc('gio', 'troi_rieng', 'suong'):
        w = bpy.data.worlds.new('TT_Troi'); bc_chung.giu_dau(w, bpy.context.scene.world); bpy.context.scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; n.clear(); x, y, r = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[1].position = 0, .5 + .25 * s; e[0].color, e[1].color = (*chan, 1), (*tron(tren, chan, .45 * s), 1); u = e.new(.14 + .16 * s); u.color = (*tron(giua, chan, .6 * s), 1)
        if s: u = e.new(.03 + .09 * s); u.color = (*chan, 1)
        a, b, t, ra, tia, lon = (n.new(k) for k in ('ShaderNodeBackground', 'ShaderNodeBackground', 'ShaderNodeMixShader', 'ShaderNodeOutputWorld', 'ShaderNodeLightPath', 'ShaderNodeMath')); lon.operation = 'MAXIMUM'
        a.inputs[0].default_value, a.inputs[1].default_value = (*nen, 1), nm
        for p, q in ((x.outputs['Generated'], y.inputs[0]), (y.outputs[2], r.inputs[0]), (r.outputs[0], b.inputs[0]), (tia.outputs['Is Camera Ray'], lon.inputs[0]), (tia.outputs['Is Glossy Ray'], lon.inputs[1]), (lon.outputs[0], t.inputs[0]), (a.outputs[0], t.inputs[1]), (b.outputs[0], t.inputs[2]), (t.outputs[0], ra.inputs[0])): l.new(p, q)
        w.cycles.sampling_method = 'NONE'      # nền đều, không cần dò hướng sáng
    if not g.goc('gio'):
        for o in [o for o in col.all_objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
        cao, huong, manh, mau = gio['nang']; C.mat_troi(cao, huong, manh, hex_(mau), .8, col)
    if g.v.get('xoay_nui'):      # xoay cả vòng mây cùng với núi để hai mẫu không chung một chân trời
        k = math.radians(g('xoay_nui')); tam = T.TAM if g.loai == 'pho' else Vector((0, 0, 0))
        for o in col.all_objects:
            if o.name.startswith(('May', 'PHO_May')): p = o.location - tam; o.location = (tam.x + p.x * math.cos(k) - p.y * math.sin(k), tam.y + p.x * math.sin(k) + p.y * math.cos(k), o.location.z); o.rotation_euler.z += k
    # mây
    ds = [o for o in col.all_objects if o.name.startswith(('May', 'PHO_May'))]; giu = round(len(ds) * g('may') / 100); ds.sort(key=lambda o: o.name); r = np.random.default_rng(8).permutation(len(ds)); bo = [ds[i] for i in r[giu:]]
    if giu and not g.goc('gio', 'mau_may', 'troi_rieng'):
        m = bpy.data.materials.get('RungMay') or bpy.data.materials.get('PHO_may'); b = m.node_tree.nodes['Principled BSDF'].inputs; tt = tuple(p * q for p, q in zip(g('mau_may'), hex_(gio['may'][0])))
        for k in ('Base Color', 'Emission Color'):
            for l in list(b[k].links): m.node_tree.links.remove(l)
        b['Base Color'].default_value, b['Emission Color'].default_value, b['Emission Strength'].default_value = (*sang(g('mau_may'), .74), 1), (*tt, 1), gio['may'][1]
    if dem and s < .6: _trang_sao(g, col)
    return dict(dem=dem, giua=giua, chan=chan, suong=s, bo=bo)      # bo: vật sẽ xoá, dồn lại xoá một lượt cho nhanh


def _trang_sao(g, col):
    r = np.random.default_rng(31); tam = np.array(T.P(300)[:2]) if g.loai == 'pho' else np.zeros(2); k = K(); n = 170
    for a, z, R in zip(r.uniform(0, 2 * pi, n), r.uniform(.10, .85, n), r.uniform(1.8, 4.6, n)):
        q = math.sqrt(1 - z * z) * 2150; p = np.array([tam[0] + math.cos(a) * q, tam[1] + math.sin(a) * q, z * 2150]); V = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
        k.them(p + V * R, V, [np.array(f)], tron(hex_('#fff6d8'), hex_('#cfe0ff'), r.uniform()), SANG)
    a, z = math.radians(100), .24; q = math.sqrt(1 - z * z) * 2050; k.bi(tam[0] + math.cos(a) * q, tam[1] + math.sin(a) * q, z * 2050, 92, hex_('#ffeebc'), hex_('#fff8dc'), n=40, k=20, m=SANG)
    o = C.vat_the('TT_TrangSao', _luoi(k, 'TT_TrangSao'), col); o.visible_shadow = False; me = o.data; me.materials[SANG] = _vl_sang('TT_sao', 1.)


def _suong(g, sc):
    """Sương theo khoảng cách. Không đặt sương thì vẫn cho lớp xa ngả rất nhẹ theo màu chân trời của giờ đang chọn."""
    s = sc['suong']; xa = 1300 * (110 / 1300) ** s
    bc_chung.phu_suong(sc['chan'], **(dict(gan=xa * .10, xa=xa, toi=.55 + .42 * s) if s else bc_chung.SUONG_NHE))


# ───────────────────────── cây thay thế: gốc ở (0,0,0), cao chừng 8-12 m ─────────────────────────
def _tan(k, r, tam, R, c, so=6, n=14, m=0):
    """Tán tròn nhiều múi."""
    lo, hi = tam[2] - R, tam[2] + R; f = lambda z: tron(bong(c), c, float(np.clip((z - lo) / (hi - lo), 0, 1)))
    for i in range(so + 2):
        a = i * 2 * pi / so + r.uniform(-.2, .2); q = 0 if i >= so else R * .55; z = tam[2] + (R * .45 * (i - so) if i >= so else r.uniform(-.2, .1) * R); b = R * (.72 if i >= so else r.uniform(.5, .62)); k.bi(tam[0] + q * math.cos(a), tam[1] + q * math.sin(a), z, b, f(z - b), f(z + b), n=n, k=max(6, n // 2 + 1), m=m)


def _nam(k, r, h, R, mu, x=0., y=0., n=18, dom=True):
    """Một cây nấm cao h, mũ bán kính R."""
    with k.tai(x, y, 0):
        th = hex_('#fff3e0'); k.tien([(R * .24, h * .80, 1, 0), (R * .20, h * .5, 1, 0), (R * .27, h * .18, 1, .1), (R * .34, 0, 1, .2), (R * .30, -1., 1, 0)], sang(th, .8), max(8, n // 2), mau2=th)
        z0, H = h * .74, h * .26 + R * .30; u = np.linspace(.02, 1, 7); k.tien([(R * math.sin(a * pi / 2), z0 + H * math.cos(a * pi / 2), math.sin(a * pi / 2) * H, math.cos(a * pi / 2) * R) for a in u] + [(R * .97, z0 - H * .10, .6, -.8)], bong(mu, .6), n, mau2=mu)
        k.tien([(R * .97, z0 - H * .10, .3, -1), (R * .6, z0 + H * .04, 0, -1), (R * .22, z0 + H * .10, 0, -1)], sang(th, .82), n)
        if dom:
            for i in range(9):
                a = i * 2.4 + r.uniform(-.2, .2); t = .30 + .55 * ((i % 3) / 2); q = R * math.sin(t * pi / 2); p = np.array([math.cos(a) * q, math.sin(a) * q, z0 + H * math.cos(t * pi / 2)]); k.bi(*p, R * r.uniform(.11, .17), TRANG, n=9, k=5)


def _xoay_keo(k, R, day, c1, c2, z, m=0):
    """Đĩa kẹo xoắn đứng, tâm cao z, nhìn được từ hai phía."""
    c = np.array([c1, c2]); n, v = 36, 5
    k.tru((0, 0, z), -day * .5, day * .5, R, c1, day * .35, 28, truc='y', m=m); u = np.linspace(0, 1, v + 1) * R * .93
    for s in (-1, 1):
        for i in range(0, 8, 2):      # bốn cánh xoắn màu thứ hai
            a0 = i * pi / 4; t = np.linspace(0, 1, 9); A, B = a0 + t * 2.4, a0 + t * 2.4 + pi / 4; q = t * R * .92; V = np.concatenate([np.c_[np.cos(A) * q, np.full(9, s * (day * .5 + .012 * R)), z + np.sin(A) * q], np.c_[np.cos(B) * q, np.full(9, s * (day * .5 + .012 * R)), z + np.sin(B) * q]])
            j = np.arange(8); F = np.stack([j, j + 1, j + 10, j + 9], 1); p = V[F[4]]; F = F if np.cross(p[1] - p[0], p[2] - p[0])[1] * s > 0 else F[:, ::-1]; k.them(V, np.tile((0, s, 0), (18, 1)), [F], c2, m)


def _soc_ong(k, q, r, c1, c2, n=10, doan=9):
    """Ống sọc hai màu xen nhau."""
    q = np.asarray(q, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, L[-1], doan * 3 + 1); Q = np.stack([np.interp(t, L, q[:, i]) for i in range(3)], 1)
    for i in range(doan): k.ong(Q[i * 3:i * 3 + 4], r, c1 if i % 2 else c2, n)


def _tinh_the(k, x, y, h, R, c, ngh=0., hg=0., n=6, m=0):
    """Một thỏi pha lê sáu cạnh, mặt phẳng sắc."""
    a = np.arange(n) * 2 * pi / n; V = np.concatenate([np.c_[np.cos(a) * R * .8, np.sin(a) * R * .8, 0 * a - .8], np.c_[np.cos(a) * R, np.sin(a) * R, 0 * a + h * .68], [[0, 0, h]]])
    with k.tai(x, y, 0, rz=hg, ry=ngh):
        for i in range(n):
            j = (i + 1) % n; p = V[[i, j, n + j, n + i]]; b = (a[i] + pi / n); f = sang(c, .72 + .5 * (i % 3) / 2); k.them(p, [(math.cos(b), math.sin(b), 0)] * 4, [np.arange(4)[None]], bong(f, .5), m, f); d = np.array([math.cos(b) * h * .32, math.sin(b) * h * .32, R]); k.them(V[[n + i, n + j, 2 * n]], [d] * 3, [np.arange(3)[None]], tron(f, TRANG, .35), m)


def _bong_hoa(k, r, h, R, c, x=0., y=0., canh=8, n=9):
    """Hoa khổng lồ cánh tròn, mặt hoa ngửa nghiêng về -Y."""
    la = hex_('#4fae4a'); k.ong([(x, y, -.8), (x + .04 * h, y + .03 * h, h * .5), (x, y, h)], h * .022 + .05, la, 8)
    for s in (-1, 1):
        with k.tai(x, y, h * .28, rz=.5 + s * 1.2, ry=-.5): k.bi(h * .16, 0, 0, h * .15, bong(la, .6), la, rz=h * .03, n=10, k=5)
    with k.tai(x, y, h, rx=.95):
        for i in range(canh):
            with k.tai(rz=i * 2 * pi / canh): k.bi(R * .64, 0, .0 + .02 * (i % 2), R * .37, sang(c, .82), c, rz=R * .13, n=n, k=6)
        k.bi(0, 0, R * .08, R * .36, hex_('#f0a81e'), hex_('#ffd84a'), rz=R * .24, n=14, k=7)


def _dua(k, r, h, c):
    q = T.dua(); d, s = bong(c), c; b = {tuple(np.round(T.MAU[a], 4)): v for a, v in (('la1', d), ('la1s', s), ('la2s', tron(s, d, .25)))}
    for i, X in enumerate(q.C):
        for a, v in b.items():
            if np.abs(X[0, :3] - a).max() < 1e-3: q.C[i] = np.c_[np.tile(v, (len(X), 1)), np.ones(len(X))]
    with k.tai(rz=r.uniform(0, 6), ti=h / 8.): k.ghep(q)


def _kho(k, r, h, c):
    """Cây trụi lá, cành vươn cong."""
    d = hex_('#6b4a3c'); R = h * .036
    def canh(p, a, t, L, R, sau):
        u = np.array([math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t)]); q = p + u * L * .55; e = q + (u * .8 + np.array([0, 0, .45])) * L * .5; k.ong([p, q, e], (R, R * .75, R * .5), d, 7 if sau else 5)
        if sau:
            for i in range(3): canh(e if i else q, a + (i - 1) * 1.1 + r.uniform(-.2, .2), t * .6 + .35 + r.uniform(-.1, .2), L * .62, R * .5, sau - 1)
        else: k.bi(*e, h * .035, bong(c, .6), c, n=6, k=4)      # chồi hoặc lá sót lại đầu cành
    k.ong([(0, 0, -1), (0, 0, 0), (.02 * h, 0, h * .22), (0, 0, h * .42)], (R * 2, R * 1.6, R * 1.15, R), d, 9); g = r.uniform(0, 6)
    for i in range(4): canh(np.array([0, 0, h * (.30 + .04 * i)]), g + i * 1.65, .6, h * .30, R * .7, 1)
    canh(np.array([0, 0, h * .42]), g, 1.35, h * .32, R * .8, 1)


def cay(kieu, i, c, xa=False):
    """Một cây kiểu kieu, biến thể i, màu c, cao chừng 9 m. xa: bản ít mặt cho rừng xa."""
    k, r = K(), np.random.default_rng(700 + i); n = 9 if xa else 18; k2 = tron(c, TRANG, .72)
    if kieu == 'thong':
        h = (10, 11.5, 8.6)[i % 3]; k.tru((0, 0, 0), -1, h * .3, .32, NAU, n=8, r1=.24)
        for j in range(4 if xa else 5):
            t = j / (3 if xa else 4); R = 2.7 * (1 - .70 * t); z = h * (.15 + .60 * t); H = h * .36; k.tien([(1e-3, z + H, .4, 1), (R * .55, z + H * .42, 1, .62), (R, z, 1, .55), (R * .93, z - .16, .5, -.8), (.2, z + .25, 0, -1)], bong(c, .5), n, mau2=c, lech=j)
    elif kieu == 'nam':
        h, R = ((7.6, 3.), (9.4, 2.6), (6., 3.3))[i % 3]; _nam(k, r, h, R, c, n=n + 4, dom=not xa)
        if not xa: _nam(k, r, h * .42, R * .42, tron(c, TRANG, .15), R * .75, -R * .3, 14)
    elif kieu == 'keo':
        if i % 3 == 0: _soc_ong(k, [(0, 0, -1), (0, 0, 6.)], .24, TRANG, c, 8, 4 if xa else 8); _xoay_keo(k, 2.5, .8, k2, c, 7.4)
        elif i % 3 == 1: _soc_ong(k, [(0, 0, -1), (0, 0, 5.)], .30, TRANG, tron(c, KEM, .3), 8, 3 if xa else 6); _tan(k, r, (0, 0, 6.6), 2.6, tron(c, TRANG, .25), 4 if xa else 6, 9 if xa else 14)      # kẹo bông
        else:
            a = np.linspace(0, pi, 8); _soc_ong(k, [(0, 0, -1), *[(1.3 - 1.3 * math.cos(t), 0, 6.6 + 1.3 * math.sin(t)) for t in a], (2.6, 0, 5.6)], .42, TRANG, c, 8 if xa else 12, 7 if xa else 13)      # gậy kẹo
    elif kieu == 'xuong_rong':
        h = (6.6, 5.2, 7.6)[i % 3]; _xr(k, r, h, c, 8 if xa else 12, 2 + i % 2, not xa)
    elif kieu == 'dua': _dua(k, r, (9., 7.8, 10.2)[i % 3], c)
    elif kieu == 'kho': _kho(k, r, (9., 7.6, 10.4)[i % 3], c)
    elif kieu == 'hoa': _bong_hoa(k, r, (6.4, 8., 5.2)[i % 3], (2.3, 2., 2.5)[i % 3], c, canh=(8, 7, 10)[i % 3], n=7 if xa else 10)
    else:
        h = (8.4, 6.4, 10.)[i % 3]; _tinh_the(k, 0, 0, h, 1.15, c)
        for j in range(3 if xa else 5): a = j * 1.26 + r.uniform(-.2, .2); _tinh_the(k, math.cos(a) * .9, math.sin(a) * .9, h * r.uniform(.35, .62), .62, tron(c, TRANG, .2 * (j % 2)), .42, a)
    return k


def _xr(k, r, h, c, n, tay, hoa, moc=None):
    """Xương rồng cột có tay, sống nổi."""
    d = bong(c, .55); R = h * .085
    def cot(q, R):
        k.ong(q, R, c, n); e = q[-1]; k.bi(*e, R, c, n=n, k=6)
        for j in range(n // 2) if hoa else ():
            a = j * 4 * pi / n; k.ong(np.asarray(q, float) + R * .93 * np.array([math.cos(a), math.sin(a), 0]), R * .12, d, 4)
    cot([(0, 0, -.8), (0, 0, h * .5), (0, 0, h)], R); g = r.uniform(0, 6)
    for i in range(tay):
        a = g + i * (pi if tay == 2 else 2.1); z = h * (.36 + .11 * i); L = h * .20; x, y = math.cos(a), math.sin(a); t = np.linspace(0, pi / 2, 5); cot([(0, 0, z)] + [(x * (L * .55 + L * .45 * math.sin(b)), y * (L * .55 + L * .45 * math.sin(b)), z + L * .45 * (1 - math.cos(b))) for b in t] + [(x * L, y * L, z + h * (.28 + .06 * i))], R * .68)
    if hoa:
        for i in range(3): a = g + i * 2.1; k.bi(math.cos(a) * R * .5, math.sin(a) * R * .5, h + R * .85, R * .36, moc or hex_('#ff6f9f'), n=8, k=5)


def _lum(kieu, i, mau, tuyet):
    """Lùm cây rừng xa của duong_rung: 7 đến 9 cây trong bán kính 9 m."""
    k, r = K(), np.random.default_rng(40 + i); n = 7; j = np.arange(n) + .5
    for q, (x, y) in enumerate(np.c_[np.cos(j * 2.4), np.sin(j * 2.4)] * (8.5 * np.sqrt(j / n))[:, None]):
        with k.tai(x, y, 0, rz=r.uniform(0, 6), ti=r.uniform(.85, 1.25)): k.ghep(cay(kieu, i + q, mau[(q * 3 + i) % len(mau)], True)); k.tru((0, 0, 0), -5, .1, .3, NAU if kieu not in ('nam', 'keo') else KEM, n=6)
    return _luoi(k, f'TT_Lum{i}', tuyet)


def _thay(bang):
    """Mọi vật đang dùng mesh cũ chuyển sang mesh mới."""
    for cu, moi in bang.items():
        me = bpy.data.meshes.get(cu)
        if me and me != moi: me.user_remap(moi)


# ───────────────────────── đồ trang trí: (khối, bán kính, có tự sáng) ─────────────────────────
def mon(ten, i, c1, c2, dem):
    """Đồ đặt hai bên đường, cao chừng 1,5 đến 3 m, mặt chính nhìn -Y. Trả về (K, bán kính)."""
    k, r = K(), np.random.default_rng(900 + i); a, b = (c1, c2) if i % 2 == 0 else (c2, c1); S = SANG if dem else 0
    if ten == 'nam': _nam(k, r, 2.5, 1.05, a, n=22); _nam(k, r, 1.35, .55, b, .85, -.55, 16); _nam(k, r, .9, .4, a, -.75, -.6, 14); return k, 1.3
    if ten == 'keo_que':
        _soc_ong(k, [(0, 0, -.8), (0, 0, 1.75)], .085, TRANG, a, 8, 5); _xoay_keo(k, .85, .34, tron(a, TRANG, .75), a, 2.35)
        with k.tai(.85, -.35, 0, ti=.62, rz=.4): _soc_ong(k, [(0, 0, -.8), (0, 0, 1.75)], .085, TRANG, b, 8, 4); _xoay_keo(k, .85, .34, tron(b, TRANG, .75), b, 2.35)
        return k, 1.35
    if ten == 'kem':
        v = hex_('#e8a552'); k.tien([(.62, 1.35, 1, .3), (.66, 1.2, 1, 0), (.14, -.05, 1, -.4), (.02, -.3, 0, -1)], bong(v, .7), 16, mau2=v)
        for j in range(4): k.tien([(.66 - .13 * j, 1.16 - .3 * j, 1, 0), (.62 - .13 * j, 1.06 - .3 * j, 1, 0)], bong(v, .6), 16)
        k.tru((0, 0, 0), -.3, .22, .5, TRANG, .08, 16); k.bi(-.32, 0, 1.62, .5, a, tron(a, TRANG, .4), n=16, k=9); k.bi(.34, .05, 1.62, .5, b, tron(b, TRANG, .4), n=16, k=9); k.bi(0, 0, 2.15, .5, TRANG, n=16, k=9); k.bi(0, 0, 2.68, .16, hex_('#e8322c'), n=10, k=7); return k, .9
    if ten == 'xuong_rong': _xr(k, r, 2.7, hex_('#4fae55'), 12, 2 + i % 2, True, a); k.bi(.8, -.5, .28, .42, bong(hex_('#6fbf5a'), .6), hex_('#6fbf5a'), n=14, k=8); k.bi(.8, -.5, .68, .13, b, n=8, k=5); return k, 1.2
    if ten == 'nguoi_tuyet':
        t = hex_('#f4f8ff'); q = hex_('#c4d6ee')
        for z, R in ((.62, .85), (1.72, .62), (2.52, .45)): k.bi(0, 0, z, R, q, t, n=20, k=12)
        k.tru((0, 0, 0), 2.12, 2.32, .52, a, .08, 18); k.hop(.12, .36, -.62, -.42, 1.55, 2.2, a, .05)
        for s in (-1, 1): k.bi(s * .16, -.40, 2.64, .055, DEN, n=8, k=6); k.ong([(s * .5, 0, 1.9), (s * .95, -.1, 2.2), (s * 1.15, -.1, 2.5)], .045, NAU, 6)
        for z in (1.5, 1.8): k.bi(0, -.60, z, .07, DEN, n=8, k=6)
        k.ong([(0, -.42, 2.52), (0, -.62, 2.50), (0, -.82, 2.47)], (.09, .06, .015), hex_('#ff8a2a'), 8); k.tru((0, 0, 0), 2.86, 2.94, .52, DEN, .03, 18); k.tru((0, 0, 0), 2.9, 3.36, .33, DEN, .05, 18); k.tru((0, 0, 0), 2.95, 3.07, .345, b, .02, 18); return k, 1.15
    if ten == 'thong_den':
        c = hex_('#2f8f5b'); k.tru((0, 0, 0), -.4, .6, .16, NAU, n=8)
        for j in range(4): R, z = 1.05 * (1 - .22 * j), .42 + .56 * j; k.tien([(1e-3, z + 1., .4, 1), (R * .55, z + .42, 1, .62), (R, z, 1, .55), (R * .9, z - .09, .5, -.8), (.1, z + .1, 0, -1)], bong(c, .5), 16, mau2=c)
        for j in range(20): t = j / 19; R = 1.02 * (1 - .80 * t); g = j * 2.4; k.bi(R * math.cos(g), R * math.sin(g), .5 + 2. * t, .085, (a, b, hex_('#ffd84a'))[j % 3], n=8, k=5, m=S)
        k.bi(0, 0, 3.12, .2, hex_('#ffd84a'), n=6, k=4, m=S); return k, 1.1
    if ten == 'hop_qua':
        for x, y, z, w, h, c, d in ((-.25, .1, 0, .62, 1.05, a, b), (.72, -.35, 0, .42, .68, b, a), (-.2, .1, 1.05, .44, .62, tron(b, TRANG, .25), a)):
            k.hop(x - w, x + w, y - w, y + w, z - .1 * (z == 0), z + h, c, .06); k.hop(x - w - .02, x + w + .02, y - .1, y + .1, z - .05, z + h + .02, d, .02); k.hop(x - .1, x + .1, y - w - .02, y + w + .02, z - .05, z + h + .02, d, .02)
            for s in (-1, 1):
                with k.tai(x, y, z + h + .13, ry=s * .5): k.bi(s * .2, 0, 0, .22, d, rz=.12, n=10, k=6)
        return k, 1.2
    if ten == 'bi_ngo':
        for x, y, R in ((0, 0, 1.), (1.05, -.45, .52)):
            for j in range(9): g = j * 2 * pi / 9; k.bi(x + .38 * R * math.cos(g), y + .38 * R * math.sin(g), .74 * R, .62 * R, bong(c2 if x == 0 else hex_('#ff8a1e'), .55), c2 if x == 0 else hex_('#ff8a1e'), rz=.76 * R, n=12, k=9)
            k.ong([(x, y, 1.35 * R), (x, y, 1.65 * R), (x + .2 * R, y, 1.86 * R)], (.13 * R, .1 * R, .08 * R), hex_('#5a8f3a'), 8)
        m = hex_('#ffe36b'); f = lambda P: k.them([(x, -1.02 + .30 * abs(x) ** 2 + .12 * abs(z - .74), z) for x, z in P], [(0, -1, 0)] * len(P), [np.arange(len(P))[None]], m if dem else hex_('#4a1f10'), S)      # mặt cười
        for s in (-1, 1): f([(s * .34 - .15, .82), (s * .34 + .15, .82), (s * .34, 1.10)])
        f([(-.46, .62), (-.30, .46), (0, .36), (.30, .46), (.46, .62), (.2, .58), (0, .52), (-.2, .58)]); return k, 1.35
    if ten == 'den_long':
        g = hex_('#7a3a28'); k.tru((0, 0, 0), -.8, .35, .22, g, .06, 10); k.tru((0, 0, 0), .2, 3.2, .085, g, .02, 8); k.ong([(-.95, 0, 3.05), (-.6, 0, 3.12), (.6, 0, 3.12), (.95, 0, 3.05)], .07, g, 8)
        for s in (-1, 1): _long_den(k, s * .78, 0, 2.95, .42, a if s < 0 else b)
        return k, 1.25
    if ten == 'day_phao':
        g = hex_('#8a5a3c'); do = hex_('#e0251f'); k.tru((0, 0, 0), -.8, .2, .3, g, .06, 10); k.ong([(0, 0, 0), (0, 0, 3.0), (.12, 0, 3.25), (.55, 0, 3.3)], .07, g, 8); k.tru((.55, 0, 0), 2.85, 3.2, .14, hex_('#ffc53a'), .04, 10)
        for j in range(13):
            for s in (-1, 1):
                z = 2.75 - j * .17
                with k.tai(.55 + s * .13, 0, z, ry=s * .75, rz=j * .9): k.tru((0, 0, 0), -.13, .13, .075, do if (j + s) % 5 else a, .02, 7); k.tru((0, 0, 0), .10, .15, .078, hex_('#ffd84a'), .01, 7)
        k.bi(.55, 0, .45, .13, hex_('#ffc53a'), n=8, k=5); return k, .85
    if ten == 'dao_mai':
        k.tien([(.40, .72, 0, 1), (.58, .72, 0, 1), (.62, .62, 1, 0), (.5, .1, 1, -.2), (.36, -.2, 1, 0)], bong(a, .7), 16, mau2=a); k.tru((0, 0, 0), .5, .66, .5, hex_('#6b4a3c'), .02, 14); g = hex_('#6b4334'); h = b if i % 2 == 0 else hex_('#ff8fb3'); h = hex_('#ffce3a') if i % 2 else hex_('#ff86ae')
        k.ong([(0, 0, .5), (.1, 0, 1.2), (-.05, 0, 1.9)], (.12, .09, .06), g, 7)
        for j in range(9):
            t = r.uniform(0, 6) * .1 + j * 2.4; z = 1.1 + .1 * j; L = .95 - .045 * j; e = np.array([math.cos(t) * L, math.sin(t) * L, z + .75]); p = np.array([.03, 0, z]); k.ong([p, (p + e) / 2 + (0, 0, .05), e], (.045, .035, .02), g, 5)
            for u in np.linspace(.4, 1.05, 5): q = p + (e - p) * u + r.normal(0, .09, 3); k.bi(*q, r.uniform(.12, .19), bong(h, .75), tron(h, TRANG, .25), n=7, k=5)
        return k, 1.15
    if ten == 'bong_bay':
        k.tru((0, 0, 0), -.4, .25, .26, a, .06, 12); ds = [(0, 0, 2.75), (.55, .1, 2.35), (-.52, -.05, 2.4), (.2, -.45, 2.2), (-.25, .42, 2.3), (.05, .1, 3.35)]
        for j, (x, y, z) in enumerate(ds): c = (a, b, tron(a, TRANG, .5), hex_('#5db9f5'), b, a)[j]; k.ong([(0, 0, .2), (x * .5, y * .5, z * .55), (x, y, z - .45)], .012, TRANG, 4); k.bi(x, y, z, .40, bong(c, .75), tron(c, TRANG, .15), rz=.48, n=16, k=10); k.tru((x, y, 0), z - .56, z - .44, .07, c, .02, 6, r1=.03)
        return k, 1.
    if ten == 'hoa_to': _bong_hoa(k, r, 2.5, .85, a, canh=9); _bong_hoa(k, r, 1.6, .58, b, .75, -.45); _bong_hoa(k, r, 1.15, .42, tron(a, TRANG, .5), -.7, -.45); return k, 1.4
    # pha_le
    _tinh_the(k, 0, 0, 2.7, .42, a, 0, 0, m=S)
    for j in range(5): g = j * 1.256 + .3; _tinh_the(k, math.cos(g) * .35, math.sin(g) * .35, (1.9, 1.3, 1.6, 1.1, 1.45)[j], .26, b if j % 2 else a, .5, g, m=S)
    return k, 1.2


def _long_den(k, x, y, z, R, c):
    """Đèn lồng tròn treo tại z, thân tự sáng."""
    v = hex_('#ffc53a'); k.ong([(x, y, z), (x, y, z - .2)], .02, v, 5); zc = z - .22 - R * .86
    for s in (-1, 1): k.tru((x, y, 0), zc + s * R * .84 - .05, zc + s * R * .84 + .05, R * .46, v, .02, 12)
    k.bi(x, y, zc, R, bong(c, .8), tron(c, hex_('#ffb84a'), .25), rz=R * .84, n=18, k=10, m=SANG)
    for a in np.arange(6) * pi / 3: t = np.linspace(-1.1, 1.1, 7); k.ong(np.c_[x + np.cos(a) * np.cos(t) * R * 1.005, y + np.sin(a) * np.cos(t) * R * 1.005, zc + np.sin(t) * R * .845], .014, v, 4)
    k.ong([(x, y, zc - R * .84), (x, y, zc - R * .84 - .3)], (.05, .075), hex_('#e0302a'), 6)


# ───────────────────────── cổng chào, dây treo, pháo hoa: hệ toạ độ tim đường, z = 0 là mặt đường ─────────────────────────
def cong_chao(chu, c, dem):
    """Cổng vắt qua đường: lọt lòng rộng 12,9 m, cao 6,1 m; chữ hai mặt."""
    k = K(); d = bong(c, .7); v = hex_('#ffc53a'); xam = .3 * c[0] + .6 * c[1] + .1 * c[2]; cm = DEN if xam > .5 else hex_('#fff6d8')
    for s in (-1, 1):
        k.hop(s * 7.05 - .62, s * 7.05 + .62, -.62, .62, -1.5, .55, TRANG, .1); k.hop(s * 7.05 - .5, s * 7.05 + .5, -.5, .5, .4, 8.5, d, .1, mau2=c)
        for z in (1.4, 4.9): k.hop(s * 7.05 - .56, s * 7.05 + .56, -.56, .56, z, z + .28, v, .06)
        k.hop(s * 7.05 - .68, s * 7.05 + .68, -.68, .68, 8.4, 8.75, TRANG, .1); k.bi(s * 7.05, 0, 9.25, .55, bong(v, .8), v, n=18, k=11, m=SANG if dem else 0)
    k.hop(-7.3, 7.3, -.36, .36, 6.15, 8.25, c, .12)
    for z in (6.1, 8.12): k.hop(-6.6, 6.6, -.44, .44, z, z + .2, v, .06)
    u = np.linspace(-1, 1, 15); k.ong(np.c_[u * 5.2, 0 * u, 8.3 + 1.1 * (1 - u ** 2)], .16, TRANG, 10)
    for j in range(7): x = (j - 3) * 1.35; k.bi(x, 0, 8.3 + 1.1 * (1 - (x / 5.2) ** 2) + .05, .30, (v, TRANG)[j % 2], n=12, k=8, m=SANG if dem else 0)
    chu = ' '.join(''.join(q for q in str(chu) if q.isprintable() and ord(q) < 0x2000).split())
    if chu:
        for a in (0, pi):
            with k.tai(rz=a):
                n = len(k.F)
                try: T.chu(k, chu, 1.12, 0, -.38, 7.16, cm, .08, 11.6)
                except ValueError: break      # phông không có chữ này: để cổng trơn
                if dem: k.F[n:] = [(f, SANG) for f, _ in k.F[n:]]
    return k


def day_ngang(kieu, i, c1, c2, dem):
    """Dây căng giữa hai cột ở lệch 6,75 m; chỗ thấp nhất của đồ treo cách mặt đường 5,2 m trở lên."""
    k = K(); v = hex_('#f4efe2'); f = lambda x: 6.45 + .95 * (x / 6.75) ** 2
    for s in (-1, 1): k.tru((s * 6.75, 0, 0), -1.5, 7.5, .10, v, .03, 10); k.tru((s * 6.75, 0, 0), -1.5, .35, .2, c1, .05, 12); k.bi(s * 6.75, 0, 7.6, .19, c2, n=12, k=8)
    x = np.linspace(-6.75, 6.75, 19); k.ong(np.c_[x, 0 * x, f(x)], .025, v, 5); mau = (c1, c2, hex_('#5db9f5') if i % 2 else hex_('#5fd0b8'), TRANG)
    if kieu == 'co':
        for j, q in enumerate(np.linspace(-6.3, 6.3, 15)):
            V = np.array([(q - .36, 0, f(q - .36)), (q + .36, 0, f(q + .36)), (q, 0, f(q) - .92)])
            for s in (-1, 1): k.them(V + (0, s * .012, 0), [(0, s, 0)] * 3, [np.array([[0, 1, 2] if s > 0 else [2, 1, 0]])], mau[(j + i) % 4])
    elif kieu == 'den_long':
        for j, q in enumerate(np.linspace(-5.2, 5.2, 5)): _long_den(k, q, 0, f(q), .40, (c1, c2)[(j + i) % 2])
    else:
        for j, q in enumerate(np.linspace(-6.4, 6.4, 17)): k.tru((q, 0, 0), f(q) - .16, f(q), .05, DEN, .01, 6); k.bi(q, 0, f(q) - .30, .17, (c1, c2, hex_('#6fd0ff'), hex_('#8ff07a'))[(j + i) % 4], n=10, k=7, m=SANG)
    return k


def phao_bong(i, c1, c2):
    """Một chùm pháo hoa đang nở, bán kính chừng 1."""
    k, r = K(), np.random.default_rng(60 + i); n = 46; j = np.arange(n) + .5; f = np.arccos(1 - 2 * j / n); t = j * 2.39996
    for q, (a, b) in enumerate(zip(f, t)):
        d = np.array([math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)]); L = r.uniform(.82, 1.05); u = np.array([.42, .7, .9, 1.])[:, None] * L; p = d * u - np.array([0, 0, .10]) * u ** 2; c = (c1, c2, TRANG)[(q + i) % 3 if i % 2 else (q + i) % 2]; k.ong(p, (.004, .010, .014, .010), c, 4, SANG); k.bi(*p[-1], .034, tron(c, TRANG, .5), n=6, k=4, m=SANG)
    for q in range(0, n, 3): a, b = f[q], t[q] + .4; k.bi(math.sin(a) * math.cos(b) * .45, math.sin(a) * math.sin(b) * .45, math.cos(a) * .45, .024, TRANG, n=6, k=4, m=SANG)
    return k


# ───────────────────────── chỗ đặt ─────────────────────────
class Cho:
    """Các chỗ trống hai bên đường: ds = [(s, phía)] còn dùng được. dat(s, u) -> (x, y, z mặt đất, góc đường)."""
    def lay(s, q, b=None, xa=3.2):
        """Lấy những chỗ trống quanh quãng q (cả hai phía nếu b=None) ra khỏi danh sách."""
        s.ds = [(a, c) for a, c in s.ds if (b is not None and c != b) or abs(a - q) > xa]


class ChoRung(Cho):
    def __init__(s, moc=True, ha=None):
        s.moc, s.ha = moc, ha      # ha(x, y): đất đã bị hạ bao nhiêu khi có biển
        import duong_rung as D
        s.D = D; moc = [(a, 1 if u > 0 else -1, r) for a, u, r in D.MOC.values()] if s.moc else []; s.ds = [(float(q) + (1.2 if b > 0 else 0), b) for q in np.arange(4, 597, 4.6) for b in (-1, 1) if not (abs(q - D.S_CAU) < 15 or b < 0 and (D.S_DA[0] - 4 < q < D.S_DA[1] + 2 or 170 < q < 252)) and not any(b == h and abs(q - a) < r + 1.5 for a, h, r in moc)]
    def dat(s, q, u):
        D = s.D; x, y = D.lech(q, u); z = max(float(D.do_cao(np.array([x]), np.array([y]))[0][0]), float(np.interp(q, D.S, D.TZ)) + float(np.interp(abs(u), [4.7, 5.6, 7., 8.6], [-.03, -.05, -.12, -.95]))) + (s.ha(x, y) if s.ha and u < 0 else 0); return float(x), float(y), z - .06, D.duong(q)[1]
    def lech(s, r, R): return 8.3 + R + float(r.uniform(0, 1.6)) if R > .6 else 7.
    def ngang(s, ds): return [q for q in ds if abs(q - s.D.S_CAU) > 16 and not 505 < q < 572]


class ChoPho(Cho):
    """Trên vỉa hè, giữa hai món có sẵn (đèn, bồn hoa, cây) nên chắc chắn không rơi vào ngã tư."""
    def __init__(s, col):
        co = {}; vt = []
        for o in col.all_objects:
            if o.name.startswith(('PHO_CotDen', 'PHO_BonHoa', 'PHO_Cay')) and not o.name.startswith(('PHO_CayXa', 'PHO_CayLum')): vt.append(o.location[:2])
        from scipy.spatial import cKDTree
        cay = cKDTree(np.array(vt) if vt else np.zeros((1, 2)) + 1e6); g = lambda q, b: cay.query(T.P(q, b * 7.7)[:2])[0] < .9; s.ds = []
        for q in np.arange(-90, 712, 6.5):
            for b in (-1, 1):
                if 2 < q + 3.25 < 597 and g(q, b) and g(q + 6.5, b): s.ds.append((float(q) + 3.25, b))
        s.goc = list(s.ds)
    def dat(s, q, u): p = T.P(q, u); return p.x, p.y, p.z + T.CAO_VIA, T.duong(q)[1]
    def lech(s, r, R): return max(7.7, 6.4 + R)
    def ngang(s, ds): c = {b: np.array([a for a, k in s.goc if k == b]) for b in (-1, 1)}; return sorted({float(c[1][np.abs(c[1] - q).argmin()]) for q in ds if len(c[1]) and np.abs(c[1] - q).min() < 7 and np.abs(c[-1] - c[1][np.abs(c[1] - q).argmin()]).min() < .1})


# đồ trang trí lay theo gió: (biên độ mét, từ độ cao, tới độ cao)
GIO_DO = {'dao_mai': (.04, .7, 2.6), 'bong_bay': (.14, .3, 3.3), 'hoa_to': (.06, .3, 2.6), 'day_phao': (.03, 2.9, .4), 'den_long': (.05, 2.95, 1.9)}


def _them_do(g, col, cho, sc):
    """Cổng, dây, đồ trang trí, pháo hoa. Trả về [(x, y, bán kính)] để dọn cây vướng."""
    c1, c2 = g('mau_do1'), g('mau_do2'); t = g('tuyet') / 100; r = np.random.default_rng(77); ra = []; kho = C.bo_suu_tap('TuTao_Do', col); hg = lambda q: cho.D.duong(q) if g.loai == 'rung' else T.duong(q)
    def ngang(me, q): p, h = hg(q); C.vat_the(me.name, me, kho, vi_tri=p - Vector((0, 0, .05 if g.loai == 'rung' else 0)), xoay=(0, 0, h))
    if g('cong'):
        me = _luoi(cong_chao(g('chu_cong'), g('mau_cong'), sc['dem']), 'TT_Cong', t)
        for q in cho.ngang([17, 104, 152, 268, 350, 440, 588] if g.loai == 'rung' else [17, 62, 141, 368, 511, 575]):
            ngang(me, q); cho.lay(q, xa=4.5); ra += [(*cho.dat(q, b * 7.05)[:2], 1.) for b in (-1, 1)]; sc.setdefault('cong', []).append(q)
    if g('day_treo') != 'khong':
        me = [bc_chung.gio(_luoi(day_ngang(g('day_treo'), i, c1, c2, sc['dem']), f'TT_Day{i}', t), 'treo', {'co': .12, 'den_long': .06}.get(g('day_treo'), .03), 6.45, 6.45 - 1.2, .95 / 6.75 ** 2, 2.2) for i in (0, 1)]; n = int(g('so_day'))
        for i, q in enumerate(q for q in cho.ngang(np.linspace(8, 592, n).tolist()) if all(abs(q - a) > 11 for a in sc.get('cong', ()))): ngang(me[i % 2], q); cho.lay(q, xa=2.); ra += [(*cho.dat(q, b * 6.75)[:2], .4) for b in (-1, 1)]
    ds = [m for m in (g('do_1'), g('do_2'), g('do_3')) if m != 'khong']
    if ds:
        me = {}; cho.ds.sort(); n = min(int(g('so_do')), len(cho.ds))
        for i, j in enumerate(np.linspace(0, len(cho.ds) - 1, n).round().astype(int)):
            (q, b), m, v = cho.ds[j], ds[(i + i // len(ds)) % len(ds)], i // 2 % 2
            if (m, v) not in me: k, R = mon(m, v, c1, c2, sc['dem']); me[m, v] = bc_chung.gio(_luoi(k, f'TT_{m}{v}', t), 'la', *GIO_DO[m]) if m in GIO_DO else _luoi(k, f'TT_{m}{v}', t), R
            me_, R = me[m, v]; ti = g('co_do') / 100 * float(r.uniform(.9, 1.1)) * (1.25 if g.loai == 'rung' else 1.); ti = min(ti, 1.55 / R) if g.loai == 'pho' else ti; x, y, z, h = cho.dat(q, b * cho.lech(r, R * ti)); ra.append((x, y, R * ti))
            C.vat_the(me_.name, me_, kho, vi_tri=(x, y, z), xoay=(0, 0, h - b * pi / 2 + b * .4 + float(r.uniform(-.25, .25))), ti_le=(ti,) * 3)      # mặt nhìn ra đường, chếch về phía xe tới
    if g('phao_hoa'):
        me = [_luoi(phao_bong(i, *((c1, c2), (c2, hex_('#7fe3ff')), (hex_('#ff8fd0'), c1))[i]), f'TT_Phao{i}') for i in range(3)]
        for m in me: m.materials[SANG] = _vl_sang('TT_phao', 1.); m['NTV_DONG'] = 'phao'
        for i in range(int(g('phao_hoa'))):
            q = (i * 61.8 + 20) % 600; p, h = hg(q); b = (-1) ** i; o = C.vat_the(f'TT_Phao{i % 3}', me[i % 3], kho, vi_tri=(p.x + b * math.cos(h) * r.uniform(8, 75), p.y + b * math.sin(h) * r.uniform(8, 75), p.z + r.uniform(48, 95)), xoay=(0, 0, r.uniform(0, 6)), ti_le=(r.uniform(11, 19) * (1., .55, .8)[(i // 3) % 3],) * 3); o.visible_shadow = False
    return ra


def _ghi_den(g, col, duong):
    """Vị trí đèn phố, đèn lồng cho máy vẽ chiếu sáng thật: world['NTV_DEN_PHO'] = json [{s, lech, vi_tri, mau, tam, manh, loai}] xếp theo mét đường s.
    mau tuyến tính; tam: tầm chiếu mét, ngoài tầm là tắt hẳn; manh: độ sáng so với đèn phố (1)."""
    from scipy.spatial import cKDTree
    q = np.arange(-60, 660, .5); P = np.array([duong(a)[0][:] for a in q]); H = np.array([duong(a)[1] for a in q]); cay_ = cKDTree(P[:, :2]); ra = []; am = hex_('#ffc070'); c1, c2 = g('mau_do1'), g('mau_do2')
    def them(p, mau, tam, manh, loai):
        d, i = cay_.query(p[:2])
        if d < 26: ra.append(dict(s=round(float(q[i]), 1), lech=round(float((p[0] - P[i, 0]) * math.cos(H[i]) + (p[1] - P[i, 1]) * math.sin(H[i])), 2), vi_tri=[round(float(x), 2) for x in p], mau=[round(float(x), 4) for x in mau], tam=tam, manh=manh, loai=loai))
    bo = lambda o: tron(o, am, .55)      # ánh đèn màu ngả ấm để mặt nhân vật không ám màu
    for o in col.all_objects:
        t = o.name.split('.')[0]; M = o.matrix_basis
        if t == 'PHO_CotDen': them(M @ Vector((0, -1.1, 6.3)), am, 9., 1., 'cot')
        elif t.startswith('TT_Day'):
            k = int(t[-1])
            if g('day_treo') == 'den_long': [them(M @ Vector((x, 0, 5.55)), bo((c1, c2)[(j + k) % 2]), 9., .7, 'day') for j, x in ((1, -2.6), (3, 2.6))]
            elif g('day_treo') == 'den_nhay': them(M @ Vector((0, 0, 5.9)), bo(c1 if k else c2), 9., .6, 'day')
        elif t.startswith('TT_den_long'): them(M @ Vector((0, -.2, 2.3)), am, 6., .5, 'lan')
        elif t == 'TT_Cong': them(M @ Vector((0, 0, 6.)), am, 9., .8, 'cong')
    bpy.context.scene.world['NTV_DEN_PHO'] = json.dumps(sorted(ra, key=lambda d: d['s']), separators=(',', ':'))


# ───────────────────────── biển ─────────────────────────
def _dao(k, x, y, z, R, cat, la, r, n=3):
    """Đảo nhỏ: vành cát, gò xanh, vài cây dừa."""
    k.bi(x, y, z - R * .05, R, sang(cat, .9), cat, rz=R * .16, n=22, k=8); k.bi(x + R * .1, y, z + R * .02, R * .68, bong(la, .55), la, rz=R * .30, n=18, k=8); k.bi(x - R * .28, y + R * .2, z, R * .42, bong(la, .6), la, rz=R * .22, n=14, k=7)
    for i in range(n):
        a = i * 2.3 + r.uniform(0, 1); q = T.dua()
        with k.tai(x + math.cos(a) * R * .55, y + math.sin(a) * R * .55, z + R * .13, rz=r.uniform(0, 6), ti=R * .075): k.ghep(q)


def _thuyen_buom(c, c2):
    """Thuyền buồm nhỏ: thân gỗ tròn, hai cánh buồm."""
    k = K(); u = np.linspace(-1, 1, 11); rg = 1.25 * (1 - np.abs(u) ** 2.4) + .03; z = .8 + .5 * u ** 4; V, N = [], []
    for i in range(11): V += [(-rg[i], u[i] * 3.6, z[i]), (-rg[i] * .55, u[i] * 3.3, -.4), (rg[i] * .55, u[i] * 3.3, -.4), (rg[i], u[i] * 3.6, z[i])]; N += [(-1, u[i], .2), (-.8, u[i], -.6), (.8, u[i], -.6), (1, u[i], .2)]
    k.them(V, N, [np.array([(i * 4 + j + 4, i * 4 + j + 5, i * 4 + j + 1, i * 4 + j) for i in range(10) for j in range(3)])], c); k.them([v for i in range(11) for v in ((-rg[i], u[i] * 3.6, z[i] - .12), (rg[i], u[i] * 3.6, z[i] - .12))], [(0, 0, 1)] * 22, [np.array([(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(10)])], hex_('#d9965a'))
    for s in (-1, 1): k.ong(np.c_[s * rg, u * 3.6, z], .1, TRANG, 6)
    k.ong([(0, -.2, .5), (0, -.2, 8.2)], .09, NAU, 7); k.ong([(0, -.2, 1.5), (0, 3.1, 1.6)], .07, NAU, 6)
    for P, m in (([(-.25, 1.7), (3.1, 1.75), (1.9, 4.2), (.6, 6.6), (-.2, 8.)], TRANG), ([(-3.3, 1.7), (-.5, 1.9), (-.35, 7.2), (-1.6, 4.8)], c2)):
        for s in (-1, 1): Q = [(s * .03 + .28 * math.sin((z_ - 1.7) / 6.3 * pi), y, z_) for y, z_ in P]; k.them(Q, [(s, 0, 0)] * len(Q), [np.arange(len(Q))[None, ::s]], m)
    return k


def _tau(g, col, ds, z, r):
    """Thả thuyền: ds = [(x, y)]."""
    mau = [hex_(c) for c in ('#ff7f6b', '#ffc53a', '#2f7fe0', '#5fd0b8', '#fbfaf4')]; me = [bc_chung.gio(_luoi(_thuyen_buom(mau[i], mau[(i + 2) % 4]), f'TT_ThuyenBien{i}'), 'nhap_nho', .16, giay=3.6) for i in range(3)]
    for i, (x, y) in enumerate(ds): C.vat_the(f'TT_ThuyenBien{i % 3}', me[i % 3], col, vi_tri=(x, y, z), xoay=(0, 0, r.uniform(0, 6)), ti_le=(1.5,) * 3)


def _bien_rung(g, col, sc, D):
    """Phía -X của đường hạ dần thành bãi cát rồi biển. Mặt đường, lề, hàng rào giữ nguyên; cây dưới nước thì bỏ, cây trên bãi hạ theo đất.
    Quanh mét 165-245 bãi rộng, thoải, nước nông cho nhân vật chơi: cát từ ngang -17 tới mép nước khoảng -48, lội được tới khoảng -60."""
    from scipy.interpolate import RegularGridInterpolator as RG
    BIEN = -3.; o = bpy.data.objects['DiaHinh']; me = o.data; n = len(me.vertices); V = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float)
    xs, ys = np.unique(np.round(V[:, 0], 3)), np.unique(np.round(V[:, 1], 3)); X, Y = V[:, 0].reshape(len(ys), len(xs)), V[:, 1].reshape(len(ys), len(xs)); Z0 = V[:, 2].reshape(X.shape).copy(); j = np.argsort(D.TY)
    def vao(x, y): return np.interp(y, D.TY[j], D.TX[j]) - x      # xa đường về phía biển
    cua = lambda y: D.muot(-y, *(-float(D.duong(q)[0].y) for q in (440, 474))) * (1 - D.muot(-y, *(-float(D.duong(q)[0].y) for q in (556, 590))))
    dl = vao(X, Y) + 7 * D.on(Y, 0 * Y + 40, 55, 12) - 22 * cua(Y); w = D.muot(dl, 10, 27)
    if g('moc_duong'): w = w * D.muot(np.min([np.hypot(X - a, Y - b) - c for a, b, c in D.VUNG_MOC], 0), 0, 12)      # đất quanh nhà gỗ, tháp canh giữ nguyên
    bai = np.interp(dl, [8, 27, 40, 50, 60, 85, 150], [BIEN + 5.5, BIEN + 3.4, BIEN + 1.5, BIEN + .3, BIEN - 1.1, BIEN - 3.5, BIEN - 6]); Z = Z0 * (1 - w) + bai * w
    rong = vao(X, Y) + 2.2 * D.on(Y, 0 * Y + 9, 24, 5); yb = float(D.duong(205)[0].y); vung = D.muot(-abs(Y - yb), -58, -40); vung = vung * D.muot(np.min([np.hypot(X - a, Y - b) - c for a, b, c in D.VUNG_MOC], 0), 0, 12) if g('moc_duong') else vung; mat = np.interp(rong, [6, 13, 18, 30, 48, 60, 76, 92, 150], BIEN + np.array([3.4, 2.2, 1.15, .72, 0, -.42, -1.1, -3.5, -6.])); k = D.muot(rong, 7, 15); Z = Z * (1 - vung) + (Z0 * (1 - k) + mat * k) * vung
    V[:, 2] = Z.ravel(); me.vertices.foreach_set('co', V.astype('f').ravel()); sac = np.empty(n, 'f'); a = me.attributes['sac'].data; a.foreach_get('value', sac); sac = np.maximum(sac, ((Z < BIEN + 3.) & (dl > 12) & (vung < .5) | (vung >= .5) & (rong > 14.5)).ravel()); a.foreach_set('value', sac.astype('f')); me.update()
    f0, f1, fd, fb = (RG((ys, xs), q, bounds_error=False, fill_value=None) for q in (Z0, Z, dl, np.where(vung > .4, rong, 0))); bo = []
    for q in list(col.all_objects):
        t = q.name.split('.')[0]
        if q.type != 'MESH' or not t.startswith(('Thong', 'Tron', 'Bui', 'Co', 'Hoa', 'Lum', 'Da')) or t == 'CocTieu': continue
        p = np.array([[q.location.y, q.location.x]]); xa = float(fd(p)[0])
        if float(fb(p)[0]) > 12: bo.append(q); continue      # bãi chơi để trống
        if xa < 10: continue
        z = float(f1(p)[0]); q.location.z += z - float(f0(p)[0])
        if z < BIEN + (.9 if t.startswith('Lum') is False else 2.2) or t.startswith('Lum') and xa > 25 or t.startswith(('Co', 'Hoa')) and z < BIEN + 2.4 or t.startswith(('Thong', 'Tron')) and hash_(q.location) < .55: bo.append(q)
    sc['ha'] = lambda x, y: float((f1((y, x)) - f0((y, x))).item()); sc['bo'] += bo; nuoc = bpy.data.objects['Nuoc'].data; v = np.empty(len(nuoc.vertices) * 3, 'f'); nuoc.vertices.foreach_get('co', v); v = v.reshape(-1, 3); xa = fd(v[:, [1, 0]]); v[:, 2] = np.where(xa > 14, np.minimum(v[:, 2], f1(v[:, [1, 0]]) + .12), v[:, 2]); nuoc.vertices.foreach_set('co', v.ravel()); nuoc.update()
    # mặt biển: lưới theo bờ, dày ở chỗ nước nông để bọt bám đúng mép cát
    gu, gy = np.r_[24, 30, np.arange(36, 85, 1.5), 88, 94, 102, 112, 126, 145, 170, 200, 240, 300, 380, 500, 700, 1000, 1500, 2000, 2600], np.r_[-2600, -1700, -1100, -800, -620, -500, np.arange(-420, 421, 2.), 500, 620, 800, 1100, 1700, 2600]; GU, GY = np.meshgrid(gu, gy); GX = np.interp(GY, D.TY[j], D.TX[j]) - GU
    i = (np.arange(len(gy) - 1)[:, None] * len(gu) + np.arange(len(gu) - 1)).ravel(); w_ = len(gu); cat = diu(g('mau_dat'), .85); B.mat_nuoc(np.c_[GX.ravel(), GY.ravel(), np.full(GX.size, BIEN)], [np.stack([i, i + w_, i + w_ + 1, i + 1], 1)], np.clip(BIEN - f1((GY, GX)), -1, 4).ravel(), GU.ravel() - 50, g('mau_nuoc'), cat, col)
    x, y = np.arange(-130., 30, 1.), np.arange(-420., 421, 1.5); QX, QY = np.meshgrid(x, y); q = np.where(fd((QY, QX)) > 18, f1((QY, QX)) - BIEN, 9); B.cat_uot(q, x, y, lambda a, b: f1((b, a)), diu(g('mau_dat')), col)
    bpy.context.scene.world['NTV_BIEN'] = BIEN; bo_ = lambda y: np.interp(y, D.TY[j], D.TX[j]) - 48
    def cho(u, v): y = yb - u; x = float(bo_(y)) + v; return x, y, float(f1((y, x)).item()) if v > 0 else BIEN + .02, 0.
    B.do_bai(cho, cat, col, _luoi)
    r = np.random.default_rng(4); k = K(); la = g('mau_la1')
    for s, u, R in ((262, 330, 34), (110, 460, 48), (480, 520, 60)): p = D.duong(s)[0]; _dao(k, p.x - u, p.y, BIEN, R, cat, la, r, 4)
    C.vat_the('TT_Dao', _luoi(k, 'TT_Dao'), col); _tau(g, col, [(D.duong(s)[0].x - u, D.duong(s)[0].y) for s, u in ((70, 105), (150, 180), (222, 120), (290, 210), (340, 130), (430, 170), (560, 150))], BIEN + .1, r)


def hash_(p): return math.sin(p.x * 12.9898 + p.y * 78.233) * 43758.5453 % 1


def _bien_pho(g, col, sc):
    """Sông đổ ra biển ở phía tây: đất ngoài rìa thành phố thay bằng bãi cát, sóng, đảo, thuyền."""
    from scipy.spatial import cKDTree
    M = T.MAU; tim_ = cKDTree(np.c_[T._X, T._Y][::4]); x, y = np.arange(-700., 260, 5.), np.arange(-1000., 640, 5.); X, Y = np.meshgrid(x, y); d = tim_.query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape); bo_, _ = T.bo(X, Y)
    U = lambda px, py: T.uv_song(px, py)[0]; meo = 6 * np.sin(Y / 31.) + 4 * np.sin(Y / 13. + 1); c = np.minimum(d - 262 + meo, -U(X, Y) - 50); NUOC = T.NUOC; cao = lambda q: np.interp(q, [-8, 0, 10, 24, 40, 52, 62, 72], [-.06, -.12, NUOC + 1.4, NUOC + .6, NUOC, NUOC - .42, NUOC - 1., NUOC - 2.4])
    # bỏ đất, kè cũ phía tây
    me = bpy.data.objects['PHO_Dat'].data; n = len(me.polygons); tam, no = np.empty(n * 3, 'f'), np.empty(n * 3, 'f'); me.polygons.foreach_get('center', tam); me.polygons.foreach_get('normal', no); tam, no = tam.reshape(-1, 3), no.reshape(-1, 3); u = U(tam[:, 0], tam[:, 1]); cx = np.minimum(tim_.query(tam[:, :2])[0] - 262, -u - 50)
    dat = (np.abs(tam[:, 2] + .06) < .02) & (no[:, 2] > .9) & (u < -20); ke = (cx > -6) & (tam[:, 2] > NUOC + .1) & (u < -50)
    import bmesh; b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.nonzero(dat | ke)[0]], context='FACES'); b.to_mesh(me); b.free(); me.update()
    t = g('tuyet') / 100; co, cat, mau = tron(g('mau_co'), TUYET, .95 * t), tron(diu(tron(hex_('#f7deaa'), g('mau_via'), .3), .85), TUYET, .5 * t), g('mau_nuoc'); k = K(); tay = -20 - U(X, Y) + 2
    from scipy.interpolate import RegularGridInterpolator as RG
    fc = RG((y, x), c, bounds_error=False, fill_value=None)
    for F, m in ((np.minimum(np.minimum(-6 - c, bo_), tay), co), (np.minimum(np.minimum(np.minimum(71 - c, c + 6), bo_), tay), cat)):
        V, f, _ = T.cat_muc(F, x, y, False); k.them(np.c_[V, cao(fc(V[:, ::-1]))], np.tile((0., 0, 1), (len(V), 1)), f, m)
    C.vat_the('TT_BoBien', k.luoi('TT_BoBien'), col)
    # mặt nước của sông và biển: ô to ở ngoài, ô nhỏ ven bãi cát
    me = bpy.data.objects['PHO_Dat'].data; v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); rong = (np.abs(v[:, 2] - NUOC) < .002) & (np.abs(v[:, :2]).max(1) > 1500); v[rong, 2] -= .6; me.vertices.foreach_set('co', v.ravel()); me.update()
    def tren_dat(a, b): q = fc((b, a)); return np.where((T.bo(a, b)[0] > -2) & (U(a, b) < -40), cao(q) - NUOC, -2.)      # cao hơn mặt nước bao nhiêu; lòng sông và ngoài khơi thì sâu
    o_, P_, F_, n_ = 20., [], [], 0; X0, Y0 = np.meshgrid(np.arange(-2600., 2600, o_), np.arange(-2600., 2600, o_)); X0, Y0 = X0.ravel(), Y0.ravel(); trong = (X0 >= -700) & (X0 < 200) & (Y0 >= -1000) & (Y0 < 600)
    mau_ = [tren_dat(X0 + a * o_, Y0 + b * o_) for a in (0, .5, 1) for b in (0, .5, 1)]; lo, hi = np.min(mau_, 0), np.max(mau_, 0); ven = trong & (hi > -1.4) & (lo < .3); can = trong & (lo >= .3)
    xa_ = ~trong & (X0 % 100 == 0) & (Y0 % 100 == 0)      # ngoài khung thì mỗi ô 100 mét
    for cho_, h0_, chia in ((xa_, 100., 1), (trong & ~ven & ~can, o_, 1), (ven, o_, 10)):
        a, b = X0[cho_], Y0[cho_]; h_ = h0_ / chia; t_ = np.arange(chia) * h_; a, b = (q.ravel() for q in np.broadcast_arrays(a[:, None, None] + t_[None, :, None], b[:, None, None] + t_[None, None, :]))
        P_.append(np.stack([np.c_[a, b], np.c_[a + h_, b], np.c_[a + h_, b + h_], np.c_[a, b + h_]], 1).reshape(-1, 2))
    P_, i = np.unique(np.round(np.concatenate(P_), 2), axis=0, return_inverse=True); xa = np.clip(tim_.query(P_)[0] - 262 - 40, 0, 2000); B.mat_nuoc(np.c_[P_, np.full(len(P_), NUOC + .02)], [i.reshape(-1, 4)], np.clip(-tren_dat(P_[:, 0], P_[:, 1]), -1, 4), xa, mau, cat, col); bpy.context.scene.world['NTV_BIEN'] = float(NUOC + .02)
    x2, y2 = np.arange(-560., 100, 2.), np.arange(-700., 560, 2.); X2, Y2 = np.meshgrid(x2, y2); q = tren_dat(X2, Y2); B.cat_uot(np.where(q > -1.9, q, 9), x2, y2, lambda a, b: cao(fc((b, a))), cat, col)
    # bãi chơi ở cuối mét 200 phía tây, và hàng dừa dọc bờ
    P0, h0 = T.P(200), T.duong(200)[1]; n_ = np.array([-math.cos(h0), -math.sin(h0)]); t_ = np.array([-n_[1], n_[0]])
    def mep(u): q = np.arange(240., 360, .25); W_ = np.array([P0.x, P0.y]) + t_ * u + n_ * q[:, None]; return float(q[np.argmax(fc(W_[:, ::-1]) > 40)])
    def cho(u, v): W_ = np.array([P0.x, P0.y]) + t_ * u + n_ * (mep(u) - v); return float(W_[0]), float(W_[1]), float(cao(fc((W_[1], W_[0])))) if v > 0 else NUOC + .04, math.atan2(-n_[1], -n_[0])
    B.do_bai(cho, cat, col, _luoi); r = np.random.default_rng(8); dua_ = [bc_chung.gio(_luoi(T.dua(), f'TT_DuaBai{i}', t), 'la', .09, 2.5, 9., giay=3.) for i in range(2)]
    for a in np.arange(-700., 200, 17.):      # quét theo hàng, dừng ở vạch cỏ giáp cát
        for b in np.arange(-980., 620, 17.):
            a_, b_ = a + r.uniform(-6, 6), b + r.uniform(-6, 6); q = float(fc((b_, a_)))
            if -5 < q < 9 and T.bo(np.array([a_]), np.array([b_]))[0][0] > 4 and U(a_, b_) < -60: C.vat_the('TT_DuaBai', dua_[int(r.integers(2))], col, vi_tri=(a_, b_, cao(q) - .05), xoay=(0, 0, r.uniform(0, 6)), ti_le=(r.uniform(.85, 1.15),) * 3)
    # đồi, lùm cây nằm trong biển thì bỏ
    for o in [o for o in col.all_objects if o.name.startswith(('PHO_CayLum', 'PHO_CayXa', 'PHO_KhoiPho', 'PHO_Nha'))]:
        if min(float(tim_.query(o.location[:2])[0]) - 262, -float(U(o.location.x, o.location.y)) - 50) > (-34 if 'Lum' in o.name else -9): sc['bo'].append(o)
    me = bpy.data.objects['PHO_Doi'].data; f, kh, tm = _manh_roi(me, 0); xoa = f[(U(tm[:, 0], tm[:, 1]) < -90)[kh]]; b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in xoa], context='FACES'); b.to_mesh(me); b.free(); me.update()
    r = np.random.default_rng(6); k = K(); la = g('mau_la1'); W = lambda u, v: T.GS + T.CX * u + T.CY * v
    for u, v, R in ((-470, 35, 42), (-640, -260, 60), (-560, 330, 50)): _dao(k, *W(u, v), NUOC, R, cat, la, r, 4)
    C.vat_the('TT_Dao', _luoi(k, 'TT_Dao', t), col); _tau(g, col, [tuple(W(u, v)) for u, v in ((-150, -14), (-330, 20), (-390, -70), (-420, 120), (-360, -220), (-420, -330), (-230, 16), (-520, -120))], NUOC + .1, r)


# ───────────────────────── hai loại gốc ─────────────────────────
def _rung(g, col, sc):
    import duong_rung as D
    c = g; t = g('tuyet') / 100; TH, TR, BU, CO, LU = [f'Thong{i}' for i in range(4)], [f'Tron{i}' for i in range(3)], [f'Bui{i}' for i in range(3)], [f'Co{i}' for i in range(3)] + [f'Hoa{i}' for i in range(3)], [f'Lum{i}' for i in range(4)]
    la = [c('mau_la1'), c('mau_la2'), c('mau_la3')]; ngot = lambda x, k: tron(x, TUYET, t * k)
    if not g.goc('mau_la1'): _hai('LaThong', bong(la[0], .38), la[0])
    if not g.goc('mau_la2'): _hai('LaTron', bong(la[1], .45), la[1]); _hai('LaBui', bong(la[1], .36), sang(la[1], .82))
    if not g.goc('mau_la3'): _hai('LaVang', bong(la[2], .5), la[2])
    h = c('mau_hoa')
    if not g.goc('mau_hoa'):
        for ten, x in (('HoaTrang', tron(h, TRANG, .55)), ('HoaHong', h), ('HoaTim', sang(h, .8))): _hai(ten, x, x)
    co = c('mau_co'); dat, da, duong = diu(ngot(c('mau_dat'), .55)), diu(c('mau_da')), ngot(c('mau_duong'), .22); cap = []
    if not g.goc('mau_co', 'tuyet'):
        co_ = diu(ngot(co, .95)); cap += [((.235, .43, .045), sang(co_, .80)), ((.40, .53, .065), co_), ((.62, .59, .11), tron(sang(co_, 1.12), TRANG, .10)), ((.155, .34, .04), sang(co_, .66)), ((.30, .47, .055), sang(co_, .92))]; _hai('Co', bong(co_, .55), tron(co_, TRANG, .12)); [_hai(f'NuiChan{i}', sang(x, .88), x) for i, x in enumerate((sang(co_, .75), tron(sang(co_, .85), sc['giua'], .35)))]
    if not g.goc('mau_dat', 'tuyet'): cap.append((D.CAT, dat))
    if not g.goc('mau_da'): cap += [((.47, .36, .25), sang(da, .78)), ((.60, .49, .35), da), ((.36, .36, .38), bong(da, .62)), ((.62, .61, .58), da)]
    if not g.goc('mau_duong', 'tuyet'): cap += [((.155, .165, .185), sang(duong, .85)), ((.185, .195, .215), duong)]
    if not g.goc('mau_vach'): cap.append(((.93, .56, .03), c('mau_vach')))
    if cap:
        for m in ('RungCo', 'RungDuong', 'Da', 'DaVach'): _hang(m, cap)
    if not g.goc('mau_nuoc'): _hai('RungNuoc', tron(c('mau_nuoc'), TRANG, .6), c('mau_nuoc'))
    if not g.goc('mau_nui'): x = c('mau_nui'); _hai('NuiDa0', sang(x, .85), x); x = tron(x, sc['giua'], .35); _hai('NuiDa1', sang(x, .9), x)
    if not g.goc('mau_dinh_nui'): [_hai(f'NuiTuyet{i}', sang(c('mau_dinh_nui'), .88), c('mau_dinh_nui')) for i in (0, 1)]
    if sc['dem'] or g('gio') == 'chieu':      # núi xa ngả theo màu trời cho có chiều sâu
        for ten in ('NuiDa0', 'NuiDa1', 'NuiChan0', 'NuiChan1'):
            for n in _nut(bpy.data.materials[ten], 'ShaderNodeMix'):
                for o in (n.inputs[6], n.inputs[7]): o.default_value = (*tron(o.default_value[:3], sc['giua'], .3), 1)
    if t:
        for m in ('LaThong', 'LaTron', 'LaVang', 'LaBui', 'Go', 'Da', 'DaVach'): _tuyet_vl(m, t, TUYET)
        for m in ('MocMai', 'MocKinh', 'SonTrang'): _tuyet_vl(m, t, TUYET)
    # núi, mốc dọc đường, biển
    nui = bpy.data.objects['Nui']; bien = g('bien'); kn = g('kieu_nui'); xoay = math.radians(g('xoay_nui')); huong = lambda a: math.cos(math.radians(a) + xoay) < -.05
    if kn != 'goc' or bien: cu = nui.data; nui.data = D.luoi_nui(list(cu.materials), kn, huong if bien else None); bpy.data.meshes.remove(cu)
    nui.rotation_euler.z = xoay
    if kn == 'tinh_the' and sc['dem']:      # tinh thể ban đêm hắt sáng nhẹ
        for i in (0, 1): b = bpy.data.materials[f'NuiTuyet{i}'].node_tree.nodes['Principled BSDF'].inputs; b['Emission Color'].default_value = (*c('mau_dinh_nui'), 1); b['Emission Strength'].default_value = .28
    if not g('moc_duong'): sc['bo'] += [o for o in col.all_objects if o.name.startswith('Moc_')]
    if bien: _bien_rung(g, col, sc, D)
    kieu = g('kieu_cay'); lay = bpy.data.meshes.get
    if kieu == 'thong': _thay({**{a: lay(TH[i]) for i, a in enumerate(TR)}, 'TronVang': lay(TH[3]), LU[0]: lay(LU[1]), LU[2]: lay(LU[1]), LU[3]: lay(LU[1])})
    elif kieu == 'tron': _thay({**{a: lay(TR[i % 3]) for i, a in enumerate(TH)}, LU[0]: lay(LU[2]), LU[1]: lay(LU[2]), LU[3]: lay(LU[2])})
    elif kieu != 'hon_hop':
        moi = [_luoi(cay(kieu, i, la[(0, 1, 0, 1, 1, 0, 1, 2)[i]]), f'TT_Cay{i}', t) for i in range(8)]; lum = [_lum(kieu, i, (la[0], la[1], la[1], la[0], la[2]), t) for i in range(3)]
        if kieu == 'pha_le' and sc['dem']:      # một phần tư số cây tự sáng
            for m in moi[::4]: m.polygons.foreach_set('material_index', np.full(len(m.polygons), SANG, 'i')); m.materials[SANG] = _vl_sang('TT_cay_sang', .75); m.update()
        for m in moi:
            if kieu not in ('xuong_rong', 'pha_le', 'nam'): bc_chung.gio(m, 'la', .09 if kieu == 'dua' else .05, 2.5, 9., giay=3.)
        _thay({**dict(zip(TH + TR + ['TronVang'], moi)), **{a: lum[i % 3] for i, a in enumerate(LU)}})
    # thưa bớt cây, cỏ
    nhom = lambda ten: [o for o in col.all_objects if o.name.split('.')[0] in ten]; bo = sc['bo']; r = np.random.default_rng(5)
    for ten, k in ((TH + TR + BU + LU + ['TronVang'], g('mat_do_cay')), (CO, g('mat_do_co'))):
        if k < 100: ds = nhom(ten); bo += [o for o, u in zip(ds, r.uniform(size=len(ds))) if u * 100 >= k]
    vat = _them_do(g, col, ChoRung(g('moc_duong'), sc.get('ha')), sc)
    if vat:
        from scipy.spatial import cKDTree
        V = np.array(vat); cay_ = cKDTree(V[:, :2]); da = set(bo); ds = nhom(TH + TR + BU + CO + ['TronVang'] + [f'Da{i}' for i in range(4)]); q, j = cay_.query(np.array([o.location[:2] for o in ds])); le = {'Thong': 2.6, 'Tron': 3.2, 'TronV': 3.2, 'Bui': .9, 'Da': .5}
        bo += [o for o, a, i in zip(ds, q, j) if o not in da and a < V[i, 2] + le.get(o.name[:5].rstrip('0123456789.'), .1)]


BANG_NHA = {'pastel': '#ffc9c9 #ffe3b8 #c9f0dd #c9e4ff #ffd3e8 #dccfff #fff1da #dcf2c4 #ffd9bd #fbfaf4', 'trang_xanh': '#fbfaf4 #ffffff #dff1ff #3f8fe0 #fbfaf4 #a9d8ff #fff6e4 #f4fbff #2f6fc8 #ffffff',
            'dat_nung': '#e08a5a #f0b26a #d9714a #f2c896 #c85f45 #e8a27c #f7dcb4 #d99a55 #b9553f #fbeeda', 'keo': '#ff9cc7 #ffe27a #9eeedd #8fd0ff #ff7fb0 #c9a4ff #fff0d0 #c6f08c #ffb27a #ffffff',
            'co_kinh': '#f2c14e #e8b04a #f7d98a #d9a05a #f0c878 #c98a4a #fff0cc #b9c08a #e0923f #fbf0dc', 'tim_dem': '#6a5acd #8f6fe0 #4a5fc0 #5a86d8 #b06fd0 #7a4fb8 #a9a0e8 #4f7fa8 #c878b8 #d8d0f8'}


def _pho(g, col, sc):
    M = T.MAU; t = g('tuyet') / 100; dem = g('den_pho') == 'bat' or (g('den_pho') == 'tu_dong' and sc['dem']); ds = list(col.all_objects); ho = lambda o: o.name.split('.')[0][4:]
    la, hoa, co, via, nhua = g('mau_la1'), g('mau_la2'), g('mau_co'), g('mau_via'), g('mau_duong'); la_, hang, nen = [], [], []
    if not g.goc('mau_la1'): la_ += [(M['la1'], M['la1s'], bong(la), la), (M['la2'], M['la2s'], bong(la, .36), sang(la, .88)), (M['la3'], M['la3s'], bong(la, .5), tron(la, TRANG, .15))]
    if not g.goc('mau_la2'): la_ += [(M['phuong'], M['phuongs'], bong(hoa, .55), hoa), (M['bl'], M['bls'], bong(hoa, .7), tron(hoa, TRANG, .35))]
    if not g.goc('mau_mai'): hang += [(M['ngoi'], None, g('mau_mai'), None), (tuple(v * .82 for v in M['ngoi']), None, sang(g('mau_mai'), .82), None)]
    if not g.goc('mau_co'): nen.append((M['co'], None, co, None))
    nhua_ = tron(nhua, TUYET, .22 * t); via_ = tron(via, TUYET, .9 * t)
    if not g.goc('mau_duong', 'tuyet'): nen.append((M['nhua'], None, nhua_, None))
    if not g.goc('mau_via', 'tuyet'):
        nen += [(M['via'], None, via_, None), (M['be_via'], None, tron(via_, TRANG, .55), None)]
        for n in _nut(bpy.data.materials['PHO_via'], 'ShaderNodeTexChecker'): n.inputs['Color1'].default_value, n.inputs['Color2'].default_value = (*via_, 1), (*sang(via_, .9), 1)
    VAN = tron(M['bot'], M['nuoc'], .38)      # vân của tia đài phun, xem thanh_pho.dai_phun
    if not g.goc('mau_nuoc'): nen += [(M['nuoc'], None, g('mau_nuoc'), None), (M['bot'], None, bot := tron(g('mau_nuoc'), TRANG, .75), None), (VAN, None, tron(bot, g('mau_nuoc'), .38), None)]
    if not g.goc('mau_vach'): nen.append((M['vang'], None, g('mau_vach'), None))
    # nhà: màu thân nằm ở từng vật thể
    tong = g('tong_nha')
    if tong == 'rieng': m = g('mau_nha'); bang = [tron(sang(m, a), TRANG, b) for a, b in ((1, 0), (1, .55), (.72, 0), (1, .25), (.85, .1), (1, .75), (.6, .05), (1, .4), (.9, .3))] + [M['trang']]
    else: bang = [hex_(x) for x in BANG_NHA[tong].split()] if tong in BANG_NHA else None
    if bang:
        goc = np.array(T.TUONG); moi = [x for x in ds if ho(x).startswith('Nha')]
        for o in moi:
            d = np.abs(goc - np.array(o.color[:3])).max(1); i = int(d.argmin())
            if d[i] < .01: o.color = (*bang[i], 1)
    vp = [(a, None, b, None) for a, b in zip(T.TUONG[:9], bang)] if bang else []; luoi = {o.data: ho(o) for o in ds if o.type == 'MESH'}
    # cây: thay loại, thưa bớt
    kieu = g('kieu_cay'); laC = lambda n: n.startswith('Cay')
    if kieu != 'goc':
        mau = (la, tron(la, hoa, .2), sang(la, .85), la, *((la, la) if kieu == 'dua' else (hoa, hoa))); moi = {}; ti = {'nam': .50, 'dua': .44, 'kho': .46}.get(kieu, .60)      # bề ngang nằm gọn trên vỉa hè
        def mot(i, xa): k = K(); k.tai(ti=ti).__enter__(); k.ghep(cay(kieu, i, mau[i], xa)); return k
        for i in range(6): moi[f'Cay{i}'] = _luoi(mot(i, False), f'TT_Cay{i}', t)
        for i in range(5): moi[f'CayXa{i}'] = _luoi(mot(i, True), f'TT_CayXa{i}', t)
        for i in range(3):
            k, r = K(), np.random.default_rng(i)
            for a in range(9):
                with k.tai((a % 3 - 1) * 8 + r.uniform(-1.5, 1.5), (a // 3 - 1) * 8 + r.uniform(-1.5, 1.5), 0, rz=r.uniform(0, 6)): k.ghep(mot((a + i) % 6, True))
            moi[f'CayLum{i}'] = _luoi(k, f'TT_CayLum{i}', t)
        for m in moi.values():
            if kieu not in ('xuong_rong', 'pha_le', 'nam'): bc_chung.gio(m, 'la', .06 if kieu == 'dua' else .04, 2.5 * ti, 9. * ti, giay=3.)
        _thay(moi); luoi = {m: n for m, n in luoi.items() if not laC(n)}
    cho = ChoPho(col)      # xét chỗ trước khi thưa cây
    if g('mat_do_cay') < 100: c = [o for o in ds if laC(ho(o)) or ho(o) == 'Dua']; sc['bo'] += ([o for o, u in zip(c, np.random.default_rng(5).uniform(size=len(c))) if u * 100 >= g('mat_do_cay')])
    # màu theo đỉnh và tuyết
    for me, n in luoi.items():
        if n in ('Doi',) or n.startswith(('May', 'Nguoi', 'XeDo', 'XeChay')): continue
        if n in ('Dat', 'Cau', 'VachKe'): cap, s = nen, t if n == 'Cau' else 0
        elif n in ('QuangTruong', 'DaiPhun'): cap, s = la_ + [q for q in nen if q[0] not in (M['vang'], M['via'])], t * .8
        elif n.startswith('VanPhong'): cap, s = vp + la_ + hang + nen[:1] * (not g.goc('mau_co')), t
        else: cap, s = hang + ([] if g.goc('mau_co') else nen[:1]) + la_, t
        if n == 'Dat' and t: cap = [q for q in cap if q[0] != M['co']] + [(M['co'], None, tron(co, TUYET, .95 * t), None)]
        if cap or s: _doi_dinh(me, cap, s, (nhua_, M['nhua'], M['nuoc'], M['bot'], VAN))
    me = next((m for m, n in luoi.items() if n == 'Doi'), None)
    if me and not (g.goc('mau_la1', 'gio', 'troi_rieng', 'tuyet')):      # đồi xa: tách lại hai hệ số (cao thấp, xa gần) rồi trộn màu mới
        a = me.color_attributes['Mau'].data; X = np.empty(len(a) * 4, 'f'); a.foreach_get('color', X); X = X.reshape(-1, 4); p, q, z = (np.array(M[k]) for k in ('la1', 'la1s', 'troi')); u = np.linalg.lstsq(np.stack([q - p, z - p], 1), (X[:, :3] - p).T, rcond=None)[0]; x = np.clip(u[1], 0, .6)[:, None]; y = np.clip(u[0] / (1 - x[:, 0]), 0, 1)[:, None]
        d = tron(la if not g.goc('mau_la1') else M['la1s'], TUYET, .8 * t); X[:, :3] = (np.array(bong(d, .55)) * (1 - y) + np.array(d) * y) * (1 - x) + np.array(sc['giua']) * x; a.foreach_set('color', X.ravel())
    if g('bien'): _bien_pho(g, col, sc)
    elif g('gio') == 'chieu': _nuoc_chieu(g, col, sc)
    if dem: _den_pho(col, luoi, nhua_, via_, .62 if sc['dem'] else .6)
    vat = np.array(_them_do(g, col, cho, sc) or [(1e6, 1e6, 0)]); dan = [o for o in ds if ho(o).startswith(('Nguoi', 'XeChay'))]; r = np.random.default_rng(9)
    vuong = [o for o in dan if (np.hypot(vat[:, 0] - o.location.x, vat[:, 1] - o.location.y) < vat[:, 2] + (.42 if ho(o)[0] == 'N' else 2.)).any()]
    sc['bo'] += list(dict.fromkeys(vuong + [o for o, u in zip(dan, r.uniform(size=len(dan))) if u * 100 >= g('dan_pho')]))


def _o_sang_thap(col, me, vl, r, ti_le=.30):
    """Ô cửa sáng của tháp kính: miếng phẳng dán sát mặt kính theo từng tầng 4 m, ô 2,4 m; phần kính còn lại vẫn phản chiếu trời."""
    n = len(me.polygons); mi, bd, so, no = np.empty(n, 'i'), np.empty(n, 'i'), np.empty(n, 'i'), np.empty(n * 3, 'f'); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('loop_start', bd); me.polygons.foreach_get('loop_total', so); me.polygons.foreach_get('normal', no); no = no.reshape(-1, 3)
    v = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', v); P = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); ks = [K(), K()]; tang = {}
    for i in np.nonzero((mi == T.KINH) & (so == 4) & (np.abs(no[:, 2]) < .2))[0]:
        q = P[v[bd[i]:bd[i] + 4]]; z0, z1 = q[:, 2].min(), q[:, 2].max(); nn = no[i] * (1, 1, 0); nn /= np.linalg.norm(nn); e = np.array([-nn[1], nn[0], 0]); u = (q - q[0]) @ e; w = np.ptp(u)
        if z0 < 5 or z1 - z0 < 2.5 or w < 1.2: continue
        g = q.mean(0); g = g + e * ((u.min() + u.max()) / 2 - (g - q[0]) @ e); nu, nv = max(1, round(w / 2.4)), max(1, round((z1 - z0) / 4)); a, h = w / nu, (z1 - z0) / nv
        for j in range(nv):
            z = z0 + (j + .5) * h; muc = tang.setdefault(round(z / 4), r.choice((.08, .30, .55)))      # có tầng gần tắt hết, có tầng sáng nhiều
            for x in range(nu):
                if r.uniform() > muc * ti_le / .30: continue
                c = np.array([g[0], g[1], z]) + e * (x + .5 - nu / 2) * a + nn * .05; d, t = e * a * .36, np.array([0, 0, h * .29]); ks[int(r.uniform() < .45)].them([c - d - t, c + d - t, c + d + t, c - d + t], [nn] * 4, [np.arange(4)[None]], (1, .9, .7))
    ds = [o for o in col.all_objects if o.data is me]
    for k, m in zip(ks, vl):
        if not k.V: continue
        x = k.luoi('TT_OSang'); x.materials.clear(); x.materials.append(m); x.polygons.foreach_set('material_index', np.zeros(len(x.polygons), 'i'))
        for o in ds: p = C.vat_the('TT_OSang', x, col, vi_tri=o.location, xoay=o.rotation_euler); p.scale = o.scale; p.visible_shadow = False


def _nuoc_chieu(g, col, sc):
    """Mặt sông lúc hoàng hôn: gần cầu tím xanh sẫm, xa ngả dần sang màu chân trời, có dải lấp lánh theo hướng mặt trời."""
    mau, chan, giua = g('mau_nuoc'), sc['chan'], sc['giua']; r = np.random.default_rng(17); NU = T.NUOC; d = bpy.data.objects['PHO_Dat'].data; v = np.empty(len(d.vertices) * 3, 'f'); d.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[(np.abs(v[:, 2] - NU) < 1e-3) & (np.hypot(v[:, 0], v[:, 1]) > 1500), 2] -= 1.; d.vertices.foreach_set('co', v.ravel()); d.update()      # mặt nước phẳng cũ hạ xuống dưới
    W = lambda u, v, z: np.c_[T.GS + np.outer(u, T.CX) + np.outer(v, T.CY), np.full(len(u), z)]
    gu = np.r_[-2400, -1600, -1100, -800, -600, np.arange(-460, 461, 7.), 600, 800, 1100, 1600, 2400]; gt = np.linspace(-1.04, 1.04, 15); U, Q = (a.ravel() for a in np.meshgrid(gu, gt, indexing='ij')); V = T.tim_song(U) + Q * T.nua_song(U)
    k = K(); m = len(gt); i = (np.arange(len(gu) - 1)[:, None] * m + np.arange(m - 1)).ravel(); F = np.stack([i, i + m, i + m + 1, i + 1], 1); X = W(U, V, NU); p = X[F[0]]; F = F if np.cross(p[1] - p[0], p[2] - p[0])[2] > 0 else F[:, ::-1]
    xa = np.clip((np.hypot(U, V) - 25) / 430, 0, 1) ** .65; vet = .5 + .5 * np.sin(V * .19 + 1.3 * np.sin(U * .021) + 2.1 * np.sin(U * .055 + 1)); phan = np.array(tron(giua, chan, .45)); c = np.array(mau) * (1 - .30 * vet[:, None] * (1 - xa[:, None])) + phan * (.22 * vet * (1 - xa))[:, None]
    k.them(X, np.tile((0., 0, 1), (len(X), 1)), [F], mau, T.NUOC_); k.C[-1][:, :3] = np.clip(c * (1 - .82 * xa[:, None]) + phan * (.82 * xa)[:, None], 0, 1); o = C.vat_the('TT_NuocSong', k.luoi('TT_NuocSong'), col); o.visible_shadow = False
    nang = next((np.array(o.matrix_world.col[2][:2]) for o in col.all_objects if o.type == 'LIGHT'), np.array([1., 0])); ben = 1 if nang @ T.CX > 0 else -1; k = K()      # mảnh nắng: dày ở giữa dòng về phía mặt trời
    for _ in range(620):
        chinh = r.uniform() < .74; u = 14 + 420 * r.uniform() ** 1.7; R = 1 + u / 95; u *= ben if chinh else -ben; rong = float(T.nua_song(np.array(u))); v = float(T.tim_song(np.array(u))) + float(np.clip(r.normal() * (6 + abs(u) * .05) if chinh else r.uniform(-1, 1) * rong * .9, -rong * .92, rong * .92)); a, b = r.uniform(.7, 1.9) * R, r.uniform(.07, .16) * R
        t = np.linspace(-1, 1, 5); h = 1 - t ** 2; q = np.r_[np.c_[t * a, h * b], np.c_[t[1:-1][::-1] * a, -h[1:-1][::-1] * b]]; Y = W(u + q[:, 1], v + q[:, 0], NU + .045); f = np.arange(len(Y))[None]; n = np.cross(Y[2] - Y[0], Y[6] - Y[0])[2]; k.them(Y, [(0, 0, 1)] * len(Y), [f if n < 0 else f[:, ::-1]], tron(chan, TRANG, r.uniform(.1, .6)), SANG)
    x = k.luoi('TT_NangNuoc'); x.materials.append(_vl_sang('TT_sang', .45)); o = C.vat_the('TT_NangNuoc', x, col); o.visible_shadow = False


def _den_pho(col, luoi, nhua, via, ti_le=.62):
    """Cửa sổ sáng, bóng đèn đường sáng, vũng sáng dưới chân đèn."""
    am, trang = _vl_sang('TT_cua_am', .85, hex_('#ffca78')), _vl_sang('TT_cua_trang', .80, hex_('#ffeabd')); r = np.random.default_rng(12)
    for me, n in luoi.items():
        if not n.startswith(('Nha', 'VanPhong', 'Thap')): continue
        if n.startswith('Thap'): _o_sang_thap(col, me, (am, trang), np.random.default_rng(40 + int(n[4:] or 0)))
        f, k, tam = _manh_roi(me, T.KINH)
        if not len(f): continue
        cao = n.startswith('Thap'); u = r.uniform(size=len(tam)); bat = np.where(tam[:, 2] < 4.7, u < .95, u < (0 if cao else ti_le)); i0 = len(me.materials); me.materials.append(am); me.materials.append(trang)
        mi = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', mi); mi[f] = np.where(bat[k], i0 + (r.uniform(size=len(tam))[k] < .35), T.KINH); me.polygons.foreach_set('material_index', mi); me.update()
    den = next((m for m, n in luoi.items() if n == 'CotDen'), None)
    if not den: return
    den.materials.append(_vl_sang('TT_den', 1., hex_('#ffeab0'))); i0 = len(den.materials) - 1; tam = np.empty(len(den.polygons) * 3, 'f'); den.polygons.foreach_get('center', tam); tam = tam.reshape(-1, 3); mi = np.empty(len(tam), 'i'); den.polygons.foreach_get('material_index', mi)
    mi[(np.linalg.norm(tam - (0, -1.1, 6.45), axis=1) < .40) & (tam[:, 2] < 6.5)] = i0; den.polygons.foreach_set('material_index', mi); den.update()
    # vũng sáng: chỉ là màu nhạt hơn sơn sát mặt đường, viền trùng màu mặt đường nên không thấy mép
    k = K(); am_ = hex_('#ffd48a'); R = 6.5; yt = -2.4      # tâm vũng dời ra lòng đường
    for y0, y1, z, c in ((-7.6, -1.75, .012, nhua), (-1.2, 2.1, .012, via)):
        x, y = np.meshgrid(np.linspace(-R, R, 19), np.linspace(y0, y1, 11)); q = (np.clip(1 - np.hypot(x, y - yt) / R, 0, 1).ravel() ** 1.4) * np.clip((y.ravel() + 7.6) / 1.5, 0, 1); V = np.c_[x.ravel(), y.ravel(), np.full(x.size, z - (T.CAO_VIA if c is nhua else 0))]; i = (np.arange(10)[:, None] * 19 + np.arange(18)).ravel(); F = np.stack([i, i + 1, i + 20, i + 19], 1); F = F[q[F].max(1) > 0]
        k.them(V, np.tile((0, 0, 1.), (len(V), 1)), [F], c); k.C[-1][:, :3] = np.array(c) * (1 - q[:, None] * .85) + np.array(am_) * q[:, None] * .85
    me = _luoi(k, 'TT_VungSang')
    for o in [o for o in col.all_objects if o.name.startswith('PHO_CotDen')]:
        q = C.vat_the('TT_VungSang', me, col, vi_tri=o.location, xoay=o.rotation_euler); q.visible_shadow = False


def dung(ct, col):
    """Dựng bối cảnh theo công thức. Trả về như kho_dem.boi_canh: {'duong': fn(s), 'dai': 600}."""
    g = Doc(ct); import duong_rung, thanh_pho
    kq = kho_dem.boi_canh(thanh_pho if g.loai == 'pho' else duong_rung, col); T.cac_vl(); _vl_sang('TT_sang', 1. if g('gio') == 'dem' else .45)
    sc = _troi(g, col); (_pho if g.loai == 'pho' else _rung)(g, col, sc); _suong(g, sc)
    if sc['dem'] or g.loai == 'pho' and g('den_pho') == 'bat': bpy.context.view_layer.update(); _ghi_den(g, col, kq['duong'])
    if sc['bo']: bpy.data.batch_remove(sc['bo'])
    bpy.context.view_layer.update(); return kq


# ───────────────────────── tự kiểm ─────────────────────────
def kiem_tra(g, duong):
    """Vật tự tạo (TT_...) có đỉnh nào nằm trong vùng lệch ngang < 6 m và thấp hơn 5 m không? Trả về danh sách vi phạm."""
    from scipy.spatial import cKDTree
    q = np.arange(-30, 640, .25); P = np.array([duong(s)[0][:] for s in q]); cay_ = cKDTree(P[:, :2]); loi = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or not o.data.name.startswith('TT_') or o.data.name.startswith(('TT_TrangSao', 'TT_VungSang', 'TT_Bien')): continue
        v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; d, i = cay_.query(v[:, :2]); h = v[:, 2] - P[i, 2]; x = (d < 6.) & (h > .08) & (h < 5.)
        if x.any(): loi.append((o.data.name, round(float(q[i[x][0]])), round(float(d[x].min()), 2), round(float(h[x].min()), 2)))
    return loi


if __name__ == '__main__':
    import time
    for l, b in BANG.items():
        for m in b['mau_san']:
            C.canh_moi(); t = time.time(); c = C.bo_suu_tap('BOI_CANH'); kq = dung(dict(ma='bc_thu', loai=l, gia_tri=m['gia_tri']), c); print(f"{l} {m['ten']}: {time.time()-t:.1f} giây, vướng:", kiem_tra(None, kq['duong'])[:6], flush=True)
