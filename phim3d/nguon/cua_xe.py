"""Cửa xe mở được. Chỉ tách cửa khi có diễn viên lên xe (xe_song.KHOANG bật), cảnh khác giữ nguyên từng đỉnh.

Mỗi cánh: cắt khỏi vỏ theo đúng đường viền cửa đang vẽ trên xe, treo vào bản lề đứng; nút 'cua_<tên>' 0 đóng, 1 mở hết.
Tay nắm, gương, huy hiệu, chữ nằm trên cánh nào thì đi theo cánh đó.
"""
import math
import numpy as np

A = lambda *a: np.array(a, float)
DAY = .14      # cánh dày nhất bấy nhiêu, tính từ mặt ngoài xe
KHE = .004


def _hinh():
    from xe_song import da_giac as D, hop2
    # cs: mép sau né chắn bùn, kẻo cửa mở ra mang theo cả mảng vè
    cs = D([(-.80, 1.02), (-.36, 1.78), (1.0, 1.77), (1.32, 1.10), (.98, .96), (.80, .72), (.78, .40), (-.66, .40)], .08); ch = D([(-2.27, 1.42), (-2.06, 2.35), (-1.38, 2.35), (-1.38, 1.42)], .1)
    return {
        'canh_sat': lambda y, z: np.maximum(cs(y, z), y-.47), 'canh_sat_sau': lambda y, z: np.maximum(cs(y, z), .47-y),
        'cuu_thuong': D([(-1.74, 1.42), (-1.22, 2.36), (-.30, 2.36), (-.30, .62), (-1.18, .62), (-1.32, 1.05), (-1.60, 1.30)], .08),
        'may_xuc': D([(-.90, 1.60), (-.72, 2.58), (.77, 2.58), (.77, 1.06), (-.60, 1.06), (-.72, 1.40)], .09),
        'lam_lam': lambda y, z: hop2(y, z, -.82, 1.08, .43, .68, .1),
        'bac_buyt_1': lambda y, z: np.maximum(hop2(y, z, .05, 1.47, .37, .93, .12), y-.05), 'bac_buyt_2': lambda y, z: np.maximum(hop2(y, z, .05, 1.47, .37, .93, .12), .05-y),
        'cuu_hoa': ch, 'cuu_hoa_sau': lambda y, z: hop2(y, z, -.88, 1.885, .45, .465, .1),
        'ben_ut': D([(-1.18, 1.62), (-1.02, 2.42), (-.14, 2.42), (-.14, .92), (-.36, .92), (-.52, 1.40), (-.80, 1.62)], .08)}


def _c(hinh, ben, y0, y1, z0, z1, goc=102, sau=False, nut=None, day=DAY): return dict(hinh=hinh, ben=ben, y=(y0, y1), z=(z0, z1), goc=goc, sau=sau, nut=nut, day=day)
# ben: 1 trái xe (+X), -1 phải. y, z: khung bao của cánh. goc: mở mấy độ. sau: bản lề ở mép sau. nut: nhiều cánh chung một nút
CUA = {
    'canh_sat': {'lai': _c('canh_sat', 1, -.80, .47, .40, 1.78), 'ben': _c('canh_sat', -1, -.80, .47, .40, 1.78), 'sau': _c('canh_sat_sau', 1, .47, 1.34, .40, 1.78, goc=110), 'sau_2': _c('canh_sat_sau', -1, .47, 1.34, .40, 1.78, goc=110)},
    'cuu_thuong': {'lai': _c('cuu_thuong', 1, -1.74, -.30, .62, 2.36), 'ben': _c('cuu_thuong', -1, -1.74, -.30, .62, 2.36)},
    'may_xuc': {'lai': _c('may_xuc', 1, -.90, .77, 1.06, 2.58)},
    'lam_lam': {'lai': _c('lam_lam', 1, -1.25, -.39, .40, 1.76, goc=112, day=.10), 'ben': _c('lam_lam', -1, -1.25, -.39, .40, 1.76, goc=112, day=.10)},
    'bac_buyt': {'khach': _c('bac_buyt_1', -1, -.32, .05, .54, 2.40, goc=165, day=.05), 'khach_2': _c('bac_buyt_2', -1, .05, .42, .54, 2.40, goc=165, sau=True, nut='khach', day=.05)},
    'cuu_hoa': {'lai': _c('cuu_hoa', 1, -2.27, -1.38, 1.42, 2.35), 'ben': _c('cuu_hoa', -1, -2.27, -1.38, 1.42, 2.35), 'sau_2': _c('cuu_hoa_sau', 1, -1.33, -.43, 1.42, 2.35), 'sau': _c('cuu_hoa_sau', -1, -1.33, -.43, 1.42, 2.35)},
    'ben_ut': {'lai': _c('ben_ut', 1, -1.18, -.14, .92, 2.42), 'ben': _c('ben_ut', -1, -1.18, -.14, .92, 2.42)}}
