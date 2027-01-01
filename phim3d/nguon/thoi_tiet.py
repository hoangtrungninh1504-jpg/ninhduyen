"""Thời tiết của một cảnh: p.thoi_tiet('mua') / 'tuyet' / 'u_am'.

Trời, nắng, sương, mây đổi ngay trong cảnh Blender nên máy vẽ nhanh và Blender cùng thấy. Hạt mưa, vòng nước, mặt đường ướt:
máy vẽ nhanh đọc canh.json['thoi_tiet'] và các hạt kiểu MUA, VANH của hieu_ung.py; đường Blender dùng hạt dựng bằng lưới, vật liệu đường bóng hơn."""
import math
import bpy
import numpy as np
from mathutils import Vector
import bc_chung

KIEU = ('mua', 'tuyet', 'u_am')
FPS = 24


class CuaPhim:
    """Trộn vào lớp Phim."""
    _tt_troi = None
    def thoi_tiet(s, kieu='mua', t=0., den=None, manh=1.):
        """Mưa rơi, tuyết rơi hoặc trời u ám cho cả cảnh này. t, den: giây bắt đầu, giây tạnh. manh: .4 lất phất, 1 vừa, 1.6 to."""
        from hieu_ung import _so
        if kieu not in KIEU: raise ValueError(f"không có thời tiết '{kieu}', chọn một trong: {', '.join(KIEU)}")
        if s._xong: raise ValueError('thoi_tiet phải gọi trước khi dựng xong cảnh')
        if s._tt_troi: raise ValueError('mỗi cảnh chỉ một thời tiết; đang nắng rồi mưa thì tách thành hai Doan')
        t = _so(t, 'thời điểm', 0); den = None if den is None else _so(den, 'den')
        if den is not None and den <= t: raise ValueError('den là giây tạnh, phải lớn hơn t')
        s._tt_troi = dict(kieu=kieu, t=t, den=den, manh=_so(manh, 'manh', .2, 2.))

    def _muc_troi(s, n):
        """Độ ướt (hoặc độ phủ tuyết) từng khung: đường ướt dần trong vài giây, mưa tạnh thì còn ướt."""
        w = s._tt_troi; T = np.arange(n)/FPS; dau = .75 if w['t'] <= 0 else 0.; k = np.clip(dau+(T-w['t'])/5., 0, 1)*(T >= w['t']); return np.round(np.clip(k*min(1., .55+.45*w['manh']), 0, 1), 3)


def _xam(c, k=1.): l = .3*c[0]+.59*c[1]+.11*c[2]; return tuple(v+(l-v)*k for v in c)


def troi_u_am(p):
    """Đổi trời, nắng, mây, sương theo thời tiết. Gọi một lần trước khi ghi chuyển động."""
    w = p._tt_troi; sc = bpy.context.scene
    if not w or not sc.world: return
    import xuat_nhanh
    cu = xuat_nhanh._troi(sc); den_nang = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN']; dem = p.mon_bc.get('gio') == 'dem'
    m = min(1., w['manh']) if w['kieu'] != 'tuyet' else .6*min(1., w['manh']); k = .55+.45*m
    sang = {'mua': 1.08, 'u_am': 1.18, 'tuyet': 1.22}[w['kieu']]
    if dem: dinh, chan, nen, nm = [tuple(x*1.15 for x in _xam(cu[q], .45*k)) for q in ('dinh', 'chan')]+[_xam(cu['nen']['mau'], .35), cu['nen']['manh']*.9]
    else:      # ngày: mây xám phủ kín, chân trời sáng hơn đỉnh; ánh trời bù cho nắng đã yếu nên mặt nhân vật không tối
        tron = lambda a, b: tuple(x+(y-x)*k for x, y in zip(a, b)); dinh = tron(cu['dinh'], tuple(x*sang for x in (.20, .255, .33))); chan = tron(cu['chan'], tuple(x*sang for x in (.44, .50, .57))); nen = tron(cu['nen']['mau'], (.62, .74, .92)); nm = cu['nen']['manh']*(1-k)+1.02*sang**.3*k
    moi = bpy.data.worlds.new('TT_ThoiTiet'); bc_chung.giu_dau(moi, sc.world); sc.world = moi; moi.use_nodes = True; n, l = moi.node_tree.nodes, moi.node_tree.links; n.clear()
    x, y, r = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = 0, .45; e[0].color, e[1].color = (*chan, 1), (*dinh, 1)
    a, b, t, ra, tia, lon = (n.new(q) for q in ('ShaderNodeBackground', 'ShaderNodeBackground', 'ShaderNodeMixShader', 'ShaderNodeOutputWorld', 'ShaderNodeLightPath', 'ShaderNodeMath')); lon.operation = 'MAXIMUM'; a.inputs[0].default_value, a.inputs[1].default_value = (*nen, 1), nm
    for u, v in ((x.outputs['Generated'], y.inputs[0]), (y.outputs[2], r.inputs[0]), (r.outputs[0], b.inputs[0]), (tia.outputs['Is Camera Ray'], lon.inputs[0]), (tia.outputs['Is Glossy Ray'], lon.inputs[1]), (lon.outputs[0], t.inputs[0]), (a.outputs[0], t.inputs[1]), (b.outputs[0], t.inputs[2]), (t.outputs[0], ra.inputs[0])): l.new(u, v)
    moi.cycles.sampling_method = 'NONE'
    for o in den_nang:      # nắng xuyên mây: yếu, hết vàng, bóng nhòe
        g = {'mua': .14, 'u_am': .22, 'tuyet': .34}[w['kieu']] if not dem else .7
        o.data.energy *= 1+(g-1)*k; c = tuple(o.data.color); o.data.color = tuple(x+(y-x)*.8*k for x, y in zip(c, (.90, .96, 1.))) if not dem else c; o.data.angle = max(o.data.angle, .35)
    toi = .62*k if w['kieu'] == 'mua' else .5*k
    bc_chung.phu_suong(chan, 25. if w['kieu'] != 'u_am' else 60., 420., toi)
    for ten in ('RungMay', 'PHO_may'):
        m_ = bpy.data.materials.get(ten); q = m_ and m_.node_tree and m_.node_tree.nodes.get('Principled BSDF')
        if not q: continue
        for s_, c in (('Base Color', (.40, .43, .48)), ('Emission Color', (.40, .44, .50))):
            for d in list(q.inputs[s_].links): m_.node_tree.links.remove(d)
            q.inputs[s_].default_value = (*(c if not dem else (.05, .06, .10)), 1)


