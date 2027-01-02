"""Đổi tệp .glb một chiếc xe tách mảnh (thân, hàm dưới, bánh) thành bộ phận ghép cho xe_quai.py. Chỉ chạy lúc thêm mẫu mới, app không dùng tới.

    python nap_xe_mau.py <xe.glb> <ra.npz> [tỉ lệ]
    python nap_xe_mau.py ma <thư mục có tv2.py và xe_*.py> <xe_buyt|xe_ham_doc|xe_can_cau|xe_co_gia> <ra.npz>      # dựng thẳng từ mã gốc, giữ tên từng mảnh, mép sơn cắt vào lưới
Hình sơn dán bằng ảnh được đổi thành màu từng đỉnh. Mỗi mảnh: tên bộ phận, đỉnh, mặt, pháp tuyến góc, vật liệu, màu đỉnh nếu có."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
import numpy as np


def manh(me):
    """Số đảo của từng mặt: các mặt dính nhau (kể cả đỉnh trùng chỗ) là một đảo."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(me.vertices); v = np.empty(n*3); me.vertices.foreach_get('co', v); _, g = np.unique(np.round(v.reshape(-1, 3), 4), axis=0, return_inverse=True); g = g.ravel(); F = [tuple(p.vertices) for p in me.polygons]
    a = np.concatenate([[f[0]]*len(f) for f in F]); b = np.concatenate(F); c = connected_components(coo_matrix((np.ones(len(a)), (g[a], g[b])), shape=(g.max()+1,)*2), directed=False)[1]; return v.reshape(-1, 3), F, np.array([c[g[f[0]]] for f in F])


def lay_mau(px, uv):
    """Màu của ảnh tại uv, nội suy giữa bốn điểm ảnh."""
    H, W = px.shape[:2]; x, y = np.clip(uv[:, 0]*W-.5, 0, W-1.001), np.clip(uv[:, 1]*H-.5, 0, H-1.001); i, j = x.astype(int), y.astype(int); a, b = (x-i)[:, None], (y-j)[:, None]
    return (px[j, i]*(1-a)+px[j, i+1]*a)*(1-b)+(px[j+1, i]*(1-a)+px[j+1, i+1]*a)*b


def chia_min(me, px, nho=.010, lan=9):
    """Chia nhỏ lưới ở những chỗ hình sơn đổi màu, tới khi cạnh ngắn hơn nho mét: mép hình sắc mà chỗ trơn vẫn thưa."""
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b, faces=b.faces); lp = b.loops.layers.uv.active
    for _ in range(lan):
        E = [e for e in b.edges if e.calc_length() > nho and e.link_loops]
        if not E: break
        U = np.array([(*e.link_loops[0][lp].uv, *e.link_loops[0].link_loop_next[lp].uv) for e in E]); t = np.linspace(0, 1, 9); C = np.stack([lay_mau(px, U[:, :2]*(1-k)+U[:, 2:]*k) for k in t], 1); khac = np.abs(C-C[:, :1]).max((1, 2)) > .10
        D = [e for e, k in zip(E, khac) if k]
        if not D: break
        bmesh.ops.subdivide_edges(b, edges=D, cuts=1); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    ra = bpy.data.meshes.new('min'); b.to_mesh(ra); b.free(); return ra


def ten_bo(goc, vl, lo, hi):
    """Mảnh này thuộc bộ phận nào. lo, hi: hộp bao theo mét của tệp gốc."""
    x = 'T' if lo[0] > -.05 else 'P' if hi[0] < .05 else ''; t = (lo+hi)/2
    if goc.startswith('Banh'): return 'banh' if 'truoc_P' in goc else None
    if goc == 'Ham_duoi': return 'ham'
    if goc == 'Lua_ong_xa': return 'lua'
    if goc == 'Xe': return 'truc'
    if vl == 'Mat': return 'mat_'+x
    if vl == 'Dong_tu' and lo[1] < -2.4 and .3 < abs(t[0]) < .6: return 'nguoi_'+x
    if vl == 'Son_tron' and hi[1] < -2.0 and lo[2] > 2.28 and hi[2] > 2.8: return 'may_'+x
    if vl == 'Den' and lo[1] < -2.4 and hi[2] > 2.9: return 'may_'+x
    if vl == 'Sung': return 'sung'
    if vl == 'Son_tron' and lo[1] > 1.3 and hi[2] > 3.4: return 'vay'
    if lo[2] > 3.5 and -.5 < t[1] < .3 and abs(t[0]) < .55: return 'den'
    if lo[1] > -2.1 and hi[1] < -.35 and lo[2] > 2.62 and abs(t[0]) < 1.15 and not (vl == 'Den' and abs(t[0]) > .9): return 'dong_co'
    if vl == 'Thep' and abs(t[0]) > 1.0 and hi[2] > 2.55: return 'gai'
    return 'than'


