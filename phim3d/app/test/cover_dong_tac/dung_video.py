"""Dựng video thử có đáp án cho cover_dong_tac.py: người đơn giản, khớp thật biết trước, nhiều góc máy.

    python dung_video.py <thư mục ra> [tên đoạn ...] [--rong 640] [--mau 8]
Mỗi đoạn ra <tên>.mp4 và <tên>.that.json: {fps, may, cu, nguoi:[{khop: N x 33 x 3 mét hệ "app", goc: N x 3, anh: N x 33 x 2 điểm ảnh}]}
Cần bpy, scikit-image, ffmpeg. Người chỉ là hình khối nguyên bản, không giống ai.
"""
import json, math, os, subprocess, sys
import numpy as np

FPS = 24
R = math.radians


def xoay(x=0., y=0., z=0.):
    cx, sx, cy, sy, cz, sz = math.cos(R(x)), math.sin(R(x)), math.cos(R(y)), math.sin(R(y)), math.cos(R(z)), math.sin(R(z))
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ Y @ X


# khớp tư thế gốc: chữ T, mặt nhìn -Y, bên trái +X
def _khung():
    k = {'hong': (0, 0, .94), 'lung': (0, .01, 1.06), 'nguc': (0, .01, 1.24), 'co': (0, .01, 1.46), 'dau': (0, 0, 1.54)}
    cha = {'hong': None, 'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co'}
    ngon = {'cai': [(.035, -.035, -.005), (.065, -.062, -.008), (.09, -.078, -.01)],
            'tro': [(.092, -.028, 0), (.13, -.031, 0), (.165, -.033, 0)],
            'giua': [(.096, -.006, 0), (.138, -.007, 0), (.177, -.007, 0)],
            'nhan': [(.092, .015, 0), (.13, .016, 0), (.165, .017, 0)],
            'ut': [(.083, .034, 0), (.112, .037, 0), (.138, .039, 0)]}
    for b, d in (('T', 1), ('P', -1)):
        for ten, p, c in (('vai', (.17, .01, 1.41), 'nguc'), ('khuyu', (.445, .01, 1.41), 'vai'), ('co_tay', (.69, .01, 1.41), 'khuyu'),
                          ('hang', (.095, 0, .92), 'hong'), ('goi', (.095, 0, .50), 'hang'), ('co_chan', (.095, .02, .085), 'goi'),
                          ('mui_chan', (.10, -.10, .03), 'co_chan')):
            k[f'{ten}_{b}'] = (p[0] * d, p[1], p[2]); cha[f'{ten}_{b}'] = c if c in ('nguc', 'hong') else f'{c}_{b}'
        for t, ds in ngon.items():
            for i, q in enumerate(ds):
                k[f'{t}_{b}_{i}'] = ((.69 + q[0]) * d, .01 + q[1], 1.41 + q[2])
                cha[f'{t}_{b}_{i}'] = f'co_tay_{b}' if i == 0 else f'{t}_{b}_{i-1}'
    return {t: np.array(p, float) for t, p in k.items()}, cha


KHOP, CHA = _khung()
# 33 mốc: (khớp mang nó, chỗ ở tư thế gốc)
def _moc():
    m = [('dau', (0, -.125, 1.60))]
    m += [('dau', (x, -.10, 1.64)) for x in (.018, .032, .046, -.018, -.032, -.046)]
    m += [('dau', (.078, 0, 1.62)), ('dau', (-.078, 0, 1.62)), ('dau', (.026, -.105, 1.555)), ('dau', (-.026, -.105, 1.555))]
    hai = lambda t: [(f'{t}_T', KHOP[f'{t}_T']), (f'{t}_P', KHOP[f'{t}_P'])]
    m += hai('vai') + hai('khuyu') + hai('co_tay')
    for n in ('ut', 'tro', 'cai'):
        m += [(f'co_tay_{b}', KHOP[f'{n}_{b}_0'] if n != 'cai' else KHOP[f'cai_{b}_1']) for b in 'TP']
    m += hai('hang') + hai('goi') + hai('co_chan')
    m += [(f'co_chan_{b}', (d * .095, .065, .03)) for b, d in (('T', 1), ('P', -1))]
    m += [(f'mui_chan_{b}', (d * .105, -.17, .025)) for b, d in (('T', 1), ('P', -1))]
    return [(a, np.array(b, float)) for a, b in m]


MOC = _moc()