# chỗ ngồi vào bằng cửa nào; không có ở đây là lên thẳng (thùng xe, cửa sổ, cửa lùa luôn mở)
CHO_CUA = {'canh_sat': dict(lai='lai', ben='ben', sau='sau', sau_2='sau_2'), 'cuu_thuong': dict(lai='lai', ben='ben'), 'may_xuc': dict(lai='lai'), 'lam_lam': dict(lai='lai'),
           'bac_buyt': {k: 'khach' for k in ('ben', 'sau', 'sau_2', 'sau_3', 'sau_4')}, 'cuu_hoa': dict(lai='lai', ben='ben', sau='sau', sau_2='sau_2'), 'ben_ut': dict(lai='lai', ben='ben')}


def nut_cua(kieu, cho):
    """Tên nút mở cửa cho chỗ ngồi này, None nếu chỗ đó không có cửa."""
    c = CHO_CUA.get(kieu, {}).get(cho); return c and 'cua_'+c


def ban_le(kieu, cho):
    """[(x, y bản lề, dài cánh, hướng cánh lúc đóng (+1 về đuôi), bên, góc mở rad)] của cửa vào chỗ ngồi: cho biết cánh quét tới đâu."""
    c = CHO_CUA.get(kieu, {}).get(cho); ra = []
    for k, d in CUA.get(kieu, {}).items():
        if (d['nut'] or k) == c: ra.append((d['y'][1] if d['sau'] else d['y'][0], d['y'][1]-d['y'][0], -1 if d['sau'] else 1, d['ben'], math.radians(d['goc'])))
    return ra


def them_nut(goc, kieu):
    """Thêm nút cua_* vào gốc xe. Phải cập nhật cảnh ngay, không thì driver nối vào nút mới bị Blender coi là hỏng và đứng im."""
    import bpy
    for k in dict.fromkeys('cua_'+(d['nut'] or t) for t, d in CUA.get(kieu, {}).items()):
        if k not in goc: goc[k] = 0.; goc.id_properties_ui(k).update(default=0., min=0., max=1., soft_min=0., soft_max=1., description='mở cửa')
    goc.update_tag(); bpy.context.view_layer.update()


def canh_mo(kieu, cho, hong):
    """Các điểm (x, y) nhìn từ trên xuống của cánh cửa vào chỗ này lúc mở hết: người đi bộ tới phải tránh. hong: nửa bề rộng xe."""
    ra = []
    for y, l, chieu, b, goc in ban_le(kieu, cho): u = np.arange(.04, l+.24, .04)[:, None]; d = A(b*hong*.94, y)+u*A(b*math.sin(goc), chieu*math.cos(goc)); ra += [d, d+.22*A(-b*math.cos(goc), chieu*math.sin(goc))]      # cả bề dày cánh
    return np.concatenate(ra) if ra else np.zeros((0, 2))