def chay(vao, ra, ti_le=.745):
    canh_moi(); bpy.ops.import_scene.gltf(filepath=vao); bpy.context.view_layer.update(); D = {}; vls = []; dem = {}
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        goc = o.parent.name if o.parent else o.name; m = o.data.materials[0]; vl = m.name.split('.')[0]; anh = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None); me = o.data
        if anh:
            W, H = anh.size; px = np.array(anh.pixels[:], 'f4').reshape(H, W, 4)[..., :3]; me = chia_min(o.data, px)
            uv = np.empty(len(me.loops)*2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); c = lay_mau(px, uv.reshape(-1, 2)); c = np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
            L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); mau = np.zeros((len(me.vertices), 3)); k = np.zeros(len(mau)); np.add.at(mau, L, c); np.add.at(k, L, 1); mau /= np.maximum(k, 1)[:, None]
        else: mau = None
        v, F, dao = manh(me); M = np.array(o.matrix_world); v = v@M[:3, :3].T+M[:3, 3]; N = np.empty(len(me.vertices)*3); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)@M[:3, :3].T
        for d in np.unique(dao):
            fs = [F[i] for i in np.flatnonzero(dao == d)]; u = np.unique(np.concatenate(fs)); b = ten_bo(goc, vl, v[u].min(0), v[u].max(0))
            if b is None: continue
            doi = {int(a): i for i, a in enumerate(u)}; T = [(f[0], f[i], f[i+1]) for f in fs for i in range(1, len(f)-1)]; dem.setdefault((b, vl), []).append((v[u]*ti_le, np.array([[doi[int(q)] for q in t] for t in T]), N[u], None if mau is None else mau[u]))
    for i, ((b, vl), ds) in enumerate(sorted(dem.items())):
        n = np.cumsum([0]+[len(q[0]) for q in ds]); D[f'{b}|{vl}|v'] = np.vstack([q[0] for q in ds]).astype('f4'); D[f'{b}|{vl}|f'] = np.vstack([q[1]+k for q, k in zip(ds, n)]).astype('i4'); D[f'{b}|{vl}|n'] = (np.vstack([q[2] for q in ds])*127).round().astype('i1')
        if ds[0][3] is not None: D[f'{b}|{vl}|c'] = (np.clip(np.vstack([q[3] for q in ds]), 0, 1)**.5*255).round().astype('u1')
        print(f'{b:10} {vl:10} {len(ds):3} mảnh {n[-1]:6} đỉnh')
    for o in bpy.data.objects:
        if o.type == 'EMPTY': D['goc|'+o.name] = np.array(o.matrix_world.translation)*ti_le
    np.savez_compressed(ra, **D); print(round(os.path.getsize(ra)/1e6, 2), 'MB')


# ───────────────────────── Dựng thẳng từ mã gốc của xe (tv2.py) ─────────────────────────
O_LUOI = 2e-4      # bước làm tròn toạ độ khi cất, mét: 0,2 mm, mắt không thấy
NHE_TV2 = [('smooth=True,bev=0,seg=3', 'smooth=True,bev=0,seg=2'), ('ob(n,vs,fs,m,par,bev=.008,seg=2)', 'ob(n,vs,fs,m,par,bev=.008,seg=1)'),
    ('for i in range(25): a=pi/2*i/24*1.28', 'for i in range(19): a=pi/2*i/18*1.28'), ('.46,.066,.115,13,1.3,.70', '.46,.066,.115,10,1.3,.70'),      # chỗ khuất hoặc nhỏ xíu thì bớt tam giác, chỗ nhìn thấy giữ nguyên
    ('N=vong*14', 'N=vong*9'), ('cos(i/14*2*pi)+q*sin(i/14*2*pi)', 'cos(i/9*2*pi)+q*sin(i/9*2*pi)'), ('for i in range(N+1)],d,m,par,k=8)', 'for i in range(N+1)],d,m,par,k=6)'),
    ("ob('Gai_lop',vs,fs,LOP,G,bev=.010,seg=2)", "ob('Gai_lop',vs,fs,LOP,G,bev=.012,seg=1)"), ('for w in np.linspace(0,2*pi,21)],r*.27,m,par,k=8)', 'for w in np.linspace(0,2*pi,13)],r*.27,m,par,k=6)'),
    ('    xs=[q[0] for q in S]; a,b=sub', "    K,N={'Loi_do':(90,20),'Vom':(90,20),'San':(80,8),'Mep':(150,10),'Loi':(130,16),'Loi_duoi':(130,16),'Thung':(124,36) if K>150 else (K,24),'Ham':(130,40),'Mui':(130,40),'Giap_ham':(130,24),'Ham_tren':(150,48),'Cabin':(150,40),'Than_sau':(150,44),'Hong_truoc':(150,48)}.get(n,(K,N))\n    xs=[q[0] for q in S]; a,b=sub")]


CAT_SON = ('Thung', 'Mui', 'Ham', 'Than', 'Cabin', 'Ham_tren', 'Mom', 'Than_sau', 'Hong_truoc', 'Vom_sau', 'Vay')      # mảng sơn lớn: mép vết tróc, mảng màu cắt thẳng vào lưới; món nhỏ thì sơn trơn


class _Du(Exception): pass