def fk(goc_xoay, vi_tri, huong=0.):
    """goc_xoay: {khớp: (x, y, z) độ}. Trả ma trận 4x4 mỗi khớp đưa điểm tư thế gốc sang tư thế mới."""
    M = {}
    for t in KHOP:                     # KHOP xếp cha trước con
        A = np.eye(4); A[:3, :3] = xoay(*goc_xoay.get(t, (0, 0, 0)))
        if CHA[t] is None:
            A[:3, :3] = xoay(0, 0, huong) @ A[:3, :3]
            A[:3, 3] = KHOP[t] + vi_tri - A[:3, :3] @ KHOP[t]
            M[t] = A
        else:
            A[:3, 3] = KHOP[t] - A[:3, :3] @ KHOP[t]
            M[t] = M[CHA[t]] @ A
    return M


def moc33(M):
    return np.array([M[t][:3, :3] @ p + M[t][:3, 3] for t, p in MOC])


# ---- động tác: hàm (giây, dài) -> (góc, dời hông, hướng quay mặt)
XUOI = {'vai_T': (0, 74, 0), 'vai_P': (0, -74, 0), 'khuyu_T': (0, 0, -14), 'khuyu_P': (0, 0, 14)}
em = lambda a: a * a * (3 - 2 * a)
kep = lambda a: max(0., min(1., a))


def nam_tay(g, b, a):
    d = 1 if b == 'T' else -1
    for n in ('tro', 'giua', 'nhan', 'ut'):
        for i in range(3): g[f'{n}_{b}_{i}'] = (0, d * a * (70, 85, 60)[i], 0)
    g[f'cai_{b}_1'] = (0, 0, d * a * 45)


def dung_yen(t, D): return dict(XUOI), (0, 0, 0), 0


def di(t, D, toc=1.1, huong=90):
    """Đi bộ: chân trụ đứng yên trên đất, chân kia co gối đưa lên."""
    L, nua = .835, .526; bien = toc * nua / 2 / L; g = dict(XUOI); goc = {}
    for b, lech in (('T', 0.), ('P', 1.)):
        u = (t / nua + lech + 10) % 2
        if u < 1: x, gap = bien * (1 - 2 * u), 0.                  # trụ: bàn chân lùi đều đúng bằng người tiến
        else: x, gap = bien * (2 * em(u - 1) - 1), 52 * math.sin(math.pi * (u - 1)) ** 1.5
        a = math.degrees(math.asin(x)); goc[b] = a, u < 1; g[f'hang_{b}'] = (-a - gap * .45, 0, 0); g[f'goi_{b}'] = (gap, 0, 0); g[f'co_chan_{b}'] = (a - gap * .3, 0, 0)
    s = goc['T'][0] / 20; tru = goc['T'][0] if goc['T'][1] else goc['P'][0]
    g['vai_T'], g['vai_P'], g['khuyu_T'], g['khuyu_P'], g['nguc'] = (0, 74, 22 * s), (0, -74, 22 * s), (0, 0, -28), (0, 0, 28), (3, 0, 4 * s)
    q, h = toc * (t - D / 2), R(huong); return g, (math.sin(h) * q, -math.cos(h) * q, -L * (1 - math.cos(R(tru)))), huong


def nhay(t, D):
    u = (t % 1.5) / 1.5; g = dict(XUOI)
    if u < .3: n, z = em(u / .3), None
    elif u < .7: n, z = 0, math.sin(math.pi * (u - .3) / .4)
    else: n, z = math.sin(math.pi * (u - .7) / .3), None
    bay = z or 0
    for b, d in (('T', 1), ('P', -1)):
        g[f'hang_{b}'] = (-62 * n - 18 * bay, 0, 0); g[f'goi_{b}'] = (105 * n + 30 * bay, 0, 0); g[f'co_chan_{b}'] = (-43 * n + 30 * bay, 0, 0)
        g[f'vai_{b}'] = (0, d * (74 - 135 * bay), -d * 15 + d * 45 * n); g[f'khuyu_{b}'] = (0, 0, -d * (14 + 20 * n))
    g['lung'] = (22 * n, 0, 0)
    ha = .42 * (1 - math.cos(R(62 * n))) + .415 * (1 - math.cos(R(43 * n)))
    return g, (0, 0, -ha + .38 * bay), 25


