"""Chỗ rẽ: đường nhánh hai bên đường chính cho xe rẽ vào.

    cho = cho_re.tim(p, s, 'trai', 1)     # chỗ rẽ gần mét s nhất, hoặc None
    cho_re.mo(p, cho)                     # gọi một lần khi có xe rẽ vào: dọn lòng nhánh (phố), dựng đường đất (rừng)
    cho_re.diem(p, cho, d, u)             # điểm trên mặt nhánh, cách tim đường chính d mét, lệch trái u mét

Phố: nhánh là đường phụ có sẵn, bảng PHO tính một lần từ thanh_pho.MatBang rồi ghi cứng (dựng lại MatBang lúc chạy thì chậm).
Rừng: nhánh thẳng, mo() mới dựng. Độ cao tính từ duong_rung.do_cao nên diem() dùng được cả trước khi mo().
Cảnh không gọi mo() thì không có gì thay đổi.
"""
import bpy, json, math
import numpy as np
from mathutils import Vector

DAI_RUNG, CUOI = 50., 58.      # mét chạy được trong nhánh rừng; hết dải đất
NUA_RUNG, LOE = 3.8, 5.        # nửa lòng nhánh rừng; bán kính góc loe chỗ nối
# (mét s, phía, góc lệch so với hướng vuông góc trục phố: tính ở _pho)
PHO = ((90., 'A', 100., 'phố ngang ở ngã tư đèn tín hiệu'), (170., 'A', 100., 'phố ngang đầu đại lộ'), (396., 'B', 62., 'đường ven sông trước cầu'), (528., 'B', 100., 'phố ngang khu nhà tháp'))
RUNG = ((29., -1), (72., -1), (93., 1), (141., 1), (184., 1), (249., -1), (288., 1), (333., -1), (403., 1), (454., -1), (454., 1), (547., 1), (569., -1))
_nho = {}


def _D():
    import duong_rung
    return duong_rung


def _T():
    import thanh_pho
    return thanh_pho


# ───────────────────────── bảng chỗ rẽ ─────────────────────────
def ds(loai):
    """Mọi chỗ rẽ của 'rung' | 'pho'."""
    if loai not in _nho:
        ra = []
        if loai == 'pho':
            for s, khu, dai, ten in PHO:
                truc = _T()._hc if khu == 'B' else 0.      # khu B xoay theo cầu
                ra += [dict(s=s, phia=g, h=truc + g * math.pi / 2, dai=dai, nua=4.5, ten=ten, loai='pho') for g in (1, -1)]
        elif loai == 'rung':
            for s, g in RUNG: ra.append(dict(s=s, phia=g, h=_D().duong(s)[1] + g * math.pi / 2, dai=DAI_RUNG, nua=NUA_RUNG, ten='đường đất vào rừng', loai='rung'))
        _nho[loai] = ra
    return [dict(c) for c in _nho[loai]]


def tim(p, s, ben, chieu=1):
    """Chỗ rẽ gần mét s nhất về phía ben ('trai' | 'phai' của người chạy theo chieu=±1), hoặc None."""
    g = (1 if ben == 'trai' else -1) * (1 if chieu >= 0 else -1)
    return min((c for c in ds(getattr(p, 'loai', None)) if c['phia'] == g), key=lambda c: abs(c['s'] - s), default=None)


# ───────────────────────── hình học ─────────────────────────
def _truc(cho):
    """Gốc trên tim đường chính, hướng vào nhánh, hướng lệch trái (đều theo mặt phẳng ngang)."""
    p = (_D() if cho['loai'] == 'rung' else _T()).duong(cho['s'])[0]; h = cho['h']
    return np.array(p[:2]), np.array([math.sin(h), -math.cos(h)]), np.array([math.cos(h), math.sin(h)])


def _tai(cho, x, y):
    """Toạ độ (d, u) trong nhánh của các điểm."""
    o, v, m = _truc(cho); dx, dy = np.asarray(x, float) - o[0], np.asarray(y, float) - o[1]
    return dx * v[0] + dy * v[1], dx * m[0] + dy * m[1]


def _nua(d, nua, R):
    """Nửa bề rộng ở mét d: loe tròn bán kính R nơi gặp mép đường chính."""
    t = np.clip(np.asarray(d, float) - 4.5, 0, R); return nua + R - np.sqrt(R * R - (R - t) ** 2)