def _tach_canh(V, N, F, g, nho, lan=6):
    """Chẻ nhỏ các tam giác có đường mức g = 0 chạy qua tới khi cạnh ngắn hơn nho. g: hàm của toạ độ."""
    G = g(V)
    for _ in range(lan):
        E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); s = np.sort(E, 1); qua = (G[E[:, 0]] > 0) != (G[E[:, 1]] > 0); dai = np.linalg.norm(V[E[:, 0]]-V[E[:, 1]], axis=1) > nho; tg = qua.reshape(3, -1).any(0); chon = dai & np.tile(tg, 3)
        if not chon.any(): break
        k = {}; moi = []
        # đỉnh trùng chỗ mà khác pháp tuyến phải cùng chẻ: khoá theo toạ độ
        P = np.round(V/1e-5).astype(np.int64); cho = {tuple(sorted((tuple(P[a]), tuple(P[b])))) for a, b in s[chon]}
        co = np.array([tuple(sorted((tuple(P[a]), tuple(P[b])))) in cho for a, b in s]).reshape(3, -1).T; n = len(V); ra = []
        def giua(a, b):
            q = (min(a, b), max(a, b))
            if q not in k: k[q] = n+len(moi); moi.append(q)
            return k[q]
        for (a, b, c), (x, y, z) in zip(F.tolist(), co.tolist()):
            m = x+y+z
            if not m: ra.append((a, b, c)); continue
            while not x or (m == 2 and z and not y): a, b, c, x, y, z = b, c, a, y, z, x      # xoay cho cạnh ab là cạnh chẻ
            p = giua(a, b)
            if m == 1: ra += [(a, p, c), (p, b, c)]
            elif m == 2: q = giua(b, c); ra += [(p, b, q), (a, p, q), (a, q, c)]
            else: q, r = giua(b, c), giua(c, a); ra += [(a, p, r), (p, b, q), (r, q, c), (p, q, r)]
        m = np.array(moi); v = (V[m[:, 0]]+V[m[:, 1]])/2; nn = N[m[:, 0]]+N[m[:, 1]]; V, N, F = np.vstack([V, v]), np.vstack([N, nn/np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]]), np.array(ra); G = np.r_[G, g(v)]
    return V, N, F, G


def cat_muc(V, N, F, g, nho=.02):
    """Cắt lưới theo đường mức g = 0: hai bên là hai mảnh có đỉnh riêng nên mép màu sắc như cắt giấy. Trả về V, N, F, bên (True: g > 0) của từng đỉnh."""
    V, N, F, G = _tach_canh(V, N, F, g, nho); d = G > 0; ra, them, kh = [], [], {}; n = len(V); ben = d.tolist()
    def diem(a, b, phia):
        q = (min(a, b), max(a, b), phia)
        if q not in kh: a, b = q[:2]; t = min(.98, max(.02, G[a]/(G[a]-G[b]))); kh[q] = n+len(them); nn = N[a]*(1-t)+N[b]*t; them.append((*(V[a]*(1-t)+V[b]*t), *nn/max(np.linalg.norm(nn), 1e-9))); ben.append(phia)
        return kh[q]
    for a, b, c in F.tolist():
        x, y, z = d[a], d[b], d[c]
        if x == y == z: ra.append((a, b, c)); continue
        while not (x != y and x != z): a, b, c, x, y, z = b, c, a, y, z, x      # a đứng một mình
        x = bool(x); ra += [(a, diem(a, b, x), diem(a, c, x)), (diem(a, b, not x), b, c), (diem(a, b, not x), c, diem(a, c, not x))]
    if them: q = np.array(them); V, N = np.vstack([V, q[:, :3]]), np.vstack([N, q[:, 3:]])
    return V, N, np.array(ra), np.array(ben)


def _do_cong(V, N, F):
    """Độ lồi của mặt tại từng đỉnh (1/m), để vết mòn nằm đúng ở cạnh."""
    _, k = np.unique(np.round(V, 5), axis=0, return_inverse=True); k = k.ravel(); m = k.max()+1; n = np.zeros((m, 3)); np.add.at(n, k, N); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; P = np.zeros((m, 3)); P[k] = V
    E = k[np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])]; E = np.unique(np.sort(E, 1), axis=0); E = E[E[:, 0] != E[:, 1]]; d = P[E[:, 1]]-P[E[:, 0]]; kv = ((n[E[:, 1]]-n[E[:, 0]])*d).sum(1)/((d*d).sum(1)+1e-9); c, t = np.zeros(m), np.zeros(m); np.add.at(c, E.ravel(), np.repeat(kv, 2)); np.add.at(t, E.ravel(), 1); t = np.maximum(t, 1); c /= t
    for _ in range(2): q = np.zeros(m); np.add.at(q, E[:, 0], c[E[:, 1]]); np.add.at(q, E[:, 1], c[E[:, 0]]); c = c*.4+q/t*.6      # vuốt đều, kẻo tam giác mảnh ở mép khoét thành vệt răng cưa
    return c[k]