def quay_vong(t, D):
    a = em(kep((t - .3) / (D - .6))) * 360; g = dict(XUOI); s = math.sin(2 * math.pi * t)
    g['vai_T'], g['vai_P'] = (0, 20 + 15 * s, -10), (0, -20 + 15 * s, 10)
    g['khuyu_T'], g['khuyu_P'] = (0, 0, -35), (0, 0, 35)
    g['hang_T'], g['goi_T'] = (-14 * abs(s), 0, 0), (28 * abs(s), 0, 0)
    return g, (0, 0, 0), a


def ngoi(t, D):
    n = em(kep((t - .3) / .9)) * (1 - em(kep((t - D + 1.1) / .8))); g = dict(XUOI)
    g['lung'] = (28 * math.sin(math.pi * n) + 4 * n, 0, 0)
    for b, d in (('T', 1), ('P', -1)):
        g[f'hang_{b}'] = (-88 * n, 0, 0); g[f'goi_{b}'] = (88 * n, 0, 0)
        g[f'vai_{b}'] = (0, d * 74, -d * 35 * n); g[f'khuyu_{b}'] = (0, 0, -d * (14 + 45 * n))
    return g, (0, .42 * n, -.42 * (1 - math.cos(R(88 * n)))), 0


def vay(t, D):
    s = math.sin(2 * math.pi * 1.4 * t); g = dict(XUOI)
    g['vai_P'] = (0, -10, 0); g['khuyu_P'] = (0, 95 + 22 * s, 0); g['co_tay_P'] = (90, 0, 0)
    g['vai_T'] = (0, 60, -30); g['khuyu_T'] = (0, 0, -95)
    nam_tay(g, 'T', .5 - .5 * math.cos(2 * math.pi * t / 1.5)); g['dau'] = (0, 6 * s, 14 * math.sin(math.pi * t))
    return g, (0, 0, 0), 0


def mua(t, D):
    s, c = math.sin(2 * math.pi * t), math.cos(2 * math.pi * t); g = {}
    g['vai_T'], g['vai_P'] = (0, 10 - 55 * s, 0), (0, -10 - 55 * s, 0)
    g['khuyu_T'], g['khuyu_P'] = (0, -45 - 30 * c, -20), (0, 45 - 30 * c, 20)
    g['lung'] = (0, 9 * s, 10 * c); g['dau'] = (0, 8 * s, 0)
    g['hang_T'], g['goi_T'] = (-55 * max(0, s), 0, 0), (75 * max(0, s), 0, 0)
    g['hang_P'], g['goi_P'] = (-55 * max(0, -s), 0, 0), (75 * max(0, -s), 0, 0)
    return g, (.12 * c, 0, 0), -10


# may(t) -> (chỗ máy, điểm nhìn, tiêu cự mm trên cảm biến 36)
def may_dung(vt, nhin=(0, 0, .95), f=32): return lambda t, D: (vt, nhin, f)


def may_lia(t, D):                    # máy đứng một chỗ, xoay theo người
    q = 1.1 * (t - D / 2); return (0, -4.6, 1.5), (q * .92, 0, .95), 32


def may_theo(t, D):                   # máy chạy song song với người
    q = 1.1 * (t - D / 2) * .95; return (q, -4.6, 1.5), (q, 0, .95), 32


DO1 = dict(da=(.80, .55, .40), toc=(.10, .06, .04), ao=(.85, .16, .12), quan=(.08, .14, .38), giay=(.92, .92, .92))
DO2 = dict(da=(.55, .34, .22), toc=(.03, .03, .03), ao=(.10, .50, .24), quan=(.55, .48, .36), giay=(.10, .10, .10))
DOAN = {
    'di_ngang': dict(giay=3, nguoi=[(di, DO1)], cu=[(0, may_dung((0, -5.2, 1.4)))]),
    'di_cheo': dict(giay=3, nguoi=[(lambda t, D: di(t, D, 1.1, 35), DO2)], cu=[(0, may_dung((-.6, -5.6, 1.5)))]),
    'nhay': dict(giay=3, nguoi=[(nhay, DO1)], cu=[(0, may_dung((0, -4.8, 1.3), (0, 0, 1.05)))]),
    'xoay': dict(giay=3, nguoi=[(quay_vong, DO2)], cu=[(0, may_dung((0, -4.4, 1.4)))]),
    'ngoi': dict(giay=3.5, ghe=True, nguoi=[(ngoi, DO1)], cu=[(0, may_dung((2.6, -3.6, 1.4), (0, .15, .85)))]),
    'nua_nguoi': dict(giay=3, nguoi=[(vay, DO2)], cu=[(0, may_dung((0, -2.0, 1.5), (0, 0, 1.38), 34))]),
    'nhin_cao': dict(giay=3, nguoi=[(mua, DO1)], cu=[(0, may_dung((-1.2, -4.0, 3.4), (0, 0, .9)))]),
    'may_lia': dict(giay=3, nguoi=[(di, DO2)], cu=[(0, may_lia)]),
    'may_theo': dict(giay=3, nguoi=[(di, DO2)], cu=[(0, may_theo)]),
    'hai_nguoi': dict(giay=5, nguoi=[(lambda t, D: di(t, 3.2, 1.0, 90), DO1), (lambda t, D: _doi(di(t, 3.2, 1.0, -90), 0, .8), DO2)],
                      cu=[(0, may_dung((0, -5.6, 1.5))), (3.2, may_dung((3.6, -4.6, 1.6), (1.0, .3, .95), 24))]),
}