def _doc(cho):
    """Độ cao tim nhánh rừng theo mét d: bám đất, dốc dọc không quá 11%."""
    k = ('doc', cho['s'], cho['phia'])
    if k not in _nho:
        from scipy.optimize import lsq_linear
        D = _D(); o, v, m = _truc(cho); d = np.arange(9., CUOI + 1); q = o + d[:, None, None] * v + np.array([-3.5, 0, 3.5])[:, None] * m; zt = D.do_cao(q[..., 0], q[..., 1])[0].mean(1); z0 = D.duong(cho['s'])[0].z - .1
        nut = np.arange(8., CUOI + 7, 7.); I = np.eye(len(nut)); x = np.arange(0, CUOI + 1, .5); G = np.cumsum(np.stack([np.interp(x, nut, i, left=0) for i in I], 1) * .5, 0)
        gh = np.r_[1e-4, np.full(len(nut) - 1, .11)]      # miệng nhánh gần như phẳng rồi mới lên dốc
        r = lsq_linear(np.r_[np.stack([np.interp(d, x, g) for g in G.T], 1), np.diff(I, axis=0) * 9], np.r_[zt - z0, np.zeros(len(nut) - 1)], bounds=(-gh, gh)).x; _nho[k] = x, z0 + G @ r
    return _nho[k]


def _cao_rung(cho, x, y):
    """Mặt dải: sát đường chính thì theo mặt đường và lề, vào trong thì phẳng ngang."""
    D = _D(); x, y = np.asarray(x, float), np.asarray(y, float); r, i = D._cay.query(np.c_[x.ravel(), y.ravel()]); r, i = r.reshape(x.shape), i.reshape(x.shape); d, _ = _tai(cho, x, y)
    chinh = D.TZ[i] + np.interp(r, [0, 1.5, 3, 4.5, 4.7, 5.6, 7.], [.05, .045, .028, 0, -.015, -.02, -.05]); w = D.muot(r, 5.2, 12.)
    return chinh * (1 - w) + np.interp(d, *_doc(cho)) * w


def diem(p, cho, d, u=0.):
    """Điểm trên mặt nhánh cách tim đường chính d mét, lệch trái u mét theo chiều đi vào."""
    o, v, m = _truc(cho); q = o + v * d + m * u
    z = float(_cao_rung(cho, q[:1], q[1:])[0]) if cho['loai'] == 'rung' else 0.
    return Vector((float(q[0]), float(q[1]), z))


# ───────────────────────── mở nhánh ─────────────────────────
def mo(p, cho):
    """Dọn và dựng nhánh cho xe vào. Gọi lại cùng chỗ thì thôi."""
    da = p.__dict__.setdefault('_nhanh_da_mo', set()); k = cho['loai'], cho['s'], cho['phia']
    if k in da: return
    da.add(k); (_mo_rung if cho['loai'] == 'rung' else _mo_pho)(p, cho)


def _vat_gan(p, cho, xa):
    """Vật bối cảnh gần nhánh: [(vật, đỉnh Nx3 trong thế giới)]; bỏ các lưới gộp lớn của cảnh."""
    cot = getattr(p, 'cot', None); nv = set(cot.all_objects) if cot else set(); dinh = {}; ra = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.parent or o.hide_render or o in nv: continue
        d, u = _tai(cho, o.location.x, o.location.y)
        if not (-12 < d < xa + 15 and abs(u) < 32): continue
        k = o.data.as_pointer()
        if k not in dinh: V = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', V); dinh[k] = V.reshape(-1, 3)
        V = dinh[k]
        if not len(V) or np.abs(V[:, :2]).max() > 30: continue
        M = np.array(o.matrix_basis); ra.append((o, V @ M[:3, :3].T + M[:3, 3]))
    return ra


def _bo(o):
    """Ẩn vật, tắt luôn đèn của nó trong bảng đèn phố."""
    o.hide_render = True; w = bpy.context.scene.world
    if w and w.get('NTV_DEN_PHO') and o.name.startswith(('PHO_CotDen', 'TT_')):
        x, y = o.location[:2]; r = 4. if o.name.startswith(('TT_Day', 'TT_Cong')) else 1.6
        w['NTV_DEN_PHO'] = json.dumps([q for q in json.loads(w['NTV_DEN_PHO']) if math.hypot(q['vi_tri'][0] - x, q['vi_tri'][1] - y) > r], separators=(',', ':'))


