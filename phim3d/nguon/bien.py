"""Biển của hai bối cảnh mau_dao_dua, mau_pho_bien (trường 'bien'): mặt nước có độ sâu, bãi cát, đồ chơi trên bãi.

Mặt nước là lưới 'TT_Bien', vật liệu 'TT_bien': màu đỉnh 'Mau' và thuộc tính 'Sau' = số mét nước trên đáy cát (âm là trên cạn).
Máy vẽ nhanh (ve.js, loại 'bien') nhận độ sâu qua kênh thứ tư của màu đỉnh ((Sau + 1) / 5), tự cho nước dâng rút, bọt, lấp lánh.
Đường Blender dùng chính vật liệu này: bọt chạy theo khung hình, mặt gợn, không dâng rút.
world['NTV_BIEN'] = độ cao mặt nước: máy quay ở trên mặt nước, diễn viên lội trên đáy cát, hieu_ung thêm vòng nước ở chân."""
import bpy, math
import numpy as np
import chung as C, bc_chung
from thanh_pho import K, hex_

pi = math.pi; TRANG = (1., 1., 1.)
def _tron(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def _sang(c, k): return tuple(min(1., x * k) for x in c)


# ───────────────────────── vật liệu cho Blender ─────────────────────────
def vat_lieu():
    m = bpy.data.materials.get('TT_bien')
    if m: return m
    import duong_rung as D
    m, N, b = D._vl('TT_bien', .12, .5); P, _ = N.dia(); mau = N.n.new('ShaderNodeAttribute'); mau.attribute_name = 'Mau'; sau = N.thuoc('Sau')
    gio = N.n.new('ShaderNodeValue').outputs[0]; gio.driver_add('default_value').driver.expression = 'frame/24'
    n1, n2 = N.mang(P, 3.2), N.mang(P, 1.1); cong = lambda *a: a[0] if len(a) == 1 else N.toan('ADD', a[0], cong(*a[1:])); nhan = lambda a, k: N.toan('MULTIPLY', a, k)
    d = cong(sau, nhan(N.toan('SINE', gio), .03), nhan(n1, .10), -.05)      # mép bọt lúc rộng lúc hẹp
    mep = nhan(N.buoc(d, .05, .11, 1, 0), 1.)
    q = N.toan('FRACT', cong(nhan(d, 3.), nhan(gio, .16), nhan(n1, .9))); lan = nhan(nhan(N.toan('MULTIPLY', N.buoc(q, .80, .84), N.buoc(q, .95, .99, 1, 0)), N.buoc(d, .5, 1.1, 1, 0)), N.buoc(n2, .36, .42)); lan = nhan(lan, .8)
    N.l.new(N.tron(N.toan('MAXIMUM', mep, lan), mau.outputs['Color'], (.97, 1., 1.)), b.inputs['Base Color'])
    g = N.n.new('ShaderNodeTexNoise'); g.noise_dimensions = '4D'; g.inputs['Scale'].default_value = .9; g.inputs['Detail'].default_value = 1; N.l.new(P, g.inputs['Vector']); N._v(g.inputs['W'], nhan(gio, .35))
    u = N.n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .18; u.inputs['Distance'].default_value = .25; N.l.new(g.outputs[0], u.inputs['Height']); N.l.new(u.outputs[0], b.inputs['Normal'])
    m.diffuse_color = (.1, .7, .8, 1); return m


def mat_nuoc(V, F, sau, xa, mau, cat, col):
    """V: đỉnh Nx3; F: [(n, 4)...]; sau: mét nước; xa: mét tính từ bờ ra khơi; mau: màu nước; cat: màu đáy."""
    khoi = _tron(_sang(mau, .72), hex_('#1f6fd0'), .35); nong = _sang(_tron(mau, TRANG, .16), .92); sat = _sang(_tron(_tron(mau, TRANG, .2), cat, .42), .9)
    k = lambda x, a, b: (lambda t: (t * t * (3 - 2 * t))[:, None])(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); A = np.array
    c = A(sat) * (1 - k(sau, 0, .30)) + A(nong) * k(sau, 0, .30); c = c * (1 - k(sau, .35, 1.3)) + A(_sang(mau, .9)) * k(sau, .35, 1.3); t = np.clip((np.asarray(xa, float) - 25) / 260, 0, 1)[:, None] ** .6; c = c * (1 - t) + A(khoi) * t
    F = [np.asarray(f) for f in F if len(f)]; me = bpy.data.meshes.new('TT_Bien'); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f').ravel()); dai = np.concatenate([np.full(len(f), f.shape[1]) for f in F]); L = np.concatenate([f.ravel() for f in F])
    me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i')); me.polygons.add(len(dai)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(dai)[:-1]].astype('i')); me.materials.append(vat_lieu()); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(dai), bool))
    me.color_attributes.new('Mau', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[c, np.ones(len(c))].astype('f').ravel()); me.attributes.new('Sau', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(sau, 'f'))
    o = C.vat_the('TT_Bien', me, col); o.visible_shadow = False; return o


def cat_uot(q, x, y, cao, cat, col):
    """Dải cát sẫm vừa bị sóng liếm. q: độ cao đất trên mặt nước theo lưới (y, x); cao(x, y): độ cao đặt dải."""
    import thanh_pho as T
    X, Y = np.meshgrid(x, y); gon = .022 * np.sin(Y * .31 + X * .13) + .012 * np.sin(Y * .83 + 1); k = K()
    for tren, dam, nho in ((.15, .90, .018), (.085, .80, .026)):
        V, f, _ = T.cat_muc(np.minimum(q + .12, tren + gon - q), x, y, False)
        if len(V): k.them(np.c_[V, cao(V[:, 0], V[:, 1]) + nho], np.tile((0., 0, 1), (len(V), 1)), f, _sang(cat, dam))
    if k.V: C.vat_the('TT_CatUot', k.luoi('TT_CatUot'), col).visible_shadow = False


# ───────────────────────── đồ trên bãi ─────────────────────────
def _du(c1, c2):
    """Dù che nắng nghiêng, khăn trải bên dưới."""
    k = K(); k.ong([(0, 0, -.3), (.10, 0, 1.2), (.24, 0, 2.55)], .035, (.95, .95, .95), 7); n, v = 24, 6; a = np.arange(n + 1) * 2 * pi / n; t = np.linspace(0, 1, v)
    for s in (1, -1):      # hai mặt của tán
        for i in range(8):
            g = np.linspace(i, i + 1, 4) * pi / 4; G, R = np.meshgrid(g, t); r = 1.45 * np.sin(R * 1.25) / math.sin(1.25); z = .62 * np.cos(R * 1.25) - .62 * math.cos(1.25) - .05 * np.sin((G * 4 / pi % 1) * pi) * R ** 3; X = np.stack([r * np.cos(G), r * np.sin(G), z], -1).reshape(-1, 3); N_ = np.stack([np.sin(R * 1.0) * np.cos(G), np.sin(R * 1.0) * np.sin(G), np.cos(R * 1.0)], -1).reshape(-1, 3) * s
            j = (np.arange(v - 1)[:, None] * 4 + np.arange(3)).ravel(); f = np.stack([j, j + 4, j + 5, j + 1], 1)[:, ::s]; c, d = math.cos(.10), math.sin(.10); Q = np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]]); k.them(X @ Q.T + [.2, 0, 2.02 - .005 * (s < 0)], N_ @ Q.T, [f], c1 if i % 2 else c2)
    k.bi(.265, 0, 2.66, .07, c1, n=8, k=5); return k


