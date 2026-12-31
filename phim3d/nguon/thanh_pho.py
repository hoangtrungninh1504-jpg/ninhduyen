"""Phố Việt Nam: đường 12 m, ngã tư, nhà ống, cây, dây điện, toà kính. Hoàn toàn dựng bằng mã.
dung(col) -> {'duong': fn(s) -> (Vector, heading)}, s = 0..220 m."""
import bpy, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import canh_moi, bo_suu_tap, vat_the, vat_lieu, may_quay, mat_troi, render, luu

pi = math.pi
R = random.Random(7)
S_NGA_TU = 90.          # ngã tư nằm tại gốc toạ độ
RONG, VIA = 6., 10.     # nửa lòng đường, mép nhà
PHU, VIA_PHU = 5., 8.5  # đường phụ
S0, S1, X1 = -30., 250., 70.
SAU = 12.               # chiều sâu nhà
CAO_VIA = .15


def hex_(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# ───────────────────────── tim đường ─────────────────────────
def _tich_phan():
    ds = .25
    s = np.arange(-60, 280 + ds, ds)
    t = np.clip((s - 118) / 74, 0, 1)
    h = math.radians(27) * (t * t * (3 - 2 * t))
    x = np.concatenate([[0], np.cumsum((np.sin(h[1:]) + np.sin(h[:-1])) * .5 * ds)])
    y = np.concatenate([[0], np.cumsum(-(np.cos(h[1:]) + np.cos(h[:-1])) * .5 * ds)])
    i = int(round((S_NGA_TU + 60) / ds))
    return s, x - x[i], y - y[i], h


_S, _X, _Y, _H = _tich_phan()


def duong(s):
    return (Vector((float(np.interp(s, _S, _X)), float(np.interp(s, _S, _Y)), 0.)), float(np.interp(s, _S, _H)))


def P(s, t, z=0.):
    p, h = duong(s)
    return Vector((p.x + t * math.cos(h), p.y + t * math.sin(h), z))


def Nn(s):
    h = duong(s)[1]
    return Vector((math.cos(h), math.sin(h), 0))


def huong_mat(f):
    return math.atan2(f[0], -f[1])


# ───────────────────────── vật liệu ─────────────────────────
class Nut:
    """Viết node ngắn gọn."""
    def __init__(s, m):
        s.t = m.node_tree; s.n = s.t.nodes; s.l = s.t.links

    def noi(s, o, i):
        if isinstance(o, bpy.types.NodeSocket): s.l.new(o, i)
        elif o is not None: i.default_value = o

    def m(s, op, a, b=None, c=None, kep=False):
        x = s.n.new('ShaderNodeMath'); x.operation = op; x.use_clamp = kep
        for i, v in enumerate((a, b, c)):
            if v is not None: s.noi(v, x.inputs[i])
        return x.outputs[0]

    def tron(s, f, a, b, kieu='MIX'):
        x = s.n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kieu
        s.noi(f, x.inputs[0])
        for v, i in ((a, 6), (b, 7)):
            s.noi((*v, 1) if isinstance(v, tuple) and len(v) == 3 else v, x.inputs[i])
        return x.outputs[2]

    def nhieu(s, vec, tl, ct=3, ro=.5):
        x = s.n.new('ShaderNodeTexNoise'); s.noi(vec, x.inputs['Vector'])
        x.inputs['Scale'].default_value = tl; x.inputs['Detail'].default_value = ct
        x.inputs['Roughness'].default_value = ro
        return x.outputs[0]

    def mr(s, v, a, b, c=0., d=1.):
        x = s.n.new('ShaderNodeMapRange'); x.inputs[1].default_value = a; x.inputs[2].default_value = b
        x.inputs[3].default_value = c; x.inputs[4].default_value = d
        s.noi(v, x.inputs[0]); return x.outputs[0]

    def nhan_v(s, v, tl):
        x = s.n.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'
        s.noi(v, x.inputs[0]); x.inputs[1].default_value = tl; return x.outputs[0]

    def toa_do(s, k='Object'):
        return s.n.new('ShaderNodeTexCoord').outputs[k]

    def xyz(s, v):
        x = s.n.new('ShaderNodeSeparateXYZ'); s.noi(v, x.inputs[0]); return x.outputs

    def vec(s, a, b, c=0.):
        x = s.n.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((a, b, c)): s.noi(v, x.inputs[i])
        return x.outputs[0]

    def tt(s, k): return s.n.new('ShaderNodeObjectInfo').outputs[k]
    def dao(s): return s.n.new('ShaderNodeNewGeometry').outputs['Random Per Island']

    def trang(s, v):
        x = s.n.new('ShaderNodeTexWhiteNoise'); x.noise_dimensions = '2D'
        s.noi(v, x.inputs['Vector']); return x.outputs[0]

    def go(s, h, manh=.4, kc=.01):
        x = s.n.new('ShaderNodeBump'); x.inputs['Strength'].default_value = manh
        x.inputs['Distance'].default_value = kc; s.noi(h, x.inputs['Height']); return x.outputs[0]

    @property
    def b(s): return s.n['Principled BSDF'].inputs


VL = {}


def _suong():
    """Nhóm node: sương theo khoảng cách camera (rẻ hơn volume rất nhiều)."""
    g = bpy.data.node_groups.new('PHO_Suong', 'ShaderNodeTree')
    g.interface.new_socket('Mat', in_out='INPUT', socket_type='NodeSocketShader')
    g.interface.new_socket('Ra', in_out='OUTPUT', socket_type='NodeSocketShader')
    class T: pass
    m = T(); m.node_tree = g
    k = Nut(m)
    i, o = k.n.new('NodeGroupInput'), k.n.new('NodeGroupOutput')
    d = k.n.new('ShaderNodeCameraData').outputs['View Distance']
    f = k.m('SUBTRACT', 1., k.m('EXPONENT', k.m('DIVIDE', k.m('MAXIMUM', k.m('SUBTRACT', d, 25.), 0.), -900.)))
    f = k.m('MULTIPLY', k.m('MULTIPLY', f, .8), k.n.new('ShaderNodeLightPath').outputs['Is Camera Ray'])
    e = k.n.new('ShaderNodeEmission'); e.inputs[0].default_value = (.95, .80, .70, 1); e.inputs[1].default_value = 1.9
    x = k.n.new('ShaderNodeMixShader')
    k.l.new(f, x.inputs[0]); k.l.new(i.outputs[0], x.inputs[1]); k.l.new(e.outputs[0], x.inputs[2])
    k.l.new(x.outputs[0], o.inputs[0])
    return g


def lap_vat_lieu():
    VL.clear()
    H = hex_

    def don(ten, mau, **kw):
        VL[ten] = vat_lieu('PHO_' + ten, H(mau) if isinstance(mau, str) else mau, **kw); return VL[ten]

    # màu đơn
    don('trang', '#efe9dc', nham=.6, lem=.18, ti_le_go=2.)
    don('kem', '#e6d3ae', nham=.7, lem=.2, ti_le_go=2.)
    don('da', '#8d8984', nham=.6, lem=.35, ti_le_go=5.)
    don('ximang', '#a29a8e', nham=.85, lem=.4, ti_le_go=1.2)
    don('be_tong', '#8f8b84', nham=.85, lem=.35, ti_le_go=3., go=.15)
    don('nen_nha', '#b9b0a2', nham=.35, lem=.2, ti_le_go=3.)
    don('go', '#8a4f28', nham=.45, lem=.4, ti_le_go=6.)
    don('nhom', '#3c4147', nham=.35, kim_loai=.6)
    don('sat', '#2b3436', nham=.45, kim_loai=.3)
    don('sat_xanh', '#2f6d63', nham=.45)
    don('chop', '#3a7d6d', nham=.5, lem=.2, ti_le_go=4.)
    don('inox', '#d6d9dc', nham=.2, kim_loai=1., lem=.12, ti_le_go=3.)
    don('kem_thiec', '#a7abab', nham=.42, kim_loai=.7, lem=.4, ti_le_go=2.)
    don('ngoi', '#b4532f', nham=.7, lem=.45, ti_le_go=3.)
    don('ton', '#5f86a0', nham=.45, kim_loai=.3, lem=.35, ti_le_go=1.5)
    don('nhua_trang', '#e9ebe8', nham=.4)
    don('den', '#1c1c1e', nham=.5)
    don('cao_su', '#19191a', nham=.8, lem=.3)
    don('dat', '#5b3a24', nham=.95)
    don('gom', '#a65230', nham=.6, lem=.3)
    don('chau_xanh', '#2d6fa0', nham=.25, phu_bong=.4)
    don('than_cay', '#6e5a47', nham=.95, lem=.5, ti_le_go=5., go=.6)
    don('voi', '#e4e2d8', nham=.9, lem=.2)
    for t, c in dict(do='#cf2f26', vang='#f2b52a', xanh='#2476b8', la='#3f9a45', cam='#ee7a24', hong='#e8698f',
                     tim='#7a559e', ngoc='#21a096').items():
        don(t, c, nham=.42)
    don('day', '#17181a', nham=.6)
    # phát sáng
    for t, c, e in (('den_am', '#ffd08a', 7.), ('den_trang', '#eaf4ff', 5.), ('den_do', '#ff2a18', 6.),
                    ('den_xanh', '#18ff8a', 1.), ('phong', '#f3d3a4', .4), ('pha', '#fff1d0', 1.5)):
        don(t, c, phat_sang=e).cycles.emission_sampling = 'NONE'
    don('tat', '#3a2a12', nham=.3)

    # tường: màu lấy theo từng vật thể, vệt nước mưa chảy dọc
    for ten, dam in (('tuong', 1.), ('tuong_dam', .55), ('tuong_ben', 1.)):
        m = don(ten, '#ffffff', nham=.8); k = Nut(m)
        o = k.toa_do(); g = k.n.new('ShaderNodeNewGeometry').outputs['Position']
        vet = k.mr(k.nhieu(k.nhan_v(g, (2.2, 2.2, .16)), 1., 4, .6), .42, .72, 0., 1.)
        mang = k.mr(k.nhieu(g, .45, 5), .4, .75, 0., 1.)
        c = k.tt('Color')
        if ten == 'tuong_dam': c = k.tron(1., c, (.50, .47, .47), 'MULTIPLY')
        if ten == 'tuong_ben': c = k.tron(.55, c, H('#a89c8c'))
        d = k.tron(1., c, (.62, .57, .52), 'MULTIPLY')
        c = k.tron(k.m('ADD', k.m('MULTIPLY', vet, .5), k.m('MULTIPLY', mang, .3), kep=True), c, d)
        chan = k.mr(k.xyz(g)[2], .15, 1.3, .55, 0.)
        c = k.tron(k.m('MULTIPLY', chan, k.mr(k.nhieu(g, 3., 4), .3, .7)), c, (.20, .17, .14))
        k.noi(c, k.b['Base Color'])
        k.noi(k.go(k.nhieu(g, 14., 3), .12, .02), k.b['Normal'])

    # màu theo vật thể (xe, bạt, bảng hiệu)
    for ten, nh, co in (('mau_vt', .3, .6), ('bat', .8, 0.), ('bang', .45, .2)):
        m = don(ten, '#ffffff', nham=nh, phu_bong=co); k = Nut(m)
        c = k.tt('Color'); k.noi(c, k.b['Base Color'])
        if ten == 'bang':
            k.noi(c, k.b['Emission Color']); k.b['Emission Strength'].default_value = .35
            m.cycles.emission_sampling = 'NONE'
    don('chu_trang', '#fff6e2', nham=.5, phat_sang=.55).cycles.emission_sampling = 'NONE'
    don('chu_vang', '#ffd23c', nham=.5, phat_sang=.55).cycles.emission_sampling = 'NONE'
    don('chu_do', '#c8201a', nham=.5, phat_sang=.25).cycles.emission_sampling = 'NONE'

    # kính cửa sổ: mỗi ô một số ngẫu nhiên -> rèm / tối / sáng đèn
    m = don('kinh', '#20303a', nham=.06); k = Nut(m)
    r = k.m('FRACT', k.m('ADD', k.m('MULTIPLY', k.dao(), 7.31), k.m('MULTIPLY', k.tt('Random'), 13.7)))
    o = k.xyz(k.toa_do())
    song = k.m('ADD', k.m('MULTIPLY', k.m('SINE', k.m('MULTIPLY', k.m('ADD', o[0], o[1]), 46.)), .18), .8)
    rem = k.m('LESS_THAN', r, .36)
    c = k.tron(k.m('MULTIPLY', rem, song), H('#1c2b35'), H('#cdbfa6'))
    k.noi(c, k.b['Base Color'])
    sang = k.m('GREATER_THAN', r, .80)
    k.noi(k.tron(k.m('MULTIPLY', song, .7), H('#ff9a3c'), H('#ffd694')), k.b['Emission Color'])
    k.noi(k.m('MULTIPLY', sang, k.mr(r, .8, 1., .7, 2.1)), k.b['Emission Strength'])
    m.cycles.emission_sampling = 'NONE'
    # kính trong mặt tiền cửa hàng
    m = don('kinh_trong', '#dfeeee', nham=.03); k = Nut(m)
    tr, gl, mx = (k.n.new('ShaderNode' + q) for q in ('BsdfTransparent', 'BsdfGlossy', 'MixShader'))
    tr.inputs[0].default_value = (.82, .9, .9, 1); gl.inputs['Roughness'].default_value = .03
    fr = k.n.new('ShaderNodeFresnel')
    k.noi(k.m('ADD', k.m('MULTIPLY', fr.outputs[0], .8), .05), mx.inputs[0])
    k.l.new(tr.outputs[0], mx.inputs[1]); k.l.new(gl.outputs[0], mx.inputs[2])
    k.l.new(mx.outputs[0], k.n['Material Output'].inputs[0])

    # lá: hơi xuyên sáng
    for ten, a, b in (('la_cay', '#3f7a22', '#9cb83a'), ('la_dam', '#22592c', '#5f9a3c'), ('hoa_giay', '#c22a72', '#f06ba4')):
        m = don(ten, a, nham=.5); k = Nut(m)
        c = k.tron(k.dao(), H(a), H(b)); k.noi(c, k.b['Base Color'])
        tl, mx = k.n.new('ShaderNodeBsdfTranslucent'), k.n.new('ShaderNodeMixShader')
        k.noi(k.tron(.5, c, H('#c6d84a') if ten != 'hoa_giay' else H(b)), tl.inputs[0]); mx.inputs[0].default_value = .38
        k.l.new(k.n['Principled BSDF'].outputs[0], mx.inputs[1]); k.l.new(tl.outputs[0], mx.inputs[2])
        k.l.new(mx.outputs[0], k.n['Material Output'].inputs[0])

    _vl_duong(); _vl_via()

    # toà kính: phản chiếu trời, từng tấm lệch sắc nhẹ, vài ô sáng đèn
    for ten, c1, c2 in (('thap_xanh', '#3f7391', '#78a9bd'), ('thap_dong', '#8a6a52', '#c39a76'), ('thap_ngoc', '#3c7f7d', '#8cbcae')):
        m = don(ten, c1, nham=.12, kim_loai=.75); k = Nut(m)
        o = k.xyz(k.toa_do())
        u = k.m('FLOOR', k.m('DIVIDE', k.m('ADD', o[0], o[1]), 1.5)); v = k.m('FLOOR', k.m('DIVIDE', o[2], 3.6))
        w = k.trang(k.vec(u, v))
        k.noi(k.tron(w, H(c1), H(c2)), k.b['Base Color'])
        k.noi(k.m('MULTIPLY', k.m('GREATER_THAN', w, .93), .9), k.b['Emission Strength'])
        k.b['Emission Color'].default_value = (*H('#ffc27a'), 1)
        m.cycles.emission_sampling = 'NONE'

    g = _suong()
    for m in VL.values():
        n, l = m.node_tree.nodes, m.node_tree.links
        ra = n['Material Output'].inputs[0]
        q = n.new('ShaderNodeGroup'); q.node_tree = g
        l.new(ra.links[0].from_socket, q.inputs[0]); l.new(q.outputs[0], ra)


def _nhua(k, u, v):
    """Màu, độ nhám và độ cao mặt nhựa đường tại toạ độ mét (u ngang, v dọc)."""
    H = hex_
    p = k.vec(u, v)
    lon = k.nhieu(p, .22, 5, .6); hat = k.nhieu(p, 55., 2, .7)
    c = k.tron(k.mr(lon, .3, .7), H('#5e5d61'), H('#827c76'))
    # vệt bánh xe sẫm bóng
    au = k.m('ABSOLUTE', u)
    vb = k.m('MULTIPLY', k.mr(k.m('ABSOLUTE', k.m('SUBTRACT', k.m('ABSOLUTE', k.m('SUBTRACT', au, 3.)), .95)), .1, .55, 1., 0.), .4)
    c = k.tron(vb, c, H('#4a494c'))
    # miếng vá chữ nhật
    cu, cv = k.m('DIVIDE', k.m('ADD', u, 6.), 3.), k.m('DIVIDE', v, 6.5)
    oc = k.vec(k.m('FLOOR', cu), k.m('FLOOR', cv))
    r = k.trang(oc); r2 = k.trang(k.nhan_v(oc, (3.7, 1.9, 1.)))
    fu, fv = k.m('FRACT', cu), k.m('FRACT', cv)
    lech = k.m('MULTIPLY', k.m('SUBTRACT', k.nhieu(p, 5., 2), .5), .05)
    du = k.m('SUBTRACT', k.m('ADD', k.m('MULTIPLY', r2, .2), .22), k.m('ABSOLUTE', k.m('SUBTRACT', k.m('ADD', fu, lech), .5)))
    dv = k.m('SUBTRACT', k.m('ADD', k.m('MULTIPLY', r2, .26), .14), k.m('ABSOLUTE', k.m('SUBTRACT', k.m('ADD', fv, lech), .5)))
    trong = k.m('MINIMUM', k.m('MULTIPLY', du, 3.), k.m('MULTIPLY', dv, 6.5))
    co = k.m('GREATER_THAN', r, .80)
    va = k.m('MULTIPLY', co, k.mr(trong, 0., .03))
    vien = k.m('MULTIPLY', va, k.mr(trong, .05, .12, 1., 0.))
    c = k.tron(k.m('MULTIPLY', va, .75), c, k.tron(r2, H('#38383c'), H('#5d5a58')))
    c = k.tron(k.m('MULTIPLY', vien, .8), c, H('#222224'))
    # vết nứt
    vo = k.n.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = .55
    meo = k.n.new('ShaderNodeVectorMath'); meo.operation = 'ADD'
    q = k.m('MULTIPLY', k.nhieu(p, 1.6, 4), 1.3); k.noi(p, meo.inputs[0]); k.noi(k.vec(q, q), meo.inputs[1])
    k.l.new(meo.outputs[0], vo.inputs['Vector'])
    nut = k.m('MULTIPLY', k.mr(vo.outputs[0], .004, .018, 1., 0.), k.mr(k.nhieu(p, .12, 2), .5, .62))
    c = k.tron(k.m('MULTIPLY', nut, .8), c, H('#1d1d1f'))
    c = k.tron(k.m('MULTIPLY', k.mr(hat, .35, .7), .28), c, H('#a39d95'))
    # bụi sát mép vỉa
    c = k.tron(k.m('MULTIPLY', k.mr(k.m('ADD', au, k.nhieu(p, 1.2, 4)), 5.7, 6.5), .4), c, H('#8f7f6c'))
    nh = k.mr(k.m('ADD', lon, k.m('MULTIPLY', vb, -.35)), .2, .75, .5, .82)
    cao = k.m('ADD', k.m('MULTIPLY', hat, .5), k.m('MULTIPLY', nut, -1.))
    return c, nh, cao


def _vl_duong():
    H = hex_
    for ten in ('duong', 'duong_phu', 'nga_tu'):
        m = VL[ten] = vat_lieu('PHO_' + ten, (.2, .2, .2)); k = Nut(m)
        uv = k.xyz(k.toa_do('UV')); u, v = uv[0], uv[1]
        c, nh, cao = _nhua(k, u, v)
        if ten != 'nga_tu':
            nua = RONG if ten == 'duong' else PHU
            au = k.m('ABSOLUTE', u)
            net = k.m('LESS_THAN', au, .075)
            net = k.m('MULTIPLY', net, k.m('LESS_THAN', k.m('FRACT', k.m('DIVIDE', v, 6.)), .5))
            bien = k.m('LESS_THAN', k.m('ABSOLUTE', k.m('SUBTRACT', au, nua - .55)), .06)
            hep = k.m('MULTIPLY', k.m('LESS_THAN', k.m('ABSOLUTE', k.m('SUBTRACT', au, 3.1)), .05),
                      k.m('LESS_THAN', k.m('FRACT', k.m('DIVIDE', v, 3.)), .34)) if ten == 'duong' else 0.
            tam = S_NGA_TU if ten == 'duong' else 0.
            xa = k.m('GREATER_THAN', k.m('ABSOLUTE', k.m('SUBTRACT', v, tam)), 13.4 if ten == 'duong' else 13.9)
            son = k.m('MULTIPLY', xa, k.m('MAXIMUM', k.m('MAXIMUM', net, bien), hep))
            son = k.m('MULTIPLY', son, k.mr(k.nhieu(k.vec(u, v), 7., 5, .7), .34, .5, .25, 1.))
            c = k.tron(son, c, H('#e9e3d2'))
        k.noi(c, k.b['Base Color']); k.noi(nh, k.b['Roughness']); k.noi(k.go(cao, .35, .012), k.b['Normal'])
    m = VL['son'] = vat_lieu('PHO_son', (.8, .8, .8), nham=.6); k = Nut(m)
    g = k.n.new('ShaderNodeNewGeometry').outputs['Position']
    mon = k.mr(k.m('ADD', k.nhieu(g, 6., 5, .75), k.m('MULTIPLY', k.nhieu(g, .7, 2), .3)), .6, .85, .6, 0.)
    k.noi(k.tron(k.m('SUBTRACT', 1., mon), H('#efe8d6'), H('#5d5b5a')), k.b['Base Color'])


def _vl_via():
    H = hex_
    m = VL['via'] = vat_lieu('PHO_via', (.5, .4, .3), nham=.7); k = Nut(m)
    uv = k.toa_do('UV'); x = k.xyz(uv)
    a, b = k.m('DIVIDE', x[0], .4), k.m('DIVIDE', x[1], .4)
    ia, ib = k.m('FLOOR', a), k.m('FLOOR', b)
    r = k.trang(k.vec(ia, ib))
    # hoa văn: hàng gạch vàng xen gạch đỏ/xám
    soc = k.m('LESS_THAN', k.m('ABSOLUTE', k.m('SUBTRACT', k.m('MODULO', k.m('ADD', ia, 400.), 5.), 2.)), .5)
    cheo = k.m('LESS_THAN', k.m('MODULO', k.m('ADD', k.m('ADD', ia, ib), 4000.), 2.), .5)
    c = k.tron(cheo, H('#a9604a'), H('#b9a592')); c = k.tron(soc, c, H('#d6a748'))
    c = k.tron(k.m('MULTIPLY', r, .45), c, H('#8b8078'))
    da, db = (k.m('ABSOLUTE', k.m('SUBTRACT', k.m('FRACT', q), .5)) for q in (a, b))
    mach = k.mr(k.m('MAXIMUM', da, db), .47, .488)
    c = k.tron(k.m('MULTIPLY', mach, .75), c, H('#4a4039'))
    ban = k.mr(k.nhieu(uv, .8, 6, .65), .42, .72)
    c = k.tron(k.m('MULTIPLY', ban, .5), c, H('#62564b'))
    k.noi(c, k.b['Base Color'])
    k.noi(k.go(k.m('ADD', k.m('MULTIPLY', mach, -1.), k.m('MULTIPLY', r, .5)), .5, .012), k.b['Normal'])
    k.noi(k.mr(r, 0., 1., .55, .8), k.b['Roughness'])
    m = VL['bo_via'] = vat_lieu('PHO_bo_via', (.5, .5, .5), nham=.8); k = Nut(m)
    uv = k.toa_do('UV'); v = k.xyz(uv)[1]
    mach = k.mr(k.m('ABSOLUTE', k.m('SUBTRACT', k.m('FRACT', v), .5)), .482, .492)
    r = k.trang(k.vec(k.m('FLOOR', v), 3.))
    c = k.tron(r, H('#a7a097'), H('#c4bdb0'))
    c = k.tron(k.m('MULTIPLY', k.mr(k.nhieu(uv, 3., 5), .4, .7), .5), c, H('#6d655b'))
    k.noi(k.tron(mach, c, H('#3b3733')), k.b['Base Color'])


# ───────────────────────── bộ dựng lưới ─────────────────────────
def _hop_vat():
    d, ten = [], {}
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                for a in range(3):
                    ten[sx, sy, sz, a] = len(d); d.append((sx, sy, sz, a))
    f = []
    for a in range(3):
        b, c = [i for i in range(3) if i != a]
        for v in (0, 1):
            q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                s = [0] * 3; s[a] = v; s[b] = i; s[c] = j; q.append(ten[(*s, a)])
            f.append(q)
        for i in (0, 1):
            for j in (0, 1):
                s = [0] * 3; s[b] = i; s[c] = j; t = list(s); s[a] = 0; t[a] = 1
                f.append([ten[(*s, b)], ten[(*t, b)], ten[(*t, c)], ten[(*s, c)]])
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1): f.append([ten[sx, sy, sz, a] for a in range(3)])
    d = np.array(d); S = d[:, :3]; full = np.eye(3)[d[:, 3]]
    toa = np.where(S == 1, 1., -1.) * (1 - .2 * (1 - full))
    for i, q in enumerate(f):
        p = toa[q]; n = np.cross(p[1] - p[0], p[2] - p[0])
        if n @ p.mean(0) < 0: f[i] = q[::-1]
    return S, full, f