def _son_xe(ten, g):
    """Cách sơn từng xe: hàm mảng (V, N, độ lồi) -> trường mảng màu, và màu hai bên. Trả về (trường hoặc None, hàm màu(V, N, c, bên) -> (màu còn lại, phần sơn thân))."""
    fb, V3, L3 = g['fb'], g['V'], g['L3']; fbm = lambda V, t, o=4, d=(0, 0, 0): np.array([fb(V3(p)+V3(d), t, o) for p in V.tolist()]) if len(V) else np.zeros(0); bk = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); c_ = lambda h: L3(h)[None]
    def tron(w, m, a, mau): a = a[:, None]; return w*(1-a[:, 0]), m*(1-a)+mau*a      # phủ thêm một lớp màu lên trên
    if ten == 'xe_buyt':
        den, gi, bun = L3('#211f22'), L3('#6b3418'), L3('#4a3220')
        def mau(V, N, c, b):
            s = 1+.10*fbm(V, 1.8)+.04*fbm(V, 16, 2); w, m = s.copy(), np.zeros((len(V), 3)); k = np.where((fbm(V, 2., 2) > .12)[:, None], gi, den)*(1+.25*fbm(V, 12, 3))[:, None]; w, m = tron(w, m, b, k)
            w, m = tron(w, m, .8*bk(13, 24, c+13*fbm(V, 8, 3)), den*1.3); return tron(w, m, .30*bk(.2, .95, (3.2-V[:, 2])*.25+.6*fbm(V, 1.5, d=(0, 9, 0))), bun)
        return lambda V: fbm(V, 3.6, 2, (4, 1, 0))-.42, mau
    if ten == 'xe_ham_doc':
        tim, bun, sang = L3('#5a1f9a'), L3('#3d2413'), L3('#b7e39a')
        def mau(V, N, c, b):
            s = 1+.16*fbm(V, 5, 3); w, m = s.copy(), np.zeros((len(V), 3)); w, m = tron(w, m, b, tim*s[:, None])
            w, m = tron(w, m, .55*bk(.1, .6, fbm(V, 2.6, d=(7, 0, 0))+.35*(1.9-V[:, 2])), bun); return tron(w, m, .6*bk(8, 18, c+9*fbm(V, 7, 2)), sang)
        return lambda V: fbm(V, 1.3, 3)+.16*(V[:, 2]-3.75)-.135, mau
    if ten == 'xe_can_cau':
        bn = L3('#6a4526')
        def mau(V, N, c, b): s = 1+.07*fbm(V, 1.6)+.03*fbm(V, 18, 2); return tron(s, np.zeros((len(V), 3)), .26*bk(.15, 1., (3.1-V[:, 2])*.45+.5*fbm(V, 2.2)), bn)
        return None, mau
    gi, bui, lot = L3('#6e3217'), L3('#8a5a42'), L3('#c9b7a8')
    def mau(V, N, c, b):
        s = 1+.18*fbm(V, 2.2)+.07*fbm(V, 16, 2); w, m = s.copy(), np.zeros((len(V), 3)); w, m = tron(w, m, b, gi*(1+.35*fbm(V, 12, 3))[:, None])
        w, m = tron(w, m, .7*bk(14, 25, c+13*fbm(V, 9, 3))*bk(.12, .30, np.abs(np.hypot(V[:, 1]+1.5, V[:, 2]-1.60)-.92)), lot*.55); return tron(w, m, .45*bk(.1, .85, (2.35-V[:, 2])*.55+.55*fbm(V, 1.8, d=(0, 9, 0))+.18*np.maximum(N[:, 2], 0)), bui)
    return lambda V: fbm(V, 3.0, 2, (4, 1, 0))+.10*(2.3-V[:, 2])-.39, mau


def _bo_phan(ten, cha, vat, vl, t):
    """Mảnh tên vat thuộc bộ phận nào của xe; t: tâm mảnh trong hệ thân xe. None: bỏ, app tự dựng (mí mắt, môi) hoặc trùng bánh."""
    b = 'T' if t[0] > 0 else 'P'
    if cha.startswith('Banh'): return 'banh' if cha == 'Banh_truoc_P' else None
    if cha == 'Xe': return 'truc'
    if cha.startswith('Cua_'): return 'cua' if cha == 'Cua_P' else None
    if ten == 'xe_buyt':
        if vat == 'Mat': return 'mat_'+b
        if vat == 'Long_mat': return 'nguoi_'+b
        if vat == 'Giap' and vl == 'Toi_gi' and t[1] < -1.75 and 3.2 < t[2] < 4.1 and abs(t[0]) < 1.: return 'may_'+b
    if ten == 'xe_ham_doc':
        if vat in ('Mat', 'Dong_tu', 'May'): return {'Mat': 'mat_', 'Dong_tu': 'nguoi_', 'May': 'may_'}[vat]+b
        if vat in ('Mang', 'Xich', 'Khuyen') and cha == 'Than_xe': return None      # màng má, xích: co theo hai hàm, _mem dựng
        if cha == 'Ham_tren': return 'hamtren'
    if ten in ('xe_can_cau', 'xe_co_gia'):
        if vat in ('Mi_tren', 'Mi_duoi', 'Moi', 'Trong_mieng', 'Hoc_mieng') or vat == 'Rang' and ten == 'xe_co_gia': return None
        if vat == 'Soc' and t[1] < -.4 and t[2] > 3.1: return 'may_'+b      # vằn trên trán là lông mày
        if vat == 'Khung' and ten == 'xe_co_gia': return 'ham'
        if vat in ('Mat', 'Iris', 'Dong_tu', 'Sang'): return ('mat_' if vat == 'Mat' else 'nguoi_')+b
    return {'Ham_duoi': 'ham', 'Ham_tren': 'hamtren'}.get(cha, 'than')