def _khan(c1, c2):
    k = K()
    for i in range(6): k.hop(-.45, .45, -.9 + i * .3, -.6 + i * .3, .0, .035, c1 if i % 2 else c2, .012)
    return k


def _lau_dai(c):
    """Lâu đài cát: bốn tháp, cổng, cờ giấy."""
    k = K(); d, s = _sang(c, .86), _sang(c, 1.04); k.tru((0, 0, 0), -.1, .10, 1.0, d, .05, 22, r1=.92); k.hop(-.52, .52, -.52, .52, .05, .46, c, .03)
    for x in (-.52, .52):
        for y in (-.52, .52): k.tru((x, y, 0), .05, .66, .21, s, .03, 14, r1=.17); k.tien([(.001, 1.0, .5, .8), (.23, .64, .8, .5), (.001, .62, 0, -1)], d, 14, c=(x, y, 0))
    k.tru((0, 0, 0), .4, .98, .27, s, .03, 16, r1=.22); k.tien([(.001, 1.44, .5, .8), (.29, .96, .8, .5), (.001, .94, 0, -1)], d, 16); k.hop(-.13, .13, -.56, -.5, .05, .32, _sang(c, .55), .02)
    for q in np.linspace(-.36, .36, 4):
        for w in (-.5, .5): k.hop(q - .06, q + .06, w - .05, w + .05, .44, .54, s, .01); k.hop(w - .05, w + .05, q - .06, q + .06, .44, .54, s, .01)
    k.ong([(0, 0, 1.4), (0, 0, 1.86)], .012, (.5, .3, .15), 6); R = hex_('#ff5a5a'); [k.them([(0, 0, 1.84), (.26, 0, 1.75), (0, 0, 1.64)], [(0, g, 0)] * 3, [np.array([[0, 1, 2][::-g]])], R) for g in (1, -1)]; return k