_VS, _VF, _VQ = _hop_vat()
_HS = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
_HQ = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


class K:
    def __init__(s): s.v, s.f, s.m, s.t, s.n, s.ten = [], [], [], [], 0, []

    def _vl(s, m):
        if m not in s.ten: s.ten.append(m)
        return s.ten.index(m)

    def them(s, v, f, m, muot=False):
        v = np.asarray(v, float).reshape(-1, 3); i = s._vl(m)
        s.v.append(v); s.f += [[a + s.n for a in q] for q in f]
        s.m += [i] * len(f); s.t += [muot] * len(f); s.n += len(v)

    def hop(s, x0, x1, y0, y1, z0, z1, m, vat=0.):
        a, b = np.array([min(x0, x1), min(y0, y1), min(z0, z1)]), np.array([max(x0, x1), max(y0, y1), max(z0, z1)])
        if vat:
            c = min(vat, (b - a).min() * .45)
            s.them(np.where(_VS == 1, b, a) + np.where(_VS == 1, -1, 1) * c * (1 - _VF), _VQ, m)
        else: s.them(a + _HS * (b - a), _HQ, m)

    def tam(s, *p, m): s.them(p, [tuple(range(len(p)))], m)

    def ong(s, pts, r, m, n=6, nap=True, muot=True):
        """Ống theo đường gấp khúc; r là số hoặc danh sách."""
        P_ = np.asarray([tuple(p) for p in pts], float); rr = np.broadcast_to(r, len(P_))
        T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
        a = np.linspace(0, 2 * pi, n, endpoint=False) + pi / n
        V, u = [], None
        for p, t, q in zip(P_, T, rr):
            if u is None: u = np.cross(t, (0, 0, 1.) if abs(t[2]) < .9 else (1., 0, 0))
            else: u = u - t * (u @ t)
            u = u / np.linalg.norm(u); w = np.cross(t, u)
            V.append(p + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        L = len(P_)
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(L - 1) for j in range(n)]
        s.them(np.concatenate(V), F, m, muot)
        if nap: s.them(V[0], [tuple(range(n))[::-1]], m); s.them(V[-1], [tuple(range(n))], m)

    def xoay(s, tiet, m, c=(0, 0, 0), truc='z', n=16, muot=True):
        """Tiện tròn: tiet = [(r, z)...]."""
        a = np.linspace(0, 2 * pi, n, endpoint=False); V = []
        for r, z in tiet: V.append(np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1))
        V = np.concatenate(V)
        if truc == 'x': V = V[:, [2, 0, 1]]
        if truc == 'y': V = V[:, [1, 2, 0]]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(tiet) - 1) for j in range(n)]
        s.them(V + np.asarray(c, float), F, m, muot)

    def cau(s, c, r, m, n=12, nn=8):
        r = np.broadcast_to(r, 3); a = np.linspace(-pi / 2, pi / 2, nn)
        i = s.n; s.xoay([(math.cos(q) + 1e-4, math.sin(q)) for q in a], m, n=n)
        s.v[-1] = s.v[-1] * r + np.asarray(c, float)

    def la(s, c, r, n, m, rg, co=.2, tren=False):
        """n chiếc lá trong khối elip."""
        d = rg.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
        if tren: d[:, 2] = np.abs(d[:, 2])
        p = np.asarray(c) + d * np.broadcast_to(r, 3) * (rg.uniform(.45, 1., (n, 1)) ** .5)
        h = d + rg.normal(size=(n, 3)) * .6 + (0, 0, .5); h /= np.linalg.norm(h, axis=1)[:, None]
        t = np.cross(h, rg.normal(size=(n, 3))); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(h, t)
        L = co * rg.uniform(.7, 1.3, (n, 1)); W = L * .33
        V = np.stack([p - t * L * .5, p + b * W - h * L * .06, p + t * L * .5 - h * L * .12, p - b * W - h * L * .06], 1).reshape(-1, 3)
        s.them(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], m)

    def ghep(s, o, M=None):
        if not o.n: return
        v = np.concatenate(o.v)
        if M is not None:
            A = np.array(M); v = v @ A[:3, :3].T + A[:3, 3]
        idx = [s._vl(q) for q in o.ten]
        s.v.append(v); s.f += [[a + s.n for a in q] for q in o.f]
        s.m += [idx[i] for i in o.m]; s.t += o.t; s.n += len(v)

    def luoi(s, ten):
        m = bpy.data.meshes.new('PHO_' + ten)
        m.from_pydata(np.concatenate(s.v).tolist(), [], s.f)
        for q in s.ten: m.materials.append(VL[q])
        m.polygons.foreach_set('material_index', np.array(s.m, 'i'))
        m.polygons.foreach_set('use_smooth', np.array(s.t, bool))
        m.update(); return m


def doi(x=0, y=0, z=0, h=0., s=1.):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(h, 4, 'Z') @ Matrix.Scale(s, 4)


FONT = {}


def chu(k, text, m, cao=.5, x=0., y=0., z=0., day=.03, font='Inter-ExtraBold', rong_max=None, vuong=False):
    """Chữ 3D nhìn từ -Y, tâm tại (x, z). Font Inter có đủ dấu tiếng Việt."""
    if font not in FONT:
        p = {'Inter-ExtraBold': '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf',
             'Serif': '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'}[font]
        FONT[font] = bpy.data.fonts.load(p) if os.path.exists(p) else None
    c = bpy.data.curves.new('tam', 'FONT')
    if FONT[font]: c.font = FONT[font]
    c.body, c.extrude, c.resolution_u, c.align_x = text, day / 2, 3, 'CENTER'
    c.space_line = .92 if vuong else 1.
    o = bpy.data.objects.new('tam', c); me = o.to_mesh()
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    f = [tuple(p.vertices) for p in me.polygons]
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    a, b = v.min(0), v.max(0); tl = cao / (b[1] - a[1])
    if rong_max: tl = min(tl, rong_max / (b[0] - a[0]))
    q = (a + b) / 2
    s_ = np.array([tl, tl, 1])
    v = (v - (q[0], q[1], 0)) * s_
    k.them(np.stack([v[:, 0] + x, -v[:, 2] + y, v[:, 1] + z], 1), f, m)