def _mo_pho(p, cho):
    w = bpy.context.scene.world; xe = json.loads(w.get('NTV_XE_CHAY', '[]')) if w else []; giu = []
    for x in xe:       # xe chạy dọc trong nhánh thì bỏ cả xe lẫn đường chạy
        D = np.array(x['diem'], float); d, u = _tai(cho, D[:, 0], D[:, 1]); o = bpy.data.objects.get(x['ten'])
        if o and ((d > 4) & (d < cho['dai'] + 12) & (np.abs(u) < 4)).any(): o.hide_render = True
        else: giu.append(x)
    if len(giu) < len(xe): w['NTV_XE_CHAY'] = json.dumps(giu)
    for o, V in _vat_gan(p, cho, cho['dai']):
        if o.name.startswith('PHO_XeChay'): continue
        V = V[V[:, 2] < 2.6]; d, u = _tai(cho, V[:, 0], V[:, 1])
        if ((d > 6) & (d < cho['dai'] + 6) & (np.abs(u) < _nua(d, 4.35, 2.))).any(): _bo(o)


def _cat_manh(ten, vuong):
    """Bỏ các mảnh rời (cọc, thanh rào) có đỉnh nằm trong vùng vuong(x, y) của một lưới gộp."""
    o = bpy.data.objects.get(ten)
    if not o: return
    import bmesh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    me = o.data; n = len(me.vertices); V = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); g = vuong(V[:, 0], V[:, 1])
    if not g.any(): return
    E = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); _, c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False)
    xoa = np.isin(c, np.unique(c[g])); b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.nonzero(xoa)[0]], context='VERTS'); b.to_mesh(me); b.free(); me.update()


def _ha_dat(cho):
    """San đất quanh dải đường cho phẳng, mái hai bên thoải dần. Trả về hàm (x, y) -> đất đã đổi bao nhiêu mét."""
    from scipy.interpolate import RegularGridInterpolator as RG
    D = _D(); o = bpy.data.objects.get('DiaHinh')
    if not o: return lambda x, y: 0. * np.asarray(x, float)
    me = o.data; n = len(me.vertices); V = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); rong = int(np.argmax(V[1:, 1] != V[0, 1])) + 1; X, Y, Z = (V[:, i].reshape(-1, rong).astype(float) for i in range(3))
    d, u = _tai(cho, X, Y); g = (d > 3) & (d < CUOI + 14) & (np.abs(u) < 30); x, y, z, d, u = X[g], Y[g], Z[g], d[g], np.abs(u[g]); r = D._cay.query(np.c_[x, y])[0]
    dich = _cao_rung(cho, x, y) - .09; dich = np.where(r < 8.8, np.minimum(z, dich), dich); e = u - _nua(d, NUA_RUNG, LOE) - 2.6; mai = 4 + 2.2 * np.abs(dich - z)
    k = (1 - D.muot(e / mai, 0, 1)) * (1 - D.muot(d, CUOI + 2, CUOI + 13)); moi = Z.copy(); moi[g] = z + (dich - z) * k
    V[:, 2] = moi.ravel(); me.vertices.foreach_set('co', V.ravel()); me.update(); f = RG((Y[:, 0], X[0]), moi - Z, bounds_error=False, fill_value=0.)
    return lambda a, b: f(np.stack(np.broadcast_arrays(np.asarray(b, float), np.asarray(a, float)), -1))


def _vl_vet():
    """Vật liệu mặt đường với màu đất sẫm đi, dùng cho vệt bánh xe."""
    m = bpy.data.materials.get('RungDuongVet')
    if not m:
        m = bpy.data.materials['RungDuong'].copy(); m.name = 'RungDuongVet'
        for l in m.node_tree.links:
            n = l.from_node
            if n.bl_idname == 'ShaderNodeMapRange' and abs(n.inputs[1].default_value - 4.49) < 1e-3 and l.to_node.bl_idname == 'ShaderNodeMix': c = l.to_node.inputs[7]; c.default_value = (*(x * .74 for x in c.default_value[:3]), 1)
    return m