MIENG_MEM = {      # miệng nhựa dẻo đổi nét được: tâm, lỗ khoét trên vỏ (nửa rộng, lên, xuống), môi lúc thường, bán kính môi trên và dưới, sâu
    'xe_can_cau': dict(z=1.95, lo=(.78, .34, .45), w=.60, hu=.215, hl=.215, cong=-.10, nga=-.07, moi=(.080, .080), sau=.42, vat=('Mom',), vl='Moi', trong='Nuou', mu=(.75, .85),
        nut=dict(cuoi=dict(w=.68, cong=.15, hl=.235, nga=-.03), buon=dict(w=.52, cong=-.27, hu=.24, hl=.17, nga=-.02), tron=dict(w=.30, hu=.24, hl=.24, cong=0., nga=0.), ham=dict(w=.57, hu=.25, hl=.345, cong=-.06, nga=-.04))),
    'xe_co_gia': dict(z=1.90, lo=(.60, .27, .30), w=.49, hu=.155, hl=.13, cong=-.07, nga=0., moi=(.050, .036), sau=.40, vat=('Hong_truoc', 'Mui'), vl='Son', trong='Den', mu=(.62, .80),
        nut=dict(cuoi=dict(w=.525, cong=.10, hl=.17), buon=dict(w=.44, cong=-.18, hu=.19, hl=.08), tron=dict(w=.27, hu=.18, hl=.18, cong=0.), ham=dict(w=.47, hu=.20, hl=.25, cong=-.03)))}


def _lo(M): return lambda V: np.where(V[:, 1] < -1.5, (np.abs(V[:, 0]/M['lo'][0])**2.6+np.abs((V[:, 2]-M['z'])/np.where(V[:, 2] > M['z'], M['lo'][1], M['lo'][2]))**2.6)**(1/2.6)-1, 1.)      # âm: trong lỗ khoét