# ───────────────────────── chi tiết nhà ─────────────────────────
def tuong_lo(k, x0, x1, z0, z1, lo, m, day=.2, m_ho=None):
    """Mảng tường tại y=0 khoét các ô chữ nhật, có thành ô sâu 'day'."""
    xs = sorted({x0, x1, *[q for o in lo for q in o[:2]]}); zs = sorted({z0, z1, *[q for o in lo for q in o[2:4]]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            x, z = (a + b) / 2, (c + d) / 2
            if any(o[0] < x < o[1] and o[2] < z < o[3] for o in lo): continue
            k.tam((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), m=m)
    for a, b, c, d in [o[:4] for o in lo]:
        q = m_ho or m
        k.tam((a, 0, c), (a, 0, d), (a, day, d), (a, day, c), m=q); k.tam((b, 0, c), (b, day, c), (b, day, d), (b, 0, d), m=q)
        k.tam((a, 0, d), (b, 0, d), (b, day, d), (a, day, d), m=q); k.tam((a, 0, c), (a, day, c), (b, day, c), (b, 0, c), m=q)


def cua_so(k, a, b, c, d, y=.16, canh=2, ngang=1, m='nhua_trang', be=True, kinh='kinh', duc=()):
    """Khung + đố + từng ô kính riêng (để ngẫu nhiên hoá sáng/tối)."""
    t = .055
    for x in (a, b): k.hop(x - (t if x == b else 0), x + (t if x == a else 0), y - .05, y + .03, c, d, m)
    for z in (c, d): k.hop(a, b, y - .05, y + .03, z - (t if z == d else 0), z + (t if z == c else 0), m)
    k.tam((a, y, c), (b, y, c), (b, y, d), (a, y, d), m=kinh)
    for i in range(1, canh):
        x = a + (b - a) * i / canh; k.hop(x - .035, x + .035, y - .045, y + .02, c, d, m)
    for f in ([i / (ngang + 1) for i in range(1, ngang + 1)] if ngang else []) if not duc else duc:
        z = c + (d - c) * f; k.hop(a, b, y - .035, y + .02, z - .025, z + .025, m)
    if be: k.hop(a - .08, b + .08, -.09, .12, c - .08, c, 'trang', .015)


def vien(k, a, b, c, d, m='trang', r=.1, day=.05):
    for x in (a - r, b): k.hop(x, x + r, -day, .02, c, d + r, m)
    k.hop(a - r, b + r, -day - .02, .02, d, d + r, m)


def canh_chop(k, x0, x1, z0, z1, m='chop'):
    """Cánh cửa chớp mở áp tường."""
    y = -.07
    for x in (x0, x1 - .06): k.hop(x, x + .06, y, y + .045, z0, z1, m)
    for z in (z0, (z0 + z1) / 2 - .03, z1 - .06): k.hop(x0, x1, y, y + .045, z, z + .06, m)
    n = max(4, int((z1 - z0) / .13))
    for i in range(n):
        z = z0 + .06 + (z1 - z0 - .1) * i / n
        k.tam((x0 + .06, y + .005, z), (x1 - .06, y + .005, z), (x1 - .06, y + .04, z + .1), (x0 + .06, y + .04, z + .1), m=m)


def vom(k, a, b, d, h, m, day=.2):
    """Lấp góc phía trên ô cửa thành vòm; đỉnh ô là d, vòm cao h."""
    n = 10; x = (a + b) / 2; r = (b - a) / 2
    p = [(x - r * math.cos(pi * i / n), d - h + h * math.sin(pi * i / n)) for i in range(n + 1)]
    for (x0, z0), (x1, z1) in zip(p, p[1:]):
        k.tam((x0, 0, z0), (x1, 0, z1), (x1, 0, d), (x0, 0, d), m=m)
        k.tam((x0, 0, z0), (x0, day, z0), (x1, day, z1), (x1, 0, z1), m=m)
        e = 1 + .12 / r
        q = lambda X, Z: ((X - x) * e + x, (Z - d + h) * e + d - h)
        (xa, za), (xb, zb) = q(x0, z0), q(x1, z1)
        k.tam((x0, -.05, z0), (x1, -.05, z1), (xb, -.05, zb), (xa, -.05, za), m='trang')
        k.tam((xa, -.05, za), (xb, -.05, zb), (xb, 0, zb), (xa, 0, za), m='trang')
        k.tam((x0, -.05, z0), (x0, 0, z0), (x1, 0, z1), (x1, -.05, z1), m='trang')


def lan_can(k, pts, z, kieu, cao=1., m='sat'):
    """Lan can theo đường gấp khúc trên mặt bằng."""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya); q = K()
        if kieu == 'sat':
            q.hop(0, L, -.025, .025, cao - .045, cao, m); q.hop(0, L, -.015, .015, .08, .11, m)
            n = max(2, round(L / .125))
            for i in range(n + 1): q.hop(L * i / n - .009, L * i / n + .009, -.009, .009, .0, cao, m)
        elif kieu == 'hoa':
            q.hop(0, L, -.025, .025, cao - .045, cao, m); q.hop(0, L, -.015, .015, .08, .11, m); q.hop(0, L, -.015, .015, cao - .26, cao - .235, m)
            n = max(1, round(L / .42)); w = L / n
            for i in range(n + 1): q.hop(w * i - .013, w * i + .013, -.013, .013, 0, cao, m)
            for i in range(n):
                for zz, r in ((.42, .19), (cao - .14, .075)):
                    a = np.linspace(0, 2 * pi, 13)
                    q.ong([(w * (i + .5) + r * .95 * math.cos(t), 0, zz + r * math.sin(t)) for t in a], .011, m, 4, False)
                q.hop(w * (i + .5) - .009, w * (i + .5) + .009, -.009, .009, .1, cao - .25, m)
        elif kieu == 'kinh':
            q.hop(0, L, -.03, .03, cao - .04, cao, 'inox')
            n = max(1, round(L / 1.2))
            for i in range(n + 1): q.hop(L * i / n - .02, L * i / n + .02, -.02, .02, 0, cao, 'inox')
            q.hop(.03, L - .03, -.006, .006, .06, cao - .1, 'kinh_trong')
        elif kieu == 'tien':
            q.hop(-.05, L + .05, -.09, .09, cao - .12, cao, 'trang', .02); q.hop(0, L, -.08, .08, 0, .1, 'trang', .015)
            n = max(2, round(L / .23))
            for i in range(n):
                q.xoay([(.045, .1), (.03, .16), (.068, .32), (.062, .42), (.03, .62), (.045, .74), (.05, cao - .12)], 'trang', (L * (i + .5) / n, 0, 0), n=8)
        elif kieu == 'dac':
            q.hop(-.05, L + .05, -.06, .06, 0, cao - .25, 'tuong', .015); q.hop(0, L, -.03, .03, cao - .05, cao, m)
            n = max(1, round(L / 1.))
            for i in range(n + 1): q.hop(L * i / n - .02, L * i / n + .02, -.02, .02, cao - .25, cao, m)
        k.ghep(q, doi(xa, ya, z, math.atan2(yb - ya, xb - xa)))


def chau(k, x, y, z, rg, r=.16, kieu=0):
    """Chậu cây; kieu 0 bụi, 1 hoa giấy rủ, 2 lưỡi hổ/cau."""
    k.xoay([(0.001, 0), (r * .7, 0), (r, r * 1.5), (r * 1.08, r * 1.5), (r * 1.08, r * 1.7), (r * .9, r * 1.7), (r * .88, r * 1.5), (.001, r * 1.5)],
           ('gom', 'chau_xanh', 'nhua_trang')[int(rg.integers(3))], (x, y, z), n=10)
    zz = z + r * 1.6
    if kieu == 1:
        k.la((x, y, zz + r * 1.2), (r * 1.9, r * 1.7, r * 1.7), 50, 'la_dam', rg, r * .8)
        k.la((x, y - r, zz + r * .6), (r * 2.4, r * 1.3, r * 2.4), 90, 'hoa_giay', rg, r * .55)
    elif kieu == 2:
        n = 11
        for i in range(n):
            a = 2 * pi * i / n + rg.uniform(-.2, .2); L = r * rg.uniform(3.5, 6); e = rg.uniform(.3, .75)
            w = r * .22; dx, dy = math.cos(a), math.sin(a)
            p = [(x + dx * L * e * t, y + dy * L * e * t, zz + L * (t - .45 * e * t * t)) for t in (0, .4, .75, 1.)]
            ww = (.5, 1.2, .9, .05); V = []
            for q, o in zip(p, ww): V += [(q[0] - dy * w * o, q[1] + dx * w * o, q[2]), (q[0] + dy * w * o, q[1] - dx * w * o, q[2])]
            k.them(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], 'la_cay')
    else: k.la((x, y, zz + r * 1.3), (r * 1.7, r * 1.7, r * 1.9), 90, ('la_cay', 'la_dam')[int(rg.integers(2))], rg, r * .85)


def dieu_hoa(k, x, z, y=0.):
    k.hop(x - .42, x + .42, y - .42, y - .1, z, z + .58, 'nhua_trang', .03)
    k.xoay([(.23, 0), (.23, -.015), (.2, -.015), (.2, 0)], 'nhom', (x - .1, y - .42, z + .29), 'y', 14)
    k.xoay([(.2, -.004), (.001, -.004)], 'den', (x - .1, y - .42, z + .29), 'y', 14)
    for i in range(4):
        a = pi * i / 4; k.ong([(x - .1 - .21 * math.cos(a), y - .432, z + .29 - .21 * math.sin(a)), (x - .1 + .21 * math.cos(a), y - .432, z + .29 + .21 * math.sin(a))], .005, 'nhua_trang', 3, False)
    for q in (-.3, .3): k.hop(x + q - .02, x + q + .02, y - .45, y, z - .04, z, 'sat'); k.hop(x + q - .02, x + q + .02, y - .03, y, z - .3, z, 'sat')
    k.ong([(x + .42, y - .2, z + .15), (x + .52, y - .12, z + .1), (x + .53, y - .05, z - .3), (x + .53, y - .05, z - 1.3)], .025, 'nhua_trang', 5)


def bon_nuoc(k, x, y, z, ngang=True):
    """Bồn inox trên chân sắt."""
    r, L = .55, 1.5
    if ngang:
        for i in (-1, 1):
            for j in (-1, 1): k.ong([(x + i * .55, y + j * .42, z), (x + i * .5, y + j * .33, z + .75)], .03, 'sat', 4)
            k.hop(x + i * .5 - .03, x + i * .5 + .03, y - .45, y + .45, z + .62, z + .68, 'sat')
        t = [(.001, -L / 2 - .13), (.3, -L / 2 - .1), (r, -L / 2)]
        for i in range(1, 6): q = -L / 2 + L * i / 6; t += [(r, q - .03), (r + .018, q), (r, q + .03)]
        k.xoay(t + [(r, L / 2), (.3, L / 2 + .1), (.001, L / 2 + .13)], 'inox', (x, y, z + 1.2), 'x', 20)
        k.xoay([(.16, 0), (.16, .1), (.001, .13)], 'inox', (x, y, z + 1.73), n=12)
    else:
        for i in (-1, 1):
            for j in (-1, 1): k.ong([(x + i * .4, y + j * .4, z), (x + i * .35, y + j * .35, z + .6)], .03, 'sat', 4)
        t = [(.001, 0), (r, .05)]
        for i in range(1, 6): q = .05 + L * i / 6; t += [(r, q - .03), (r + .018, q), (r, q + .03)]
        k.xoay(t + [(r, L + .05), (.2, L + .3), (.2, L + .36), (.001, L + .38)], 'inox', (x, y, z + .6), n=20)
    k.ong([(x + .3, y, z + .7), (x + .3, y + .3, z + .3), (x + .3, y + .6, z)], .025, 'nhua_trang', 5)