def _xo(c1, c2):
    """Xô và xẻng nhựa."""
    k = K(); k.tien([(.15, .30, 0, 1), (.17, .30, 1, 0), (.12, 0, 1, 0), (.001, 0, 0, -1)], c1, 16); k.tru((0, 0, 0), .2, .27, .145, hex_('#e9c77f'), .01, 14); a = np.linspace(0, pi, 9); k.ong(np.c_[np.cos(a) * .165, 0 * a, .29 + np.sin(a) * .16], .012, TRANG, 6)
    k.ong([(.34, -.1, .03), (.52, .12, .05)], .018, c2, 6); k.bi(.30, -.15, .03, .085, c2, rz=.03, n=10, k=5); return k


def _bong(mau):
    """Bóng bãi biển sáu múi."""
    k = K(); R = .32
    for i in range(6):
        g, t = np.linspace(i, i + 1, 5) * pi / 3, np.linspace(.01, pi - .01, 11); G, W = np.meshgrid(g, t); N_ = np.stack([np.sin(W) * np.cos(G), np.sin(W) * np.sin(G), np.cos(W)], -1).reshape(-1, 3); j = (np.arange(10)[:, None] * 5 + np.arange(4)).ravel(); Q = np.array([[.8, 0, .6], [0, 1, 0], [-.6, 0, .8]]); k.them(N_ @ Q.T * R + [0, 0, R], N_ @ Q.T, [np.stack([j, j + 5, j + 6, j + 1], 1)], mau[i % len(mau)])
    return k


def _phao(c1):
    k = K(); n, m = 24, 10; a, b = np.arange(n + 1) * 2 * pi / n, np.arange(m + 1) * 2 * pi / m; A, B = np.meshgrid(a, b, indexing='ij'); N_ = np.stack([np.cos(B) * np.cos(A), np.cos(B) * np.sin(A), np.sin(B)], -1); P = np.stack([.40 * np.cos(A), .40 * np.sin(A), 0 * A], -1) + N_ * .15
    for i in range(n): j = np.arange(m); q = m + 1; f = np.stack([j, q + j, q + j + 1, j + 1], 1); k.them(P[i:i + 2].reshape(-1, 3) + [0, 0, .13], N_[i:i + 2].reshape(-1, 3), [f], c1 if i // 3 % 2 else TRANG)
    return k


def _sao_bien(c):
    k = K(); a = np.arange(10) * pi / 5; r = np.where(np.arange(10) % 2, .07, .18); V = np.r_[np.c_[np.cos(a) * r, np.sin(a) * r, 0 * a + .01], [[0, 0, .07]]]; k.them(V, np.r_[np.c_[np.cos(a) * .5, np.sin(a) * .5, 0 * a + .8], [[0, 0, 1]]], [np.stack([np.arange(10), (np.arange(10) + 1) % 10, np.full(10, 10)], 1)], c); return k


def do_bai(cho, cat, col, luoi):
    """Bày đồ lên bãi. cho(u, v) -> (x, y, z, hướng): u mét dọc bờ tính từ giữa bãi, v mét từ mép nước lên bờ (âm là dưới nước). Giữa bãi để trống cho nhân vật."""
    D_, V_, X_, T_ = (hex_(c) for c in ('#ff5f6b', '#ffc83a', '#2f9be8', '#fbfaf4')); H_ = hex_('#ff8fb4'); L_ = hex_('#4fcf9a')
    me = {'Du0': _du(D_, T_), 'Du1': _du(X_, V_), 'Khan0': _khan(X_, T_), 'Khan1': _khan(V_, D_), 'LauDai': _lau_dai(cat), 'Xo': _xo(D_, V_), 'Bong': _bong((D_, T_, V_, T_, X_, T_)), 'Phao0': _phao(D_), 'Phao1': _phao(L_), 'Sao': _sao_bien(H_)}
    me = {t: luoi(k, 'TT_Bai' + t) for t, k in me.items()}; me['Phao1'] = bc_chung.gio(me['Phao1'], 'nhap_nho', .05, giay=2.8)
    for t, u, v, q in (('Du0', -13, 13, .3), ('Khan0', -12.2, 12.4, .2), ('Khan1', -14.4, 12.6, -.15), ('Du1', 14, 14.5, 2.2), ('Khan1', 13.2, 13.6, .1), ('LauDai', 9.5, 6.2, .2), ('Xo', 8, 6.8, .4), ('Bong', -7.5, 9, 0), ('Phao0', 11.8, 11.2, 0), ('Phao1', -10, -7.5, 0), ('Sao', -4.6, 4.2, .3), ('Sao', 5.4, 3.4, 1.1), ('Sao', -9.2, 3.6, 2.), ('Du0', -27, 15, 1.), ('Khan0', -26, 14.4, .1), ('Du1', 29, 15, 0), ('Khan0', 28, 14.2, 0)):
        x, y, z, h = cho(u, v); o = C.vat_the('TT_Bai' + t, me[t], col, vi_tri=(x, y, z - .01), xoay=(0, 0, h + q))