# ───────────────────────── đường Blender dự phòng ─────────────────────────
def _vung(p):
    """Quãng đường có người diễn: (từ, tới) mét."""
    S = [n.s0+n._s(t) for n in p.nv for t in np.linspace(0, p.giay, 9)] or [10., 40.]
    return max(0., min(S)-14), min(p.dai, max(S)+34)


def dung_blender(p):
    """Hạt mưa, tuyết bằng lưới rơi lặp, mặt đường bóng. Máy vẽ nhanh tự làm nên không gọi hàm này."""
    from chung import mesh, vat_lieu, vat_the
    w = p._tt_troi; mua = w['kieu'] == 'mua'
    if w['kieu'] == 'u_am': return
    a, b = _vung(p); rg = np.random.default_rng(5); CAO = 11.; n = min(9000, int((b-a)*(60 if mua else 26)*w['manh'])); q = rg.uniform(a, b, n); ngang = rg.uniform(-13, 13, n); z = rg.uniform(0, CAO, n); nho = {}
    def cho(x):
        k = round(x)
        if k not in nho: P, h = p.duong(min(max(k, 0), p.dai)); nho[k] = np.array(P), h
        return nho[k]
    P = np.array([cho(x)[0]+np.array((math.cos(cho(x)[1])*y, math.sin(cho(x)[1])*y, 0)) for x, y in zip(q, ngang)]); P[:, 2] += z
    if mua: d = np.array([[-.007, -.004, 0], [.007, -.004, 0], [0, .008, 0], [.05, 0, .55]]); F = [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)]; v, mau, mo = 10.5, (.80, .88, .96), .42
    else: d = .028*np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float); F = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]; v, mau, mo = 1.1, (1, 1, 1), 1.
    V = (P[:, None]+d[None]).reshape(-1, 3); f = [tuple(i*len(d)+j for j in x) for i in range(n) for x in F]; vl = vat_lieu('TT_hat_'+w['kieu'], mau, .3); I = vl.node_tree.nodes['Principled BSDF'].inputs; I['Alpha'].default_value = mo; I['Emission Color'].default_value = (*mau, 1); I['Emission Strength'].default_value = .25
    me = mesh('TT_hat', V, f, [vl]); t0, t1 = w['t'], w['den'] if w['den'] is not None else 1e9
    for j in (0, 1):      # hai tầng nối nhau, rơi hết một tầng thì quay lên
        o = vat_the(f'TT_hat_{j}', me, p.cot); o.visible_shadow = False
        for k in range(p.so_khung+2+p._dau_duoi):
            t = (k-1)/FPS; o.location.z = CAO*j-(v*t) % CAO-.3 if t0 <= t < t1 else -400.; o.keyframe_insert('location', index=2, frame=k)      # chưa mưa, đã tạnh thì cất sâu dưới đất
    if not mua: return
    for ten in ('RungDuong', 'PHO_mau', 'PHO_via'):
        m = bpy.data.materials.get(ten); I = m and m.node_tree and m.node_tree.nodes.get('Principled BSDF'); I = I and I.inputs
        if not I: continue
        I['Coat Weight'].default_value, I['Coat Roughness'].default_value = .55, .12
        if not I['Roughness'].is_linked: I['Roughness'].default_value = min(I['Roughness'].default_value, .35)