def cua_cuon(k, a, b, z0, z1, y=.12, m='kem_thiec'):
    n = max(2, int((z1 - z0) / .09)); V, F = [], []
    for i in range(n):
        z = z0 + (z1 - z0) * i / n; dz = (z1 - z0) / n
        for q, yy in ((0, 0), (.25, -.018), (.7, -.018), (1, 0)): V += [(a, y + yy, z + dz * q), (b, y + yy, z + dz * q)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(V) // 2 - 1)]
    k.them(V, F, m); k.hop(a, b, y - .03, y + .03, z0, z0 + .07, 'nhom')


HANG = ['do', 'vang', 'xanh', 'la', 'cam', 'nhua_trang', 'hong', 'ngoc']


def cua_hang(k, w, loai, rg, h=3.05):
    """Tầng trệt: ô mở rộng, phòng sâu 4 m có đồ đạc theo loại hàng."""
    a, b = -w / 2 + .3, w / 2 - .3; D = 4.
    tuong_lo(k, -w / 2, w / 2, 0, h + .15, [(a, b, 0, h)], 'tuong_dam' if loai != 'nha' else 'tuong', .2)
    for x in (-w / 2, w / 2 - .3): k.hop(x, x + .3, -.06, .0, 0, .5, 'da', .01)
    k.hop(a, b, -.35, .2, -.02, .05, 'da')
    if loai == 'dong':
        cua_cuon(k, a, b, .05, h - .28); k.hop(a, b, .02, .3, h - .3, h, 'kem_thiec', .03); return
    if loai == 'nha':  # cổng sắt xếp + cửa kính trong
        k.tam((a, .3, 0), (b, .3, 0), (b, .3, h), (a, .3, h), m='go')
        n = 4
        for i in range(n):
            x0, x1 = a + (b - a) * i / n + .02, a + (b - a) * (i + 1) / n - .02
            for x in (x0, x1 - .05): k.hop(x, x + .05, .08, .13, .06, h - .05, 'sat_xanh')
            for z in (.06, 1.05, 1.9, h - .1): k.hop(x0, x1, .08, .13, z, z + .05, 'sat_xanh')
            k.hop(x0, x1, .1, .115, .08, 1.05, 'sat_xanh')
            for j in range(1, 6): x = x0 + (x1 - x0) * j / 6; k.hop(x - .01, x + .01, .095, .115, 1.1, h - .05, 'sat_xanh')
            q = (x0 + x1) / 2; r = (x1 - x0) * .3; t = np.linspace(0, 2 * pi, 15)
            k.ong([(q + r * math.cos(c), .08, 1.5 + r * math.sin(c)) for c in t], .014, 'chu_vang', 4, False)
        return
    # phòng
    V = [(a, .2, .05), (b, .2, .05), (b, D, .05), (a, D, .05), (a, .2, h), (b, .2, h), (b, D, h), (a, D, h)]
    k.them(V, [(0, 1, 2, 3)], 'nen_nha'); k.them(V, [(0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7), (4, 7, 6, 5)], 'phong')
    op = {'pho': 'ngoc', 'cafe': 'go', 'taphoa': 'trang', 'suaxe': 'xanh'}[loai]
    k.hop(a, b, D - .02, D, .05, 1.35, op); k.hop(a, a + .015, .2, D, .05, 1.35, op); k.hop(b - .015, b, .2, D, .05, 1.35, op); k.hop(a, b, D - .04, D, 1.35, 1.41, 'kem')
    for q in (1.2, 2.2, 3.1):
        for x in (a, b - .04): k.hop(x, x + .04, q, q + .6, 1.65, 2.35, HANG[int(rg.integers(8))]); k.hop(x - .005, x + .045, q + .08, q + .52, 1.73, 2.27, 'kem')
    k.hop(a, b, .02, .32, h - .32, h, 'kem_thiec', .03)
    for x in (a + .02, b - .07): k.hop(x, x + .05, .1, .16, .05, h - .3, 'nhom')
    for y in (1.3, 2.8): k.hop(-.6, .6, y - .025, y + .025, h - .12, h - .07, 'den_trang')

    def ke(x0, x1, y0, y1, tang=5, z1=2.4):
        doc = (x1 - x0) > (y1 - y0)
        for i in range(tang + 1): z = .1 + (z1 - .1) * i / tang; k.hop(x0, x1, y0, y1, z, z + .03, 'trang')
        for x in (x0, x1 - .03): k.hop(x, x + .03, y0, y1, .05, z1, 'nhom')
        for i in range(tang):
            z = .13 + (z1 - .1) * i / tang; L = (x1 - x0) if doc else (y1 - y0); u = .04
            while u < L - .22:
                q = rg.uniform(.1, .22); hh = rg.uniform(.15, .36); m = HANG[int(rg.integers(8))]
                n = int(rg.integers(1, 4))
                for _ in range(n):
                    if u + q > L - .04: break
                    if doc: k.hop(x0 + u, x0 + u + q - .015, y0 + .03, y1 - .04, z, z + hh, m)
                    else: k.hop(x0 + .03, x1 - .03, y0 + u, y0 + u + q - .015, z, z + hh, m)
                    u += q
                u += .02

    if loai == 'taphoa':
        ke(a + .05, b - .05, D - .4, D - .05); ke(a + .03, a + .4, .5, D - .5); ke(b - .4, b - .03, 1.4, D - .5)
        k.hop(b - 1.3, b - .1, .5, 1.05, .05, .95, 'go', .02); k.hop(b - 1.35, b - .05, .45, 1.1, .95, 1., 'kem', .01)
        for i in range(9):  # dây hàng treo
            x = a + .3 + (b - a - .6) * i / 8; L = rg.uniform(.35, .7)
            for j in range(int(L / .12)): k.hop(x - .06, x + .06, .36, .39, h - .5 - .12 * j, h - .4 - .12 * j, HANG[(i * 3) % 8])
    elif loai == 'pho':
        k.hop(a + .1, a + 1.6, .45, 1.05, .05, .9, 'inox', .02)
        for x in (a + .15, a + 1.5): k.hop(x, x + .03, .5, .53, .9, 1.6, 'nhom')
        k.hop(a + .12, a + 1.58, .48, 1.02, 1.55, 1.6, 'nhom'); k.hop(a + .14, a + 1.56, .5, .51, .92, 1.55, 'kinh_trong')
        for i in range(4): k.cau((a + .35 + .32 * i, .75, 1.0), (.13, .13, .1), ('cam', 'kem', 'gom', 'la')[i], 10, 6)
        k.xoay([(.28, 0), (.3, .05), (.3, .55), (.33, .56), (.001, .62)], 'inox', (a + 2.0, .8, .45), n=18); k.hop(a + 1.7, a + 2.3, .5, 1.1, .05, .45, 'da', .02)
        for i in range(3):
            for s in (-1, 1): k.hop(s * .8 - .4 + .3, s * .8 + .4 + .3, 1.7 + i * .8, 2.2 + i * .8, .68, .72, 'inox', .01); k.hop(s * .8 + .27, s * .8 + .33, 1.9 + i * .8, 1.98 + i * .8, .05, .7, 'nhom')
        k.hop(-1., 1., D - .04, D - .01, 1.5, 2.4, 'do'); chu(k, 'THỰC ĐƠN', 'chu_vang', .22, 0, D - .06, 2.2, .02)
        for i in range(4): k.hop(-.8, .5 + rg.uniform(-.3, .2), D - .06, D - .04, 1.62 + .11 * i, 1.67 + .11 * i, 'chu_trang')
    elif loai == 'cafe':
        n = 4
        for i in range(n):
            x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            if i == 2: continue
            for x in (x0, x1 - .07): k.hop(x, x + .07, .1, .18, .05, h - .3, 'go')
            for z in (.05, .75, 2.2, h - .38): k.hop(x0, x1, .1, .18, z, z + .07, 'go')
            k.hop(x0, x1, .12, .16, .1, .75, 'go'); k.hop(x0 + .05, x1 - .05, .135, .14, .8, h - .35, 'kinh_trong')
        k.hop(a + .3, b - 1., 2.8, 3.3, .05, 1.1, 'go', .02); k.hop(a + .2, b - .9, 2.7, 3.35, 1.1, 1.15, 'da', .01)
        ke(a + .2, b - .2, D - .3, D - .05, 4, 2.3)
        for i in range(3): x = a + (b - a) * (i + 1) / 4; k.ong([(x, 1.4, h), (x, 1.4, 2.35)], .008, 'day', 3); k.xoay([(.03, .2), (.16, 0), (.15, 0), (.02, .17)], 'den', (x, 1.4, 2.2), n=12); k.cau((x, 1.4, 2.22), .06, 'den_am', 8, 6)
        chau(k, a + .4, .7, .05, rg, .2, 2); chau(k, b - .4, .8, .05, rg, .22, 0)
    elif loai == 'suaxe':
        k.hop(a + .02, a + .06, .6, D - .4, 1.1, 2.4, 'la')
        for i in range(24): y, z = .8 + (i % 8) * .35, 1.3 + (i // 8) * .38; k.hop(a + .06, a + .09, y, y + rg.uniform(.05, .22), z, z + rg.uniform(.04, .25), ('inox', 'do', 'den')[i % 3])
        k.hop(a + .1, a + .7, 1., 3., .05, .85, 'nhom', .02)
        for i in range(4):
            for j in range(3): lop(k, b - .25, .8 + i * .68, 1. + j * .66 - .6, 'x')
        k.hop(-1, 1, D - .4, D - .1, .05, 1.1, 'do', .03)
        for z in (.35, .6, .85): k.hop(-.95, .95, D - .42, D - .4, z, z + .02, 'inox')


def lop(k, x, y, z, truc='z', r=.31, m='cao_su'):
    q = np.linspace(0, 2 * pi, 9)
    k.xoay([(r - .06 + .06 * math.cos(t), .055 * math.sin(t)) for t in q], m, (x, y, z), truc, 18)


def mat_tien(w, tang, p, rg, hg, ht, ben=0):
    """Mặt tiền tại y=0; phần nhô ra phía -y."""
    k = K(); T = 'tuong'
    if not ben: cua_hang(k, w, p['tret'], rg)
    else:  # ben: hướng (theo x cục bộ) của góc phố
        q = K(); cua_hang(q, 7., p['tret'], rg); k.ghep(q, doi(-ben * (w / 2 - 3.5))); q = K(); lo = [(-2.0, 1.9, .55, 2.75)]
        tuong_lo(q, -2.5, 2.5, 0, 3.2, lo, 'tuong_dam'); cua_so(q, *lo[0], canh=4, m='go', duc=(.75,)); vien(q, *lo[0]); q.hop(-2.5, 2.5, -.05, 0, 0, .45, 'da', .01)
        for i in range(4): chau(q, -1.7 + i * 1.1, -.35, 0, rg, .2, i % 3)
        k.ghep(q, doi(ben * (w / 2 - 2.5)))
    k.tam((-w / 2, 0, 3.2), (w / 2, 0, 3.2), (w / 2, 0, hg), (-w / 2, 0, hg), m='tuong_dam')
    kh, lc = p.get('khung', 'nhua_trang'), p.get('lc', 'sat')
    for i in range(1, tang):
        z = hg + (i - 1) * ht; kieu = p['tang'][(i - 1) % len(p['tang'])]; a, b = -w / 2, w / 2
        z1 = z + ht
        k.hop(a, b, -.07, 0, z - .1, z + .1, p.get('gio', 'trang'), .02)
        if kieu in ('bancong', 'chop'):
            cw = min(2.2, w - 2.2) / 2 if kieu == 'bancong' else .62
            lo = [(-cw, cw, z + .12, z + 2.55)]
            if w > 4.6 and kieu == 'bancong': lo += [(q * (cw + .75) - .32, q * (cw + .75) + .32, z + 1., z + 2.55) for q in (-1, 1)]
            tuong_lo(k, a, b, z, z1, lo, T)
            for j, o in enumerate(lo):
                cua_so(k, *o, canh=2 if j == 0 else 1, m=kh, be=j > 0, duc=(.32, .8) if j == 0 else (.7,)); vien(k, *o)
            if kieu == 'chop': canh_chop(k, -cw - .72, -cw - .1, z + .14, z + 2.5, p.get('chop', 'chop')); canh_chop(k, cw + .1, cw + .72, z + .14, z + 2.5, p.get('chop', 'chop'))
            u, y = w / 2 - .25, -1.
            k.hop(-u, u, y, .0, z - .1, z + .08, 'trang', .025)
            lan_can(k, [(-u + .06, -.02), (-u + .06, y + .07), (u - .06, y + .07), (u - .06, -.02)], z + .08, lc, m=p.get('m_lc', 'sat'))
            for j in range(int(rg.integers(2, 5))): chau(k, rg.uniform(-u + .3, u - .3), y + .3, z + .08, rg, rg.uniform(.11, .16), int(rg.choice([0, 0, 1, 2])))
            if rg.random() < .35:  # dây phơi
                k.ong([(-u + .1, y + .25, z + 2.2), (0, y + .25, z + 2.13), (u - .1, y + .25, z + 2.2)], .008, 'day', 3); x = -u + .4
                while x < u - .6:
                    q, L = rg.uniform(.3, .5), rg.uniform(.45, .8); m = HANG[int(rg.integers(8))]
                    k.them([(x, y + .24, z + 2.17), (x + q / 2, y + .24, z + 2.15), (x + q, y + .24, z + 2.17), (x + q * .95, y + .19, z + 2.17 - L), (x + q / 2, y + .3, z + 2.15 - L), (x + .02, y + .2, z + 2.17 - L)], [(0, 1, 4, 5), (1, 2, 3, 4)], m); x += q + rg.uniform(.05, .3)
        elif kieu == 'sodoi':
            n = 2 if w < 5.2 else 3; ww = .55
            lo = [(a + w * (j + .5) / n - ww, a + w * (j + .5) / n + ww, z + .95, z + 2.55) for j in range(n)]
            tuong_lo(k, a, b, z, z1, lo, T)
            for o in lo:
                cua_so(k, *o, m=kh, duc=(.72,)); vien(k, *o)
                if p.get('o_van'): k.hop(o[0] - .15, o[1] + .15, -.45, 0, o[3] + .16, o[3] + .23, 'trang', .02)
                if p.get('chuong'):  # khung sắt chuồng cọp nhỏ
                    lan_can(k, [(o[0] - .05, 0), (o[0] - .05, -.32), (o[1] + .05, -.32), (o[1] + .05, 0)], o[2] - .02, 'sat', .75); k.hop(o[0] - .05, o[1] + .05, -.33, 0, o[2] - .05, o[2] - .02, 'sat')
                    chau(k, (o[0] + o[1]) / 2, -.17, o[2] - .02, rg, .11, int(rg.integers(2)))
        elif kieu == 'rong':
            o = (a + .45, b - .45, z + .85, z + 2.6); tuong_lo(k, a, b, z, z1, [o], T)
            cua_so(k, *o, canh=4 if w < 5 else 5, m=kh, duc=(.7,)); vien(k, *o, m=p.get('gio', 'trang'), r=.14, day=.12)
        elif kieu == 'vom':
            n = 2 if w < 5 else 3; ww = min(.55, w / n / 2 - .3); lo = [(a + w * (j + .5) / n - ww, a + w * (j + .5) / n + ww, z + .25, z + 2.65) for j in range(n)]
            tuong_lo(k, a, b, z, z1, lo, T)
            for o in lo:
                vom(k, *o[:2], o[3], ww, T); cua_so(k, *o, m=kh, be=False, duc=(.35, .76)); lan_can(k, [(o[0] - .06, 0), (o[0] - .06, -.22), (o[1] + .06, -.22), (o[1] + .06, 0)], z + .2, 'hoa', .85)
                k.hop(o[0] - .12, o[1] + .12, -.28, .15, z + .1, z + .22, 'trang', .02)
                for x in (o[0] - .11, o[1]): k.hop(x, x + .11, -.05, 0, z + .22, o[3] - ww, 'trang')
        elif kieu == 'lam':
            o = (a + .3, b - .3, z + .3, z1 - .25); tuong_lo(k, a, b, z, z1, [o], T, .35); cua_so(k, *o, y=.33, canh=3, m=kh, be=False, duc=(.3,))
            n = round((o[1] - o[0]) / .26)
            for j in range(n + 1): x = o[0] + (o[1] - o[0]) * j / n; k.hop(x - .03, x + .03, -.18, .1, o[2], o[3], p.get('lam', 'go'))
            for zz in (o[2], o[3]): k.hop(o[0] - .05, o[1] + .05, -.2, .1, zz - .05, zz + .05, p.get('lam', 'go'))
        elif kieu == 'bonggio':
            o1, o2 = (a + .35, -.15, z + .4, z1 - .4), (.15, b - .35, z + .9, z + 2.5); tuong_lo(k, a, b, z, z1, [o1, o2], T)
            cua_so(k, *o2, m=kh, duc=(.7,)); vien(k, *o2); k.tam((o1[0], .2, o1[2]), (o1[1], .2, o1[2]), (o1[1], .2, o1[3]), (o1[0], .2, o1[3]), m='den')
            nx = max(1, round((o1[1] - o1[0]) / .3)); nz = round((o1[3] - o1[2]) / .3); dx, dz = (o1[1] - o1[0]) / nx, (o1[3] - o1[2]) / nz
            for i_ in range(nx + 1): x = o1[0] + dx * i_; k.hop(x - .02, x + .02, .0, .15, o1[2], o1[3], 'trang')
            for j in range(nz + 1): zz = o1[2] + dz * j; k.hop(o1[0], o1[1], .0, .15, zz - .02, zz + .02, 'trang')
            for i_ in range(nx):
                for j in range(nz): k.xoay([(.075, .02), (.075, .13), (.05, .13), (.05, .02), (.075, .02)], 'trang', (o1[0] + dx * (i_ + .5), 0, o1[2] + dz * (j + .5)), 'y', 8); k.hop(o1[0] + dx * i_, o1[0] + dx * (i_ + 1), .06, .09, o1[2] + dz * (j + .5) - .012, o1[2] + dz * (j + .5) + .012, 'trang')
        elif kieu == 'loggia':
            o = (a + .25, b - .25, z + .08, z1 - .35); D = 1.3; tuong_lo(k, a, b, z, z1, [o], T, D, 'tuong_dam')
            q = K(); lo = [(-.2, 1.2, .0, 2.4), (-w / 2 + .5, -.6, .9, 2.4)]; tuong_lo(q, o[0], o[1], 0, o[3] - o[2], lo, 'trang'); cua_so(q, *lo[0], m=kh, be=False, duc=(.35, .8)); cua_so(q, *lo[1], canh=1 if w < 4.6 else 2, m=kh)
            k.ghep(q, doi(0, D, o[2])); lan_can(k, [(o[0], -.05), (o[1], -.05)], z + .1, lc, m=p.get('m_lc', 'sat')); k.hop(a + .2, b - .2, -.15, .1, z - .05, z + .1, 'trang', .02)
            for j in range(3): chau(k, rg.uniform(o[0] + .3, o[1] - .3), .25, z + .08, rg, rg.uniform(.12, .2), int(rg.choice([0, 1, 2])))
            k.cau((0, .6, o[3] - .08), (.14, .14, .06), 'den_am', 10, 6)
        elif kieu == 'kinh':
            o = (a + .2, b - .2, z + .15, z1 - .15); tuong_lo(k, a, b, z, z1, [o], T); cua_so(k, *o, canh=4, m='nhom', be=False, duc=(.28, .8))
        if rg.random() < p.get('dh', .5) and kieu not in ('lam', 'kinh', 'loggia'): dieu_hoa(k, (w / 2 - .75) * (1 if rg.random() < .5 else -1), z1 - .72 if kieu not in ('bancong', 'chop') else z1 - .68)
    return k


def nha(ten, w, tang, p, hat, goc=0):
    """Nhà ống hoàn chỉnh, mặt tiền nhìn -Y tại y=0, tâm x=0. goc=±1: thêm mặt bên cho nhà góc phố."""
    rg = np.random.default_rng(hat); hg, ht = 4.05, 3.3; H = hg + (tang - 1) * ht; a, b, D = -w / 2, w / 2, SAU
    k = mat_tien(w, tang, p, rg, hg, ht)
    for s, x in ((-1, a), (1, b)):
        if goc == s:
            q = mat_tien(D, tang, {**p, 'tret': 'cafe' if p['tret'] != 'cafe' else 'taphoa'}, rg, hg, ht, -s)
            k.ghep(q, doi(x, D / 2, 0, s * pi / 2)); continue
        k.tam((x, 0, 0), (x, D, 0), (x, D, H), (x, 0, H), m='tuong_ben')
        for i in range(1, tang):  # ô thoáng nhỏ bên hông
            if rg.random() < .5: y, z = rg.uniform(4, 9), hg + (i - 1) * ht + 1.3; k.hop(x - .03, x + .03, y, y + .7, z, z + .9, 'kinh')
    k.tam((a, D, 0), (b, D, 0), (b, D, H), (a, D, H), m='tuong_ben')
    k.tam((a, 0, H), (b, 0, H), (b, D, H), (a, D, H), m='ximang')
    # tường chắn mái + phào
    mai = p['mai']; k.hop(a - .0, b, -.22, .0, H - .16, H + .06, p.get('gio', 'trang'), .03)
    if mai == 'ngoi':
        e, hh = .5, 1.7; ym = D * .45
        for (y0, z0, y1, z1) in ((-e, H + .02, ym, H + hh), (D + .2, H + .02, ym, H + hh)):
            n = round(w / .28); V, F = [], []
            m_ = 9
            for i in range(m_ + 1):
                t = i / m_
                for j in range(n * 4 + 1): V.append((a - .1 + (w + .2) * j / (n * 4), y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + .055 * max(0, math.cos(2 * pi * j / 4)) + .05 * (1 - (i % 2))))
            for i in range(m_):
                for j in range(n * 4): c = i * (n * 4 + 1) + j; F.append((c, c + 1, c + n * 4 + 2, c + n * 4 + 1))
            k.them(V, F, 'ngoi')
        k.hop(a - .12, b + .12, ym - .12, ym + .12, H + hh - .02, H + hh + .14, 'ngoi', .05)
        for x in (a, b): k.tam((x, 0, H), (x, D, H), (x, ym, H + hh), m='tuong')
        k.hop(a - .1, b + .1, -e - .1, -e + .02, H - .05, H + .06, 'kem_thiec')
        return k, w
    hs = 1.
    k.hop(a, b, 0, .15, H, H + hs, 'tuong', .01); k.hop(a, a + .15, 0, D, H, H + hs, 'tuong_ben'); k.hop(b - .15, b, 0, D, H, H + hs, 'tuong_ben'); k.hop(a, b, D - .15, D, H, H + hs, 'tuong_ben')
    k.hop(a - .04, b + .04, -.08, .2, H + hs - .02, H + hs + .1, 'trang', .02)
    if mai == 'phao':  # trán tường cổ điển
        n = 14; z = H + hs + .08; r = w * .32
        pts = [(-r * math.cos(pi * i / n), z + .95 * math.sin(pi * i / n)) for i in range(n + 1)]
        for y in (-.02, .14): k.them([(x, y, zz) for x, zz in pts], [tuple(range(n + 1))], 'tuong')
        k.ong([(x, .06, zz) for x, zz in pts], .1, 'trang', 6)
        k.xoay([(.27, -.06), (.3, 0), (.24, .02), (.001, .03)], 'trang', (0, -.03, z + .42), 'y', 18)
        for x in (a + .2, b - .2): k.hop(x - .16, x + .16, -.08, .24, H + hs + .08, H + hs + .4, 'trang', .03); k.cau((x, .08, H + hs + .55), .17, 'trang', 12, 8)
    # tum
    if mai in ('tum', 'phao', 'gian'):
        y0 = 4.2 if mai != 'gian' else 6.; z = H; q = K()
        lo = [(-.2, .75, .05, 2.2), (-w / 2 + .5, -.6, 1., 2.1)]; tuong_lo(q, a + .15, b - .15, 0, 2.8, lo, 'tuong'); cua_so(q, *lo[0], canh=1, be=False, m='sat_xanh', duc=(.45,)); cua_so(q, *lo[1])
        k.ghep(q, doi(0, y0, z)); yb = 9.
        for x in (a + .15, b - .15): k.tam((x, y0, z), (x, yb, z), (x, yb, z + 2.8), (x, y0, z + 2.8), m='tuong_ben')
        k.tam((a + .15, yb, z), (b - .15, yb, z), (b - .15, yb, z + 2.8), (a + .15, yb, z + 2.8), m='tuong_ben')
        k.hop(a, b, y0 - .5, yb + .1, z + 2.8, z + 2.95, 'ximang', .02); bon_nuoc(k, w * .1, 6.8, z + 2.95, tang % 2 == 0)
        if tang % 3 == 0: k.ong([(a + .6, 5, z + 2.9), (a + .6, 5, z + 6.)], .025, 'kem_thiec', 5); [k.ong([(a + .6 - q_, 5, z + 5 + .25 * i), (a + .6 + q_, 5, z + 5 + .25 * i)], .012, 'kem_thiec', 3) for i, q_ in enumerate((.6, .5, .4, .3))]
    if mai == 'gian':
        for x in (a + .3, 0, b - .3):
            for y in (.4, 4.6): k.hop(x - .05, x + .05, y - .05, y + .05, H, H + 2.4, 'go')
            k.hop(x - .05, x + .05, .1, 5.2, H + 2.4, H + 2.52, 'go')
        for i in range(12): y = .2 + 4.8 * i / 11; k.hop(a + .1, b - .1, y - .03, y + .03, H + 2.52, H + 2.6, 'go')
        k.la((0, 1.2, H + 2.6), (w / 2 - .1, 1.5, .4), 420, 'la_cay', rg, .26); k.la((a + 1., .1, H + 2.), (.9, .3, .8), 190, 'hoa_giay', rg, .16)
    if mai == 'ton':
        n = 26; V = []
        for y, z in ((-.6, H + 2.5), (6.5, H + 3.1)):
            for i in range(n * 2 + 1): V.append((a - .1 + (w + .2) * i / (n * 2), y, z + (.04 if i % 4 < 2 else 0)))
        q = n * 2 + 1; k.them(V, [(i, i + 1, q + i + 1, q + i) for i in range(q - 1)], 'ton')
        for x in (a + .2, b - .2):
            for y, z in ((.1, 2.54), (6.2, 3.06)): k.ong([(x, y, H), (x, y, H + z)], .04, 'sat', 5)
        for y, z in ((.1, 2.5), (3.2, 2.76), (6.2, 3.02)): k.hop(a, b, y - .03, y + .03, H + z - .04, H + z + .02, 'sat')
        bon_nuoc(k, 0, 9., H, False); lan_can(k, [(a + .1, -.0), (b - .1, -.0)], H + hs + .1, 'sat', .5)
    for i in range(4): chau(k, rg.uniform(a + .5, b - .5), .45, H if mai == 'ton' else H + .02, rg, rg.uniform(.2, .32), int(rg.integers(3)))
    return k, w


MAU_NHA = {  # tên: (rộng, tầng, thông số)
    'A': (4.4, 4, dict(tret='pho', tang=['bancong', 'chop', 'bancong'], mai='tum', lc='sat', khung='go')),
    'B': (5.0, 3, dict(tret='cafe', tang=['chop', 'vom'], mai='ngoi', lc='hoa', khung='go')),
    'C': (4.2, 5, dict(tret='taphoa', tang=['loggia', 'bancong', 'rong', 'bancong'], mai='gian', lc='sat', m_lc='sat_xanh')),
    'D': (5.4, 4, dict(tret='suaxe', tang=['rong', 'sodoi', 'bonggio'], mai='ton', gio='da', chuong=1, khung='nhom')),
    'E': (4.6, 6, dict(tret='dong', tang=['lam', 'loggia', 'lam', 'bancong', 'kinh'], mai='tum', lc='kinh', khung='nhom', gio='da')),
    'F': (5.6, 4, dict(tret='cafe', tang=['vom', 'bancong', 'vom'], mai='phao', lc='tien', khung='go', dh=.2)),
    'G': (4.0, 5, dict(tret='nha', tang=['bancong', 'bonggio', 'bancong', 'sodoi'], mai='tum', lc='hoa', chuong=1)),
    'H': (5.2, 5, dict(tret='taphoa', tang=['kinh', 'rong', 'loggia', 'rong'], mai='gian', lc='dac', khung='nhom', gio='nhom')),
    'I': (4.8, 3, dict(tret='pho', tang=['sodoi', 'loggia'], mai='ton', o_van=1, khung='go', lc='sat')),
    'J': (5.8, 6, dict(tret='dong', tang=['bancong', 'vom', 'bancong', 'vom', 'bancong'], mai='phao', lc='tien', dh=.15)),
    'L': (4.4, 3, dict(tret='suaxe', tang=['chop', 'chop'], mai='ngoi', lc='tien', khung='go')),
    'M': (4.0, 6, dict(tret='nha', tang=['loggia', 'lam', 'bancong', 'lam', 'loggia'], mai='gian', lc='kinh', khung='nhom', lam='trang')),
    'N': (5.0, 4, dict(tret='dong', tang=['sodoi', 'rong', 'sodoi'], mai='tum', chuong=1, o_van=1, dh=.9)),
    'O': (4.6, 5, dict(tret='cafe', tang=['bancong', 'chop', 'loggia', 'sodoi'], mai='ton', lc='hoa', m_lc='sat_xanh', khung='go')),
}
MAU_TUONG = ['#e9b44c', '#e7c987', '#7fb8a4', '#6fa8c4', '#e08a6a', '#efe0c2', '#d99aa0', '#4f9a94', '#c9674a', '#b7c58a', '#f0c9a0', '#8ea7cf', '#d8d2c6', '#f2d36b']


# ───────────────────────── đồ phố ─────────────────────────
def ghe(k, x, y, z, m, h=.42):
    a, b = .15, .19
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        V = [(x + i * a * q, y + j * a * r, z + h) for q, r in ((1, 1), (.55, 1), (1, .55))] + [(x + i * b * q, y + j * b * r, z) for q, r in ((1, 1), (.62, 1), (1, .62))]
        k.them(V, [(0, 1, 4, 3), (0, 3, 5, 2)], m)
    k.hop(x - a - .012, x + a + .012, y - a - .012, y + a + .012, z + h - .05, z + h, m, .015)


def ban(k, x, y, z, m='inox', h=.62, w=.42):
    k.hop(x - w, x + w, y - w * .75, y + w * .75, z + h - .03, z + h, m, .01)
    for i in (-1, 1):
        for j in (-1, 1): k.ong([(x + i * w * .85, y + j * w * .6, z), (x + i * w * .8, y + j * w * .55, z + h - .03)], .014, 'nhom', 4)
    k.xoay([(.03, 0), (.09, .06), (.085, .06), (.02, .015)], 'nhua_trang', (x - .15, y, z + h), n=10)
    k.xoay([(.035, 0), (.03, .16), (.012, .2), (.012, .24)], 'do', (x + .14, y + .08, z + h), n=8); k.xoay([(.035, 0), (.04, .1), (.03, .1)], 'cam', (x + .05, y - .1, z + h), n=8)


def xe_may():
    """Xe tay ga chung chung, đầu hướng -Y, có chân chống."""
    k = K()
    for y in (-.62, .6):
        lop(k, 0, y, .25, 'x', .25); k.xoay([(.19, -.03), (.17, -.045), (.05, -.05), (.05, .05), (.17, .045), (.19, .03)], 'kem_thiec', (0, y, .25), 'x', 14)

    def tl(ds, m, n=14):  # loft theo y: (y, z, rx, rz)
        V, a = [], np.linspace(0, 2 * pi, n, endpoint=False)
        for y, z, rx, rz in ds:
            c, s_ = np.cos(a), np.sin(a); V.append(np.stack([rx * np.sign(c) * abs(c) ** .75, np.full(n, y), z + rz * np.sign(s_) * abs(s_) ** .75], 1))
        L = len(ds); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(L - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((L - 1) * n, L * n))]
        k.them(np.concatenate(V), F, m, True)
    tl([(-.02, .42, .1, .1), (.1, .5, .15, .17), (.35, .55, .17, .17), (.65, .62, .14, .13), (.86, .7, .06, .05)], 'mau_vt')
    tl([(.0, .72, .1, .04), (.12, .75, .15, .06), (.4, .77, .15, .055), (.68, .81, .12, .05), (.78, .82, .07, .03)], 'den')
    k.hop(-.17, .17, -.36, .06, .26, .33, 'den', .03); k.hop(-.13, .13, -.3, .5, .2, .28, 'nhom', .03)
    # yếm trước + đầu xe
    V, F, n = [], [], 7
    for z, y, w in ((.3, -.38, .15), (.5, -.44, .2), (.72, -.46, .21), (.9, -.43, .15), (1., -.4, .09)):
        for i in range(n): t = (i / (n - 1) - .5) * 2; V.append((t * w, y - .07 * (1 - t * t), z))
    for j in range(4):
        for i in range(n - 1): F.append((j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i))
    k.them(V, F, 'mau_vt', True); k.them(np.array(V) + (0, .05, 0), F, 'den', True)
    tl([(-.88, .5, .03, .015), (-.78, .54, .065, .03), (-.6, .55, .07, .035), (-.42, .5, .05, .03)], 'mau_vt', 10)
    tl([(-.56, 1., .06, .05), (-.5, 1.01, .13, .08), (-.4, 1.03, .13, .07), (-.32, 1.03, .06, .04)], 'mau_vt'); k.cau((0, -.545, 1.), (.075, .03, .05), 'pha', 12, 8)
    for s in (-1, 1):
        k.ong([(s * .05, -.62, .25), (s * .06, -.5, .6)], .022, 'kem_thiec', 6); k.ong([(s * .1, -.4, 1.05), (s * .24, -.36, 1.07), (s * .34, -.29, 1.04)], [.018, .018, .026], 'den', 6)
        k.ong([(s * .2, -.38, 1.08), (s * .24, -.36, 1.26)], .008, 'den', 4); k.cau((s * .26, -.36, 1.3), (.065, .015, .04), 'den', 10, 6); k.cau((s * .1, -.5, .8), (.035, .025, .02), 'cam', 8, 6)
        k.ong([(s * .12, .5, .78), (s * .11, .75, .86), (0, .86, .87)], .012, 'kem_thiec', 5)
    k.cau((0, .85, .66), (.07, .03, .03), 'do', 10, 6); k.hop(-.08, .08, .86, .87, .42, .54, 'nhua_trang'); k.ong([(.13, .2, .25), (.15, .5, .3), (.15, .85, .36)], [.025, .05, .05], 'nhom', 8)
    k.ong([(-.08, .12, .25), (-.2, .16, .0)], .013, 'nhom', 5); q = K(); q.ghep(k, Matrix.Rotation(-.09, 4, 'Y')); return q


def cay(hat, cao=7.5):
    rg = np.random.default_rng(hat); k = K()
    z = np.linspace(0, cao * .55, 7); x = np.cumsum(rg.normal(0, .07, 7)); y = np.cumsum(rg.normal(0, .07, 7)); x -= x[0]; y -= y[0]
    k.ong(np.stack([x, y, z], 1), np.linspace(.21, .13, 7) * [1.45, 1.05, 1, 1, 1, 1, 1], 'than_cay', 9)
    k.xoay([(.235, .25), (.225, .5), (.217, 1.05)], 'voi', n=9)  # quét vôi gốc
    dinh = np.array([x[-1], y[-1], z[-1]]); C = [dinh + (0, 0, cao * .3)]
    for i in range(8):
        a = 2 * pi * i / 8 + rg.uniform(-.3, .3); L = rg.uniform(1.4, 2.3); t0 = dinh - (0, 0, rg.uniform(0, .8)); e = t0 + (math.cos(a) * L, math.sin(a) * L, rg.uniform(.7, 2.)); mid = (t0 + e) / 2 + (0, 0, .3)
        k.ong([t0, mid, e], [.085, .055, .02], 'than_cay', 5); C.append(e)
    for c in C + [dinh + (rg.uniform(-.9, .9), rg.uniform(-.9, .9), rg.uniform(1., 2.4)) for _ in range(5)]:
        r = rg.uniform(.85, 1.35); k.la(c, (r * 1.15, r * 1.15, r * .8), 430, 'la_cay', rg, .3)
        k.la(c - (0, 0, .25), (r, r, r * .6), 140, 'la_dam', rg, .3)
    return k


def bon_cay():
    k = K(); a = .62
    for s in (-1, 1): k.hop(-a, a, s * a - .06, s * a + .06, -.02, .09, 'da', .015); k.hop(s * a - .06, s * a + .06, -a, a, -.02, .09, 'da', .015)
    k.hop(-a, a, -a, a, -.02, .03, 'dat'); k.la((0, 0, .05), (.5, .5, .16), 130, 'la_dam', np.random.default_rng(4), .17, True); return k


def cot_dien():
    k = K(); k.ong([(0, 0, 0), (0, 0, 9.2)], [.19, .12], 'be_tong', 10)
    for z in (7.2, 7.9, 8.6): k.hop(-.06, .06, -.9, .9, z, z + .09, 'sat'); [k.xoay([(.02, 0), (.05, .04), (.03, .09), (.05, .12), (.01, .17)], 'gom', (0, y, z + .09), n=8) for y in (-.8, -.45, .45, .8)]
    k.hop(.12, .5, -.28, .28, 4.6, 5.4, 'kem_thiec', .02); k.hop(.1, .38, -.2, .2, 3.2, 3.75, 'nhua_trang', .02); k.hop(-.42, -.14, -.22, .22, 4.4, 4.9, 'nhom', .02)
    rg = np.random.default_rng(3)
    for i in range(7):  # cuộn dây cáp treo
        r = rg.uniform(.22, .42); cz = rg.uniform(6.2, 6.9); t = np.linspace(0, 2 * pi, 17); x0 = rg.uniform(-.2, .2); k.ong([(x0 + rg.normal(0, .01), r * math.cos(q), cz + r * 1.15 * math.sin(q)) for q in t], .013, 'day', 4, False)
    for i in range(6): a = 2 * pi * i / 6; k.ong([(.17 * math.cos(a), .17 * math.sin(a), 0), (.18 * math.cos(a), .18 * math.sin(a), 3.), (.15 * math.cos(a), .15 * math.sin(a), 7.)], .012, 'day', 4)
    chu(k, 'Nº 25', 'do', .14, 0, -.2, 2.2, .01); k.hop(-.24, .24, -.195, -.16, 2.05, 2.35, 'trang'); return k


def cot_den():
    """Đèn đường, cần vươn về +X."""
    k = K(); k.xoay([(.2, 0), (.2, .1), (.13, .2), (.12, .9), (.09, 1.), (.075, 1.05)], 'sat_xanh', n=12); k.ong([(0, 0, 1.), (0, 0, 7.8)], [.075, .05], 'sat_xanh', 10)
    k.ong([(0, 0, 7.6), (.25, 0, 8.25), (.9, 0, 8.6), (1.7, 0, 8.65)], [.05, .042, .038, .035], 'sat_xanh', 8); k.xoay([(.06, 7.45), (.1, 7.55), (.06, 7.65)], 'chu_vang', n=10)
    k.hop(1.5, 2.3, -.14, .14, 8.56, 8.7, 'sat_xanh', .04); k.hop(1.6, 2.22, -.1, .1, 8.53, 8.565, 'den_am')
    # giỏ hoa
    for s in (-1, 1): k.ong([(0, 0, 4.4), (0, s * .5, 4.5)], .015, 'sat', 5); k.xoay([(.001, 0), (.18, .08), (.24, .24)], 'dat', (0, s * .55, 4.1), n=10); k.la((0, s * .55, 4.36), (.36, .36, .28), 70, 'la_dam', np.random.default_rng(8), .16); k.la((0, s * .55, 4.38), (.38, .38, .3), 80, 'hoa_giay', np.random.default_rng(9), .11)
    return k


def den_giao_thong(bat=0):
    """Cột đèn tín hiệu, mặt đèn nhìn -Y, cần vươn +X cao 6 m (xe 3,7 m qua lọt)."""
    k = K(); k.xoay([(.2, 0), (.2, .12), (.1, .25), (.08, 6.5), (.001, 6.55)], 'kem_thiec', n=12); k.ong([(0, 0, 6.05), (1.5, 0, 6.3), (4.2, 0, 6.35)], [.065, .055, .04], 'kem_thiec', 8)

    def hop_den(x, z, bat):
        k.hop(x - .17, x + .17, -.14, .14, z, z + 1.05, 'den', .04)
        k.hop(x - .27, x + .27, .1, .12, z - .1, z + 1.15, 'den')
        for i, (m, t) in enumerate((('den_xanh', 0), ('vang', 1), ('den_do', 2))):
            zz = z + .19 + .33 * i; k.xoay([(.12, -.01), (.07, -.035), (.001, -.045)], m if bat == i else 'tat', (x, -.14, zz), 'y', 14)
            n = 8; V = [(x - .135 * math.cos(pi * j / n), y, zz + .135 * math.sin(pi * j / n)) for y in (-.14, -.32) for j in range(n + 1)]; k.them(V, [(j, j + 1, j + n + 2, j + n + 1) for j in range(n)], 'den')
    hop_den(0.0, 2.6, bat); hop_den(3.6, 5.6, bat)
    k.hop(1.4, 2.9, -.05, -.02, 6.0, 6.55, 'xanh', .01); chu(k, 'PHỐ CHỢ', 'chu_trang', .2, 2.15, -.06, 6.27, .01); return k


def thung_rac():
    k = K(); k.hop(-.26, .26, -.3, .3, .12, .85, 'la', .05); k.hop(-.29, .29, -.34, .34, .85, .93, 'la', .03); k.hop(-.2, .2, .3, .37, .85, .89, 'den')
    for s in (-1, 1): lop(k, s * .25, .24, .1, 'x', .1)
    k.hop(-.12, .12, -.31, -.3, .4, .62, 'nhua_trang'); return k


def cum(loai, hat):
    """Cụm đồ trước cửa hàng, gốc tại mép nhà, nhô về -Y."""
    rg = np.random.default_rng(hat); k = K()
    if loai == 'pho':
        for i, x in enumerate((-1.1, .75)):
            ban(k, x, -1.15, 0, 'inox')
            for a, b in ((-.62, 0), (.62, .05), (.05, -.62), (-.1, .58)): ghe(k, x + a + rg.uniform(-.06, .06), -1.15 + b, 0, ('do', 'xanh')[i])
        for i in range(5): ghe(k, 1.85, -.4, .09 * i, 'do')
    elif loai == 'cafe':
        for x in (-1.3, .5):
            k.xoay([(.19, 0), (.19, .02), (.03, .05), (.03, .5), (.3, .5), (.3, .54), (.001, .54)], 'go', (x, -.95, 0), n=16)
            for a in (-.55, .55): ghe(k, x + a, -.95 + rg.uniform(-.1, .1), 0, 'vang' if x < 0 else 'ngoc', .36)
            k.xoay([(.03, 0), (.035, .11), (.03, .11), (.025, .02)], 'go', (x + .08, -.95, .54), n=8)
        chau(k, -2., -.45, 0, rg, .26, 2); chau(k, 2., -.5, 0, rg, .24, 0)
        for y, r in ((-1.55, -.13), (-1.33, .13)): k.ghep(_bang_a(), Matrix.Translation((1.75, y, 0)) @ Matrix.Rotation(r, 4, 'X') @ (Matrix.Rotation(pi if r > 0 else 0, 4, 'Z')))
    elif loai == 'taphoa':
        for i in range(4):
            x = -1.5 + i * .62; k.hop(x - .28, x + .28, -1.05, -.35, .0, .3, 'go', .01)
            for j in range(4):  # giá gỗ nghiêng chứa hoa quả
                pass
            m = ('cam', 'do', 'vang', 'la')[i]
            k.them([(x - .28, -1.1, .3), (x + .28, -1.1, .3), (x + .28, -.35, .62), (x - .28, -.35, .62)], [(0, 1, 2, 3)], 'dat')
            for a in range(4):
                for b in range(6): k.cau((x - .21 + .14 * a + rg.uniform(-.015, .015), -1.03 + .13 * b, .36 + .0555 * b + rg.uniform(0, .02)), .066, m, 8, 6)
            for s in (-.29, .27): k.them([(x + s, -1.12, 0), (x + s, -.35, 0), (x + s, -.35, .68), (x + s, -1.12, .4)], [(0, 1, 2, 3)], 'go')
        for i in range(3): k.hop(1.3, 1.75, -.75, -.4, .28 * i, .28 * i + .26, ('do', 'xanh', 'vang')[i], .02)
    elif loai == 'suaxe':
        for i in range(5): lop(k, -1.7 + rg.uniform(-.03, .03), -.8 + rg.uniform(-.03, .03), .06 + .115 * i)
        k.xoay([(.001, -.42), (.12, -.38), (.17, -.3), (.17, .3), (.12, .38), (.001, .42)], 'do', (-.7, -.6, .4), 'x', 14); k.hop(-.85, -.5, -.72, -.48, .56, .78, 'nhom', .03)
        for x in (-.95, -.45): lop(k, x, -.6, .1, 'x', .1)
        k.hop(.9, 1.4, -1.25, -.95, 0, .28, 'do', .03); k.ong([(1., -1.1, .28), (1., -1.1, .36), (1.3, -1.1, .36), (1.3, -1.1, .28)], .012, 'inox', 4); ghe(k, .55, -1.2, 0, 'xanh', .28)
    else:
        for i in range(4): chau(k, -1.8 + i * .5 + rg.uniform(-.08, .08), -.35, 0, rg, rg.uniform(.16, .27), int(rg.integers(3)))
        chau(k, 1.9, -.4, 0, rg, .3, 1)
    return k


def _bang_a():
    k = K(); k.hop(-.27, .27, -.015, .015, .05, .95, 'go', .01); k.hop(-.22, .22, -.022, .0, .15, .9, 'den'); chu(k, 'CÀ PHÊ', 'chu_trang', .1, 0, -.026, .75, .006); chu(k, '25K', 'chu_vang', .16, 0, -.026, .48, .006); return k


def bat_che():
    """Mái hiên bạt sọc, rộng 4 m, nhô 1,5 m."""
    k = K(); n = 10; w = 4.; y1, z0, z1 = -1.5, 3.12, 2.62
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n; m = 'bat' if i % 2 == 0 else 'trang'
        k.tam((x0, -.02, z0), (x1, -.02, z0), (x1, y1, z1), (x0, y1, z1), m=m)
        q = [(x0 + (x1 - x0) * j / 6, y1, z1 - .2 - .07 * math.sin(pi * j / 6)) for j in range(7)]; k.them([(x0, y1, z1), *q, (x1, y1, z1)], [tuple(range(9))], m)
    for s in (-1, 1): k.ong([(s * w / 2, 0, z0 - .5), (s * w / 2, y1, z1 - .02)], .016, 'sat', 5); k.ong([(s * w / 2, 0, z0), (s * w / 2, y1, z1)], .016, 'sat', 5)
    k.ong([(-w / 2, y1, z1), (w / 2, y1, z1)], .018, 'sat', 5); return k


BANG = {  # loại hàng: [(chữ, dòng nhỏ, màu nền, màu chữ)]
    'pho': [('PHỞ BÒ', 'GIA TRUYỀN', '#b3231c', 'chu_vang'), ('BÚN CHẢ', 'NEM RÁN', '#0f6b4f', 'chu_trang'), ('BÁNH MÌ', 'NÓNG GIÒN', '#f0b323', 'chu_do'), ('CƠM TẤM', 'SƯỜN BÌ CHẢ', '#d4601e', 'chu_trang')],
    'cafe': [('CÀ PHÊ', 'TRỨNG • SỮA ĐÁ', '#4a2d1c', 'chu_vang'), ('TRÀ SỮA', 'TRÂN CHÂU', '#d9688f', 'chu_trang'), ('CHÈ BỐN MÙA', 'KEM • SINH TỐ', '#1f8a83', 'chu_trang')],
    'taphoa': [('TẠP HÓA', 'BÁNH KẸO • NƯỚC NGỌT', '#1d5fa3', 'chu_vang'), ('HOA QUẢ SẠCH', 'TƯƠI MỖI NGÀY', '#2f8b3a', 'chu_trang')],
    'suaxe': [('SỬA XE', 'THAY LỐP • RỬA XE', '#c62a20', 'chu_trang'), ('RỬA XE', 'BƠM VÁ', '#176a9c', 'chu_vang')],
    'dong': [('MAY ĐO', 'ÁO DÀI', '#7b2f58', 'chu_vang'), ('HIỆU SÁCH', 'VĂN PHÒNG PHẨM', '#24598a', 'chu_trang'), ('CẮT TÓC', 'NAM NỮ', '#20333f', 'chu_vang'), ('NHÀ THUỐC', 'MỞ CỬA 7H - 22H', '#1b8a55', 'chu_trang')],
}
BANG_DOC = [('PHỞ', '#b3231c', 'chu_vang'), ('CÀ\nPHÊ', '#4a2d1c', 'chu_vang'), ('BÚN\nBÒ', '#d4601e', 'chu_trang'), ('NHÀ\nNGHỈ', '#2b4d9a', 'chu_trang'), ('GIÀY\nDÉP', '#1f8a83', 'chu_trang'), ('ĐIỆN\nNƯỚC', '#f0b323', 'chu_do')]


def bang_hieu(t, nho, mc):
    k = K(); w, h = 4., .84; k.hop(-w / 2, w / 2, -.22, -.02, 0, h, 'bang', .02)
    for z in (0, h): k.hop(-w / 2 - .03, w / 2 + .03, -.25, 0, z - .025, z + .025, 'kem_thiec')
    chu(k, t, mc, .5, 0, -.235, h * .59, .05, rong_max=3.6); chu(k, nho, 'chu_trang' if mc != 'chu_do' else 'chu_do', .13, 0, -.23, .13, .02, rong_max=3.4)
    for x in (-1.5, 0, 1.5): k.ong([(x, -.2, h), (x, -.45, h + .16), (x, -.62, h + .1)], .013, 'sat', 4); k.xoay([(.03, .08), (.085, 0), (.075, 0), (.02, .06)], 'sat', (x, -.63, h + .0), n=10); k.cau((x, -.63, h + .02), .045, 'den_am', 8, 6)
    return k


def bang_doc(t, mc):
    """Biển vẫy vuông góc mặt nhà, hai mặt; nằm trong mặt phẳng YZ, nhô -Y."""
    k = K(); h = 1.5; q = K(); q.hop(-.5, .5, -.08, .08, 0, h, 'bang', .03)
    for s in (0, 1):
        a = K(); chu(a, t, mc, 1.15, 0, -.095, h / 2, .03, rong_max=.84, vuong=True); q.ghep(a, Matrix.Rotation(pi * s, 4, 'Z'))
    for x in (-.52, .52): q.hop(x - .02, x + .02, -.095, .095, 0, h, 'kem_thiec')
    k.ghep(q, doi(0, -.75, 0, pi / 2))
    for z in (.25, h - .25): k.hop(-.02, .02, -.25, .02, z - .02, z + .02, 'sat')
    return k


def co():
    """Cờ đỏ sao vàng trên cán nghiêng."""
    k = K(); k.ong([(0, 0, 0), (0, -1.25, 1.0)], .016, 'go', 5); a = Vector((0, -.35, .28)); d = Vector((0, -.78, .625)).normalized(); V, F = [], []; n, m = 10, 7
    for i in range(n + 1):
        for j in range(m + 1): u, v = i / n, j / m; p = a + d * (1.0 * v); V.append((.06 * math.sin(u * 7 + v * 2) * u, p.y - .05 * u, p.z - 1.15 * u * .85))
    F = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]; k.them(V, F, 'do', True)
    for s in (-1, 1):
        c = a + d * .5 + Vector((s * .045 + .02, -.02, -.5)); q = [(c.x, c.y + (.24 if i % 2 == 0 else .092) * math.sin(pi * i / 5), c.z + (.24 if i % 2 == 0 else .092) * math.cos(pi * i / 5)) for i in range(10)]; k.them([tuple(c), *q], [(0, i + 1, (i + 1) % 10 + 1) for i in range(10)], 'vang')
    return k