def _mieng_mem(M, sau):
    """Má, môi, lòng miệng thành từng vòng quanh miệng. sau(x, z): y của mặt vỏ. Trả về {tên: (V, F, {nút: V})} và hàm mép môi trên(x, nút)."""
    n = 120; t = np.linspace(0, 2*math.pi, n, endpoint=False); C, S = np.cos(t), np.sin(t); mu = lambda v, e: np.sign(v)*np.abs(v)**e; W, hT, hB = M['lo']; sau = np.vectorize(sau)
    ngoai = np.stack([W*mu(C, 2/2.6), M['z']+np.where(S > 0, hT, hB)*mu(S, 2/2.6)], 1)*1.
    def dang(**kw):
        q = {**{k: M[k] for k in ('w', 'hu', 'hl', 'cong', 'nga')}, **kw}; x = q['w']*mu(C, M['mu'][0]); z = M['z']+np.where(S > 0, q['hu'], q['hl'])*mu(S, M['mu'][1])+q['cong']*(x/q['w'])**2+q['nga']*x/q['w']*M['w']; c = np.stack([x, z], 1); T = np.roll(c, -1, 0)-np.roll(c, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; b = np.stack([T[:, 1], -T[:, 0]], 1); r = np.where(S > 0, M['moi'][0], M['moi'][1]); r = np.convolve(np.r_[r[-9:], r, r[:9]], np.ones(19)/19, 'valid')
        kh = lambda P, dy=0.: np.stack([P[:, 0], sau(P[:, 0], P[:, 1])+dy, P[:, 1]], 1); rim = c+b*(r*.9)[:, None]; A_ = [kh(ngoai*(1-u)+rim*u, -.004*(0 < u)) for u in np.linspace(0, 1, 12)]; y0 = kh(c)[:, 1]
        y0 = np.convolve(np.r_[y0[-4:], y0, y0[:4]], np.ones(9)/9, 'valid'); m = [np.stack([c[:, 0]+b[:, 0]*r*math.cos(a), y0-.012-r*math.sin(a)*.95, c[:, 1]+b[:, 1]*r*math.cos(a)], 1) for a in np.linspace(-.5, math.pi+.45, 17)]
        g = np.array([0., M['z']+(q['hu']-q['hl'])/2]); tr = [np.stack([*(g+(c-g)*k).T, y0+d], 1)[:, [0, 2, 1]] for k, d in ((1.0, .03), (.99, .09), (.97, .18), (.90, .30), (.70, M['sau']), (.35, M['sau']+.04), (0., M['sau']+.05))]; return A_, m, tr
    nen = dang(); nut = {k: dang(**v) for k, v in M['nut'].items()}; ra = {}
    def vong(k): F = []; [F.extend([(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n), (j*n+i, (j+1)*n+(i+1) % n, (j+1)*n+i)]) for j in range(k-1) for i in range(n)]; return np.array(F)
    for i, ten in enumerate(('ma', 'moi', 'long')): ra[ten] = np.vstack(nen[i]), vong(len(nen[i])), {k: np.vstack(v[i]) for k, v in nut.items()}
    def tren(x, k=None): q = {**{a: M[a] for a in ('w', 'hu', 'cong')}, **(M['nut'][k] if k else {})}; u = np.clip(np.abs(x)/q['w'], 0, .98); return M['z']+q['hu']*(1-u**(2/M['mu'][0]))**(M['mu'][1]/2)+q['cong']*u*u
    return ra, tren


def _min_doc(P, n):
    """Vuốt mịn một đường ít điểm thành n điểm cong đều -> (các điểm, cột đầu)."""
    from scipy.interpolate import PchipInterpolator
    P = np.array([tuple(p) for p in P], float); Q = PchipInterpolator(np.linspace(0, 1, len(P)), P)(np.linspace(0, 1, n)); return [tuple(q) for q in Q], Q[:, 0]


def _mem_ham_doc(g, ra_):
    """Màng má và xích của Hàm Độc ở hai thế hàm: thường và há hết cỡ."""
    V, M_, rad, thon, H = (g[k] for k in ('V', 'M', 'rad', 'thon', 'H')); X = lambda d: M_.Translation(H)@M_.Rotation(rad(d), 4, 'X')@M_.Translation(-H); pi, sin, cos = math.pi, math.sin, math.cos
    def lay(ham):
        for o in [o for o in bpy.data.objects if o.name.startswith('_tam')]: bpy.data.objects.remove(o)
        XT, XD = X(HAM_DOC['tren'][ham]), X(HAM_DOC['duoi'][ham]); mang, xich = [], []; truoc = set(bpy.data.objects)
        for s in (1, -1):
            N = 18
            for lop in (0, 1):
                for i in range(N+1):
                    t = i/N; u = XT@V(thon(V((s*.90, -.30-.85*t, 2.12)))); d = XD@V(thon(V((s*.90, -.30-.85*t, 1.94))))
                    for j in range(N+1): q = j/N; p = u.lerp(d, q); p.y += .75*t*sin(pi*q); p.x -= s*(.10*sin(pi*q)*t+.05*lop); mang.append(tuple(p))
            a = XT@V(thon(V((s*.92, -1.35, 2.02)))); b = V((s*.92, -.10, 2.25)); g['xich'](a, b, .30*(a-b).length/1.45, g['NAU'], 15, .068); g['tube']('Khuyen', [a+V((.0, .09*cos(w), .09*sin(w))) for w in np.linspace(0, 2*pi, 25)], .026, g['NAU'], k=8)
        n = 0; Fx = []
        for o in [o for o in bpy.data.objects if o not in truoc]:
            me = o.data; me.calc_loop_triangles(); xich += [tuple(v.co) for v in me.vertices]; Fx += [tuple(i+n for i in t.vertices) for t in me.loop_triangles]; n += len(me.vertices); bpy.data.objects.remove(o)
        return np.array(mang), np.array(xich), np.array(Fx)
    a, b = lay(0), lay(1); N = 19; F = []
    for s in range(2):
        for lop in range(2):
            k = (s*2+lop)*N*N; F += [f if (lop+s) % 2 else f[::-1] for i in range(N-1) for j in range(N-1) for f in ((k+i*N+j, k+i*N+j+1, k+(i+1)*N+j+1), (k+i*N+j, k+(i+1)*N+j+1, k+(i+1)*N+j))]
        u, d = s*2*N*N, (s*2+1)*N*N; e = [i*N+N-1 for i in range(0)]+[(N-1)*N+j for j in range(N)]; F += [f for p, q in zip(e, e[1:]) for f in ((u+p, u+q, d+q), (u+p, d+q, d+p))]      # mép trước của màng dày
    ra_['mem', 'Loi'] = [(a[0], np.array(F), {'ham': b[0]})]; ra_['xich', 'Xich'] = [(a[1], a[2], {'ham': b[1]})]


HAM_DOC = dict(tren=(-19., -39.), duoi=(5., 15.))      # độ mở của hai hàm Hàm Độc: lúc thường, lúc há hết


def tu_ma(thu_muc, ten, ra):
    """Chạy mã gốc của xe tới chỗ xuất tệp, lấy từng mảnh kèm tên, khoét miệng, sơn, rồi cất."""
    tv = open(os.path.join(thu_muc, 'tv2.py'), encoding='utf-8').read(); ma = open(os.path.join(thu_muc, ten+'.py'), encoding='utf-8').read(); g = {'__name__': 'xe'}
    for a, b in NHE_TV2: assert a in tv, a; tv = tv.replace(a, b)
    ma = ma.replace("exec(open('tv2.py').read())", 'exec(_TV2)').replace('\nxuat(', '\n_XUAT(').replace('c.extrude=day', 'c.extrude=day;c.resolution_u=3')
    ma = ma.replace("(g*1.05,y+.05,1.78),26); tube('Ong_u',P,[.125+.010*(k%2) for k in range(26)],GI,k=18)", "(g*1.05,y+.05,1.78),20); tube('Ong_u',P,[.125+.010*(k%2) for k in range(20)],GI,k=14)")
    for a, b in (("SON,'y',3.0,(.16,0))", "SON,'y',3.0,(.196,0))"), ("(g*.55,.45,1.72),(.20,8.0,.26)", "(g*.55,1.45,1.72),(.20,6.0,.26)"), ("for y in(-3.2,-1,.2,2.6,4.3): box('Ng'", "for y in(-1.4,-.6,.2,2.6,4.3): box('Ng'"), ("return L3('#d3121f')*(1+.5*fb(p,7,3)),0", "return L3('#d3121f')*(1+.10*fb(p,3,2)),0"), ("],.016,SON,k=8)", "],[.002,.009]+[.016]*36+[.009,.002],SON,k=8)"),
                 ("(.95,.16),(1,.02)];vs=[];fs=[];k=18", "(.95,.16),(1,.02)];pr=_RANG(pr);vs=[];fs=[];k=24")): ma = ma.replace(a, b)      # dầm gầm không chọc vào miệng, răng tròn đều, gờ nổi vuốt đầu
    ma = ma.replace('20)],.022,SON,k=10)', '20)],[.003,.016]+[.022]*18,SON,k=10)')
    def cat(ten_, L, bang): g['_bang'], g['_L'] = bang, L; raise _Du
    g.update(_TV2=tv, _XUAT=cat, _RANG=lambda pr: _min_doc(pr, 15)[0])
    try: exec(compile(ma, ten, 'exec'), g)
    except _Du: pass
    L, bang = g['_L'], g['_bang']; D_ = bpy.data; ho = D_.objects; g['THAN'].location.z = L
    for k in ('Ham_duoi', 'Ham_tren'):
        if k in ho: ho[k].rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); M = MIENG_MEM.get(ten); gom = {}; vls = {}; son = _son_xe(ten, g)
    for o in [o for o in ho if o.type == 'MESH']:
        vat = o.name.split('.')[0]; me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); m = o.data.materials[0]; vl = m.name.split('.')[0]; cha = o.parent.name
        n = len(me.loops); dv = np.empty(n, int); me.loops.foreach_get('vertex_index', dv); N = np.empty(n*3); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3); P = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); T = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('loops', T)
        W = np.array(o.matrix_world); b = _bo_phan(ten, cha, vat, vl, (P@W[:3, :3].T+W[:3, 3]).mean(0)-(0, 0, L)); vls[vl] = m; lap = P
        if b is None: continue
        if vat == 'Luoi' and ten == 'xe_ham_doc': P = P+(0, 0, .07)      # lưỡi nằm hẳn trên sàn miệng, không cắt ngang nó
        if b == 'cua': W = np.array(o.matrix_local)
        P = P@W[:3, :3].T+W[:3, 3]; R = np.linalg.inv(W[:3, :3]); N = N@R; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        q, i, k = np.unique(np.c_[dv, np.round(N*60)], axis=0, return_index=True, return_inverse=True); V, N, F = P[dv[i]], N[i], k.ravel()[T].reshape(-1, 3)      # đỉnh tách theo pháp tuyến: cạnh vát giữ đúng bóng
        if vat == 'Mui' and ten == 'xe_co_gia':      # chóp mũi phẳng lì, mỏng: nặn cong ra trước và lên xuống cho tròn
            q = np.clip((-2.02-V[:, 1])/.18, 0, 1); q = q*q*(3-2*q); z_ = V[:, 2]-L-2.2; V = V.copy(); V[:, 1] -= q*np.maximum(0, .07*(1-(V[:, 0]/.62)**2)-.5*z_**2); N = N+np.stack([q*V[:, 0]*.36, 0*q, q*z_*1.0], 1); N /= np.linalg.norm(N, axis=1)[:, None]
        if M and vat in M['vat']: V, N, F, be = cat_muc(V-(0, 0, L), N, F, _lo(M if vat != 'Mui' else {**M, 'lo': (.56, .19, .30)}), .03); F = F[be[F].all(1)]; u, k = np.unique(F, return_inverse=True); V, N, F = V[u]+(0, 0, L), N[u], k.reshape(-1, 3)
        gom.setdefault((b, vl, vat in CAT_SON), []).append((V, N, F, lap[dv[i]] if vl == 'Lop' else None))
    D = {}; them = {}
    if M:
        from mathutils.bvhtree import BVHTree
        vs, fs, n = [], [], 0
        for o in ho:
            if o.type == 'MESH' and o.name.split('.')[0] in M['vat']: me = o.data; vs += [v.co for v in me.vertices]; fs += [[n+i for i in p.vertices] for p in me.polygons]; n += len(me.vertices)
        cay = BVHTree.FromPolygons(vs, fs)
        def sau(x, z): h = cay.ray_cast(Vector((x, -9, z)), Vector((0, 1, 0)))[0]; return h.y if h else -2.1
        K, tren = _mieng_mem(M, sau); them['ma', 'Son'] = [K['ma']]; them['moi', M['vl']] = [K['moi']]; them['mieng', M['trong']] = [K['long']]; D['mieng'] = np.array([M['z']+L, M['w'], M['hu'], sau(0, M['z'])])
        if ten == 'xe_co_gia':      # răng mạ crôm đi theo môi trên
            for i, x in enumerate((-.39, -.26, -.13, 0, .13, .26, .39)):
                l = (.20, .24, .20, .25, .21, .24, .19)[i]; y = -2.36+.05*(abs(x)/.6)**2; Q = lambda x, z: [(x, y, z+.02), (x, y-.02, z-l*.35), (x, y-.02, z-l*.75), (x, y-.005, z-l)]; z0 = float(tren(x))-.01; o = g['tube']('Rang', _min_doc(Q(x, z0), 15)[0], [(.050+.014*min(1, u/.4))*max(.06, 1-max(0, (u-.45)/.55)**2.8)**.5 for u in np.linspace(0, 1, 15)], g['CROM'], k=28); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); V = np.array([v.co for v in me.vertices]); F = np.array([t.vertices for t in me.loop_triangles])
                them.setdefault(('rangtren', 'Crom'), []).append((V, F, {k: V+(x*(M['nut'][k]['w']/M['w']-1)*(.9 if k == 'tron' else 1), 0, float(tren(x*M['nut'][k]['w']/M['w'], k))-.01-z0) for k in M['nut']})); ho.remove(o)
    if ten == 'xe_ham_doc': _mem_ham_doc(g, them)
    def to(vl, V, N, F, lap, lon):      # -> V, N, F, màu còn lại, phần sơn
        f = bang.get(vl)
        if f is None: return V, N, F, None, None
        if f is g.get('fson'):
            truong, mau = son; be = np.zeros(len(V)) if vl != 'Mam' else np.clip(truong(V)/.07+.5, 0, 1)
            if truong and lon: V, N, F, be = cat_muc(V, N, F, truong, .07 if ten == 'xe_buyt' else .055)
            c = _do_cong(V, N, F); m, w = mau(V, N, c, be.astype(float))[::-1]; return V, N, F, m, w
        c = _do_cong(V, N, F); return V, N, F, np.array([f(Vector(p), float(k), n)[0] for p, k, n in zip(V if lap is None else lap, c, N)]), None
    def cat_(b, vl, V, N, F, mau, w, nut=None):
        k = f'{b}|{vl}|'; u, i = np.unique(F, return_index=True); thu = u[np.argsort(i)]; doi = np.zeros(len(V), int); doi[thu] = np.arange(len(thu)); F = doi[F]; q = lambda X: np.round(X[thu]/O_LUOI).astype('<i2')      # đánh số đỉnh theo thứ tự gặp: nén nhỏ hẳn
        D[k+'v'] = q(V); D[k+'f'] = np.diff(F.ravel(), prepend=0).astype('<i4'); D[k+'n'] = np.round(N[thu]*127).astype('i1')
        if mau is not None: D[k+'c'] = (np.clip(mau[thu], 0, 1)**.5*255).round().astype('u1')
        if w is not None: D[k+'w'] = (np.clip(w[thu], 0, 1.27)*200).round().astype('u1')
        for a, X in (nut or {}).items(): D[f'{k}k_{a}'] = q(X-V)
        print(f'{b:10} {vl:10} {len(F):7} tam giác {len(thu):7} đỉnh', flush=True); return len(F)
    so = {}
    ket = {}
    for (b, vl, lon), ds in sorted(gom.items()):
        n = np.cumsum([0]+[len(x[0]) for x in ds]); V, N, F = np.vstack([x[0] for x in ds]), np.vstack([x[1] for x in ds]), np.vstack([x[2]+k for x, k in zip(ds, n)]); ket.setdefault((b, vl), []).append(to(vl, V, N, F, np.vstack([x[3] for x in ds]) if ds[0][3] is not None else None, lon))
    for (b, vl), ds in ket.items():
        n = np.cumsum([0]+[len(x[0]) for x in ds]); V, N, m, w = (None if ds[0][j] is None else np.concatenate([x[j] for x in ds]) for j in (0, 1, 3, 4)); F = np.vstack([x[2]+k for x, k in zip(ds, n)]); so[b] = so.get(b, 0)+cat_(b, vl, V, N, F, m, w)
    for (b, vl), ds in them.items():
        n = np.cumsum([0]+[len(x[0]) for x in ds]); d = np.array([0, 0, L]); V, F = np.vstack([x[0] for x in ds])+d, np.vstack([x[1]+k for x, k in zip(ds, n)]); nut = {k: np.vstack([x[2][k] for x in ds])+d for k in ds[0][2]}
        fn = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, j], fn) for j in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        if b == 'ma':      # mép ngoài của má nối với vỏ: lấy đúng hướng mặt vỏ để không lộ đường ghép
            e = .035; Q = V-d; g_ = np.array([((sau(x+e, z)-sau(x-e, z))/(2*e), -1., (sau(x, z+e)-sau(x, z-e))/(2*e)) for x, _, z in Q.tolist()]); g_ /= np.linalg.norm(g_, axis=1)[:, None]; w_ = np.clip(1.25-np.repeat(np.arange(12), 120)/8, 0, 1)[:, None]; N = N*(1-w_)+g_*w_; N /= np.linalg.norm(N, axis=1)[:, None]
        if b == 'mieng': N[-360:] = (0, -1, 0)
        f = bang.get(vl); m = w = None
        if f is g.get('fson') and f:
            m, w = son[1](V, N, np.zeros(len(V)), (son[0](V) > 0)*1. if son[0] else np.zeros(len(V)))[::-1]
        elif f: m = np.array([f(Vector(p), 0., k)[0] for p, k in zip(V, N)])
        vls.setdefault(vl, next(q for q in D_.materials if q.name.split('.')[0] == vl)); so[b] = so.get(b, 0)+cat_(b, vl, V, N, F, m, w, nut)
    for o in ho:
        if o.type == 'EMPTY': D['goc|'+o.name] = np.array(o.matrix_world.translation); D['mt|'+o.name] = np.array(o.matrix_world)
    V_ = {}
    for k, m in vls.items(): I = m.node_tree.nodes['Principled BSDF'].inputs; V_[k] = dict(mau=[round(x, 4) for x in I['Base Color'].default_value[:3]], nham=round(I['Roughness'].default_value, 3), kim_loai=round(I['Metallic'].default_value, 2), phu_bong=round(I['Coat Weight'].default_value, 2), phat_sang=round(I['Emission Strength'].default_value, 2) if sum(I['Emission Color'].default_value[:3]) < 2.99 or I['Emission Strength'].default_value > 0 else 0.)
    import json; D['vl'] = np.array(json.dumps(V_)); D['so_banh'] = np.array(sum(k.startswith('goc|Banh') for k in D)); tong = sum(so.values())+so['banh']*(int(D['so_banh'])-1)+so.get('cua', 0); np.savez_compressed(ra, **D); print(ten, 'tam giác cả xe', tong, '·', round(os.path.getsize(ra)/1e6, 2), 'MB', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'ma': tu_ma(*sys.argv[2:5]); sys.stdout.flush(); os._exit(0)
    chay(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:4]))