def _doi(k, x, y):
    g, v, h = k
    return g, (v[0] + x, v[1] + y, v[2]), h


# ---- dựng lưới da: khối trơn quanh xương rồi gán trọng số theo khoảng cách
def _vien(P, a, b, ra, rb):
    ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def _da(vien, buoc, muot):
    from skimage.measure import marching_cubes
    A = np.array([np.minimum(a - ra, b - rb) for _, a, b, ra, rb, _ in vien]).min(0) - .03
    B = np.array([np.maximum(a + ra, b + rb) for _, a, b, ra, rb, _ in vien]).max(0) + .03
    n = np.ceil((B - A) / buoc).astype(int) + 1; f = np.full(n, .05)
    truc = [A[i] + buoc * np.arange(n[i]) for i in range(3)]
    for _, a, b, ra, rb, _ in vien:                 # mỗi viên chỉ tính quanh nó
        r = max(ra, rb) + .05; lo = np.maximum(((np.minimum(a, b) - r - A) / buoc).astype(int), 0); hi = np.minimum(((np.maximum(a, b) + r - A) / buoc).astype(int) + 2, n)
        s = tuple(slice(l, h) for l, h in zip(lo, hi)); G = np.stack(np.meshgrid(*[truc[i][s[i]] for i in range(3)], indexing='ij'), -1)
        d = _vien(G.reshape(-1, 3), a, b, ra, rb).reshape(G.shape[:3]); c = f[s]
        h = np.clip(.5 + .5 * (c - d) / muot, 0, 1); f[s] = c * (1 - h) + d * h - muot * h * (1 - h)
    V, F, _, _ = marching_cubes(f, 0., spacing=(buoc,) * 3); V = V + A
    D = np.stack([_vien(V, a, b, ra, rb) for _, a, b, ra, rb, _ in vien], 1)
    mau = np.array([v[5] for v in vien])[D.argmin(1)]
    ten = sorted({v[0] for v in vien}); W = np.zeros((len(V), len(ten)))
    for j, v in enumerate(vien):
        c = ten.index(v[0]); W[:, c] = np.maximum(W[:, c], 1 / np.maximum(D[:, j] + .012, .004) ** 3)
    W[W < W.max(1, keepdims=True) * .03] = 0
    return V, F[:, ::-1], mau, ten, W / W.sum(1, keepdims=True)