def thap(hat, w, d, h, m):
    """Toà kính: khối kính + gờ sàn + nẹp đứng, đỉnh giật cấp."""
    rg = np.random.default_rng(hat); k = K(); z = 0.; W, D = w, d
    for i, f in enumerate((.12, .62, .26)):
        z1 = z + h * f
        if i == 0: a, b = W / 2 + 2, D / 2 + 2
        else: a, b = W / 2 * (1 - .14 * (i - 1)), D / 2 * (1 - .14 * (i - 1))
        k.hop(-a, a, -b, b, z, z1, m)
        for j in range(1, int((z1 - z) / 3.6) + 1): q = z + 3.6 * j; k.hop(-a - .12, a + .12, -b - .12, b + .12, q - .22, q + .12, 'trang' if hat % 2 else 'nhom')
        nx = int(2 * a / (3. if hat % 3 else 4.5))
        for j in range(nx + 1):
            x = -a + 2 * a * j / nx
            for y in (-b, b): k.hop(x - .13, x + .13, y - .28, y + .28, z, z1, 'trang')
        ny = int(2 * b / 3.)
        for j in range(ny + 1):
            y = -b + 2 * b * j / ny
            for x in (-a, a): k.hop(x - .28, x + .28, y - .13, y + .13, z, z1, 'trang')
        k.hop(-a - .3, a + .3, -b - .3, b + .3, z1 - .2, z1 + 1.1, 'trang', .1); z = z1
    k.hop(-a * .5, a * .5, -b * .5, b * .5, z, z + 5, 'da'); k.ong([(0, 0, z), (0, 0, z + 18)], [.35, .06], 'kem_thiec', 6); return k