def tach(s, kieu, vx, vl, lop):
    """Gọi trong Xe.vo sau khi khoét buồng lái. Trả về f của vỏ đã trừ các cánh; dựng lưới từng cánh vào s.cua_ = [(tên, cánh, khung bản lề, gốc)]."""
    f1, f0, H = s.f1, s.f0, _hinh(); s.cua_ = []; M = []; them_nut(s.goc, kieu)
    for i, L in enumerate(lop):      # khe đen chỉ vẽ ở mặt ngoài; mặt cắt quanh khung cửa giữ màu sơn
        if 'khe' not in L or kieu not in CUA: continue
        g = L['f'] if kieu != 'canh_sat' else lambda x, y, z, h=H['canh_sat'], k=H['canh_sat_sau']: np.where(np.abs(x) > .5, np.where(y < .47, h(y, z), k(y, z)), 9.)
        mat = (lambda x, y, z: np.abs(x)-(.625-.10*np.maximum(z-1., 0)-.15*np.maximum(.6-z, 0))) if kieu == 'lam_lam' else lambda x, y, z: f0(x, y, z)+.035      # Lam Lam: cabin áp sát thùng, phải tính theo mặt hông
        lop[i] = dict(L, khe=max(L['khe'], .011), f=lambda x, y, z, g=g, mat=mat: np.where(mat(x, y, z) < 0, 9., g(x, y, z)))
    for ten, d in CUA.get(kieu, {}).items():
        h, b, day = H[d['hinh']], d['ben'], d['day']; mien = lambda x, y, z, h=h, b=b, day=day: np.maximum(np.maximum(h(y, z), -f0(x, y, z)-day), .28-b*x); M.append((d, lambda x, y, z, q=mien: q(x, y, z, day=DAY)))      # thân thủng hết bề dày vách, cánh mỏng hơn cũng vậy
        yl = d['y'][1] if d['sau'] else d['y'][0]; z = np.linspace(d['z'][0]+.15, d['z'][1]-.15, 7); ym = np.full(7, yl+(-.1 if d['sau'] else .1)); xl = float(s.hong_(ym, z)[:, 0].max())-.015; g = A(b*xl, yl, 0)
        e = s.rong(f'CUA_{ten}', s.than, g-A(0, 0, s.tam)); k = 'cua_'+(d['nut'] or ten)
        s.dk(e, 'rotation_euler', f'a*{-b*(-1 if d["sau"] else 1)*math.radians(d["goc"]):.4f}', 2, a=k); s.cua_.append((ten, d, e, g, h))
        lo = (min(b*.28, b*s.hi[0]), d['y'][0]-.03, d['z'][0]-.03); hi = (max(b*.28, b*s.hi[0]), d['y'][1]+.03, d['z'][1]+.03)
        s.khoi(f'CUAVO_{ten}', lambda x, y, z, q=mien: np.maximum(f1(x, y, z), q(x, y, z)+KHE), lo, hi, vx, e, vl, lop, 9000, goc=tuple(g), mep=(f1, lambda x, y, z, q=mien: q(x, y, z)+KHE))
    def f(x, y, z):
        d = f1(x, y, z)
        for c, q in M:
            if np.max(y) < c['y'][0]-.1 or np.min(y) > c['y'][1]+.1: continue
            d = np.maximum(d, KHE-q(x, y, z))
        return d
    def cat(x, y, z): return KHE-np.minimum.reduce([q(x, y, z) for _, q in M])
    if M: s.mep_ = f1, cat
    return f if M else f1


def _trong(s, P, neo=None):
    """Mảnh có đỉnh P (toạ độ xe) nằm trên cánh nào."""
    c = np.asarray(neo if neo is not None else (P.min(0)+P.max(0))/2, float)
    for q in s.cua_:
        d, h = q[1], q[4]
        if c[0]*d['ben'] < .3 or float(h(*A(c[1], c[2])[:, None])[0]) > (0 if neo is not None else -.01): continue
        if neo is not None: return q
        if float(h(P[:, 1], P[:, 2]).max()) < .07 and -.13 < float(s.f0(*c[:, None])[0]) < .25: return q


def chi_tiet(s):
    """Gọi trong Xe.xong trước khi gom chi tiết: chuyển tay nắm, gương, huy hiệu, chữ trên cánh sang cho cánh."""
    import bpy
    from xe_song import Gom
    if not getattr(s, 'cua_', None): return
    G, o, j = s.g, 0, 0; di = {}; giu = Gom()
    F = np.array([f[0] for f in G.f]); thu = np.argsort(F, kind='stable')
    bd = np.cumsum([0]+[len(v) for v in G.v]); m = np.searchsorted(bd, F, 'right')-1; cua = [[] for _ in G.v]
    for i in thu: cua[m[i]].append(i)
    for i, v in enumerate(G.v):
        q = _trong(s, v, getattr(s, 'neo_', {}).get(i)); D = giu if q is None else di.setdefault(q[0], (q, Gom()))[1]
        theo = {}
        for k in cua[i]: theo.setdefault(G.i[k], []).append(tuple(a-bd[i] for a in G.f[k]))
        dau = D.o; D.v.append(v); D.o += len(v)
        for l, fs in theo.items():
            if G.vl[l] not in D.vl: D.vl.append(G.vl[l])
            D.f += [tuple(a+dau for a in f) for f in fs]; D.i += [D.vl.index(G.vl[l])]*len(fs)
    s.g = giu
    for ten, (q, D) in di.items(): D.xong(f'{s.ten}_CUACT_{ten}', s.col, q[2], tuple(q[3]))
    bpy.context.view_layer.update(); T = np.array(s.than.matrix_world); I = np.linalg.inv(T)
    for x in [x for x in s.than.children if x.type == 'MESH' and '_CHU' in x.name]:      # chữ trên cánh
        v = np.empty(len(x.data.vertices)*3, 'f4'); x.data.vertices.foreach_get('co', v); M = I @ np.array(x.matrix_world); P = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]+A(0, 0, s.tam); q = _trong(s, P)
        if q is not None: x.parent = q[2]; x.location = A(*x.location)+A(0, 0, s.tam)-q[3]