def dung_da(do):
    K, da, ao, quan, giay = KHOP, do['da'], do['ao'], do['quan'], do['giay']; P = np.array; v = []
    them = lambda k, a, b, ra, rb, m: v.append((k, P(a, float), P(b, float), ra, rb, m))
    for x in (-.055, .055):
        them('hong', (x, .01, .93), (x, .01, 1.02), .115, .105, quan); them('lung', (x, .005, 1.08), (x, .005, 1.2), .10, .105, ao)
        them('nguc', (x * 1.3, .01, 1.24), (x * 1.5, .01, 1.36), .11, .10, ao)
    them('co', (0, .015, 1.42), (0, .0, 1.56), .055, .05, da)
    for b, d in (('T', 1), ('P', -1)):
        them('nguc', (d * .05, .01, 1.42), (d * .15, .01, 1.41), .06, .062, ao)
        them(f'vai_{b}', K[f'vai_{b}'], K[f'vai_{b}'] + (d * .16, 0, 0), .062, .052, ao)
        them(f'vai_{b}', K[f'vai_{b}'] + (d * .17, 0, 0), K[f'khuyu_{b}'], .042, .038, da)
        them(f'khuyu_{b}', K[f'khuyu_{b}'], K[f'co_tay_{b}'], .038, .026, da)
        them(f'hang_{b}', K[f'hang_{b}'], K[f'goi_{b}'], .088, .06, quan); them(f'goi_{b}', K[f'goi_{b}'], K[f'co_chan_{b}'] + (0, 0, .03), .06, .042, quan)
        them(f'co_chan_{b}', K[f'co_chan_{b}'] + (0, .02, -.035), K[f'mui_chan_{b}'] + (0, 0, .012), .045, .04, giay)
        them(f'mui_chan_{b}', K[f'mui_chan_{b}'] + (0, 0, .01), (d * .105, -.15, .035), .04, .032, giay)
    ra = [_da(v, .012, .03)]
    for b, d in (('T', 1), ('P', -1)):
        v = []; g = K[f'co_tay_{b}']; them(f'khuyu_{b}', g - (d * .03, 0, 0), g, .026, .025, da)
        for n in ('tro', 'giua', 'nhan', 'ut'): them(f'co_tay_{b}', g + (d * .02, (K[f'{n}_{b}_0'][1] - g[1]) * .7, 0), K[f'{n}_{b}_0'], .015, .012, da)
        them(f'co_tay_{b}', g + (d * .01, -.01, 0), K[f'cai_{b}_0'], .015, .014, da)
        for n in ('cai', 'tro', 'giua', 'nhan', 'ut'):
            r = .0105 if n == 'cai' else .0088 if n != 'ut' else .0075
            for i in (0, 1): them(f'{n}_{b}_{i}', K[f'{n}_{b}_{i}'], K[f'{n}_{b}_{i+1}'], r, r * .93, da)
            c = K[f'{n}_{b}_2']; them(f'{n}_{b}_2', c, c + (c - K[f'{n}_{b}_1']) * .7, r * .92, r * .8, da)
        ra.append(_da(v, .004, .008))
    return ra


def dung_dau(do):
    """Đầu cứng: các khối cầu méo (tâm, bán kính, màu)."""
    da, toc = do['da'], do['toc']; toi = tuple(c * .72 for c in da)
    ds = [((0, 0, 1.625), (.078, .10, .115), da), ((0, -.02, 1.56), (.058, .082, .06), da), ((0, .018, 1.655), (.086, .10, .105), toc),
          ((0, -.105, 1.605), (.013, .022, .02), da), ((0, -.10, 1.622), (.008, .014, .022), da), ((0, -.0955, 1.556), (.027, .010, .0055), (.62, .22, .2))]
    for d in (1, -1):
        ds += [((d * .032, -.086, 1.64), (.0145, .0125, .0085), (.95, .95, .95)), ((d * .032, -.0965, 1.64), (.0065, .005, .0068), (.05, .03, .02)),
               ((d * .033, -.093, 1.662), (.018, .008, .0035), toc), ((d * .079, 0, 1.62), (.009, .017, .027), toi)]
    return ds


def ma_tran_may(vt, nhin):
    z = np.array(vt, float) - nhin; z /= np.linalg.norm(z); x = np.cross((0, 0, 1), z); x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)          # cột: phải, lên, lùi


def chieu(P, vt, nhin, f, rong, cao):
    q = (P - np.array(vt, float)) @ ma_tran_may(vt, nhin); s = f / 36 * rong / -q[..., 2]
    return np.stack([rong / 2 + q[..., 0] * s, cao / 2 - q[..., 1] * s], -1)