def khoi_nha(hat):
    """Dãy nhà nền phía sau (ít chi tiết), dài 24 m, hai mặt."""
    rg = np.random.default_rng(hat); k = K(); x = -12.
    while x < 11.9:
        w = rg.uniform(4, 6.5); w = 12 - x if x + w > 9 else w; h = 4 + 3.3 * rg.integers(1, 6); m = ('tuong', 'tuong_ben', 'kem', 'trang', 'tuong_dam')[int(rg.integers(5))]
        k.hop(x, x + w, -6, 6, 0, h, m); k.hop(x - .05, x + w + .05, -6.3, 6.3, h - .15, h + .1, 'trang')
        for z in np.arange(4.4, h - 1.5, 3.3):
            for s in (-1, 1):
                n = 2 if w < 5 else 3
                for i in range(n): c = x + w * (i + .5) / n; k.hop(c - .55, c + .55, s * 6 - .03, s * 6 + .03, z + .7, z + 2.2, 'kinh'); k.hop(c - .65, c + .65, s * 6 - .1, s * 6 + .1, z + .6, z + .7, 'trang')
                if rg.random() < .5: k.hop(x + .3, x + w - .3, s * 6, s * 6.9, z - .15, z, 'trang'); k.hop(x + .3, x + w - .3, s * 6.85, s * 6.9, z, z + .9, 'sat')
        q = rg.random(); c = x + w / 2
        if q < .4: k.hop(x + .3, x + w - .3, -2, 3, h, h + 2.7, m); bon_nuoc(k, c, 0, h + 2.7)
        elif q < .75: k.them([(x - .1, -6.4, h + .3), (x + w + .1, -6.4, h + .3), (x + w + .1, 6.4, h + 1.6), (x - .1, 6.4, h + 1.6)], [(0, 1, 2, 3)], ('ton', 'ngoi')[int(rg.integers(2))]); k.hop(x, x + w, -5.9, 5.9, h, h + .35, m); k.them([(x, 6, h), (x + w, 6, h), (x + w, 6, h + 1.5), (x, 6, h + 1.5)], [(0, 1, 2, 3)], m)
        else: k.hop(x, x + w, -6, -5.85, h, h + .9, m); bon_nuoc(k, c, 3, h, False)
        x += w
    return k