# ───────────────────────── trong phim ─────────────────────────
MO, DONG, CACH = .5, .4, .30      # giây mở, giây đóng; người phải cách vùng cánh quét chừng này mét thì cánh mới quay


def lap(g1, g2, cu):
    """Chuyển các cánh của bản khoét g2 sang xe đang đóng phim g1 (gọi trong len_xe.mo_khoang). Trả về những vật đã chuyển."""
    import bpy
    giu = [o for o in g2.children_recursive if '_CUA_' in o.name]
    if not giu: return []
    k = [v for v in g2.keys() if v.startswith('cua_')]
    for v in k: g1[v] = 0.; g1.id_properties_ui(v).update(default=0., min=0., max=1., soft_min=0., soft_max=1., description='mở cửa')
    g1.update_tag(); bpy.context.view_layer.update()
    for o in list(giu):
        o.parent = cu['THAN']; con = list(o.children_recursive); giu += con
        for c in con:      # chữ nay nằm trên cánh: bỏ chữ cũ trên thân
            t = c.name.split('.')[0].split('_khoang_')[-1]
            if 'CUA' in t: continue
            for x in [x for x in cu['THAN'].children if x.type == 'MESH' and x.name.split('.')[0].endswith('_'+t)]: bpy.data.objects.remove(x)
    return giu


def _vung(p, x, r, T):
    """Người r.nv ở giây T có đứng trong vùng cánh cửa quét không (chưa kể lúc đã rời đất)."""
    B = ban_le(p._kieu_xe(x), r.cho); pos = r.nv._cho_dung(T)[0][:, :2]; trong = np.zeros(len(T), bool)
    hong = float(x._do()['hi'][0]); nua = .17*r.nv._than_tt.cao*r.nv.co
    for i, t in enumerate(T):
        P, h, _, _ = x._vi_tri(max(0., float(t))); d = pos[i]-A(P.x, P.y); q = A(d[0]*math.cos(h)+d[1]*math.sin(h), -d[0]*math.sin(h)+d[1]*math.cos(h))
        trong[i] = any(math.dist(q, (b*hong*.9, y)) < l+nua+CACH*.5 for y, l, _, b, _ in B)
    return trong


def nhip(p):
    """Cửa mở xong trước khi người tới, đóng sau khi người đã ngồi vào hoặc đã bước khỏi tầm cánh. Gọi một lần, trước khi ghi chuyển động."""
    mo = {}
    for n in p.nv:
        for r in getattr(n, 'chuyen_xe', ()):
            k = nut_cua(p._kieu_xe(r.xe), r.cho)
            if not k or k not in r.xe.xe: continue
            het = p.giay+2.; ds = mo.setdefault((p.nv.index(r.xe), k), [])
            if not r.san:
                T = np.arange(0., r.t0+.01, 1/12); m = _vung(p, r.xe, r, T); i = np.flatnonzero(~m); vao = float(T[i[-1]]) if len(i) else -1.      # từ giây này người ở trong tầm cánh cho tới lúc nhảy
                ds.append((min(vao, r.t0)-MO, r.t1-.15*(r.t1-r.t0)))
            if r.t3 < 1e5:
                T = np.arange(r.t3, het, 1/12); m = _vung(p, r.xe, r, T) if len(T) else np.zeros(0, bool); i = np.flatnonzero(~m); ra = float(T[i[0]]) if len(i) else het+9
                q = np.arange(r.t3, min(ra, het), 1/12); v = [t for t in q if abs(r.xe._s(t+.1)-r.xe._s(t)) > .02]; ra = min([ra, *(t-DONG for t in v[:1])])      # xe sắp chạy thì phải đóng
                ds.append((r.t2-MO, max(ra, r.t3+.1)))
    for (i, k), ds in mo.items():
        if not ds: continue      # ngồi sẵn từ đầu, không xuống
        x = p.nv[i]; ds.sort(); gop = [list(ds[0])]
        for a, b in ds[1:]:
            if a < gop[-1][1]+DONG+.5: gop[-1][1] = max(gop[-1][1], b)      # người kế tiếp sắp vào thì để ngỏ luôn
            else: gop.append([a, b])
        d = x._nut(x.xe, k)
        for a, b in gop:
            if a <= 0: d.dau = 1.
            else: d.them(a, 1., MO)
            if b < p.giay+1.9: d.them(b, 0., DONG)