def lam(ten, ra, rong, mau):
    import bpy
    from mathutils import Matrix
    c = DOAN[ten]; D = c['giay']; N = round(D * FPS); cao = rong * 9 // 16
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = mau; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = rong, cao; sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
    if os.environ.get('NTV_LUONG'): sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['NTV_LUONG'])
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .74, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8; sc.world = w

    def vl(m):
        v = bpy.data.materials.new('m'); v.use_nodes = True; b = v.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .7
        if m is None:
            a = v.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Mau'; v.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color'])
        else: b.inputs['Base Color'].default_value = (*m, 1)
        return v

    def luoi(V, F, m, mau_dinh=None):
        me = bpy.data.meshes.new('l'); me.from_pydata(V.tolist(), [], F.tolist()); me.materials.append(vl(m)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        if mau_dinh is not None:
            a = me.color_attributes.new('Mau', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[mau_dinh, np.ones(len(V))].astype('f').ravel())
        o = bpy.data.objects.new('v', me); sc.collection.objects.link(o); return o

    def hop(tam, kt, m):
        V = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * kt + tam
        o = luoi(V, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]), m); o.data.polygons.foreach_set('use_smooth', np.zeros(6, bool))

    hop((0, 0, -.05), (30, 30, .1), (.42, .55, .33)); hop((0, 5, 1.6), (30, .2, 3.4), (.70, .62, .50))
    rs = np.random.default_rng(5)                   # vật nền để máy quay có chỗ bám
    for i in range(16): hop((-7.5 + i, 4.6, rs.uniform(.3, 2.6)), (rs.uniform(.25, .7), .2, rs.uniform(.3, .9)), tuple(rs.uniform(.1, .9, 3)))
    for i in range(24): hop((rs.uniform(-6, 6), rs.uniform(1.8, 4), .02), (.35, .35, .04), tuple(rs.uniform(.15, .7, 3)))
    if c.get('ghe'): hop((0, .62, .23), (.48, .46, .42), (.35, .2, .1)); hop((0, .87, .62), (.48, .06, .8), (.35, .2, .1))
    d = bpy.data.objects.new('nang', bpy.data.lights.new('nang', 'SUN')); d.data.energy = 3.2; d.data.angle = .1; d.rotation_euler = (R(48), R(12), R(-28)); sc.collection.objects.link(d)
    cam = bpy.data.objects.new('may', bpy.data.cameras.new('may')); cam.data.sensor_width = 36; sc.collection.objects.link(cam); sc.camera = cam

    nguoi = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1); cau = bpy.context.object; cau.data.polygons.foreach_set('use_smooth', np.ones(len(cau.data.polygons), bool)); cau.hide_render = True
    for ham, do in c['nguoi']:
        da = [(luoi(V, F, None, m), np.c_[V, np.ones(len(V))], t, W) for V, F, m, t, W in dung_da(do)]; dau = []
        for tam, kt, m in dung_dau(do):
            me = cau.data.copy(); me.materials.clear(); me.materials.append(vl(m)); o = bpy.data.objects.new('d', me); sc.collection.objects.link(o)
            dau.append((o, Matrix.Translation(tam) @ Matrix.Diagonal((*kt, 1))))
        nguoi.append((ham, da, dau, [], [], []))
    tam = os.path.join(ra, '_' + ten); os.makedirs(tam, exist_ok=True); may = []
    for k in range(N):
        t = k / FPS; ham_may = [m for a, m in c['cu'] if t >= a - 1e-6][-1]; vt, nhin, f = ham_may(t, D); may.append([*vt, *nhin, f])
        A = np.eye(4); A[:3, :3] = ma_tran_may(vt, nhin); A[:3, 3] = vt; cam.matrix_world = Matrix(A.tolist()); cam.data.lens = f
        for ham, da, dau, kh, goc, anh in nguoi:
            g, v, h = ham(t, D); M = fk(g, np.array(v, float), h); p = moc33(M); kh.append(np.round(p, 4).tolist())
            goc.append(np.round((p[23] + p[24]) / 2, 4).tolist()); anh.append(np.round(chieu(p, vt, nhin, f, rong, cao), 2).tolist())
            for o, V, ten_k, W in da:
                T = np.stack([M[q][:3] for q in ten_k]); o.data.vertices.foreach_set('co', np.einsum('vj,jab,vb->va', W, T, V).astype('f').ravel()); o.data.update()
            for o, m in dau: o.matrix_world = Matrix(M['dau'].tolist()) @ m
        sc.cycles.seed = k; sc.render.filepath = os.path.join(tam, f'{k:04d}.jpg'); bpy.ops.render.render(write_still=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tam, '%04d.jpg'), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', os.path.join(ra, ten + '.mp4')], check=True)
    with open(os.path.join(ra, ten + '.that.json'), 'w') as fi:
        json.dump(dict(fps=FPS, rong=rong, cao=cao, may=may, cu=[a for a, _ in c['cu']], nguoi=[dict(khop=n[3], goc=n[4], anh=n[5]) for n in nguoi]), fi)
    for n in os.listdir(tam): os.remove(os.path.join(tam, n))
    os.rmdir(tam)


if __name__ == '__main__':
    a = sys.argv[1:]; so = {}
    for k, m in (('--rong', 640), ("--mau", 8)):
        so[k] = m
        if k in a: i = a.index(k); so[k] = int(a[i + 1]); del a[i:i + 2]
    os.makedirs(a[0], exist_ok=True)
    for t in a[1:] or DOAN: lam(t, os.path.abspath(a[0]), so['--rong'], so['--mau']); print('xong', t, flush=True)