# ───────────────────────── mặt đất ─────────────────────────
def dai(ten, hang, m, col, uv):
    """Lưới dải: hang[i][j] điểm; uv[i][j]."""
    a, b = len(hang), len(hang[0]); me = bpy.data.meshes.new('PHO_' + ten)
    me.from_pydata([tuple(p) for h in hang for p in h], [], [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)])
    me.materials.append(VL[m]); _uv(me, [q for h in uv for q in h]); me.update(); return vat_the('PHO_' + ten, me, col)


def _uv(me, uv):
    l = me.uv_layers.new(name='UV'); i = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', i); l.data.foreach_set('uv', np.asarray(uv, 'f')[i].ravel())


def mat_dat(col):
    ss = np.arange(S0 - 16, S1 + 17, 2.)
    dai('MatDuong', [[P(s, t) for t in (-RONG, 0, RONG)] for s in ss], 'duong', col, [[(t, s) for t in (-RONG, 0, RONG)] for s in ss])
    for g in (-1, 1):
        xs = np.linspace(RONG, X1 + 2, 12); dai(f'DuongPhu{g}', [[(g * x, y, 0) for y in (-PHU, 0, PHU)] for x in xs], 'duong_phu', col, [[(y, g * x) for y in (-PHU, 0, PHU)] for x in xs])
        for sy in (-1, 1): q = [[(g * x, sy * y, -.004) for x in (5.9, 9.2)] for y in (4.9, 8.2)]; dai(f'GocNhua{g}{sy}', q, 'nga_tu', col, [[(p[0] * .3, p[1]) for p in h] for h in q])
    # vạch sang đường, vạch dừng
    k = K(); z = .004
    def o(x0, x1, y0, y1): k.tam((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), m='son')
    for g in (-1, 1):
        for i in range(12): x = -5.5 + i * 1.; o(x - .24, x + .24, g * 8.8, g * 11.8)
        for i in range(10): y = -4.5 + i * 1.; o(g * 9.4, g * 12.2, y - .24, y + .24)
    o(-5.7, -.15, 12.9, 13.3); o(.15, 5.7, -13.3, -12.9); o(12.9, 13.3, .15, 4.7); o(-13.3, -12.9, -4.7, -.15)
    # mũi tên đi thẳng
    for x, y, g in ((-1.6, 17.5, -1), (-4.5, 17.5, -1), (1.6, -17.5, 1), (4.5, -17.5, 1)): o(x - .08, x + .08, y - 1.2, y + .8); k.tam((x - .32, y + g * .8, z), (x + .32, y + g * .8, z), (x, y + g * 1.9, z), m='son')
    vat_the('PHO_VachSon', k.luoi('VachSon'), col)
    # vỉa hè + bó vỉa từng góc phần tư
    for g in (-1, 1):
        for sy in (1, -1):
            sm = np.append(np.arange(S0 - 14, S_NGA_TU - 8, 2.), S_NGA_TU - 8) if sy > 0 else np.append(np.arange(S1 + 14, S_NGA_TU + 8, -2.), S_NGA_TU + 8)
            dai(f'Via{g}{sy}', [[P(s, g * t, CAO_VIA) for t in (RONG + .2, VIA + .3)] for s in sm], 'via', col, [[(t, s) for t in (RONG + .2, VIA + .3)] for s in sm])
            xs = np.linspace(VIA, X1 + 2, 10); dai(f'ViaPhu{g}{sy}', [[(g * x, sy * y, CAO_VIA) for y in (PHU + .2, VIA_PHU + .3)] for x in xs], 'via', col, [[(y, g * x) for y in (PHU + .2, VIA_PHU + .3)] for x in xs])
            fi = np.linspace(0, pi / 2, 13); cung = [(g * (9 - 2.8 * math.cos(a)), sy * (8 - 2.8 * math.sin(a)), CAO_VIA) for a in fi]
            me = bpy.data.meshes.new('PHO_Goc'); V = cung + [(g * VIA, sy * (PHU + .2), CAO_VIA), (g * VIA, sy * 8, CAO_VIA)]; me.from_pydata(V, [], [tuple(range(len(V)))]); me.materials.append(VL['via']); _uv(me, [(abs(p[0]), S_NGA_TU - p[1]) for p in V]); vat_the('PHO_GocVia', me, col)
            duong_vien = [(P(s, g * RONG), g * Nn(s)) for s in sm] + [(Vector((g * (9 - 3 * math.cos(a)), sy * (8 - 3 * math.sin(a)), 0)), Vector((g * math.cos(a), sy * math.sin(a), 0))) for a in fi[1:]] + [(Vector((g * x, sy * PHU, 0)), Vector((0, sy, 0))) for x in np.linspace(9.5, X1 + 2, 31)]
            tiet = ((0, -.03), (.0, .13), (.025, .16), (.24, .16), (.25, .14)); L, hang, uv, tr = 0., [], [], None
            for p, n in duong_vien:
                L += (p - tr).length if tr else 0; tr = p; hang.append([p + n * a + Vector((0, 0, b)) for a, b in tiet]); uv.append([(a + b, L) for a, b in tiet])
            dai(f'BoVia{g}{sy}', hang, 'bo_via', col, uv)
    # vỉa trước dãy nhà bịt cuối phố
    k = K()
    for g in (-1, 1): k.hop(g * (X1 - 2.5), g * (X1 + 2), -PHU - .4, PHU + .4, -.03, CAO_VIA, 'be_tong', .03)
    vat_the('PHO_ViaCuoi', k.luoi('ViaCuoi'), col)
    for s, g in ((S0, 1), (S1, -1)): k = K(); k.hop(-RONG - .4, RONG + .4, -3 if g < 0 else -3, 3, -.03, CAO_VIA, 'be_tong', .03); p, h = duong(s); vat_the('PHO_ViaCuoi2', k.luoi('ViaCuoi2'), col, vi_tri=p, xoay=(0, 0, h))
    k = K(); k.tam((-1600, -1600, -.06), (1600, -1600, -.06), (1600, 1600, -.06), (-1600, 1600, -.06), m='ximang'); vat_the('PHO_Nen', k.luoi('Nen'), col)
    # nắp cống + ghi thu nước
    k = K(); k.xoay([(.36, .0), (.36, .007), (.33, .007), (.33, .004), (.001, .004)], 'nhom', n=24); [k.hop(-.22, .22, q - .02, q + .02, .004, .009, 'sat') for q in np.linspace(-.2, .2, 5)]; nap = k.luoi('NapCong')
    k = K(); k.hop(-.2, .2, -.4, .4, 0, .006, 'den'); [k.hop(-.2, .2, q - .02, q + .02, .004, .014, 'nhom') for q in np.linspace(-.38, .38, 9)]; ghi = k.luoi('GhiNuoc')
    for i, s in enumerate(range(-10, 246, 23)):
        if abs(s - S_NGA_TU) > 9: vat_the('PHO_NapCong', nap, col, vi_tri=P(s, (1.9, -2.4, 3.6)[i % 3]))
        if abs(s + 7 - S_NGA_TU) > 14: [vat_the('PHO_Ghi', ghi, col, vi_tri=P(s + 7, g * 5.75), xoay=(0, 0, duong(s + 7)[1])) for g in (-1, 1)]


# ───────────────────────── trời + nắng ─────────────────────────
def troi(col):
    w = bpy.data.worlds.new('PHO_Troi'); bpy.context.scene.world = w
    if not w.node_tree: w.use_nodes = True
    k = Nut(w); k.n.clear(); bg, ra = k.n.new('ShaderNodeBackground'), k.n.new('ShaderNodeOutputWorld'); k.l.new(bg.outputs[0], ra.inputs[0])
    H = hex_; v = k.toa_do('Generated'); x = k.xyz(v); z = k.m('MAXIMUM', x[2], 0.)
    c = k.tron(k.mr(z, 0., .22), (1.0, .76, .56), (.42, .64, .95)); c = k.tron(k.mr(z, .18, .8), c, (.12, .33, .80))
    # quầng nắng
    e, a = math.radians(CAO_NANG), math.radians(HUONG_NANG); sd = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    dp = k.n.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; k.noi(v, dp.inputs[0]); dp.inputs[1].default_value = sd; dt = k.m('MAXIMUM', dp.outputs['Value'], 0.)
    c = k.tron(k.m('MULTIPLY', k.m('POWER', dt, 7.), .6), c, (1.5, 1.0, .58)); c = k.tron(k.m('POWER', dt, 160.), c, (4., 3., 1.9))
    # mây: chiếu lên mặt phẳng
    q = k.m('ADD', z, .14); uv = k.vec(k.m('DIVIDE', x[0], q), k.m('DIVIDE', x[1], q)); n = k.nhieu(uv, .75, 7, .56); n2 = k.nhieu(k.nhan_v(uv, (1.04, 1.06, 1.)), .75, 4, .5)
    d = k.m('MULTIPLY', k.mr(n, .52, .66), k.mr(z, .02, .14)); mc = k.tron(k.mr(k.m('SUBTRACT', n, n2), -.05, .06), (1.25, 1.02, .84), (.78, .70, .76))
    c = k.tron(k.m('MULTIPLY', d, .85), c, mc); k.noi(c, bg.inputs[0]); bg.inputs[1].default_value = 1.9
    mat_troi(CAO_NANG, HUONG_NANG, 10.5, (1., .80, .55), .8, col)


CAO_NANG, HUONG_NANG = 33, 24