def _mo_rung(p, cho):
    D = _D(); doi = _ha_dat(cho); trong = lambda x, y, le=0., xa=CUOI - 2: (lambda d, u: (d > 4.6) & (d < xa) & (np.abs(u) < _nua(d, NUA_RUNG, LOE) + le))(*_tai(cho, x, y))
    for o, V in _vat_gan(p, cho, CUOI):
        t = o.name.split('.')[0]; x, y = o.location[:2]
        if t.startswith(('TT_Day', 'TT_Cong')):      # chỉ vướng khi chân cột đứng giữa miệng nhánh
            V = V[V[:, 2] < V[:, 2].min() + 2]
            if trong(V[:, 0], V[:, 1], .3).any(): _bo(o)
            continue
        if t.startswith(('TT_Phao', 'May')): continue
        if t.startswith(('Co', 'Hoa')) and t != 'CocTieu':      # cỏ hoa trong lòng đường thì dời ra mép
            d, u = (float(q) for q in _tai(cho, x, y)); le = float(_nua(d, NUA_RUNG, LOE)) + .55
            if 4.6 < d < CUOI and abs(u) < le:
                if d < 9: _bo(o); continue
                o_, v, m = _truc(cho); q = o_ + v * d + m * math.copysign(le + .5 * (le - abs(u)) / le, u); z0 = float(D.do_cao(q[:1], q[1:])[0][0]); o.location = *q, o.location.z + z0 - float(D.do_cao(np.array([x]), np.array([y]))[0][0]); x, y = q
        else:
            g = np.array([x, y]); W = g + (V[::7, :2] - g) * .82
            if trong(W[:, 0], W[:, 1], .2).any() or trong(np.array([x]), np.array([y]), 1.).any(): _bo(o); continue
        o.location.z += float(doi(x, y).item())
    for ten in ('HangRao', 'CocTieu'): _cat_manh(ten, lambda x, y: trong(x, y, .25))
    # dải đường: cột theo bề ngang, hàng theo chiều dài, mép đầu ôm theo mép nhựa của đường chính
    o, v, m = _truc(cho); a = np.array([0, .6, 1.05, 1.75, 2.5, 3.3, 3.8, 4.4, 5., 5.8]); u0 = np.r_[-a[:0:-1], a] / NUA_RUNG; d0 = np.r_[np.arange(4.5, 8, .35), np.arange(8, CUOI + .1, 1.)]
    nua = _nua(d0, NUA_RUNG, LOE)[:, None]; U = np.where(np.abs(u0) <= 1, u0 * nua, np.sign(u0) * (nua + (np.abs(u0) - 1) * NUA_RUNG)); q = np.arange(1., 15, .05); W = o + q[:, None, None] * v + U[0][:, None] * m
    xa = D._cay.query(W.reshape(-1, 2))[0].reshape(W.shape[:2]); dau = q[(xa > 4.49).argmax(0)]; d = d0[:, None] + (np.interp(U, U[0], dau) - 4.5) * (1 - D.muot(d0, 4.5, 14))[:, None]
    P = o + d[..., None] * v + U[..., None] * m; Z = _cao_rung(cho, P[..., 0], P[..., 1]) + .012; mep = np.abs(u0) > 5.4 / NUA_RUNG; Z[:, mep] -= .22; Z[-1] -= .22
    # UV của đường chính: |u| 4,5..5,5 là lề đất, hơn nữa là cỏ; giữa đường lấm tấm cỏ
    e = np.abs(U) - nua - .9 * (1 - D.muot(d, 7, 11)); au = np.maximum(5. + np.clip((e + .7) * .8, 0, 1.5), 5.42 - .5 * np.abs(U) * (D.muot(d, 9, 14))); au = np.where((np.abs(U) < 1) & (d < 11), 5., au); au = au + 1.3 * D.muot(d + .9 * np.abs(U), CUOI - 6, CUOI + 1)
    n = len(u0); i = np.arange(len(d0) - 1)[:, None] * n + np.arange(n - 1); f = np.stack([i, i + n, i + n + 1, i + 1], -1).reshape(-1, 4); V = np.concatenate([P, Z[..., None]], -1).reshape(-1, 3)
    if np.cross(V[f[0][1]] - V[f[0][0]], V[f[0][3]] - V[f[0][0]])[2] < 0: f = f[:, ::-1]
    lan = np.abs(np.abs((u0[1:] + u0[:-1]) / 2) * NUA_RUNG - 1.4) < .1      # hai vệt bánh xe sẫm hơn, để trên tuyết, cát vẫn thấy đường
    B = D.Khoi(); B.them(V, f, np.tile(lan, len(d0) - 1) & np.repeat(d0[1:] < CUOI - 5, n - 1)); ten = f"DuongNhanh{cho['s']:.0f}{'T' if cho['phia'] > 0 else 'P'}"; me = B.mesh(ten, [bpy.data.materials['RungDuong'], _vl_vet()]); uv = np.stack([au, d], -1).reshape(-1, 2)[f.ravel()]
    me.uv_layers.new(name='UV').data.foreach_set('uv', uv.astype('f').ravel()); ob = bpy.data.objects.new(ten, me); chinh = bpy.data.objects.get('MatDuong'); (chinh.users_collection[0] if chinh else bpy.context.scene.collection).objects.link(ob)