# ───────────────────────── ráp cảnh ─────────────────────────
def dung(col):
    R.seed(7); FONT.clear(); lap_vat_lieu(); mat_dat(col); troi(col)
    c = bpy.data.curves.new('DUONG', 'CURVE'); c.dimensions = '3D'; sp = c.splines.new('POLY'); ss = np.arange(0, 221, 1.); sp.points.add(len(ss) - 1)
    for p, s in zip(sp.points, ss): p.co = (*duong(s)[0], 1)
    vat_the('DUONG', c, col).hide_render = True
    dat_n = [0]

    def dat(me, p, h=0., mau=None, tl=(1, 1, 1), ten=None):
        o = vat_the(ten or me.name, me, col, vi_tri=p, xoay=(0, 0, h), ti_le=tl)
        if mau: o.color = (*hex_(mau), 1)
        dat_n[0] += 1; return o

    # kho lưới dùng chung
    nha_, loai = {}, {}
    for i, (t, (w, n, p)) in enumerate(MAU_NHA.items()): k, _ = nha(t, w, n, p, 100 + i); nha_[t] = (k.luoi('Nha' + t), w); loai[t] = p['tret']
    goc_ = {}
    for i, (t, g, n, p) in enumerate((('G1', 1, 4, dict(tret='taphoa', tang=['bancong', 'vom', 'bancong'], mai='phao', lc='hoa', khung='go', dh=.1)), ('G2', -1, 5, dict(tret='pho', tang=['rong', 'loggia', 'rong', 'bancong'], mai='gian', lc='kinh', khung='nhom')),
                                       ('G3', 1, 5, dict(tret='cafe', tang=['loggia', 'sodoi', 'bancong', 'rong'], mai='tum', lc='sat', m_lc='sat_xanh', chuong=1)), ('G4', -1, 4, dict(tret='pho', tang=['chop', 'vom', 'chop'], mai='phao', lc='tien', khung='go', dh=0)))):
        k, w = nha(t, 6.4, n, p, 300 + i, g); goc_[t] = (k.luoi('Nha' + t), w); loai[t] = p['tret']
    bh = {t: [(bang_hieu(*q[:2], q[3]).luoi('Bang'), q[2]) for q in ds] for t, ds in BANG.items()}; bd = [(bang_doc(t, m).luoi('BangDoc'), c_) for t, c_, m in BANG_DOC]
    bat = bat_che().luoi('Bat'); xe = xe_may().luoi('XeMay'); cum_ = {t: [cum(t, 40 + i).luoi('Cum' + t) for i in range(2)] for t in ('pho', 'cafe', 'taphoa', 'suaxe', 'khac')}
    cay_ = [cay(i, 7.2 + .5 * i).luoi('Cay') for i in range(4)]; bon = bon_cay().luoi('BonCay'); cd, dd, gt, rac, co_ = cot_dien().luoi('CotDien'), cot_den().luoi('CotDen'), den_giao_thong().luoi('DenGT'), thung_rac().luoi('Rac'), co().luoi('Co')
    dem = {t: R.randrange(4) for t in bh}; truoc = [None, None, None]; mau_truoc = [None, None]
    MAU_XE = ['#c5281f', '#2f6fae', '#e8e4da', '#24282c', '#3fa08f', '#e9a52c']

    def mot_nha(me, w, t, a, b, ngoai, do=True, bang=True):
        """Nhà có mặt tiền đi từ a tới b; ngoai = hướng nhìn ra đường."""
        d = b - a; L = d.length; f = Vector((d.y, -d.x, 0)).normalized()
        if f.dot(ngoai) < 0: f = -f
        h = huong_mat(f); c_ = (a + b) / 2; c_.z = CAO_VIA; tl = L / w
        m = R.choice([q for q in MAU_TUONG if q not in mau_truoc]); mau_truoc[:] = [mau_truoc[1], m]
        dat(me, c_, h, m, (tl, 1, 1)); ngang = Vector((math.cos(h), math.sin(h), 0)); lo = loai[t]
        tren = lambda x, y, z: c_ + ngang * x - f * y + Vector((0, 0, z))
        if not bang: return
        if lo in bh:
            dem[lo] += 1; me_, m_ = bh[lo][dem[lo] % len(bh[lo])]; r = min((L - .3) / 4., 1.22); dat(me_, tren(0, 0, 3.14), h, m_, (r, 1, 1))
            if lo in ('pho', 'cafe', 'taphoa') and R.random() < .75: dat(bat, tren(0, 0, -.02), h, m_ if R.random() < .5 else R.choice(['#c5281f', '#1f7a5a', '#2468a4', '#e08a1e']), (r, 1, 1))
            if R.random() < .5: me_, m_ = R.choice(bd); dat(me_, tren(R.choice((-1, 1)) * (L / 2 - .1), 0, 4.45), h, m_)
        elif R.random() < .7: dat(co_, tren(R.choice((-1, 1)) * (L / 2 - .15), 0, 3.3), h)
        if do and lo in cum_: dat(R.choice(cum_[lo]), tren(0, 0, 0), h, None, (R.choice((-1, 1)) if lo not in ('cafe',) else 1, 1, 1))
        elif do:
            dat(R.choice(cum_['khac']), tren(0, 0, 0), h)
        if do and lo in ('dong', 'nha', 'suaxe') and R.random() < .8:
            for i in range(R.randint(1, 3)): dat(xe, tren(-.2 + i * .75, -1.75 + R.uniform(-.1, .1), 0), h + pi * R.randint(0, 1) + R.uniform(-.25, .25) + .25, R.choice(MAU_XE))
        if do and R.random() < .2: dat(rac, tren(L / 2 - .5, -2.6, 0), h + R.uniform(-.2, .2))

    def day_nha(fn, a, b, ngoai, **kw):
        """Xếp kín đoạn tham số a..b (fn: mét -> điểm)."""
        pts = np.linspace(a, b, 400); Q = [fn(q) for q in pts]; L = np.concatenate([[0], np.cumsum([(q - p).length for p, q in zip(Q, Q[1:])])]); tong = L[-1]; ds, s_ = [], 0.
        while True:
            t = R.choice([q for q in nha_ if q not in truoc]); w = nha_[t][1]
            if s_ + w > tong + 2.2 or tong - s_ < 1.8: break
            truoc[:] = truoc[1:] + [t]; ds.append(t); s_ += w
        f = tong / s_; u = 0.; tr = fn(a)
        for t in ds: u += nha_[t][1] * f; q = fn(float(np.interp(u, L, pts))); mot_nha(nha_[t][0], nha_[t][1], t, tr, q, ngoai(np.interp(u, L, pts)), **kw); tr = q

    X_ = Vector((1, 0, 0)); Y_ = Vector((0, 1, 0)); e1, e2 = S_NGA_TU - VIA_PHU, S_NGA_TU + VIA_PHU
    for g in (-1, 1):
        # nhà góc: mặt bên quay ra đường phụ
        for tren_, s0_, s1_ in ((True, e1 - 6.4, e1), (False, e2, e2 + 6.4)):
            # mặt tiền nhìn -g·X; bên phải nhà (+x cục bộ) là hướng (cos h, sin h)
            h = huong_mat((-g, 0)); phai = math.sin(h); can = -1 if tren_ else 1; t = {1: ('G1', 'G3'), -1: ('G2', 'G4')}[1 if phai * can > 0 else -1][0 if tren_ else 1]
            mot_nha(*goc_[t], t, P(s0_, g * VIA), P(s1_, g * VIA), -g * X_)
            m_, c_ = bh['cafe' if loai[t] != 'cafe' else 'taphoa'][0 if tren_ else 1]; dat(m_, (g * (VIA + 6), -can * -1 * -VIA_PHU if False else (VIA_PHU if tren_ else -VIA_PHU), CAO_VIA + 3.14), huong_mat((0, -1 if tren_ else 1)), c_, (1.5, 1, 1))
        day_nha(lambda s: P(s, g * VIA), S0, e1 - 6.4, lambda s: -g * Nn(s)); day_nha(lambda s: P(s, g * VIA), e2 + 6.4, S1, lambda s: -g * Nn(s))
        for sy in (-1, 1): day_nha(lambda x: Vector((g * x, sy * VIA_PHU, 0)), VIA + SAU, X1, lambda x: -sy * Y_)
        day_nha(lambda y: Vector((g * X1, y, 0)), -10, 10, lambda y: -g * X_, do=False)
        for a, b in ((S0 - 12, S_NGA_TU - 22), (S_NGA_TU + 22, S1 + 12)): day_nha(lambda s: P(s, g * (VIA + 2 * SAU + .1)), a, b, lambda s: g * Nn(s), do=False, bang=False)
    for s, g in ((S0, 1), (S1, -1)): n = Vector((math.sin(duong(s)[1]), -math.cos(duong(s)[1]), 0)) * g; day_nha(lambda t: P(s, t), -15, 15, lambda t: n, do=False)

    # cây, cột đèn, cột điện dọc hai vỉa
    trong = lambda s: abs(s - S_NGA_TU) > 14.5
    for g in (-1, 1):
        for i, s in enumerate(np.arange(-24, 246, 13.)):
            s = s + (3 if g > 0 else 0)
            if trong(s): p = P(s, g * 7.25, CAO_VIA); dat(R.choice(cay_), p + Vector((0, 0, .02)), R.uniform(0, 6), None, (R.uniform(.88, 1.08),) * 3); dat(bon, p, duong(s)[1])
        for s in np.arange(-18, 246, 26.):
            s = s + (3 if g > 0 else 13)
            if trong(s): dat(dd, P(s, g * 6.55, CAO_VIA), duong(s)[1] + (pi if g > 0 else 0))
        for sy in (-1, 1):
            for x in (19, 33, 47, 61): p = Vector((g * x, sy * 6.2, CAO_VIA)); dat(R.choice(cay_), p, R.uniform(0, 6), None, (R.uniform(.75, .95),) * 3); dat(bon, p)
            dat(dd, (g * 26, sy * 5.6, CAO_VIA), -sy * pi / 2)
    k = K(); rg = np.random.default_rng(5); cot = [-22., 4, 30, 56, 76, 104.5, 131, 157, 183, 209, 235]; tg = -6.75
    for s in cot: dat(cd, P(s, tg, CAO_VIA), duong(s)[1])

    def vong(a, b, vo, r, n=11):
        a, b = np.array(a), np.array(b); t = np.linspace(0, 1, n)[:, None]; q = a + (b - a) * t; q[:, 2] -= vo * 4 * (t * (1 - t))[:, 0]; k.ong(q, r, 'day', 4, False)
    for a, b in zip(cot, cot[1:]):
        for z in (7.36, 8.06, 8.76):
            for t in (-.8, -.45, .45, .8): vong(P(a, tg + 0, z + CAO_VIA) + duong(a)[0] * 0 + Nn(a) * 0 + Vector((0, 0, .0)) + Vector((math.sin(duong(a)[1]), -math.cos(duong(a)[1]), 0)) * 0 + Nn(a) * t * .0 + Nn(a) * (t * .12), P(b, tg, z + CAO_VIA) + Nn(b) * (t * .12), .35 + .1 * rg.random(), .012)
        for i in range(14): d = rg.uniform(-.16, .16); vong(P(a, tg + d, 6.75 + rg.uniform(-.12, .12)), P(b, tg + d, 6.75 + rg.uniform(-.12, .12)), rg.uniform(.45, .95), rg.choice([.014, .02, .03]))
        for i in range(3): s = a + (b - a) * rg.random(); vong(P(a, tg, 6.8), P(s, -VIA, rg.uniform(5.2, 6.6)), .3, .011, 8)
    for s in (17, 56, 131, 183):  # dây băng ngang phố
        if s in cot: [vong(P(s, tg, 7.5 + q * .1), P(s + 2 * q, VIA, 7.3 + .2 * q), .55, .014, 14) for q in range(3)]
    vat_the('PHO_DayDien', k.luoi('DayDien'), col)
    # đèn tín hiệu 4 góc: mặt đèn nhìn về xe đang tới, cần vươn ra lòng đường
    # (đặt phía bên phải chiều xe chạy; lưới gốc nhìn -Y và vươn +X)
    dat(gt, (-6.9, 8.4 + .9, CAO_VIA), 0, None, (1, -1, 1)); dat(gt, (6.9, -9.3, CAO_VIA), pi, None, (1, -1, 1)); gd = den_giao_thong(2).luoi('DenGTDo'); dat(gd, (9.9, 5.6, CAO_VIA), -pi / 2, None, (1, -1, 1)); dat(gd, (-9.9, -5.6, CAO_VIA), pi / 2, None, (1, -1, 1))

    # nền thành phố
    kh = [khoi_nha(500 + i).luoi('Khoi') for i in range(5)]
    th = [thap(700 + i, *q).luoi('Thap') for i, q in enumerate(((26, 26, 120, 'thap_xanh'), (34, 22, 88, 'thap_ngoc'), (24, 30, 150, 'thap_dong'), (30, 30, 105, 'thap_xanh'), (22, 22, 135, 'thap_ngoc')))]
    tim = np.array([duong(s)[0][:2] for s in np.arange(-45, 266, 3.)])

    def cach(x, y): return np.hypot(tim[:, 0] - x, tim[:, 1] - y).min()
    for x in np.arange(-200, 290, 20.):
        for y in np.arange(-260, 230, 25.5):
            if cach(x, y) < 50 or (abs(x) < X1 + 32 and abs(y) < 30): continue
            dat(R.choice(kh), (x, y, 0), pi / 2 + pi * R.randint(0, 1), R.choice(MAU_TUONG))
    n = 0
    for x, y in [(62 * math.cos(a) * r + 20, 62 * math.sin(a) * r - 15) for r in (2.6, 3.8, 5.4) for a in np.arange(0, 2 * pi, 2 * pi / 11) + r]:
        if cach(x, y) < 95 or (abs(y) < 48 and abs(x) < 105): continue
        n += 1; dat(th[n % 5], (x, y, 0), R.uniform(-.3, .3), None, (1, 1, R.uniform(.55, 1.15)))
    for s, xa, lech, i, c_ in ((S1, 60, -14, 2, .62), (S1, 85, 22, 0, .62), (S1, 120, 2, 4, .8), (S1, 75, -48, 1, .7), (S0, -60, 12, 0, .6), (S0, -90, -20, 4, .72), (S0, -75, 42, 1, .8), (S1 - 90, 95, 20, 3, 1.), (S1 - 90, 130, -16, 2, .9), (S1 - 90, 80, 50, 4, .75)):
        p, h = duong(s); d = Vector((math.sin(h), -math.cos(h), 0)) if s != S1 - 90 else Vector((0, -1, 0)); q = (P(s, lech) if s != S1 - 90 else Vector((lech, p.y, 0))) + d * xa; q.z = 0; dat(th[i], q, h, None, (1, 1, c_))
    for g in (-1, 1):
        for x, y, i, c_ in ((130, 14, 0, .6), (165, -18, 4, .7), (140, -50, 2, .5)): dat(th[(i + g) % 5], (g * x, y, 0), .1, None, (1, 1, c_))
    return {'duong': duong}


GOC_MAY = {'thap': ((-1.5, 72, 1.5), (-.5, 20, 4.2), 26), 'cao': ((3, 58, 24), (-3, 0, 0), 26), 'via': ((-8.4, 11.2, 1.75), (6, -14, 3.2), 24),
           'nguoc': ((2.2, -30, 1.4), (-1, 15, 4.), 28), 'cong': ((-3, -20, 2.2), (6, -75, 4), 30), 'cao2': ((8, -62, 24), (-2, 4, 0), 26), 'xa': ((-40, 95, 60), (10, -30, 0), 28),
           'xe': ((-3.2, 41., 1.5), (-10, 33.5, 1.8), 30), 'cuoi': ((8, -90, 2), (45, -170, 6), 28), 'phu': ((14, 0, 2), (60, 0, 5), 28), 'via2': ((8.6, 7.4, 1.6), (-9, 22, 3.6), 24)}

if __name__ == '__main__':
    import time
    t0 = time.time(); s = canh_moi(); dung(bo_suu_tap('PHO')); print('dựng', round(time.time() - t0, 1), 's; vật thể', len(s.objects), 'mặt', sum(len(m.polygons) for m in bpy.data.meshes))
    s.render.threads_mode, s.render.threads = 'FIXED', 2
    RA = '/tmp/claude-0/s/922162243784/scratchpad/pho/'
    for a in sys.argv[1:]:
        if a == 'luu': luu(RA + 'pho.blend'); print('blend MB', os.path.getsize(RA + 'pho.blend') / 1e6); continue
        ten, *q = a.split(':'); mau = int(q[0]) if q else 12
        v, d, f = GOC_MAY[ten]; may_quay(v, d, f); t0 = time.time(); render(RA + ten + '.png', 640, 360, mau); print(ten, round(time.time() - t0, 1), 's')
