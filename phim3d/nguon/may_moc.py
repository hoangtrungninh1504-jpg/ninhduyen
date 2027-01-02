"""Robot, quái vật dễ thương, người ngoài hành tinh, đồ vật sống có mặt và tay chân.

    r = dung(ct, cot)      # ct: công thức JSON, xem tuy_chon_may_moc.json; thiếu trường thì có mặc định
    r = dung(MAU['ly_tra_sua'], cot)

ct = {"loai": "robot"|"quai_vat"|"ngoai_hanh_tinh"|"do_vat"|"tu_do", "ma", "ten", "gia_tri": {...}, "khoi": [...], "khop_them": [...]}
Trả dict: khop, cha, da, cung, mat (hợp đồng ở DOT_2.md) và:
    he_so {khớp: k}      mặt nằm ngay trên thân (ly, sách, quái vật tròn): góc động tác của khớp nên nhân k cho đỡ vặn thân
    theo  {khớp phụ: (khớp gốc, hệ số)}   cặp tay thứ hai của quái vật bắt chước cặp chính
    loai_than, so_do     số đo cho động tác và IK
Đỉnh lưới ở toạ độ nhân vật lúc tư thế gốc (chữ T), mọi object để ma trận đơn vị. Mắt, mí, miệng, mày là con cháu của `mat`, đi theo khớp dau.

KHỐI GHÉP TỰ DO: ct['khoi'] = [{...}], chiều dài tính theo chiều cao nhân vật (1 = cao bằng nhân vật):
    hinh      hop | cau | tru | non | nang | vong
    co        [ngang x, sâu y, cao z] của khối (nang, tru, non: dài theo z; vong: vòng nằm trong mặt xz, y là bề dày)
    khop      khớp gắn vào (mọi tên khớp trong DOT_2.md hoặc khớp trong khop_them), mặc định dau
    vi_tri    tâm khối tính từ khớp, [x, y, z]; y âm là phía trước
    xoay      độ, quanh x rồi y rồi z
    mau, nham (0..1), kim_loai (0..1), sang (tự sáng 0..5)
    bo        bo góc của hop 0..1; thon: tỉ lệ đầu trên so với đầu dưới; cong: độ uốn của khối dài, uốn về phía -y của khối
    doi_xung  true: thêm một khối soi gương ở bên kia (khớp _T thành _P)
    be_mat    true: kéo khối về nằm đúng trên bề mặt theo hướng vi_tri, khỏi phải đo; chim: phần chìm vào trong (0..1, mặc định .15)
    mem       true: khối uốn theo thân thay vì gắn cứng vào một khớp
ct['khop_them'] = [{"ten": "phu_anten", "cha": "dau", "vi_tri": [x, y, z]}]   khớp phụ mới, vị trí tính từ khớp cha."""
import sys, os, json, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from math import pi, sin, cos, sqrt, radians as rad
from mathutils.bvhtree import BVHTree
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes
import thu as T_
from chung import vat_the, mesh, vat_lieu, bo_suu_tap, Vector
from thu import A, ell, cap, smin, doi, buoc, nhieu, pha, tron_mau, tien, ong, noi, lai_theo

GOC_NGUON = os.path.dirname(os.path.abspath(__file__))
NUT = dict(may=(0, -1, 1), cuoi=(.3, -1, 1), ham=(0, 0, 1), tron=(0, 0, 1), nham_mat=(0, 0, 1), nhin_x=(0, -1, 1), nhin_z=(0, -1, 1), buon=(0, 0, 1))
TIM_ANH = None      # hàm (tên) -> đường dẫn ảnh người dùng; phim.py đặt nếu ảnh nằm ở chỗ riêng


# ───────────────────────── công thức ─────────────────────────
_BANG = None
def bang(loai=None):
    global _BANG
    if _BANG is None:
        with open(os.path.join(GOC_NGUON, 'tuy_chon_may_moc.json'), encoding='utf-8') as f: _BANG = json.load(f)
    return _BANG['loai'] if loai is None else _BANG['loai'][loai]


def _la_mau(x): return isinstance(x, str) and len(x) == 7 and x[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in x[1:])


def du(ct):
    """Điền trường thiếu, giá trị lạ về mặc định hoặc về trong khoảng. Trả (loại, mã, tên, giá trị)."""
    loai = ct.get('loai') if ct.get('loai') in bang() else 'do_vat'; v = ct.get('gia_tri'); v = v if isinstance(v, dict) else ct; g = {}
    for t in bang(loai)['truong']:
        k, x, md = t['kieu'], v.get(t['ma']), t['mac_dinh']
        if k == 'chon': ok = x in [c['ma'] for c in t['chon']]
        elif k == 'so':
            ok = isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)
            if ok: x = float(min(t['max'], max(t['min'], x)))
        elif k == 'mau': ok = _la_mau(x) or (x == '' and md == '')
        elif k == 'bat': ok = isinstance(x, bool)
        else: ok = isinstance(x, str); x = '\n'.join(' '.join(''.join(c for c in d if c.isprintable()).split()) for d in x.split('\n')).strip()[:t['dai']] if ok else x
        g[t['ma']] = x if ok else md
    return loai, str(ct.get('ma') or 'mm'), str(ct.get('ten') or bang(loai)['ten']), g


def mau(h):
    """'#rrggbb' sRGB (hoặc bộ ba đã tuyến tính) -> tuyến tính."""
    if not isinstance(h, str): return tuple(h)
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)

def dam(c, k): return tuple(min(1., x*k) for x in c)
def lat_mau(a, b, t): return tuple(x*(1-t)+y*t for x, y in zip(a, b))
TRANG, DEN = (.93, .92, .90), (.018, .018, .024)


def vl(m, nham=.5, kim=0., sang=0., phu=0.):
    """Vật liệu một màu, dùng chung giữa các nhân vật."""
    m = tuple(round(float(x), 4) for x in m[:3]); k = (m, round(nham, 2), round(kim, 2), round(sang, 2), round(phu, 2))
    return vat_lieu(f'MM_{zlib.crc32(repr(k).encode()):08x}', m, nham, kim, sang, phu_bong=phu)

def vl_dinh(nham=.55, phu=0.):
    return vat_lieu(f'MMDinh_{nham:.2f}_{phu:.2f}', nham=nham, thuoc_tinh='Mau', phu_bong=phu)

def vl_kinh(m):
    """Nhựa, thuỷ tinh trong suốt (máy vẽ nhanh: loại kính)."""
    k = f'MMKinh_{zlib.crc32(repr(tuple(m)).encode()):08x}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    q = bpy.data.materials.new(k); q.use_nodes = True; c = q.node_tree; c.nodes.clear(); t, r = c.nodes.new('ShaderNodeBsdfTransparent'), c.nodes.new('ShaderNodeOutputMaterial')
    t.inputs[0].default_value = (*m, 1); c.links.new(t.outputs[0], r.inputs[0]); q.diffuse_color = (*m, 1); return q


# ───────────────────────── hình cơ bản: (đỉnh, mặt), kín, pháp tuyến ra ngoài ─────────────────────────
def Rx(a): return A([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])
def Ry(a): return A([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
def Rz(a): return A([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])

def ngoai(g):
    """Lật mặt nếu khối kín đang quay vào trong."""
    v, f = A(g[0], float), [list(q) for q in g[1]]; t = A([(q[0], q[i], q[i+1]) for q in f for i in range(1, len(q)-1)])
    c = v.mean(0); w = v-c; return (v, [q[::-1] for q in f]) if np.einsum('ij,ij->i', w[t[:, 0]], np.cross(w[t[:, 1]], w[t[:, 2]])).sum() < 0 else (v, f)

def dat(g, t=(0, 0, 0), R=None, s=1.):
    v = A(g[0])*s; v = v if R is None else v@A(R).T; return v+A(t), g[1]

def guong(g): return A(g[0])*(-1, 1, 1), [list(q)[::-1] for q in g[1]]

def cau(r=1., c=(0, 0, 0), n=24): return ngoai((lambda q: (q[0]*np.broadcast_to(r, 3)+A(c), q[1]))(tien([(max(sin(k), 1e-5), cos(k)) for k in np.linspace(0, pi, max(6, n//2)+1)], n, 'z')))

def bo_hop(co, bo=.03, m=4, chia=(1, 1, 1), c=(0, 0, 0)):
    """Hộp bo tròn cạnh; chia: số khúc trên phần phẳng mỗi trục (cần nhiều khi hộp phải uốn)."""
    h = A(co, float)/2; r = min(bo, *(h*.999)); i = h-r; ds = []; ke = np.tan(np.linspace(-pi/4, 0, m+1))
    for a in range(3): ds.append(A([(-i[a], k) for k in ke]+[(x, 0) for x in np.linspace(-i[a], i[a], chia[a]+1)[1:-1]]+[(i[a], -k) for k in ke[::-1]]))
    V, F, n = [], [], 0
    for a in range(3):
        b, d = (a+1) % 3, (a+2) % 3; U, W = ds[b], ds[d]; nu, nw = len(U), len(W)
        for sg in (-1, 1):
            u, w = np.repeat(U, nw, 0), np.tile(W, (nu, 1)); D = np.zeros((nu*nw, 3)); D[:, a], D[:, b], D[:, d] = sg, u[:, 1], w[:, 1]; D /= np.linalg.norm(D, axis=1)[:, None]
            P = r*D; P[:, a] += sg*i[a]; P[:, b] += u[:, 0]; P[:, d] += w[:, 0]; V.append(P)
            for x in range(nu-1):
                for y in range(nw-1): q = [n+x*nw+y, n+(x+1)*nw+y, n+(x+1)*nw+y+1, n+x*nw+y+1]; F.append(q if sg > 0 else q[::-1])
            n += nu*nw
    V = np.concatenate(V); _, j, k = np.unique(np.round(V*1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True); k = k.ravel()
    F = [list(dict.fromkeys(k[q].tolist())) for q in map(list, F)]; return ngoai((V[j]+A(c), [q for q in F if len(q) > 2]))

def nang(L, r0, r1=None, n=20, m=5, truc='z', giua=2):
    """Viên nang dài L (tính giữa hai tâm) dọc trục, từ gốc toạ độ."""
    r1 = r0 if r1 is None else r1; t = np.linspace(0, pi/2, m+1)
    bd = [(max(r0*sin(a), 1e-5), -r0*cos(a)) for a in t]+[(r0+(r1-r0)*k, L*k) for k in np.linspace(0, 1, giua+1)[1:-1]]+[(max(r1*cos(a), 1e-5), L+r1*sin(a)) for a in t]
    return ngoai(tien(bd, n, truc))

def xoay_tron(bd, n=40, truc='z', dz=None, cap_=(True, True)):
    """Khối tròn xoay kín từ biên dạng [(bán kính, cao)]; dz: chia nhỏ khúc dài để uốn được."""
    P = [tuple(map(float, q)) for q in bd]
    if P[0][0] > 1e-4: P = [(1e-5, P[0][1])]+P
    if P[-1][0] > 1e-4: P = P+[(1e-5, P[-1][1])]
    if dz:
        Q = [P[0]]
        for a, b in zip(P, P[1:]): k = max(1, int(np.ceil(abs(b[1]-a[1])/dz))); Q += [(a[0]+(b[0]-a[0])*i/k, a[1]+(b[1]-a[1])*i/k) for i in range(1, k+1)]
        P = Q
    return ngoai(tien(P, n, truc))

def muot_bd(bd, chia=5):
    """Biên dạng cong mềm qua các điểm (Catmull-Rom)."""
    P = A(bd, float); Q = []; m = len(P)
    for i in range(m-1):
        a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, m-1)]
        for t in np.linspace(0, 1, chia, endpoint=False): Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    Q.append(P[-1]); Q = A(Q); Q[:, 0] = np.maximum(Q[:, 0], 1e-5); return [tuple(q) for q in Q]

def vong_xuyen(R, r, n=36, m=10, truc='z', dep=1.):
    a = np.repeat(np.arange(n)*2*pi/n, m); b = np.tile(np.arange(m)*2*pi/m, n); q = R+r*np.cos(b); v = np.stack([q*np.cos(a), q*np.sin(a), r*dep*np.sin(b)], 1)
    f = [(i*m+j, ((i+1) % n)*m+j, ((i+1) % n)*m+(j+1) % m, i*m+(j+1) % m) for i in range(n) for j in range(m)]
    if truc == 'y': v = v[:, [0, 2, 1]]
    if truc == 'x': v = v[:, [2, 0, 1]]
    return ngoai((v, f))

def ong_dan(P, r, n=12, chia=6):
    P = A(P, float); m = (len(P)-1)*chia+1 if len(P) > 2 else len(P); r = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, np.size(r)), np.atleast_1d(r)) if np.size(r) > 1 else r
    return ngoai(ong(P, r, n, chia=chia))

def tam_day(P, day, vat=.25):
    """Tấm có viền P trong mặt xz (đa giác hình sao quanh tâm), dày theo y, mép bo, mặt hơi phồng."""
    P = A(P, float); n = len(P); g = P.mean(0); L = [(k, y) for k, y in ((.0, -.5), (.55, -.49), (.86, -.43), (.965, -.30), (1, -.08), (1, .08), (.965, .30), (.86, .43), (.55, .49), (.0, .5))]
    v = np.concatenate([np.c_[(g+(P-g)*max(k, 1e-4))[:, 0], np.full(n, y*day), (g+(P-g)*max(k, 1e-4))[:, 1]] for k, y in L])
    return ngoai((v, [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(len(L)-1) for j in range(n)]))

def la(L, W, day=.012, cong=.3):
    """Chiếc lá nằm dọc +z, uốn về +y."""
    n = 9; t = np.linspace(0, 1, n); w = W*np.sin(pi*t**.8)**.9*(1-.25*t); V = []
    for sg in (-1, 1):
        for i in range(n):
            for k in (-1, -.5, 0, .5, 1): V.append((k*w[i], cong*L*t[i]**2+.18*W*abs(k)*-1+sg*day*(1-abs(k)**2)*.5, L*t[i]))
    m = 5; F = []
    for s in (0, 1):
        o = s*n*m
        for i in range(n-1):
            for j in range(m-1): q = [o+i*m+j, o+i*m+j+1, o+(i+1)*m+j+1, o+(i+1)*m+j]; F.append(q if s else q[::-1])
    return ngoai((A(V), F))


# ───────────────────────── khối mềm: trường khoảng cách ─────────────────────────
def truc_luoi(lo, hi, h, min_=()):
    """Trục ô lưới: thưa h, chỗ (a, b, h2) thì mịn h2."""
    x, ra = lo, [lo]
    while x < hi:
        b = h
        for a, c, k in min_:
            if a-1e-9 <= x < c: b = min(b, k)
            elif x < a: b = min(b, max(a-x, k))
        x += b; ra.append(x)
    return A(ra)

def duc(f, ax, muot=3):
    """Lưới của mặt f = 0 trên ô lưới không đều, làm mượt rồi kéo sát lại bề mặt."""
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); V = np.concatenate([f(c) for c in np.array_split(g, max(1, len(g)//150000))]).reshape([len(a) for a in ax])
    v, t, _, _ = marching_cubes(V, 0, gradient_direction='ascent'); v = np.stack([np.interp(v[:, i], np.arange(len(a)), a) for i, a in enumerate(ax)], 1)
    from scipy import sparse
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); n = len(v); W = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); W = W+W.T; W = sparse.diags(1/np.maximum(A(W.sum(1)).ravel(), 1))@W
    for _ in range(muot):
        v = v+.5*(W@v-v); d = f(v); q = 1e-3; G = np.stack([(f(v+u)-f(v-u))/(2*q) for u in np.eye(3)*q], 1); v = v-np.clip(d, -.02, .02)[:, None]*G/np.maximum((G*G).sum(1), .25)[:, None]
    # tam giác quá mảnh gộp vào hàng xóm cho nhẹ
    i = np.arange(n); L = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); ng = np.median(L)*.28; cap_ = e[L < ng]; dung = np.zeros(n, bool)
    for a, b in cap_:
        if not dung[a] and not dung[b]: i[max(a, b)] = min(a, b); dung[a] = dung[b] = True
    t = i[t]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; u, t = np.unique(t, return_inverse=True); return ngoai((v[u], t.reshape(-1, 3).tolist()))

def chuoi(ten, diem, huong, be):
    """Trọng số dọc một chuỗi khớp: ten[0] là cha; qua diem[i] theo huong[i] (êm trong ±be[i]) thì sang ten[i+1]."""
    D = [A(d, float)/np.linalg.norm(d) for d in huong]
    def f(p):
        g = [buoc(-b, b, (p-A(q))@d) for q, d, b in zip(diem, D, be)]; ra, con = {}, np.ones(len(p))
        for k in g: k[:] = np.asarray(k)
        for i, k in enumerate(ten):
            if i < len(g): ra[k] = ra.get(k, 0)+con*(1-g[i]); con = con*g[i]
            else: ra[k] = ra.get(k, 0)+con
        return ra
    return f

class Nan:
    """Nặn khối mềm đối xứng trái phải: thêm từng miếng, mỗi miếng thuộc một chuỗi khớp và có màu riêng."""
    def __init__(s): s.m, s.chuoi = [], {}
    def them(s, f, c, mau_=None, k=.03, dao=False): s.m.append((f, c, mau_, k, dao)); return s
    def f(s, p, chi=None):
        q = doi(p); d = None
        for f, c, _, k, dao in s.m:
            if chi is not None and c not in chi: continue
            x = f(q)
            if dao: d = np.maximum(d, -x)
            else: d = x if d is None else smin(k, d, x)
        return d
    def trong_so(s, p, k=.012):
        q = doi(p); d = {}
        for f, c, _, _, dao in s.m:
            if not dao: x = f(q); d[c] = np.minimum(d[c], x) if c in d else x
        nho = np.min(list(d.values()), 0); W, tong = {}, 0
        for c, x in d.items():
            m = np.exp(-np.maximum(x-nho, 0)/k); m[m < .02] = 0; tong = tong+m
            for j, w in s.chuoi[c](q).items():
                if ben(j) != j:
                    for b, g in ((j, p[:, 0] >= 0), (ben(j), p[:, 0] < 0)): W[b] = W.get(b, 0)+m*w*g
                else: W[j] = W.get(j, 0)+m*w
        return {j: w/tong for j, w in W.items()}
    def ranh(s, them=()):
        """Các hàm đổi dấu ở ranh giới hai màu phẳng khác nhau."""
        nh = {}
        for f, _, m, _, dao in s.m:
            if m is not None and not dao: nh.setdefault(id(m) if callable(m) else tuple(np.round(m, 4)), []).append(f)
        if len(nh) < 2: return list(them)
        ds = list(nh.values()); gan = lambda fs, q: np.min([f(q) for f in fs], 0)
        return [lambda p, i=i: gan(ds[i], doi(p))-gan([f for j, k in enumerate(ds) if j != i for f in k], doi(p)) for i in range(len(ds))[:len(ds) if len(ds) > 2 else 1]]+list(them)
    def mau(s, p, em=.0004):
        q = doi(p); ds = [(f(q), m) for f, _, m, _, dao in s.m if m is not None and not dao]; nho = np.min([d for d, _ in ds], 0); C, tong = 0, 0
        for d, m in ds: w = np.exp(-np.maximum(d-nho, 0)/em); c = m(p) if callable(m) else tron_mau(len(p), m); C = C+w[:, None]*c; tong = tong+w
        return C/tong[:, None]


def cat_theo(g, F, W=None):
    """Cắt tam giác theo đường F(v) = 0 của từng hàm trong F: mảng màu có mép gọn mà không cần lưới dày. Lưới vẫn dính liền nên bề mặt vẫn mượt."""
    v, t = A(g[0], float), A([(q[0], q[i], q[i+1]) for q in g[1] for i in range(1, len(q)-1)])
    for f in F:
        x = np.asarray(f(v), float).copy(); e = np.sort(t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); d = np.abs(x[e[:, 0]]-x[e[:, 1]]); lon = np.zeros(len(v)); np.maximum.at(lon, e[:, 0], d); np.maximum.at(lon, e[:, 1], d); x[np.abs(x) < .10*lon] = 0      # đỉnh sát đường cắt coi như nằm trên đường, khỏi sinh mảnh vụn
        s_ = np.sign(x[t]); qua = (s_.max(1) > 0) & (s_.min(1) < 0)
        if not qua.any(): continue
        giu, c = [t[~qua]], t[qua]; e = np.sort(c[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); e = np.unique(e[x[e[:, 0]]*x[e[:, 1]] < 0], axis=0); k = x[e[:, 0]]/(x[e[:, 0]]-x[e[:, 1]]); so = {tuple(q): len(v)+i for i, q in enumerate(e.tolist())}; v = np.concatenate([v, v[e[:, 0]]+(v[e[:, 1]]-v[e[:, 0]])*k[:, None]]); them = []
        for a, b, c_ in c.tolist():
            P = []
            for p, q in ((a, b), (b, c_), (c_, a)):
                P.append(p)
                if x[p]*x[q] < 0: P.append(so[(min(p, q), max(p, q))])
            for dau in (1, -1):
                Q = [i for i in P if i >= len(x) or x[i]*dau >= 0]
                them += [(Q[0], Q[i], Q[i+1]) for i in range(1, len(Q)-1)]
        giu.append(A(them)); t = np.concatenate(giu)
    return v, t.tolist()

def mau_goc(g, f):
    """Màu theo góc tam giác: tính ở điểm nhích vào trong mặt, để hai bên đường cắt không lem sang nhau."""
    p = g[0][A(g[1])]; c = p.mean(1, keepdims=True); C = f((p+(c-p)*.04).reshape(-1, 3)); G = np.repeat(f(c[:, 0]), 3, 0)
    return np.where(np.abs(C-G).max(1, keepdims=True) > .03, G, C)      # góc nào khác hẳn giữa mặt là nằm lỡ sang bên kia đường cắt: theo giữa mặt


# ───────────────────────── gom mảnh ─────────────────────────
class Ban:
    """Bàn dựng ở cỡ chuẩn; xong() nhân với tỉ lệ k rồi mới tạo vật thể."""
    def __init__(s, ma, col): s.ma, s.col, s.k, s.khop, s.cha = ma, col, 1., {}, {}; s.mem, s.cung_, s.he_so, s.theo = [], {}, {}, {}; s.than = []; s.cot = None; s.so_do = {}
    # cung: vật cứng theo khớp; mem: lưới có trọng số
    def cung(s, khop, g, m, than=False):
        g = ngoai(g); s.cung_.setdefault(khop, []).append((*g, m))
        if than: s.than.append(g)
    def cung2(s, khop, g, m):
        """Cả hai bên, khớp tên không có đuôi _T."""
        a, b = (khop+'_T', khop+'_P') if khop+'_T' in s.khop else (khop, khop); s.cung(a, g, m); s.cung(b, guong(g), m)
    def uon_van(s, g, m, C1, C2, F, than=True):
        """Mảnh thân hai màu: màu C1, chỗ F(v) > 0 là C2, mép cắt gọn. C1, C2: màu hoặc hàm."""
        F = F if isinstance(F, (list, tuple)) else [F]; g = cat_theo(ngoai(g), F); lay = lambda c, p: c(p) if callable(c) else tron_mau(len(p), c); C2 = C2 if isinstance(C2, list) else [C2]
        def f(p):
            c = lay(C1, p)
            for q, h in zip(C2, F): c = np.where((h(p) > 0)[:, None], lay(q, p), c)
            return c
        C = mau_goc(g, f); s.mem.append(dict(v=g[0], f=g[1], m=m, w=s.cot(g[0]), mau=np.c_[C, np.ones(len(C))]))
        if than: s.than.append(g)
    def uon(s, g, m, than=True, mau_=None, ts=None):
        """Mảnh của thân, uốn theo chuỗi thân s.cot (hoặc hàm ts)."""
        g = ngoai(g); s.mem.append(dict(v=g[0], f=g[1], m=m, w=(ts or s.cot)(g[0]), mau=mau_))
        if than: s.than.append(g)
    def luoi_mem(s, g, m, w, mau_=None, long=None, than=False):
        s.mem.append(dict(v=A(g[0]), f=g[1], m=m, w=w, mau=mau_, long=long))
        if than: s.than.append(g)

    def bvh(s, chi=None):
        v, f, _ = noi(s.than if chi is None else chi); return BVHTree.FromPolygons(v.tolist(), [list(q) for q in f])

    def xuong(s, hong, lung, nguc, co, dau, vai, L1, L2, h, hang, goi, co_chan, mui, dau_y=0.):
        """Toàn bộ khớp chuẩn. vai, hang: (x, y, z) bên trái; h: cỡ bàn tay."""
        K = s.khop; K.update(hong=(0, 0, hong), lung=(0, 0, lung), nguc=(0, 0, nguc), co=(0, 0, co), dau=(0, dau_y, dau)); x, y, z = vai
        T = dict(vai=(x, y, z), khuyu=(x+L1, y, z), co_tay=(x+L1+L2, y, z), ban_tay=(x+L1+L2+.35*h, y, z)); w = A(T['co_tay']); s.tay = dict(vai=A(vai, float), khuyu=A(T['khuyu']), co_tay=w, h=h)
        for t, (a, d, l) in ngon_tay(w, h).items(): T[t+'_1'] = tuple(a); T[t+'_2'] = tuple(a+d*l*.52)
        T.update(hang=hang, goi=goi, co_chan=co_chan, mui_chan=mui)
        for t, q in T.items(): q = tuple(float(c) for c in q); K[t+'_T'] = q; K[t+'_P'] = (-q[0], *q[1:]) 
        for a in list(K): K[doi_ten(a)] = K.pop(a) if doi_ten(a) != a else K[a]

    def nan_tay(s, N, r, mau_tay, mau_ban, ten='', vong_co=0., goc=None, h=None, ngon=True, k=.03):
        """Một cánh tay mềm từ vai tới đầu ngón vào khối nặn N. r = bán kính vai, khuỷu, cổ tay."""
        t = s.tay if goc is None else goc; V, K, W = t['vai'], t['khuyu'], t['co_tay']; h = h or t['h']; r0, r1, r2 = r; c = 'tay'+ten; e = (W-K)/np.linalg.norm(W-K)
        N.them(lambda p: smin(.02, cap(p, V, K, r0, r1), cap(p, K, W+e*.1*h, r1, r2)), c, mau_tay, k); ten_ = ['nguc'] + [f'{x}_T' for x in ('vai', 'khuyu', 'co_tay')]
        if ten: ten_ = ['nguc', f'phu_vai{ten}_T', f'phu_khuyu{ten}_T', f'phu_tay{ten}_T']; N.chuoi[c] = chuoi(ten_, [V, K, W], [K-V, W-V, e], [r0*.9, r1*1.25, r2*.8])
        else: N.chuoi[c] = chuoi(ten_+['ban_tay_T'], [V, K, W, A(s.khop['ban_tay_T'])], [e]*4, [r0*.9, r1*1.25, r2*.8, .1*h])
        R = khung(e); q_ = lambda p: (p-W)@R      # bàn tay luôn nặn dọc +x rồi xoay theo cẳng tay
        N.them(lambda p: ell(q_(p), (.50*h, 0, 0), (.53*h, .46*h, .25*h)), c, mau_ban, .06*h if vong_co else .15*h)
        if vong_co: N.them(lambda p: ell(q_(p), (.0, 0, 0), (.13*h, vong_co, vong_co)), c, mau_ban, .02*h)
        for t_, (a, d, l) in ngon_tay(A((0, 0, 0)), h).items():
            r_ = (.175 if t_ == 'ngon_cai' else .160)*h; cn = c+t_ if ngon and not ten else c
            N.them(lambda p, a=a, d=d, l=l, r_=r_: cap(q_(p), a-d*.12*h, a+d*l, r_, r_*.92), cn, mau_ban, .07*h)
            if cn != c: N.chuoi[cn] = chuoi(['ban_tay_T', doi_ten(t_+'_1_T'), doi_ten(t_+'_2_T')], [W+a, W+a+d*l*.52], [d, d], [.10*h, .11*h])

    def nan_chan(s, N, r, mau_chan, mau_giay, f=.17, kieu='giay', k=.03, ten=''):
        """Một chân mềm và giày (giay) hoặc bàn chân trần có ngón (tran). f: dài bàn chân."""
        H, G, C, M = (A(s.khop[t+'_T']) for t in ('hang', 'goi', 'co_chan', 'mui_chan')); r0, r1, r2 = r; x, y = C[0], C[1]
        N.them(lambda p: smin(.02, cap(p, H, G, r0, r1), cap(p, G, C, r1, r2)), 'chan', mau_chan, k); N.chuoi['chan'] = chuoi(['hong', 'hang_T', 'goi_T', 'co_chan_T'], [H, G, C+A((0, 0, .2*r2))], [(0, 0, -1)]*3, [r0*.9, r1*1.2, r2*.7])
        b, a_ = (.30, .27) if kieu == 'giay' else (.33, .24); dx = .06*f      # mũi bàn chân hơi toè ra
        def ban(p):
            q = p*(1, 1, 1); d = cap(q, (x, y+.16*f, a_*f), (x+dx, y-.50*f, a_*f*.92), a_*f, b*f); d = smin(.05*f, d, ell(p, (x, y+.05*f, .40*f), (.27*f, .34*f, .30*f))); return -smin(.045*f, -d, p[:, 2])      # cắt phẳng đế, mép bo
        N.them(ban, 'bchan', mau_giay, .05*f if kieu == 'giay' else .12*f)
        if kieu == 'giay': N.them(lambda p: ell(p, (x, y, .62*f), (r2+.11*f, r2+.11*f, .10*f)), 'bchan', mau_giay, .03*f)
        else:
            for u in (-.2, 0, .2): N.them(lambda p, u=u: -smin(.03*f, -ell(p, (x+dx+u*f*1.05, y-(.78-.35*abs(u))*f, .15*f), (.125*f, .15*f, .15*f)), p[:, 2]), 'bchan', mau_giay, .035*f)
        N.chuoi['bchan'] = chuoi(['co_chan_T', 'mui_chan_T'], [M], [(0, -1, 0)], [.14*f])

    def duc_nan(s, N, hop, h, vl_, min_=((), (), ()), long=None, than=False, cat=()):
        """Đúc khối nặn N thành lưới có trọng số, màu, lông."""
        g = cat_theo(duc(N.f, [truc_luoi(a, b, h, m) for a, b, m in zip(hop[0], hop[1], min_)]), N.ranh(cat)); C = mau_goc(g, N.mau)
        s.luoi_mem(g, vl_, N.trong_so(g[0]), np.c_[C, np.ones(len(C))], None if long is None else long(g[0], N), than); return g

    # ---- xuất
    def xong(s, goc):
        k, c, T = s.k, s.col, lambda x: f'{s.ma}_{x}'; ra = dict(khop={t: tuple(float(x)*k for x in p) for t, p in s.khop.items()}, cha=dict(s.cha), da=[], cung=[], he_so=s.he_so, theo=s.theo)
        nhom_, le = {}, []
        for d in s.mem: (le if d.get('long') is not None or d['mau'] is not None else nhom_.setdefault('x', [])).append(d)
        def ghi(ten, ds):
            v, f, mi, M, n = [], [], [], [], 0; W = {}; tong = sum(len(d['v']) for d in ds)
            for d in ds:
                if d['m'] not in M: M.append(d['m'])
                for j, w in d['w'].items(): W.setdefault(j, np.zeros(tong))[n:n+len(d['v'])] = w
                v.append(d['v']); f += [[i+n for i in q] for q in d['f']]; mi += [M.index(d['m'])]*len(d['f']); n += len(d['v'])
            v = np.concatenate(v)*k; me = mesh(T(ten), v, f, M, mi, ds[0]['mau'] if len(ds) == 1 and len(ds[0]['mau'] if ds[0]['mau'] is not None else ()) == len(v) else None); mau_vao(me, ds[0]['mau'] if len(ds) == 1 else None); goc_nhon(me, 1. if ds[0].get('phang') else 42.); o = vat_the(T(ten), me, c, goc)
            if ds[0].get('long') is not None and ds[0]['long'].max() > 0: T_.ghi_long(me, v, A(f), ds[0]['long']*k); _chai_tay(me, v, sum((q for j, q in W.items() if j.startswith(('vai', 'khuyu', 'co_tay', 'phu_'))), np.zeros(len(v))))
            ra['da'].append((o, bon(W)))
        if nhom_: ghi('than', nhom_['x'])
        for i, d in enumerate(le): ghi(f'da{i}', [d])
        for j, ds in s.cung_.items():
            v, f, mi, M, n = [], [], [], [], 0
            for a, b, m in ds:
                if m not in M: M.append(m)
                v.append(a); f += [[i+n for i in q] for q in b]; mi += [M.index(m)]*len(b); n += len(a)
            me = mesh(T('c_'+j), np.concatenate(v)*k, f, M, mi); goc_nhon(me); ra['cung'].append((vat_the(T('c_'+j), me, c, goc), j))
        return ra


def mau_vao(me, C):
    """Màu theo góc mặt (mép sắc) khi số màu bằng số góc."""
    if C is None or len(C) != len(me.loops) or me.color_attributes.get('Mau'): return
    me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.asarray(C, 'f').ravel())

def rieng(o):
    """Khoá hình gốc trống: máy xuất giữ vật này thành lưới riêng, không gộp (gộp thì mất UV của nhãn, mí mắt mỏng bị dính vào nhãn cầu ở lưới xa)."""
    if not o.data.shape_keys: o.shape_key_add(name='Goc')
    return o

def goc_nhon(me, do=42.):
    me.edges.foreach_set('use_edge_sharp', np.zeros(len(me.edges), bool)); me.set_sharp_from_angle(angle=rad(do))

def bon(W):
    """Giữ 4 khớp nặng nhất mỗi đỉnh, tổng 1."""
    t = list(W); M = np.stack([W[k] for k in t], 1).astype(float); M[M < 1e-3] = 0
    if M.shape[1] > 4: ng = np.partition(M, -4, axis=1)[:, -4][:, None]; M = np.where(M >= ng, M, 0); d = (M > 0).sum(1) > 4; M[d] = np.where(np.argsort(np.argsort(-M[d], 1), 1) < 4, M[d], 0)
    M /= M.sum(1, keepdims=True); return {k: M[:, i] for i, k in enumerate(t) if M[:, i].max() > 0}

def khung(e):
    """Ma trận xoay có cột x là e, cột z hướng lên."""
    e = A(e, float)/np.linalg.norm(e); y = np.cross((0, 0, 1), e); y /= np.linalg.norm(y); return np.stack([e, y, np.cross(e, y)], 1)

def ngon_tay(w, h):
    """{ngón: (gốc, hướng, dài)}: bàn tay trái dọc +x, lòng úp, ngón cái phía trước (-y)."""
    ra = dict(ngon_cai=(w+h*A((.30, -.30, -.03)), A((.55, -.83, -.05)), .46*h))
    for t, y, g, l in (('ngon_tro', -.29, -20, .50), ('ngon_giua', 0., 0, .57), ('ngon_ut', .29, 20, .46)): a = rad(g); ra[t] = (w+h*A((.80, y, 0)), A((cos(a), sin(a), 0)), l*h)
    return {t: (a, d/np.linalg.norm(d), l) for t, (a, d, l) in ra.items()}

def ben(t):
    """Tên khớp bên kia: _T thành _P và ngược lại; khớp giữa giữ nguyên."""
    p = t.split('_'); i = next((i for i in range(len(p)-1, 0, -1) if p[i] in ('T', 'P')), None)
    if i is None: return t
    p[i] = 'P' if p[i] == 'T' else 'T'; return '_'.join(p)

def doi_ten(t):
    """ngon_tro_1_T -> ngon_tro_T_1 theo hợp đồng."""
    p = t.split('_'); return '_'.join(p[:-2]+[p[-1], p[-2]]) if t.startswith('ngon_') and p[-1] in 'TP' and p[-2] in '12' else t


# ───────────────────────── mặt: mọi thứ vẽ trên mặt phẳng (x, z) rồi áp lên bề mặt đã dựng ─────────────────────────
class BeMat:
    """Độ cao bề mặt nhìn từ trước (huong=-1) hoặc sau (1): p(x, z, nổi) -> điểm 3 chiều."""
    def __init__(s, bvh, x0, z0, R, huong=-1, n=72):
        s.h = huong; X, Z = np.linspace(x0-R, x0+R, n), np.linspace(z0-R, z0+R, n); Y = np.full((n, n), np.nan)
        for i, x in enumerate(X):
            for j, z in enumerate(Z):
                q = bvh.ray_cast(Vector((x+3e-5, 5*huong, z+2e-5)), Vector((0, -huong, 0)))[0]
                if q is not None: Y[i, j] = q.y*huong      # càng lớn càng gần người nhìn
        co = ~np.isnan(Y)
        if not co.any(): Y[:] = 0
        else: d, (a, b) = distance_transform_edt(~co, return_indices=True); Y = Y[a, b]-1.2*d*(X[1]-X[0])
        s.co, s.X, s.Z = co, X, Z; Y = gaussian_filter(Y, 1.3, mode='nearest'); s.f = RectBivariateSpline(X, Z, Y); s.lim = (X[0], X[-1], Z[0], Z[-1])
    def y(s, x, z): return s.f.ev(np.clip(x, *s.lim[:2]), np.clip(z, *s.lim[2:]))
    def phap(s, x, z):
        x, z = np.clip(x, *s.lim[:2]), np.clip(z, *s.lim[2:]); n = np.stack([-s.f.ev(x, z, dx=1), np.full(np.shape(x), 1.), -s.f.ev(x, z, dy=1)], -1); n[..., 1] *= s.h; return n/np.linalg.norm(n, axis=-1)[..., None]
    def p(s, q):
        """q: (n, 3) = x, z, độ nổi."""
        q = A(q, float); return np.c_[q[:, 0], s.y(q[:, 0], q[:, 1])*s.h, q[:, 1]]+s.phap(q[:, 0], q[:, 1])*q[:, 2:3]
    def rong(s, z, x0=0.):
        """Nửa bề ngang bề mặt ở độ cao z."""
        j = int(np.abs(s.Z-z).argmin()); k = np.flatnonzero(s.co[:, j]); return float(s.X[k[-1]]-x0) if len(k) else .1

def o_luoi(n, m, lat=False, kin=False):
    """Mặt của lưới n x m (kin: khép vòng theo n)."""
    f = [(i*m+j, i*m+j+1, ((i+1) % n)*m+j+1, ((i+1) % n)*m+j) for i in range(n if kin else n-1) for j in range(m-1)]; return [q[::-1] for q in f] if lat else f

def dia(cx, cz, rx, rz, noi_=.01, mep=.0, mu=2., n=36, m=7, goc=0.):
    """Đĩa phồng (siêu elip mũ mu) theo (x, z, nổi)."""
    a = np.repeat(np.arange(n)*2*pi/n, m); t = np.tile(np.sin(np.linspace(0, pi/2, m)), n); e = 2/mu; x, z = t*rx*np.sign(np.cos(a))*abs(np.cos(a))**e, t*rz*np.sign(np.sin(a))*abs(np.sin(a))**e
    c, s_ = cos(goc), sin(goc); return np.c_[cx+x*c-z*s_, cz+x*s_+z*c, mep+(noi_-mep)*np.sqrt(np.maximum(1-t**4, 0))], o_luoi(n, m, kin=True)

def _chai_tay(me, v, w):
    """Lông trên tay chải xuôi ra bàn tay: chải ra sau như thân thì mặt dưới cánh tay có một xoáy lông."""
    n = len(v); H, N = np.empty(n*3, 'f'), np.empty(n*3, 'f'); a = me.attributes['huong_long'].data; a.foreach_get('vector', H); me.vertices.foreach_get('normal', N); H, N = H.reshape(-1, 3), N.reshape(-1, 3)
    c = np.stack([np.sign(v[:, 0]), np.full(n, .22), np.full(n, -.15)], 1); t = c-N*(c*N).sum(1)[:, None]; t /= np.maximum(np.linalg.norm(t, axis=1), .2)[:, None]; w = buoc(.25, .75, w)[:, None]; a.foreach_set('vector', (H*(1-w)+t*w).astype('f').ravel())
def huong_mat(v, f, h=-1):
    """Miếng dán hở: cho pháp tuyến quay về phía người nhìn."""
    t = A([q[:3] for q in f]); n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]).sum(0); return [list(q)[::-1] for q in f] if n[1]*h < 0 else [list(q) for q in f]

class Mat:
    """Bộ mặt: gom vật thể con của empty `mat`."""
    def __init__(s, B, goc, be):
        s.B, s.be, k = B, be, B.k; s.g = A(B.khop['dau'], float); s.root = vat_the(f'{B.ma}_mat', None, B.col, goc, tuple(s.g*k)); s.root.empty_display_size = .1; s.n = 0
        for t, (g, a, b) in NUT.items(): s.root[t] = float(g); s.root.id_properties_ui(t).update(min=a, max=b, soft_min=a, soft_max=b)
    def ten(s, x): s.n += 1; return f'{s.B.ma}_{x}{s.n}'
    def dan(s, ten, ds, trang_thai=(), mep=None, bien=None):
        """ds: [(q (n,3) hoặc hàm(trạng thái) -> q, mặt, vật liệu)]; trang_thai: [(tên khoá, biểu thức, {biến: nút}, dict trạng thái)]."""
        be, k = s.be, s.B.k; lay = lambda st: np.concatenate([be.p(q(st) if callable(q) else q) for q, *_ in ds]); v = lay({}); F, mi, M, n = [], [], [], 0
        for q, f, m in ds:
            c = len(q({}) if callable(q) else q)
            if m not in M: M.append(m)
            f = f if callable(q) and f and isinstance(f, tuple) else huong_mat(v[n:n+c], f, be.h); F += [[i+n for i in a] for a in f]; mi += [M.index(m)]*len(f); n += c
        x = s.ten(ten); me = mesh(x, (v-s.g)*k, F, M, mi); goc_nhon(me); o = vat_the(x, me, s.B.col, s.root)
        if trang_thai:
            o.shape_key_add(name='Goc'); D = {}
            for t, bt, bn, st in trang_thai:
                d = lay(st)-v
                for cu, st2 in D.items():      # khoá kép: chỉ giữ phần dư so với hai khoá đơn cộng lại
                    if all(st.get(a) == b for a, b in st2[1].items()) and st2[1] != st: d = d-st2[0]
                D[t] = (d, st); q = o.shape_key_add(name=t); q.data.foreach_set('co', ((v+d-s.g)*k).ravel()); q.slider_min, q.slider_max = -2, 2; lai_theo(q, 'value', None, bt, s.root, **bn)
        return o

    # ---- mắt cầu có mí
    def mat_cau(s, x, z, rx, rz, day, mi, iris, trang=(.90, .89, .87), kieu='long_lanh', mo=1.0, nghieng=0., vien=None, sg=0, dong_tu=1., mi_duoi=.95, sang=.35, dom=True, be=None):
        """Nhãn cầu elip nằm trên bề mặt; day: nửa bề dày. sg: bên (-1, 1), 0 là mắt giữa."""
        k = s.B.k; p = be if be is not None else s.be; P = A(p.p([(x, z, -.18*day)])[0]) if hasattr(p, 'p') else A(p[0]); n = (p.phap(A([x]), A([z]))[0] if hasattr(p, 'p') else A(p[1])).copy(); n[2] *= .75; n[0] *= .85; n /= np.linalg.norm(n)
        y = -n; ux = np.cross(y, (0, 0, 1)); ux /= np.linalg.norm(ux); M = np.stack([ux, y, np.cross(ux, y)], 1); from_ = __import__('mathutils').Matrix(M.tolist()); col = s.B.col
        h = vat_the(s.ten('hoc'), None, col, s.root, tuple((P-s.g)*k), from_.to_euler(), (rx*k, day*k, rz*k)); h.empty_display_size = .1
        nc = vat_the(s.ten('nhan'), CAU_MAT(), col, h); nc.data = nc.data.copy(); nc.data.materials.clear(); nc.data.materials.append(vl_mat(iris, trang, kieu, dong_tu, sang)); rieng(nc)
        if kieu == 'khe':      # con ngươi khe dọc: miếng riêng ôm nhãn cầu, mép gọn
            u, w = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(-1, 1, 7), indexing='ij'); zz = .54*u.ravel(); xx = .19*dong_tu*(w*(1-abs(u)**1.7)).ravel(); q = np.c_[xx, -np.sqrt(1.014**2-xx**2-zz**2), zz]; vat_the(s.ten('khe'), mesh('khe', q, huong_mat(q, o_luoi(21, 7)), [vl((.012, .011, .014), .08, phu=1.)]), col, nc)
        yaw = float(np.arctan2(n[0], -n[1])); g = .62 if kieu != 'hat_dau' else .34
        lai_theo(nc, 'rotation_euler', 2, f'{-yaw*.45:.3f}+a*{g}', s.root, a='nhin_x'); lai_theo(nc, 'rotation_euler', 0, f'-a*{g*.8:.3f}', s.root, a='nhin_z')
        if dom:
            ds = []
            for d, r in ((A((-.34, -.86, .42)), .20), (A((.30, -.94, -.26)), .10)):
                d = d/np.linalg.norm(d); e = np.cross((0, 0, 1), d); e /= np.linalg.norm(e); ds.append(dat(cau((r, r, .03), n=12), d*1.0, np.stack([e, np.cross(d, e), d], 1)))
            v, f, _ = noi(ds); vat_the(s.ten('dom'), mesh('dom', v, f, [vl((1, 1, 1), .2, sang=1.1)]), col, h)
        if mi is not None:
            vm = vl(mi, .55); L = _mi(); a = -.0
            gm = vat_the(s.ten('goc_mi'), None, col, h); lai_theo(gm, 'rotation_euler', 1, f'({-(sg or 0)*nghieng:.3f}+min(a,0)*{sg*.42:.3f}+max(a,0)*{sg*.10:.3f}+c*{sg*.38:.3f})*(1-b)', s.root, a='may', b='nham_mat', c='buon')
            t = vat_the(s.ten('mi_tren'), mesh('mi_tren', *L, [vm]), col, gm); rieng(t); lai_theo(t, 'rotation_euler', 0, f'(-{mo:.3f}-max(b,0)*.22+max(-b,0)*.34+c*.20)*(1-a)+a*.30', s.root, a='nham_mat', b='may', c='buon')
            d = vat_the(s.ten('mi_duoi'), t.data, col, h, ti_le=(.992, .992, -.992)); lai_theo(d, 'rotation_euler', 0, f'({mi_duoi:.3f}-.50*max(c-.25,0))*(1-a)+.30*a', s.root, a='nham_mat', c='cuoi')
        if vien is not None:
            v, f = vong_xuyen(1.08, .13, 40, 10, 'y'); vat_the(s.ten('vien'), mesh('vien', v+A((0, -.05, 0)), f, [vien]), col, h)
        return h

    # ---- miệng nổi theo bề mặt
    def mieng(s, z, W, moi, rang='mot', trong=(.10, .012, .02), luoi_=(.80, .16, .20), day=None, noi_=0., sang=0., net=.12):
        n = 33; u = np.linspace(-1, 1, n); e = np.sqrt(np.maximum(1-u*u, 0)); day = day or .052*W+.0025
        ho = .40 if rang == 'quai' else 0.      # miệng quái vật lúc nào cũng hé, thấy hàm răng
        def bien(st):
            h, c, t, b = (st.get(q, 0.) for q in ('ham', 'cuoi', 'tron', 'buon')); h = ho+(1-.35*ho)*h; w = W*(1+.14*c-.06*b)*(1-.56*t); cg = W*(net+.40*c-.52*b)*(1-.85*t); g = z+cg*(u*u-.42)
            mo = W*h*(.92+.10*c)*(1+.10*t); tr, du_ = .20+.22*t-.10*c, .80-.22*t+.10*c;
            return u*w, g+mo*tr*e, g-mo*du_*e**.9
        def dai(st, a0, a1, noi_a, u0=1., m=6, phong=0.):
            """Dải giữa môi trên (0) và môi dưới (1); a0, a1: hàm hoặc số theo u."""
            x, t, d = bien(st); i = np.linspace(-u0, u0, 21); X, Tt, Dd = (np.interp(i, u, q) for q in (x, t, d)); ee = np.sqrt(np.maximum(1-(i/u0)**2, 0)); a0_, a1_ = (q(i/u0, ee) if callable(q) else np.full(21, q) for q in (a0, a1)); k = np.linspace(0, 1, m)[None]
            v = a0_[:, None]+(a1_-a0_)[:, None]*k; return np.stack([np.repeat(X[:, None], m, 1), Tt[:, None]+(Dd-Tt)[:, None]*v, noi_+noi_a+phong*np.sin(pi*k)*ee[:, None]], -1).reshape(-1, 3)
        def moi_(st):
            x, t, d = bien(st); P = np.concatenate([np.c_[x, t], np.c_[x, d][-2:0:-1]]); T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-7)[:, None]
            # khoé miệng: hướng ngang ổn định dù miệng khép hay há
            nn = np.stack([T[:, 1], -T[:, 0]], 1); nn[0], nn[n-1] = (-1, 0), (1, 0); q = np.linspace(0, pi, 9); r = day*np.r_[np.full(n, 1.), np.full(n-2, 1.)]; r = r*(.62+.38*np.sqrt(np.maximum(1-(np.r_[u, u[-2:0:-1]])**2, 0)))
            return np.stack([P[:, None, 0]+r[:, None]*np.cos(q)*nn[:, None, 0], P[:, None, 1]+r[:, None]*np.cos(q)*nn[:, None, 1], noi_+r[:, None]*np.sin(q)*1.15-.001], -1).reshape(-1, 3)
        ds = [(lambda st: dai(st, 0., 1., day*.25), o_luoi(21, 6), vl(trong, .6) if not sang else vl(trong, .4)), (moi_, o_luoi(2*n-2, 9, kin=True), vl(moi, .5) if not sang else vl(moi, .4, sang=sang))]
        if luoi_ is not None: ds.append((lambda st: dai(st, lambda a, e_: 1-.50*e_**.7, 1., day*.40, .66, 7, day*.55), o_luoi(21, 7), vl(luoi_, .45)))
        if rang in ('tren', 'hai_ham'): ds.append((lambda st: dai(st, 0., lambda a, e_: .235*np.minimum(1, 3*e_), day*.42, .80, 5, day*.22), o_luoi(21, 5), vl(TRANG, .3)))
        if rang == 'hai_ham': ds.append((lambda st: dai(st, lambda a, e_: 1-.16*np.minimum(1, 3*e_), 1., day*.62, .62, 5, day*.22), o_luoi(21, 5), vl(TRANG, .3)))
        def nanh(uc, wr, hr, tren):
            """Răng nhọn đi theo mép môi, khép miệng vẫn thấy."""
            def f(st):
                x, t, d = bien(st); c = (np.interp(uc, u, x), np.interp(uc, u, t if tren else d)); sgn = -1 if tren else 1; a = np.linspace(0, 1, 8); b = np.linspace(-1, 1, 7); w = wr*W*(1-a**1.6)**.8
                return np.stack([c[0]+w[:, None]*b[None], c[1]+sgn*(a[:, None]*hr*W-.02*W)+0*b[None], noi_+day*.5+day*1.3*np.sqrt(np.maximum(1-b[None]**2, 0))*np.sqrt(np.maximum(1-a[:, None]**2, 0))], -1).reshape(-1, 3)
            return f, o_luoi(8, 7), vl(TRANG, .3)
        if rang == 'nanh_duoi': ds += [nanh(q, .10, .26, False) for q in (-.52, .52)]
        if rang == 'nanh_tren': ds += [nanh(q, .10, .28, True) for q in (-.42, .42)]
        if rang == 'mot': ds.append(nanh(.34, .115, .20, True))
        if rang == 'quai': ds += [nanh(q, wr, hr, True) for q, wr, hr in ((-.80, .062, .17), (-.60, .085, .34), (-.38, .070, .20), (-.18, .078, .25), (.03, .066, .18), (.22, .080, .27), (.42, .070, .19), (.62, .085, .36), (.81, .060, .16))]+[nanh(q, wr, hr, False) for q, wr, hr in ((-.70, .070, .22), (-.48, .088, .40), (-.27, .066, .17), (-.07, .072, .22), (.13, .064, .16), (.32, .070, .21), (.50, .088, .38), (.71, .068, .20))]      # dài ngắn so le, bốn nanh lớn
        if rang == 'rang_cua': ds += [nanh(q, .095, .19, True) for q in np.linspace(-.72, .72, 7)]+[nanh(q, .085, .15, False) for q in np.linspace(-.56, .56, 5)]
        KD = [('cuoi', 'max(a,0)', dict(a='cuoi'), dict(cuoi=1.)), ('buon', 'min(1,b+max(-a,0))', dict(a='cuoi', b='buon'), dict(buon=1.)), ('tron', 'a', dict(a='tron'), dict(tron=1.)), ('ham', 'a', dict(a='ham'), dict(ham=1.)),
              ('ham_cuoi', 'max(a,0)*b', dict(a='cuoi', b='ham'), dict(ham=1., cuoi=1.)), ('ham_buon', 'min(1,c+max(-a,0))*b', dict(a='cuoi', b='ham', c='buon'), dict(ham=1., buon=1.)), ('ham_tron', 'a*b', dict(a='tron', b='ham'), dict(ham=1., tron=1.))]
        return s.dan('mieng', ds, KD)

    def may(s, x, z, W, day, m, sg, noi_=.0, cong=.25):
        """Lông mày áp bề mặt; may > 0 nhướn lên, < 0 cau lại."""
        n, q = 15, np.linspace(0, pi, 7); u = np.linspace(-1, 1, n)
        def f(st):
            l, c, b = st.get('len', 0.), st.get('cau', 0.), st.get('buon', 0.); t = -u*(sg or 1)      # t = 1 ở phía sống mũi
            X = x+u*W-(sg or 0)*c*.10*W; Z = z+W*cong*(1-u*u)+l*W*.50-c*W*(.12+(.42*t if sg else .10*(1-u*u)))+b*W*(.06+(.44*t if sg else .3*(1-u*u))); r = day*np.sqrt(np.maximum(1-abs(u)**3, .02))*(1+.25*t)
            return np.stack([np.repeat(X[:, None], 7, 1), Z[:, None]+r[:, None]*np.cos(q), noi_+r[:, None]*np.sin(q)*1.1], -1).reshape(-1, 3)
        return s.dan('may', [(f, o_luoi(n, 7), vl(m, .6))], [('len', 'max(a,0)', dict(a='may'), dict(len=1.)), ('cau', 'max(-a,0)', dict(a='may'), dict(cau=1.)), ('buon', 'a', dict(a='buon'), dict(buon=1.))])

    def ma_hong(s, x, z, r, m):
        for sg in (-1, 1): s.dan('ma', [(dia(sg*x, z, r*1.25, r*.82, .0035, -.004, m=8)[0], dia(0, 0, 1, 1, m=8)[1], vl(m, .8))])

    def mui(s, z, r, m, kieu='tron'):
        if kieu == 'lo':
            for sg in (-1, 1): q = dia(sg*r*.55, z, r*.22, r*.32, .002, -.003); s.dan('mui', [(q[0], q[1], vl(m, .8))])
        else: P = s.be.p([(0, z, r*.25)])[0]; v, f = cau((r*1.15, r*.8, r*.85), P, 20); vat_the(s.ten('mui'), mesh('mui', (v-s.g)*s.B.k, f, [vl(m, .35, phu=.6)]), s.B.col, s.root)

    def gan(s, ten, ds):
        """Mảnh cứng của đầu, [(lưới, vật liệu)]."""
        v, f, mi = noi([(*ngoai(g), i) for i, (g, _) in enumerate(ds)]); me = mesh(ten, (v-s.g)*s.B.k, f, [m for _, m in ds], mi); goc_nhon(me); return vat_the(s.ten(ten), me, s.B.col, s.root)


_nho = {}
def CAU_MAT():
    ten, a_, b_ = 'MM_CauMat', 18, 36; m = bpy.data.meshes.get(ten)
    if m is None: v, f = ngoai(tien([(max(sin(a), 1e-5), -cos(a)) for a in np.linspace(0, pi, a_)], b_, 'y')); m = mesh(ten, v, f, [vl((1, 1, 1))])
    return m

def _mi():
    """Nửa vỏ cầu úp trên nhãn cầu, có mép dày."""
    k, t = 1.075, 1.012; P = [(k*sin(a), k*cos(a)) for a in np.linspace(1e-4, pi/2, 8)]+[(k*1.012, -.035), ((k+t)/2, -.06), (t, -.035)]+[(t*sin(a), t*cos(a)) for a in np.linspace(pi/2, .8, 3)]
    v, f = tien(P, 30, 'z'); n = v[list(f[4])]; ra = np.cross(n[1]-n[0], n[2]-n[0])@n.mean(0) > 0; return v, f if ra else [q[::-1] for q in f]

def vl_mat(iris, trang, kieu, dong_tu=1., sang=.35):
    """Mắt: màu theo khoảng cách tới trục nhìn (-y) của nhãn cầu bán kính 1. Tên bắt đầu Mat_ để máy vẽ nhanh vẽ lớp bóng ướt."""
    k = f'Mat_MM_{zlib.crc32(repr((tuple(iris), tuple(trang), kieu, dong_tu, sang)).encode()):08x}'
    if k in bpy.data.materials: return bpy.data.materials[k]
    m = bpy.data.materials.new(k); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); xyz = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], xyz.inputs[0])
    def dai(sx=1., sz=1.):
        c = n.new('ShaderNodeCombineXYZ')
        for i, q in ((0, sx), (2, sz)): t = n.new('ShaderNodeMath'); t.operation = 'MULTIPLY'; t.inputs[1].default_value = q; l.new(xyz.outputs[i], t.inputs[0]); l.new(t.outputs[0], c.inputs[i])
        v = n.new('ShaderNodeVectorMath'); v.operation = 'LENGTH'; l.new(c.outputs[0], v.inputs[0]); return v.outputs['Value']
    def ramp(v, moc):
        cr = n.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
        while len(e) < len(moc): e.new(.5)
        for x, (t, c) in zip(e, moc): x.position = t; x.color = (*c, 1)
        l.new(v, cr.inputs[0]); return cr.outputs[0]
    def nhan(a, c):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; l.new(a, x.inputs[6]); l.new(c, x.inputs[7]); return x.outputs[2]
    O, I = (0, 0, 0), (1, 1, 1); ng = {'long_lanh': .40, 'khe': .40, 'hat_dau': .9, 'den_pha': .26}[kieu]*dong_tu; ti = {'long_lanh': .70, 'khe': .72, 'hat_dau': .96, 'den_pha': .62}[kieu]
    if kieu == 'hat_dau': mau_ = ramp(dai(), [(0, (.012, .011, .016)), (1, (.012, .011, .016))]); e_ = ramp(dai(), [(0, O), (1, O)])
    else:
        toi = dam(iris, .25); mau_ = ramp(dai(), [(0, iris), (ti*.80, iris), (ti*.90, toi), (ti*.94, (.012, .011, .014)), (ti, (.012, .011, .014)), (ti+.012, trang)]); mau_ = mau_ if kieu == 'khe' else nhan(mau_, ramp(dai(), [(0, O), (ng, O), (ng+.012, I)]))
        e_ = ramp(dai(), [(0, I), (ti*.90, I), (ti*.94, O)])
    l.new(mau_, b.inputs['Base Color']); l.new(nhan(e_, mau_), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = sang if kieu != 'hat_dau' else 0.; b.inputs['Roughness'].default_value = .08; b.inputs['Coat Weight'].default_value = 1; return m


NET = {   # nét lúc không diễn: độ mở mí, độ nghiêng mí, nút may, nút cuoi
    'hien': (.98, .0, 0., .25), 'vui': (1.12, -.06, .25, .75), 'tinh': (.72, .20, -.25, .65), 'du': (.62, .42, -.6, .1), 'buon_ngu': (.30, -.04, 0., .15), 'ngo_ngac': (1.35, 0., .5, .1)}


def bo_mat(B, be, g, z, R, da, sep=None, zm=None, mat_day=.55, may_noi=.0, noi_=0.):
    """Mặt mềm cho quái vật, đồ vật. R: cỡ một mắt; da: màu mí; z: tâm mắt; zm: tâm miệng."""
    M = Mat(B, B.goc, be); mo, ng, may_, cuoi = NET[g['net']]; M.root['may'], M.root['cuoi'] = float(may_), float(cuoi); k = g['mat_kieu']; iris = mau(g['mau_mat']); so = int(g.get('so_mat', 2)); mi = lat_mau(da, (.0, .0, .0), .14)
    hat = k == 'hat_dau'; rx, rz = (R*.74, R*.95) if hat else (R*.94, R*1.10); day = R*(.34 if hat else mat_day); mo_ = mo+.35 if hat else mo; kt = dict(iris=iris, trang=TRANG if g.get('trang') is None else g['trang'], kieu=k, mo=mo_, nghieng=ng, mi=mi)
    sep = sep or R*1.22
    cho = {1: [(0, 0, 1.5, 0)], 2: [(sep, 0, 1, 1)], 3: [(0, .52*R, 1.12, 0), (sep*1.42, -.28*R, .84, 1)], 4: [(sep*.86, .62*R, .92, 1), (sep*1.5, -.62*R, .66, 1)], 5: [(0, .72*R, 1.05, 0), (sep*1.30, .30*R, .74, 1), (sep*1.95, -.66*R, .54, 1)]}[so]
    dinh = z+R
    for x, dz, t, hai in cho:
        for sg in ((-1, 1) if hai else (0,)): M.mat_cau(sg*x, z+dz, rx*t, rz*t, day*t, sg=sg, **kt)
        dinh = max(dinh, z+dz+rz*t)
    if g['long_may']:
        m = mau(g['mau_may']) if g.get('mau_may') else dam(da, .25)
        if so in (1, 3, 5): M.may(0, dinh+.30*R, R*1.0, R*.17, m, 0, day*.25)
        else:
            for sg in (-1, 1): M.may(sg*cho[0][0]*1.04, z+cho[0][1]+rz*cho[0][2]+.34*R, R*.72, R*.155, m, sg, day*.25)
    if g['ma_hong']: M.ma_hong(sep*1.62 if so != 1 else R*1.75, zm+.55*R if zm else z-R*1.1, R*.42, lat_mau(da, (.95, .22, .25), .62))
    zm = z-R*1.75 if zm is None else zm; W = R*(1.75 if g['rang'] == 'quai' else 1.25)*g['mieng_to']
    if g.get('mui', 'khong') != 'khong': M.mui((z+zm)/2+.10*R, R*.30, mau(g['mau_mui']), g['mui'])
    M.mieng(zm, W, moi=lat_mau(da, (.10, .01, .015), .72) if sum(da) > .12 else dam(da, 3.), rang=g['rang'], noi_=noi_); return M


# ───────────────────────── nhãn, chữ ─────────────────────────
def _tim_anh(ten, ct):
    ds = [ten] + [os.path.join(d, ten+x) for d in (ct.get('thu_muc'), os.environ.get('NTV_THU_MUC_CANH'), os.getcwd()) if d for x in ('', '.png')]
    if TIM_ANH: ds.insert(0, TIM_ANH(ten))
    f = next((x for x in ds if x and os.path.isfile(x)), None)
    if f is None: raise ValueError(f'không thấy ảnh nhãn {ten!r}. Hãy nhập ảnh vào Kho rồi chọn lại.')
    return f

def doc_nhan(f):
    """Ảnh của người dùng -> (h, w, 4) u1, cạnh dài nhất 1024."""
    from PIL import Image, ImageOps
    try:
        with Image.open(f) as a:
            if a.size[0]*a.size[1] > 60e6 or min(a.size) < 4: raise ValueError
            a = ImageOps.exif_transpose(a).convert('RGBA'); a.thumbnail((1024, 1024), Image.LANCZOS); return np.asarray(a)
    except Exception: raise ValueError(f'ảnh nhãn {os.path.basename(f)} bị hỏng hoặc không phải ảnh') from None

def ve_chu(chu, m, ti, vien=None):
    """Chữ -> ảnh nền trong suốt, tự xuống dòng cho vừa khung có tỉ lệ rộng/cao = ti."""
    from PIL import Image, ImageDraw, ImageFont
    F = ImageFont.truetype(os.path.join(os.path.dirname(GOC_NGUON), 'app', 'web', 'phong', 'be-vietnam-pro-bold.ttf'), 160); d = ImageDraw.Draw(Image.new('L', (8, 8))); tu = [q.split(' ') for q in chu.split('\n')]; tot = None
    for rong in sorted({int(d.textlength(' '.join(q[i:j]), F))+1 for q in tu for i in range(len(q)) for j in range(i+1, len(q)+1)}):
        D = []
        for q in tu:
            h = ''
            for w in q:
                if h and d.textlength(h+' '+w, F) > rong: D.append(h); h = w
                else: h = f'{h} {w}'.strip()
            D.append(h)
        W = max(d.textlength(h, F) for h in D); H = len(D)*186; k = min(ti/W, 1/H)
        if tot is None or k > tot[0]*1.02: tot = (k, D, W, H)
    _, D, W, H = tot; e = 14 if vien else 0; a = Image.new('RGBA', (int(W)+40, int(H)+50), (0, 0, 0, 0)); v = ImageDraw.Draw(a); s = lambda c: tuple(int(round(255*x)) for x in np.clip(np.where(A(c) < .0031308, A(c)*12.92, 1.055*np.maximum(A(c), 1e-9)**(1/2.4)-.055), 0, 1))+(255,)
    for i, h in enumerate(D): v.text((a.size[0]/2, 20+186*i+93), h, s(m), F, anchor='mm', stroke_width=e, stroke_fill=s(vien) if vien else None)
    b = a.getbbox(); a = a.crop(b) if b else a; a.thumbnail((1024, 1024)); return np.asarray(a)

def dan_nhan(B, H, vung, ma, noi_=.004, cung=None):
    """Dán ảnh H lên thân trong vung = (tâm z, rộng nhất, cao nhất, 'truoc'|'sau'[, tâm x]); uốn theo mặt thân, không méo."""
    import do_vat; do_vat.noi_xuat_nhanh(); z, w, h, phia = vung[:4]; x0 = vung[4] if len(vung) > 4 else 0.; sg = -1 if phia == 'truoc' else 1; be = BeMat(B.bvh(), x0, z, max(w, h)*.62, sg); t = H.shape[1]/H.shape[0]; W, C = (w, w/t) if w/t <= h else (h*t, h)
    # đi theo độ dài thật trên mặt cong để nhãn quấn quanh thân mà chữ không bị bóp
    x = np.linspace(-.62*w, .62*w, 401); s_ = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(be.y(x0+x, np.full(401, z)))))]; s_ -= np.interp(0, x, s_); nx, nz = 33, 17; u, v = np.linspace(0, 1, nx), np.linspace(0, 1, nz)
    X = x0+np.interp((u-.5)*W, s_, x)*(1 if sg < 0 else -1); Q = np.c_[np.repeat(X, nz), np.tile(z+(v-.5)*C, nx), np.full(nx*nz, noi_)]; P = be.p(Q); F = huong_mat(P, o_luoi(nx, nz), sg); ten = f'{B.ma}_nhan_{ma}'
    cat = do_vat.nen_trong(H); m = do_vat.vl_anh(f'{B.ma}_{zlib.crc32(H.tobytes()):08x}', H, cat); me = mesh(ten, P*B.k, F, [m]); uv = me.uv_layers.new(name='UV'); q = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', q); uv.data.foreach_set('uv', np.c_[np.repeat(u, nz), np.tile(v, nx)][q].astype('f').ravel()); o = rieng(vat_the(ten, me, B.col, B.goc))
    if cung: return ('cung', (o, cung))
    return ('da', (o, bon(B.cot(P))))

def nhan_va_chu(B, ct, g, vung, cung=None):
    """vung: {'ca': …, 'nhan': …, 'chu': …, 'sau': …}. Trả các mảnh thêm."""
    ra = []; anh = doc_nhan(_tim_anh(g['nhan_anh'], ct)) if g.get('nhan_anh') else None; chu = g.get('chu', ''); nen = mau(g['mau_chu']) if g.get('mau_chu') else (.06, .05, .08); sau = g.get('nhan_cho') == 'sau' and 'sau' in vung
    if chu:
        v = vung['sau'] if sau and anh is None else vung['chu'] if anh is not None and not sau else vung['ca']; ra.append(dan_nhan(B, ve_chu(chu, nen, v[1]/v[2], TRANG if g.get('vien_chu') else None), v, 'chu', .0065, cung))
    if anh is not None: ra.append(dan_nhan(B, anh, vung['sau'] if sau else vung['nhan'] if chu else vung['ca'], 'anh', .0045, cung))
    return ra


# ───────────────────────── robot ─────────────────────────
def _soc_ong(B, P, r, w, m, vong=9, n=12):
    """Ống xếp mềm qua các điểm P, uốn theo hàm trọng số w."""
    P = A(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], vong*4+1); Q = np.stack([np.interp(t, L, P[:, i]) for i in range(3)], 1); rr = r*(1+.13*np.abs(np.sin(t/L[-1]*pi*vong))**.7); g = ngoai(ong(Q, rr*.9, n, chia=1)); B.luoi_mem(g, m, w(g[0]))

def _tay_kep(B, h, m, m2):
    """Bàn tay robot ba càng, vẫn dùng tên khớp ngón để cầm nắm được."""
    W = B.tay['co_tay']; X = Ry(pi/2)
    B.cung2('co_tay', dat(nang(.10*h, .17*h, .17*h, 18), W-A((.05*h, 0, 0)), X), m2); B.cung2('ban_tay', dat(xoay_tron([(.16*h, .10*h), (.36*h, .22*h), (.38*h, .50*h), (.30*h, .66*h), (0, .68*h)], 26), W, X), m)
    for t, (a, d, l) in ngon_tay(W, h).items():
        r = .125*h; b = a+d*l*.52; e = a+d*l*1.25; j1, j2 = doi_ten(t+'_1_T')[:-4], None
        for i, (p, q, r0, r1) in enumerate(((a-d*.1*h, b, r*1.05, r*.95), (b, e, r*.95, r*.62))):
            R = khung(q-p); g = dat(dat(nang(np.linalg.norm(q-p), r0, r1, 10, 3, giua=1), (0, 0, 0), X), p, R); k = doi_ten(f'{t}_{i+1}_T'); B.cung(k, g, m if i else m2); B.cung(ben(k), guong(g), m if i else m2)

def _tay_gang(B, h, m):
    """Bàn tay bốn ngón mềm (da liền), dùng cho robot và đồ vật."""
    N = Nan(); W = B.tay['co_tay']; T = dict(B.tay); T['vai'], T['khuyu'] = W-A((.30*h, 0, 0)), W-A((.16*h, 0, 0)); N2 = Nan(); r = .16*h; B.nan_tay(N2, (r, r, r), m, m, vong_co=.27*h, goc=T, h=h)
    # bỏ đoạn cẳng tay, chỉ giữ bàn tay
    N2.m = N2.m[1:]; N2.chuoi['tay'] = chuoi(['co_tay_T', 'ban_tay_T'], [A(B.khop['ban_tay_T'])], [(1, 0, 0)], [.1*h]); mot = Nan(); mot.m = [((lambda f: (lambda q: f(q)))(f), c, a, k, d) for f, c, a, k, d in N2.m]; mot.chuoi = N2.chuoi
    e = .068*h; ax = [truc_luoi(W[0]-.22*h, W[0]+1.72*h, e), truc_luoi(W[1]-.95*h, W[1]+.60*h, e), truc_luoi(W[2]-.34*h, W[2]+.34*h, e)]; g = duc(mot.f, ax); w = mot.trong_so(g[0], .10*h); B.luoi_mem(g, vl(m, .5), w); q = guong(g); B.luoi_mem(q, vl(m, .5), {ben(k): x for k, x in w.items()})

def _chi_ong(B, r, m, hai_dau, w, n=14, vong=22):
    """Ống trơn thẳng, uốn theo hàm trọng số; làm cả hai bên."""
    P, Q = (A(q, float) for q in hai_dau); g = ngoai(ong([P+(Q-P)*t for t in np.linspace(0, 1, vong)], r, n, chia=1)); T = w(g[0]); M = vl(m, .5, phu=.15); B.luoi_mem(g, M, T); B.luoi_mem(guong(g), M, {ben(k): x for k, x in T.items()})

def _tay_chan_do(B, g, mc, mg, mgi, rt, rc, h, f, giay=True, ngam=.02):
    """Tay chân kiểu nhân vật quảng cáo: ống thon, găng bốn ngón, giày có đế trắng."""
    V, K, W, H, G, C = (A(B.khop[t+'_T'], float) for t in ('vai', 'khuyu', 'co_tay', 'hang', 'goi', 'co_chan')); X = (1, 0, 0)
    _chi_ong(B, rt, mc, (V-A((.02, 0, 0)), W+A((.02*h, 0, 0))), chuoi(['nguc', 'vai_T', 'khuyu_T', 'co_tay_T'], [V, K, W], [X]*3, [rt*.8, rt*1.7, rt*.8])); _tay_gang(B, h, mg)
    _chi_ong(B, rc, mc, (H+A((0, 0, ngam)), C-A((0, 0, .1*f))), chuoi(['hong', 'hang_T', 'goi_T', 'co_chan_T'], [H, G, C], [(0, 0, -1)]*3, [rc*.8, rc*1.5, rc*.7]), vong=18)
    N = Nan(); B.nan_chan(N, (rc, rc, rc), mc, mgi, f, 'giay' if giay else 'tran'); N.m = N.m[1:]; q = duc(N.f, [truc_luoi(C[0]-.33*f-.03, C[0]+.36*f+.05, .0125), truc_luoi(-.95*f, .50*f, .0135), truc_luoi(-.012, .75*f, .0125)])
    q = cat_theo(q, [lambda p: p[:, 2]-.155*f]) if giay else q; co = mau_goc(q, (lambda p: pha(tron_mau(len(p), mgi), TRANG, 1.*(p[:, 2] < .155*f))) if giay else (lambda p: tron_mau(len(p), mgi))); co = np.c_[co, np.ones(len(co))]; T = N.trong_so(q[0]); M = vl_dinh(.45, .2); B.luoi_mem(q, M, T, co); B.luoi_mem(guong(q), M, {ben(k): x for k, x in T.items()}, co.reshape(-1, 3, 4)[:, ::-1].reshape(-1, 4))

def lam_robot(B, ct, g):
    c1, c2, c3, sang = (mau(g[k]) for k in ('mau_chinh', 'mau_phu', 'mau_khop', 'mau_den')); M1, M2, M3 = vl(c1, .32, .0, phu=.55), vl(c2, .35, .0, phu=.4), vl(c3, .38, .75); MS = vl(sang, .4, sang=1.8); MD = vl(DEN, .35, phu=.3)
    b = .82+.36*g['beo']; dt = g['dau_to']; kt, kd = g['than'], g['dau']; lien = kd == 'lien'; tl = g['tay_dai']; Lt, Lc = .205*tl, .195*tl; h = .145; w = {'hop': .185, 'trung': .195, 'tru': .175, 'cau': .225, 'phieu': .20, 'dau_oc': .19}[kt]*b; hz = .50 if g['chan'] != 'banh' else .40; ch = .43; zv = hz+ch*(.80 if kt != 'cau' else .62)
    rv = w+.055 if kt != 'phieu' else w*1.12+.05; dau = hz+ch+.085; hs = .205*dt; x1 = min(.115*b, w*.62); f = .19
    B.xuong(hz, hz+.10, hz+.20, hz+ch+.015, dau if not lien else hz+ch*.55, (rv, 0, zv), Lt, Lc, h, (x1, 0, hz-.015), (x1, -.004, (hz+.09)/2+.005), (x1, 0, .098), (x1+.01, -.075, .035))
    B.H0 = dau+2*hs*.86 if not lien else hz+ch*1.55; B.cot = chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [(0, 0, hz+.05), (0, 0, hz+.12), (0, 0, hz+ch+.02), (0, 0, dau)], [(0, 0, 1)]*4, [.04, .05, .03, .03]); z0, z1 = hz+.115, hz+ch
    # thân
    B.cung('hong', bo_hop((w*1.55, w*1.15, .115), .05, 5, c=(0, 0, hz+.012)), M2); B.uon(ngoai(ong([(0, 0, hz+.04+.012*i) for i in range(10)], [w*.60*(1+.10*(i % 2)) for i in range(10)], 26, chia=1)), M3, False)
    cz, H = (z0+z1)/2, z1-z0
    if kt == 'hop': T = bo_hop((2*w, 1.42*w, H), .055, 4, (1, 1, 1), (0, 0, cz)); D = w*.71
    elif kt == 'trung': T = xoay_tron([(w*.72*sin(a) if a < 0 else w*q, z0+H*t) for t, q, a in [(t, sin(pi*min(1, .10+.90*t)**.72)**.55, 0) for t in np.linspace(0, 1, 24)]], 36); D = w*.9
    elif kt == 'tru': T = xoay_tron([(w*.9, z0), (w*.97, z0+.008), (w, z0+.025), (w, z1-.045), (w*.95, z1-.015), (w*.82, z1)], 36); D = w
    elif kt == 'cau': T = cau((w, w*.92, H*.60), (0, 0, cz), 36); D = w*.92
    elif kt == 'phieu': T = bo_hop((2, 2, 2), .42, 5, (1, 1, 2)); v = T[0].copy(); s = 1.12+(.70-1.12)*(1-v[:, 2])/2; T = (np.c_[v[:, 0]*w*s, v[:, 1]*w*.72*s, cz+v[:, 2]*H/2], T[1]); D = w*.76
    else: T = xoay_tron(muot_bd([(w*.70, z0), (w*.98, z0+H*.16), (w*.80, z0+H*.42), (w*1.02, z0+H*.72), (w*.70, z1)]), 36); D = w*.95
    B.cung('nguc', T, M1, True)
    be = BeMat(B.bvh([ngoai(T)]), 0, cz, .26, -1, 60)
    def dan_nguc(q, m, sg=1): v = be.p(q[0]); B.mem.append(dict(v=v, f=huong_mat(v, q[1]), m=m, w={'nguc': np.ones(len(v))}, mau=None))
    dn = g['den_nguc']; zd = z0+H*.60
    if dn == 'tron': dan_nguc(dia(0, zd, .075, .075, .016, -.004, 2), M3); dan_nguc(dia(0, zd, .056, .056, .024, .012, 2), MS)
    if dn == 'tim': a = np.linspace(0, 2*pi, 40, endpoint=False); P = np.c_[16*np.sin(a)**3, 13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a)]/16*.072; t = np.sin(np.linspace(0, pi/2, 7)); q = np.stack([(P[:, None, 0]*t), zd+P[:, None, 1]*t, np.broadcast_to(.004+.02*np.sqrt(1-t**4), (40, 7))], -1).reshape(-1, 3); dan_nguc((q, o_luoi(40, 7, kin=True)), MS)
    if dn == 'vach':
        for i in range(3): dan_nguc(dia(0, zd+.05-.045*i, .085-.018*i, .013, .014, -.003, 4), MS)
    if dn == 'nut':
        dan_nguc(dia(0, zd, .105, .066, .010, -.004, 6), M2)
        for i, m in enumerate((MS, vl((1., .55, .05), .4, sang=1.), vl((.15, .75, .25), .4, sang=1.))): dan_nguc(dia(-.056+.056*i, zd, .019, .019, .024, .008, 2, 20, 5), m)
    # đầu
    zc = dau+hs*.86; J = 'dau'; ld = []
    if lien: zc, hx, hy, hzz = z1-.005, w*.98, D*.98, w*.86; ld.append((ngoai(xoay_tron([(w*.99*cos(a), zc+hzz*sin(a)) for a in np.linspace(0, pi/2, 16)], 36)), M1)); B.cung('co', xoay_tron([(w*.9, zc-.02), (w*.9, zc+.02)], 40), M3)
    else:
        B.cung('co', xoay_tron([(.062, z1-.02), (.055, z1+.02), (.07, z1+.035), (.055, z1+.05), (.07, z1+.065), (.058, z1+.09)], 28), M3)
        if kd == 'hop': hx, hy = hs*1.12, hs*.86; ld.append((bo_hop((2*hx, 2*hy, 1.72*hs), .07, 4, (1, 1, 1), (0, 0, zc)), M1))
        elif kd == 'tron': hx, hy = hs*1.08, hs*.98; ld.append((cau((hx, hy, hs*.88), (0, 0, zc), 38), M1))
        elif kd == 'tru': hx = hy = hs*.94; ld.append((xoay_tron([(hx*.90, zc-hs*.86), (hx*.985, zc-hs*.82), (hx, zc-hs*.74), (hx, zc+hs*.42)]+[(hx*cos(a), zc+hs*.42+hs*.46*sin(a)) for a in np.linspace(.1, pi/2, 10)], 38), M1))
        elif kd == 'tivi': hx, hy = hs*1.30, hs*.62; ld.append((bo_hop((2*hx, 2*hy, 1.72*hs), .055, 4, (1, 1, 1), (0, 0, zc)), M1)); ld.append((bo_hop((1.3*hx, .7*hy, 1.2*hs), .05, 5, c=(0, hy*1.0, zc)), M2))
        elif kd == 'dau_dua': hx, hy = hs*1.25, hs*.92; ld.append((cau((hx, hy, hs*.72), (0, 0, zc), 38), M1))
        else: hx, hy = hs*1.0, hs*.92; ld.append((xoay_tron([(hx*.55, zc-hs*.86)]+[(hx*(1-.30*((t-.62)/.62)**2 if t < .62 else sqrt(max(0, 1-((t-.62)/.38)**2))), zc-hs*.86+t*hs*1.76) for t in np.linspace(.05, 1, 22)], 38), M1))
    for q, m in ld: B.cung(J, q, m)
    dq = [ngoai(q) for q, _ in ld[:1]]; top = max(q[0][:, 2].max() for q in dq); fz = zc+(hs*.02 if not lien else w*.34); be2 = BeMat(B.bvh(dq), 0, fz, max(hx, hs)*1.05, -1, 72); B.k = g['cao']/B.H0
    # tai, ăng ten
    at = g['ang_ten']; hx_ = B.bvh(dq).ray_cast(Vector((9, 0, fz)), Vector((-1, 0, 0)))[0].x
    if at in ('mot', 'hai'):
        for x, n in (((0, 0),) if at == 'mot' else ((-.55*hx, 1), (.55*hx, 1))):
            q = B.bvh(dq).ray_cast(Vector((x+.0007, .0009, 9)), Vector((0, 0, -1)))[0]; P0 = A(q); P1 = P0+A((x*.35, .01, .15)); t = '' if n == 0 else '_T' if x > 0 else '_P'; j = 'phu_ang_ten'+t; B.khop[j] = tuple(P0); B.cha[j] = 'dau'
            B.cung(J, dat(xoay_tron([(.032, -.012), (.032, .008), (.018, .02), (0, .02)], 20), P0), M3); B.cung(j, ong_dan([P0, P1], .0075, 10), M3); B.cung(j, cau(.030, P1, 20), MS)
    if at == 'tai_nghe':
        B.cung(J, dat(vong_xuyen(max(hx_, hs*.9)*1.03, .018, 40, 10, 'y'), (0, 0, fz), None), M2); [B.cung(J, dat(xoay_tron([(.07, 0), (.078, .012), (.078, .04), (.06, .055), (0, .055)], 28), (sg*(hx_-.006), 0, fz), Ry(sg*pi/2)), M2) for sg in (-1, 1)]
    if at == 'oc':
        for sg in (-1, 1): B.cung(J, dat(xoay_tron([(.045, -.01), (.045, .02), (.03, .03), (.03, .045), (.05, .05), (.05, .07), (.03, .078), (0, .078)], 24), (sg*(hx_-.004), 0, fz), Ry(sg*pi/2)), M3)
    if at == 'canh_quat':
        q = A(B.bvh(dq).ray_cast(Vector((.0007, .0009, 9)), Vector((0, 0, -1)))[0]); B.khop['phu_canh_quat'] = tuple(q+A((0, 0, .06))); B.cha['phu_canh_quat'] = 'dau'; B.cung(J, ong_dan([q, q+A((0, 0, .06))], .012, 12), M3); B.cung('phu_canh_quat', cau(.022, q+A((0, 0, .065)), 16), M2)
        for sg in (0, pi): B.cung('phu_canh_quat', dat(bo_hop((.17, .045, .010), .004, 2, c=(.095, 0, 0)), q+A((0, 0, .068)), Rz(sg)@Rx(.25)), MS)
    # chân tay
    X = Ry(pi/2); V, K, W = (A(B.khop[t+'_T']) for t in ('vai', 'khuyu', 'co_tay')); r = .043
    B.cung2('vai', cau(.066, V, 20), M2); B.cung2('nguc', dat(xoay_tron([(.052, -.08), (.052, .01)], 24), V, X), M3)
    if g['tay'] == 'khop':
        B.cung2('vai', dat(nang(Lt-.03, r*.92, r*.80, 22), V+A((.02, 0, 0)), X), M1); B.cung2('khuyu', dat(bo_hop((.075, .095, .075), .035, 3), K), M3); B.cung2('khuyu', dat(xoay_tron([(r*.75, .03), (r*.95, .045), (r*1.28, Lc*.70), (r*1.25, Lc-.022), (r*1.02, Lc-.010), (0, Lc-.010)], 26), K, X), M1); B.cung2('khuyu', dat(vong_xuyen(r*1.27, .008, 28, 8), K+A((Lc*.72, 0, 0)), X), M2)
    else:
        w_ = chuoi(['vai_T', 'khuyu_T'], [K], [(1, 0, 0)], [.065]); P = [V+A((.03, 0, 0)), W-A((.035, 0, 0))]
        _soc_ong(B, P, r*.82, w_, M3, 11); _soc_ong(B, [q*(-1, 1, 1) for q in P], r*.82, lambda v: {ben(k): q for k, q in w_(v*(-1, 1, 1)).items()}, M3, 11); B.cung2('khuyu', dat(xoay_tron([(r*.9, -.055), (r*1.3, -.045), (r*1.3, -.012), (r*1.0, -.004), (0, -.004)], 26), W, X), M2)
    (_tay_kep(B, h, M1, M3) if g['ban_tay'] == 'kep' else _tay_gang(B, h, c2))
    H_, G, C = (A(B.khop[t+'_T']) for t in ('hang', 'goi', 'co_chan')); Ld, Lo = H_[2]-G[2], G[2]-C[2]; U = Rx(pi)
    B.cung2('hang', cau(.062, H_, 20), M3)
    if g['chan'] == 'ong':
        w_ = chuoi(['hang_T', 'goi_T'], [G], [(0, 0, -1)], [.06]); P = [H_-A((0, 0, .03)), C+A((0, 0, .03))]; _soc_ong(B, P, r*1.0, w_, M3, 11); _soc_ong(B, [q*(-1, 1, 1) for q in P], r*1.0, lambda v: {ben(k): q for k, q in w_(v*(-1, 1, 1)).items()}, M3, 11)
    else:
        B.cung2('hang', dat(nang(Ld-.035, r*1.12, r*.92, 22), H_-A((0, 0, .02)), U), M1); B.cung2('goi', dat(xoay_tron([(.0, -.052), (.040, -.052), (.046, -.045), (.046, .045), (.040, .052), (0, .052)], 26), G, X), M3); B.cung2('goi', dat(xoay_tron([(r*.85, .02), (r*1.0, .04), (r*1.42, Lo*.70), (r*1.45, Lo-.03), (r*1.15, Lo-.012), (0, Lo-.012)], 26), G, U), M1)
    if g['chan'] == 'banh':
        R_ = .098; j = 'phu_banh'
        for t, sg in (('_T', 1), ('_P', -1)): B.khop[j+t] = (sg*C[0], 0, R_); B.cha[j+t] = 'co_chan'+t
        q = dat(xoay_tron([(R_*.55, -.034), (R_*.88, -.036), (R_, -.022), (R_, .022), (R_*.88, .036), (R_*.55, .034)], 40), (C[0], 0, R_), X); B.cung2(j, q, vl((.03, .03, .035), .7)); B.cung2(j, dat(xoay_tron([(0, -.041), (R_*.5, -.041), (R_*.58, -.032), (R_*.58, .032), (R_*.5, .041), (0, .041)], 30), (C[0], 0, R_), X), M2)
        for a in range(5): B.cung2(j, dat(cau((.010, .012, .012), n=10), (C[0]+.041, R_*.32*sin(a*2*pi/5), R_+R_*.32*cos(a*2*pi/5))), MS)
        B.cung2('co_chan', bo_hop((.10, .20, .035), .017, 4, c=(C[0], 0, 2*R_+.018)), M1)
        B.khop['mui_chan_T'] = (C[0], -.05, .02); B.khop['mui_chan_P'] = (-C[0], -.05, .02)
    else:
        N = Nan(); x = C[0]; B.cung2('co_chan', cau(.045, C, 16), M3); g_ = bo_hop((.135, .15, .085), .038, 4, (1, 1, 1), (x, .012, .0435)); B.cung2('co_chan', g_, M2); B.cung2('mui_chan', bo_hop((.142, .105, .066), .032, 4, c=(x, -.098, .0335)), M1)
    # mặt
    M = Mat(B, B.goc, be2); mo, ng, may_, cuoi = NET[g['net']]; M.root['may'], M.root['cuoi'] = float(may_), float(cuoi); hi, wi = (hs*.60, min(hx*.82, hs*1.12)) if not lien else (w*.40, w*.80)
    if g['mat'] == 'man_hinh':
        s_mu = 5 if kd in ('hop', 'tivi') else 3; M.dan('khung', [(*dia(0, fz, wi*1.07, hi*1.10, .012, -.006, s_mu, 44, 6), M3)]); M.dan('man', [(*dia(0, fz, wi, hi, .017, .012, s_mu, 44, 6), vl((.012, .016, .03), .12, phu=1.))]); _mat_led(M, fz, wi, hi, sang, g, .0205)
    else:
        so = g['mat'] == 'mot_mat'; R = hs*(.44 if so else .30); L = [(0, 0)] if so else [(-hx*.44, -1), (hx*.44, 1)]; ze = fz+hs*.18
        for x, sg in L: M.mat_cau(x, ze, R, R, R*.62, dam(c1, .8) if sum(c1) > .3 else c2, sang, trang=(.035, .04, .06), kieu='den_pha', mo=mo+.25, nghieng=ng, vien=M3, sg=sg, sang=1.3)
        _mieng_robot(M, fz-hs*.46, hs, g, sang, c3)
    B.vung = dict(ca=(z0+H*(.30 if dn != 'khong' else .55), w*1.5, H*(.30 if dn != 'khong' else .55), 'truoc'), nhan=(z0+H*.55, w*1.2, H*.36, 'truoc'), chu=(z0+H*.2, w*1.4, H*.18, 'truoc'), sau=(cz, w*1.4, H*.7, 'sau')); B.ghim = 'nguc'; return M

def _mat_led(M, fz, wi, hi, m, g, no):
    """Mắt, miệng bằng đèn trên màn hình đen: chớp, cười cong, nhìn theo, cau, buồn."""
    vm = vl(m, .4, sang=1.9); ze = fz+hi*.16; ex = wi*.46; r = hi*.33; kieu = g['led']; n, q = 32, 6
    rx, rz, mu = {'oval': (r*.80, r*1.12, 2.), 'vuong': (r*.95, r*.95, 5.), 'tron': (r, r, 2.), 'vach': (r*1.15, r*.42, 4.)}[kieu]
    for sg in (-1, 1):
        def f(st, sg=sg):
            v = dia(0, 0, rx, rz, .004, .0, mu, n, q)[0]; x, z, o = v.T; c, d, a, b = (st.get(k, 0.) for k in ('cuoi', 'nham', 'cau', 'buon')); t = -x/rx*sg
            zc = r*.62*(1-(x/rx)**2)-r*.30+z*.30*(rx/rz)**.3; z = z*(1-c)+zc*c; zn = z*.10-r*.05; z = z*(1-d)+zn*d; z = z-a*(.55*np.clip(z/rz+.0, 0, 1)*rz*(.45+.75*t))+b*(-.5*np.clip(z/rz, 0, 1)*rz*(.35-.65*t)); s_ = 1+.10*st.get('len', 0.)
            return np.c_[sg*ex+x*s_+st.get('x', 0.)*wi*.17, ze+z*s_+st.get('z', 0.)*hi*.20, no+o]
        M.dan('led', [(f, o_luoi(n, q, kin=True), vm)], [('nham', 'a', dict(a='nham_mat'), dict(nham=1.)), ('cuoi', 'min(1,max(a-.45,0)*2.2)*(1-b)*(1-c)', dict(a='cuoi', b='nham_mat', c='ham'), dict(cuoi=1.)), ('cau', 'max(-a,0)*(1-b)', dict(a='may', b='nham_mat'), dict(cau=1.)), ('len', 'max(a,0)', dict(a='may'), dict(len=1.)), ('buon', 'a*(1-b)', dict(a='buon', b='nham_mat'), dict(buon=1.)), ('nx', 'a', dict(a='nhin_x'), dict(x=1.)), ('nz', 'a', dict(a='nhin_z'), dict(z=1.))])
    M.mieng(fz-hi*.50, wi*.30, m, 'khong', trong=dam(m, .10), luoi_=None, day=hi*.052, noi_=no, sang=1.9, net=.22)
    if g['ma_hong']:
        for sg in (-1, 1): q = dia(sg*wi*.76, fz-hi*.34, hi*.15, hi*.085, .002, .0); M.dan('ma', [(q[0]+A((0, 0, no)), q[1], vl((1., .18, .30), .5, sang=.9))])

def _mieng_robot(M, z, hs, g, sang, c3):
    if g['mieng'] == 'loa':
        n = 7; W = hs*.52; V = vl(c3, .4, .7); M.dan('khung_loa', [(*dia(0, z, W*1.18, hs*.20, .010, -.004, 5, 48, 7), V)]); M.dan('nen_loa', [(*dia(0, z, W*1.08, hs*.165, .0125, .008, 5, 48, 7), vl(DEN, .5))])
        def f(st):
            v = []
            for i in range(n):
                u = -1+2*i/(n-1); q = dia(u*W*.86, 0, W*.075, 1., .004, 0., 4, 16, 4)[0]; ho = .022+(.030*(1-u*u)+.012)*0+st.get('ham', 0.)*(.105-.06*abs(u))*(1 if i % 2 else .72); q[:, 1] = z+q[:, 1]*hs*(ho+.0)/1.+hs*(st.get('cuoi', 0.)*.09*(u*u-.4)-st.get('buon', 0.)*.09*(u*u-.4)); q[:, 0] *= 1-.35*st.get('tron', 0.); q[:, 2] += .0135; v.append(q)
            return np.concatenate(v)
        o = o_luoi(16, 4, kin=True); F = [[a+i*64 for a in q] for i in range(n) for q in o]; M.dan('loa', [(f, F, vl(sang, .4, sang=1.7))], [('ham', 'a', dict(a='ham'), dict(ham=1.)), ('cuoi', 'max(a,0)', dict(a='cuoi'), dict(cuoi=1.)), ('buon', 'min(1,b+max(-a,0))', dict(a='cuoi', b='buon'), dict(buon=1.)), ('tron', 'a', dict(a='tron'), dict(tron=1.))])
    elif g['mieng'] != 'khong': M.mieng(z, hs*.46, dam(c3, .45), 'hai_ham' if g['mieng'] == 'rang' else 'khong', trong=(.03, .025, .03), luoi_=(.75, .16, .18) if g['mieng'] == 'thuong' else None)


# ───────────────────────── quái vật, người ngoài hành tinh ─────────────────────────
def hoa_van_cat(g, bung):
    """Đường cắt của hoa văn, khớp với _hoa_van."""
    ra = [bung] if g['bung'] else []
    if g['hoa_van'] == 'dom': ra.append(_dom)
    if g['hoa_van'] == 'soc': ra.append(_soc_)
    if g['hoa_van'] == 'nut': ra.append(_nut_)
    return ra
def _dom(p): return nhieu(p, 13, 5)-.27
def _nut_(p):      # kẽ nứt: ranh giữa các mảng đá không đều
    q = np.c_[abs(p[:, 0]), p[:, 1:]]*4.8; o = np.floor(q); D = []
    for i in range(27):
        c = o+A((i % 3-1, i//3 % 3-1, i//9-1)); r = np.sin(c@A([[127.1, 269.5, 113.5], [311.7, 183.3, 271.9], [74.7, 246.1, 124.6]]))*43758.5453; D.append(np.linalg.norm(c+r-np.floor(r)-q, axis=1))
    D = np.sort(np.stack(D), 0); return .072-(D[1]-D[0])
def _soc_(p): return np.sin(p[:, 2]*36+2.2*abs(p[:, 0])*4)-.42

def _hoa_van(g, c1, c2, c3, zb, zt, bung):
    """Màu da: bụng sáng, hoa văn. bung(q) < 0 là vùng bụng."""
    hv = g['hoa_van']
    def f(p):
        q = doi(p); c = tron_mau(len(p), c1); c = pha(c, dam(c1, .80), buoc(zt, zb, p[:, 2])*.5)
        if hv == 'dom': c = pha(c, c3, 1.*(_dom(p) > 0))
        if hv == 'soc': c = pha(c, c3, 1.*(_soc_(p) > 0))
        if hv == 'nut': k = _nut_(p); c = pha(c*(.86+.28*buoc(-.1, -.5, k))[:, None], c3, 1.*(k > 0))
        if hv == 'chuyen': c = pha(c, c3, buoc(zb+.1*(zt-zb), zt, p[:, 2]))
        return pha(c, c2, 1.*(bung(q) < 0)) if g['bung'] else c
    return f

def lam_quai(B, ct, g, alien=False):
    c1, c2, c3 = (mau(g[k]) for k in ('mau_da', 'mau_bung', 'mau_van')); ct_ = mau(g['mau_tay_chan']) if g.get('mau_tay_chan') else c1; dg = g['dang']; b = .84+.32*g['beo']; N = Nan(); f = .175*g['chan_to']; zh = .235
    # (thân dưới, dáng) -> các miếng thân, đỉnh, vai, mặt
    hai = dg in ('hai_khuc', 'dau_to', 'dau_thon')
    if g['mu_kinh']: g = dict(g, mu_kinh=hai, **(dict(tai='khong', sung='khong') if hai else {}))      # mũ kính chỉ hợp dáng có đầu riêng; tai, sừng sẽ đâm thủng kính
    if dg == 'tron': E = [((0, 0, .60), (.36*b, .32*b, .385))]; top = .985; vai = (.315*b, 0, .56); zm, R = .70, .092
    elif dg == 'le': E = [((0, 0, .45), (.365*b, .32*b, .275)), ((0, 0, .74), (.255*b, .235*b, .30))]; top = 1.04; vai = (.275*b, 0, .60); zm, R = .80, .088
    elif dg == 'cao': E = [((0, 0, .46), (.265*b, .235*b, .28)), ((0, 0, .92), (.245*b, .22*b, .28))]; top = 1.20; vai = (.225*b, 0, .66); zm, R = .95, .086
    elif dg == 'vuong': E = [((0, 0, .61), (.33*b, .26*b, .37))]; top = .98; vai = (.305*b, 0, .56); zm, R = .74, .090
    elif dg == 'giot': E = [((0, 0, .47), (.35*b, .31*b, .28)), ((0, 0, .70), (.24*b, .22*b, .26)), ((0, .015, .98), (.085*b, .085*b, .20))]; top = 1.18; vai = (.29*b, 0, .55); zm, R = .70, .086
    elif dg == 'khong_lo': E = [((0, .01, .44), (.215*b, .19*b, .22)), ((0, .03, .80), (.385*b, .275*b, .255)), ((0, -.10, .90), (.215, .215, .205))]; top = 1.11; vai = (.365*b, .02, .83); zm, R = .95, .070      # vai rộng, đầu thụt giữa hai vai, hông nhỏ
    elif dg == 'hai_khuc': E = [((0, 0, .41), (.245*b, .215*b, .22)), ((0, 0, .84), (.325, .29, .275))]; top = 1.115; vai = (.205*b, 0, .50); zm, R = .87, .092
    elif dg == 'dau_to': E = [((0, 0, .38), (.150*b, .125*b, .185)), ((0, 0, .90), (.315, .275, .225)), ((0, -.02, .74), (.185, .17, .17))]; top = 1.125; vai = (.125*b, 0, .475); zm, R = .84, .098
    else: E = [((0, 0, .40), (.145*b, .12*b, .20)), ((0, .02, .90), (.215, .235, .27)), ((0, -.03, .74), (.15, .15, .15))]; top = 1.17; vai = (.12*b, 0, .50); zm, R = .86, .088
    kl = dg == 'khong_lo'; R *= g['mat_to']; zm += .0; tl = g['tay_dai']; Lt, Lc = (.165*tl, .15*tl) if not hai else (.145*tl, .135*tl)
    if kl: Lt, Lc = .215*tl, .205*tl
    h = .145*g['tay_to']*(1.25 if kl else 1); x1 = {'dau_to': .078, 'dau_thon': .075}.get(dg, .135*b if dg != 'cao' else .115*b); zd = E[0][0][2]
    dau = E[0][0][2]+E[0][1][2]+.04 if dg in ('dau_to', 'dau_thon') else (E[1][0][2]-E[1][1][2]*.80) if hai else zd+.02 if dg != 'cao' else .70; hong = zh+.05
    B.xuong(hong, hong+(dau-hong)*.33, hong+(dau-hong)*.62, dau-(dau-hong)*.12 if not hai else dau-.05, dau, vai, Lt, Lc, h, (x1, 0, zh+.045), (x1+.004, -.003, (zh+.13)/2+.012), (x1+.008, 0, .55*f), (x1+.02, -.42*f, .15*f)); B.H0 = top
    kd = B.khop; B.cot = chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [kd['lung'], kd['nguc'], (0, 0, kd['co'][2]), kd['dau']], [(0, 0, 1)]*4, [.05, .05, .05, .06 if not hai else .035]); N.chuoi['than'] = B.cot
    bung = (lambda q: ell(q, (0, E[0][0][1]-E[0][1][1]*.95, E[0][0][2]-.03), (E[0][1][0]*.66, E[0][1][1]*.75, E[0][1][2]*.78)))
    hv = _hoa_van(g, c1, c2, c3, .2, top, bung); mu = {'vuong': 4.2}.get(dg, 2.)
    for i, (c, r) in enumerate(E):
        fn = (lambda p, c=c, r=r: ((abs((p-A(c))/A(r))**mu).sum(1)**(1/mu)-1)*min(r)) if mu > 2 else (lambda p, c=c, r=r: ell(p, c, r)); m_ = hv
        N.them(fn, 'than', m_, {'le': .10, 'cao': .14, 'giot': .12, 'khong_lo': .10}.get(dg, .05 if not (i == 2) else .12))
    if alien and g['bo_do']:      # áo liền thân của người ngoài hành tinh
        cd = mau(g['mau_do']); N.m[0] = (N.m[0][0], 'than', cd, N.m[0][3], False); ct_ = cd
    if hai: N.them(lambda p: cap(p, (0, 0, E[0][0][2]+.05), (0, 0, dau+.03), .070 if not alien else .058, .075 if not alien else .058), 'than', None, .05)
    than_f = [q for q in N.m]; F0 = Nan(); F0.m = than_f
    # tai, sừng mềm nặn liền
    kt = g['tai']
    def dinh(x, y=0.):      # điểm trên đỉnh đầu tại x
        z = np.linspace(top+.3, zd, 700); j = np.flatnonzero(F0.f(np.c_[np.full(700, x), np.full(700, y), z]) < 0); return A((x, y, z[j[0]] if len(j) else zd))
    rd = E[1][1][0] if len(E) > 1 else E[0][1][0]; rd = min(rd, .33)
    if kt == 'tron': qt = dinh(rd*.68); N.them(lambda p: np.maximum(ell(p, qt+A((.03, 0, .035)), (.085, .045, .085)), -ell(p, qt+A((.03, -.05, .04)), (.052, .035, .052))), 'than', lambda p: pha(hv(p), c2, buoc(.008, -.008, ell(doi(p), qt+A((.03, -.05, .04)), (.062, .04, .062)))), .025)
    if kt == 'nhon': qt = dinh(rd*.62); N.them(lambda p: cap(p, qt-A((0, 0, .03)), qt+A((.085, .0, .17)), .062, .010), 'than', lambda p: pha(hv(p), c2, buoc(0., -.02, p[:, 1]+.025)*buoc(qt[2]+.02, qt[2]+.04, p[:, 2])), .03)
    if kt == 'cup': qt = A((rd*.93, .02, zm+.03)); N.them(lambda p: ell(p, qt+A((.075, .01, -.075)), (.055, .032, .125), ry=-.45), 'than', lambda p: hv(p)*.82, .03)
    if kt == 'dai':
        qt = dinh(rd*.38); et = qt+A((.07, .02, .32)); N.them(lambda p: np.maximum(cap(p*(1, 1.5, 1), qt*(1, 1.5, 1)-A((0, 0, .03)), et*(1, 1.5, 1), .050, .060), -cap(p*(1, 1.5, 1), qt*(1, 1.5, 1)+A((0, -.075, .05)), et*(1, 1.5, 1)+A((0, -.075, 0)), .02, .034)), 'than', lambda p: pha(hv(p), c2, buoc(-.012, -.028, p[:, 1]-np.interp(p[:, 2], [qt[2], et[2]], [qt[1], et[1]]))*buoc(qt[2]+.03, qt[2]+.07, p[:, 2])), .03)
    if kt == 'vay': qt = A((rd*.95, .02, zm)); N.them(lambda p: smin(.01, *[cap(p*(1, 1.6, 1), qt*(1, 1.6, 1), qt*(1, 1.6, 1)+A((.12*cos(a), .03, .12*sin(a))), .026, .011) for a in (.75, .15, -.45)]), 'than', c3, .03)
    # đuôi: ba khớp duoi_1..3
    kd_ = g['duoi']
    if kd_ != 'khong':
        yd = E[0][1][1]*.80; z = zd-E[0][1][2]*.45; Pd = {'nhon': [(0, yd, z), (0, yd+.13, z-.06), (0, yd+.26, z-.03), (0, yd+.36, z+.07)], 'xu': [(0, yd, z), (0, yd+.10, z+.01), (0, yd+.18, z+.09), (0, yd+.20, z+.20)], 'xoan': [(0, yd, z), (0, yd+.09, z-.02), (0, yd+.17, z+.04), (0, yd+.15, z+.13)]}[kd_]; rd_ = {'nhon': (.105, .07, .042, .012), 'xu': (.04, .035, .05, .085), 'xoan': (.045, .038, .032, .024)}[kd_]; Pd = [A(q) for q in Pd]
        for i in range(3): kd[f'duoi_{i+1}'] = tuple(Pd[i])
        N.them(lambda p: np.minimum.reduce([cap(p, Pd[i], Pd[i+1], rd_[i], rd_[i+1]) for i in range(3)]), 'duoi', hv if kd_ != 'xu' else lambda p: pha(hv(p), c3, buoc(.12, .15, p[:, 1]-yd)), .06); N.chuoi['duoi'] = chuoi(['hong', 'duoi_1', 'duoi_2', 'duoi_3'], [Pd[0]+A((0, .02, 0)), Pd[1], Pd[2]], [Pd[1]-Pd[0], Pd[2]-Pd[0], Pd[3]-Pd[1]], [.04, .045, .045])
    rt = .056*(.8+.25*g['beo']) if not hai else .043; rt *= (.75+.25*g['tay_to'])*(1.55 if kl else 1); N0 = len(N.m); mt = hv if ct_ is c1 else ct_
    mb = mau(g['mau_gang']) if g['gang'] else mt; B.nan_tay(N, (rt*1.12, rt*.92, rt*.86), mt, mb if not (alien and g['bo_do'] and not g['gang']) else hv, vong_co=rt*1.32 if g['gang'] or (alien and g['bo_do']) else 0., k=.05 if not hai else .035)
    if g['so_tay'] == 4:
        d = .15 if not hai else .095; V = A((vai[0]*(1.02 if not hai else .95), 0, vai[2]-d)); e = A((cos(.42), 0, -sin(.42))); t2 = dict(vai=V, khuyu=V+e*Lt*.86, co_tay=V+e*(Lt+Lc)*.86, h=h*.88); B.nan_tay(N, (rt*1.02, rt*.86, rt*.80), mt, mb if not (alien and g['bo_do'] and not g['gang']) else hv, ten='2', vong_co=rt*1.25 if g['gang'] or (alien and g['bo_do']) else 0., goc=t2, h=h*.88, ngon=False, k=.045)
        for a, q in (('phu_vai2', 'vai'), ('phu_khuyu2', 'khuyu'), ('phu_tay2', 'co_tay')):
            for t, sg in (('_T', 1), ('_P', -1)): kd[a+t] = tuple(t2[q]*(sg, 1, 1)); B.cha[a+t] = {'phu_vai2': 'nguc', 'phu_khuyu2': 'phu_vai2'+t, 'phu_tay2': 'phu_khuyu2'+t}[a]; B.theo[a+t] = (q+t, .8)
    rc = .072 if not hai else .050; B.nan_chan(N, (rc*1.2, rc, rc*.92), mt, mau(g['mau_gang']) if g['giay'] or (alien and g['bo_do']) else hv, f, 'giay' if g['giay'] or (alien and g['bo_do']) else 'tran', .05)
    for q in ct.get('khoi') or ():      # khối tự do "hoà vào da"
        if q.get('hoa') and q.get('hinh') in ('cau', 'nang'):
            j = q.get('khop', 'nguc'); c = A(kd.get(j, kd['nguc']))+A(q.get('vi_tri', (0, 0, 0)), float)*top; r = A(q.get('co', (.1, .1, .1)), float)*top/2; c[0] = abs(c[0]); m_ = mau(q['mau']) if q.get('mau') else hv; N.them(lambda p, c=c, r=r: ell(p, c, r), 'than', m_, .04)
    W = B.tay['co_tay']; e = (.075 if g["so_tay"] == 2 else .088)*h; ho = (.029 if g['so_tay'] == 2 else .031)*(1.15 if g['hoa_van'] in ('soc', 'dom', 'nut') else 1); mx = ((W[0]-.3*h, W[0]+1.8*h, e),); my = ((-.95*h, .55*h, e*1.15),); mz = ((W[2]-.30*h, W[2]+.30*h, e),)
    if g['so_tay'] == 4: w2 = t2['co_tay']; mz += ((w2[2]-1.05*h, w2[2]+.32*h, e*1.5),)
    ymax = E[0][1][1]*1.25 if kd_ == 'khong' else .72; tl_ = float(g['long']); L_ = {'khong': 0., 'ngan': .022, 'vua': .045, 'xu': .085}[g['kieu_long']]
    zn_ = E[0][0][2]-.005 if hai else max(zm-1.72*R-.9*R*g['mieng_to']-.075, zh+.13); vung = dict(ca=(zn_, E[0][1][0]*1.15, .13, 'truoc'), sau=(zd, E[0][1][0]*1.2, .3, 'sau')); vung.update(nhan=vung['ca'], chu=(zn_-.10, vung['ca'][1], .06, 'truoc'))
    def long(v, N_):
        if not L_: return None
        q = doi(v); d = np.full(len(v), L_)*(.75+.4*buoc(.3, 1., v[:, 2]/top)); w = N_.trong_so(v); tay = sum(x for j, x in w.items() if j.startswith(('ban_tay', 'ngon', 'co_tay', 'phu_tay2'))); d *= 1-buoc(.0, .7, tay); d *= buoc(.52*f, .52*f+.09, v[:, 2]); Wm = R*1.25*g['mieng_to']; zc = zm-1.72*R
        m = smin(.05, ell(q, (R*1.15, -.3, zm), (R*1.6, .5, R*1.45)), ell(q, (0, -.3, zc-.30*Wm), (Wm*1.10, .5, Wm*.85))); d = np.where(v[:, 1] < 0, d*buoc(.0, .11, m), d)
        if g['nhan_anh'] or g['chu']: z_, r_, c_, p_ = vung['sau' if g['nhan_cho'] == 'sau' else 'ca']; d *= np.where((v[:, 1] < 0) == (p_ == 'truoc'), buoc(.0, .05, np.maximum(abs(v[:, 0])-r_*.5, abs(v[:, 2]-z_)-c_*.5)), 1)      # lông chừa chỗ cho nhãn
        if alien and g['bo_do']: d *= sum((x for j, x in w.items() if j in ('dau', 'phu_ang_ten')), np.zeros(len(v)))      # áo thì trơn
        return np.maximum(d, .0)
    hop = ((-(W[0]+1.75*h), -max(.85*f+.03, max(r[1]-c[1] for c, r in E)*1.12), -.012), (W[0]+1.75*h, ymax, max(top+.03, top+(.40 if kt == 'dai' else .20 if kt in ('nhon', 'tron') else .03))))
    ch = lambda a: tuple((-q2, -q1, q3) for q1, q2, q3 in a)
    if g['cao'] >= 2.5 and not L_: ho *= .76 if g['hoa_van'] != 'nut' else .46      # con to: lưới mịn hơn để cú gần không gãy
    B.duc_nan(N, hop, ho, vl_dinh(.42 if not L_ else .8, .35 if alien else 0.), (mx+ch(mx), my, mz+((0, .3*f, .012),)), long, cat=hoa_van_cat(g, lambda p: bung(doi(p))))
    B.than.append(duc(F0.f, [truc_luoi(-.42, .42, .024), truc_luoi(-.42, .42, .024), truc_luoi(.15, top+.05, .024)], 1)); B.k = g['cao']/B.H0; bv = B.bvh(); be = BeMat(bv, 0, zm-R*.6, .30, -1, 80)
    # sừng, gai, ăng ten: gắn cứng vào đầu
    ms = vl(mau(g['mau_sung']), .38, phu=.35); ks = g['sung']
    def sung(P, r0, r1=.004, sg=1, vt=0):
        P = A(P, float); q = ong_dan(P, np.interp(np.linspace(0, 1, (len(P)-1)*6+1), [0, .35, 1], [r0, r0*.80, r1]), 16); return q
    if ks != 'khong':
        x = {'nho': .42, 'cong': .62, 'bo': .80, 'xoan': .60, 'nai': .45, 'mot': 0}[ks]*rd; q = dinh(x, .0) if ks != 'bo' else A((rd*.80, 0, dinh(rd*.80)[2]-.02)); q = q-A((0, 0, .025))
        D = {'nho': [(0, 0, 0), (.012, 0, .06), (.03, 0, .115)], 'cong': [(0, 0, 0), (.06, 0, .08), (.055, -.01, .17), (.0, -.03, .235)], 'bo': [(-.02, 0, 0), (.10, 0, .03), (.17, -.01, .12), (.145, -.03, .215)], 'xoan': [(0, 0, 0), (.07, .02, .06), (.12, .03, .0), (.09, -.03, -.05), (.05, -.06, .0), (.09, -.09, .04)], 'nai': [(0, 0, 0), (.04, .02, .12), (.10, .02, .23)], 'mot': [(0, -.02, 0), (0, -.045, .10), (0, -.05, .22)]}[ks]; r0 = dict(nho=.034, cong=.042, bo=.044, xoan=.042, nai=.02, mot=.042)[ks]
        gs = [sung(q+A(D), r0, .006 if ks != 'nai' else .011)]
        if ks == 'nai': gs += [sung(q+A([(.03, .02, .09), (-.02, 0, .15), (-.03, -.01, .20)]), .015, .008), sung(q+A([(.06, .02, .16), (.13, .01, .17), (.17, 0, .21)]), .014, .008)]
        if ks in ('cong', 'bo', 'mot'):
            P_ = q+A(D); gs += [(lambda c, d, r: dat(vong_xuyen(r, .006, 22, 8), c, np.stack([np.cross((0, 1, 0), d)/np.linalg.norm(np.cross((0, 1, 0), d)), (0, 1, 0), d], 1)))(P_[0]*(1-t)+P_[1]*t, (P_[1]-P_[0])/np.linalg.norm(P_[1]-P_[0]), r0*.93) for t in (.55, .85)]
        for g_ in gs:
            B.cung('dau', g_, ms)
            if ks != 'mot': B.cung('dau', guong(g_), ms)
    if g['gai']:
        for i, z in enumerate(np.linspace(zd-.10, top-.02, 6)):
            u = bv.ray_cast(Vector((.0003, 3, z+.0002)), Vector((0, -1, 0))); 
            if u[0] is None: continue
            P, n = A(u[0]), A(u[1]); n = n if n[1] > 0 or n[2] > .5 else -n; r = .032+.012*sin(pi*i/5); w_ = B.cot(P[None]); j = max(w_, key=lambda k: w_[k][0]); B.cung(j, dat(xoay_tron([(r, -.015), (r*.7, r*.9), (r*.3, r*1.9), (0, r*2.4)], 14), P, khung(n)@Ry(pi/2)), ms)
    if g['ang_ten'] != 'khong':
        for sg in ((0,) if g['ang_ten'] == 'mot' else (-1, 1)):
            q = dinh(rd*.36*abs(sg))*(sg or 1, 1, 1); d = A((.10*sg, -.01, .0)); t = '' if not sg else '_T' if sg > 0 else '_P'; j = 'phu_ang_ten'+t; kd[j] = tuple(q); B.cha[j] = 'dau'; B.cung(j, ong_dan([q-A((0, 0, .02)), q+d*.35+A((0, 0, .11)), q+d+A((0, -.03, .19))], [.014, .010, .008], 12), vl(c1, .45)); B.cung(j, cau(.036, q+d+A((0, -.03, .205)), 22), vl(c3, .4, sang=.9 if alien else 0.))
    if alien and g['bo_do']:
        zc = E[0][0][2]+E[0][1][2]+(.005 if dg in ('dau_to', 'dau_thon') else .0); q = [bv.ray_cast(Vector((2*(1-i), 2*i, zc)), Vector((-(1-i), -i, 0)))[0] for i in (0, 1)]; a_, b_ = (q[0].x if q[0] else .08), (q[1].y if q[1] else .08); v_, f_ = vong_xuyen(1., .24, 36, 10); B.cung('nguc', (v_*(a_*.98, b_*.98, .10)+A((0, 0, zc)), f_), vl(TRANG, .35, phu=.4)); bn = BeMat(bv, 0, E[0][0][2]+.05, .16, -1, 48)
        for r_, m_, n_, d_ in () if (g['chu'] or g['nhan_anh']) and g['nhan_cho'] == 'truoc' else ((.040, TRANG, .009, -.004), (.027, c3, .014, .007)): v_, f_ = dia(0, E[0][0][2]+.055, r_, r_, n_, d_, 2, 28, 6); v_ = bn.p(v_); B.mem.append(dict(v=v_, f=huong_mat(v_, f_), m=vl(m_, .35, phu=.5), w=B.cot(v_), mau=None))
    g['trang'] = None; M = bo_mat(B, be, g, zm, R, c1, sep=max(R*1.16, rd*.36), zm=zm-R*(1.95 if g['so_mat'] == 1 else 1.72), mat_day=.62)
    if g['mu_kinh']:
        r_ = max(top-dau, rd*2)*.5+.06; zc = (top+dau)/2; B.cung('dau', cau((rd+.075, rd+.075, r_+.02), (0, 0, zc+.01), 44), vl_kinh((.90, .96, 1.))); 
    B.vung = vung; return M


# ───────────────────────── đồ vật sống ─────────────────────────
ZD = .27      # đáy thân đồ vật, chân bắt đầu từ đây
def _sao(n, r0, r1, bo=7, goc=pi/2):
    P = [(cos(goc+i*pi/n)*(r1 if i % 2 else r0), sin(goc+i*pi/n)*(r1 if i % 2 else r0)) for i in range(2*n)]; P = A(P)
    Q = np.concatenate([np.linspace(P[i], P[(i+1) % len(P)], 10, endpoint=False) for i in range(len(P))])
    for _ in range(bo): Q = .25*np.roll(Q, 1, 0)+.5*Q+.25*np.roll(Q, -1, 0)
    return Q

class Do:
    """Một món: mỗi hàm d_<tên>(B, g, m1, m2, phu) dựng thân và trả số đo {rong, tren, vai, mat, R, nhan...}."""
    @staticmethod
    def ly_tra_sua(B, m1, m2):
        r = lambda z: .185+.07*(z-ZD)/.62; z1 = ZD+.62; C = xoay_tron([(.150, ZD), (.172, ZD+.006), (r(ZD+.02), ZD+.02), (r(ZD+.17), ZD+.17), (r(z1), z1)], 52, dz=.024); B.uon(C, None, mau_=None); B.mem.pop(); v = C[0]
        def to(v): z = v[:, 2]; c = pha(tron_mau(len(v), dam(m1, .62)), m1, buoc(ZD, ZD+.24, z)); return np.c_[pha(c, lat_mau(m1, (1, .97, .92), .72), buoc(z1-.15, z1-.045, z+.010*np.sin(5*np.arctan2(v[:, 1], v[:, 0])))), np.ones(len(v))]
        B.uon(C, vl_dinh(.22, .8), False, to(ngoai(C)[0])); rd_ = np.random.RandomState(3); P = []
        while len(P) < 30:
            a, z = rd_.uniform(0, 2*pi), ZD+.035+.115*rd_.rand()**1.4; q = A((cos(a), sin(a), 0))*(r(z)-.004)+A((0, 0, z))
            if all(np.linalg.norm(q-k) > .043 for k in P): P.append(q)
        for q in P: B.uon(cau(.023, q, 10), vl((.030, .012, .010), .15, phu=.8), False)
        B.uon(xoay_tron([(.262, z1-.012), (.275, z1-.008), (.275, z1+.012), (.262, z1+.018), (.24, z1+.018)], 52), vl(TRANG, .3, phu=.4), False); B.uon(xoay_tron([(.250*cos(a), z1+.012+.105*sin(a)) for a in np.linspace(0, 1.25, 12)], 44), vl_kinh((.90, .95, .98)), False)
        B.uon(cau((.215, .215, .055), (0, 0, z1+.008), 40), vl((1., .95, .86), .6), False); B.uon(ong_dan([(.045, .03, z1-.02), (.105, .055, z1+.34)], .026, 20), vl(m2, .3, phu=.5), False); return dict(tren=z1+.12, vai=(.205, ZD+.30), mat=ZD+.43, R=.066, nhan=(ZD+.235, .30, .13), sau=(ZD+.33, .40, .34))
    @staticmethod
    def ly_ca_phe(B, m1, m2):
        r = lambda z: .165+.055*(z-ZD)/.58; z1 = ZD+.58; B.uon(xoay_tron([(.15, ZD), (r(ZD), ZD+.008), (r(z1), z1)], 52, dz=.024), vl(TRANG, .5)); B.uon(xoay_tron([(r(ZD+.10)+.001, ZD+.10), (r(ZD+.105)+.011, ZD+.105), (r(ZD+.325)+.011, ZD+.325), (r(ZD+.33)+.001, ZD+.33)], 52, dz=.024), vl(m1, .7)); s = xoay_tron([(.232, z1-.01), (.24, z1), (.24, z1+.022), (.222, z1+.03), (.212, z1+.075), (.20, z1+.082), (.185, z1+.07)], 52); B.uon(s, vl(m2, .4, phu=.3), False); return dict(tren=z1+.08, vai=(.185, ZD+.30), mat=ZD+.445, R=.062, nhan=(ZD+.215, .30, .17), sau=(ZD+.215, .34, .18))
    @staticmethod
    def chai_nuoc(B, m1, m2):
        bd = muot_bd([(.155, ZD), (.185, ZD+.02), (.182, ZD+.09), (.182, ZD+.17), (.182, ZD+.25), (.187, ZD+.42), (.18, ZD+.56), (.125, ZD+.68), (.068, ZD+.74), (.062, ZD+.765)], 3); B.uon(xoay_tron(bd, 44, dz=.035), vl(m1, .10, phu=1.)); [B.uon(dat(vong_xuyen(r_, .006, 40, 6), (0, 0, z)), vl(dam(m1, .72), .2, phu=.6), False) for z, r_ in ((ZD+.055, .176), (ZD+.285, .185))]
        B.uon(xoay_tron([(.078, ZD+.765), (.080, ZD+.772), (.080, ZD+.825), (.070, ZD+.836)], 28), vl(m2, .4), False); [B.uon(dat(bo_hop((.006, .010, .05), .002, 2), (.080*cos(a), .080*sin(a), ZD+.797), Rz(a+pi/2)), vl(dam(m2, .8), .4), False) for a in np.arange(16)*2*pi/16]
        B.uon(xoay_tron([(.182, ZD+.095), (.1865, ZD+.098), (.1865, ZD+.242), (.182, ZD+.245)], 48, dz=.024), vl(TRANG, .4)); return dict(tren=ZD+.835, vai=(.155, ZD+.29), mat=ZD+.45, R=.060, nhan=(ZD+.17, .235, .115), sau=(ZD+.40, .30, .26))
    @staticmethod
    def lon_nuoc(B, m1, m2):
        z1 = ZD+.60; B.uon(xoay_tron([(.155, ZD), (.168, ZD+.006), (.20, ZD+.05), (.20, z1-.055), (.170, z1-.008)], 52, dz=.026), vl(m1, .22, .25, phu=.7)); B.uon(xoay_tron([(.168, z1-.012), (.178, z1-.004), (.178, z1+.008), (.165, z1+.010), (.158, z1-.006)], 48), vl((.75, .76, .78), .25, .9), False); B.uon(xoay_tron([(.2005, ZD+.052), (.2045, ZD+.056), (.2045, ZD+.085), (.2005, ZD+.089)], 52), vl(m2, .3), False)
        B.uon(dat(vong_xuyen(.032, .009, 24, 8, dep=.6), (0, -.05, z1+.012)), vl((.78, .79, .8), .25, .9), False); return dict(tren=z1, vai=(.170, ZD+.30), mat=ZD+.42, R=.062, nhan=(ZD+.190, .32, .16), sau=(ZD+.32, .36, .34))
    @staticmethod
    def hop_sua(B, m1, m2):
        z1 = ZD+.52; B.uon(bo_hop((.40, .34, .52), .022, 4, (3, 3, 16), (0, 0, ZD+.26)), vl(m1, .4, phu=.3)); B.uon(bo_hop((.408, .348, .15), .02, 4, (3, 3, 5), (0, 0, ZD+.082)), vl(m2, .4, phu=.3), True); q = .17
        v = A([(-.2, -q, z1-.012), (.2, -q, z1-.012), (.2, q, z1-.012), (-.2, q, z1-.012), (-.2, -.012, z1+.14), (.2, -.012, z1+.14), (.2, .012, z1+.14), (-.2, .012, z1+.14)]); B.uon((v, [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]), vl(m1, .4, phu=.3), False); B.uon(bo_hop((.404, .03, .075), .008, 3, c=(0, 0, z1+.165)), vl(m2, .4), False); B.uon(dat(xoay_tron([(.045, -.01), (.045, .035), (.038, .042)], 24), (0, -.10, z1+.058), Rx(.74)), vl(TRANG, .4), False)
        return dict(tren=z1+.2, vai=(.185, ZD+.24), mat=ZD+.35, R=.066, nhan=(ZD+.085, .34, .13), sau=(ZD+.3, .34, .36))
    @staticmethod
    def dien_thoai(B, m1, m2):
        H = .80; c = ZD+H/2; B.uon(bo_hop((.42, .07, H), .034, 6, (3, 1, 22), (0, 0, c)), vl(m1, .25, .3, phu=.7)); g = bo_hop((.385, .012, H-.036), .0058, 3, (8, 1, 22), (0, -.0335, c)); g = _bo_goc_xz(g, .385, H-.036, c, .035)
        B.uon(g, vl_dinh(.14, 1.), True, np.c_[pha(tron_mau(len(g[0]), m2), lat_mau(m2, (1, 1, 1), .45), buoc(c-H*.45, c+H*.5, g[0][:, 2]+.35*g[0][:, 0])), np.ones(len(g[0]))]); B.uon(dat(bo_hop((.085, .006, .018), .003, 3), (0, -.0400, c+H/2-.045)), vl(DEN, .2), False)
        B.uon(bo_hop((.15, .022, .15), .010, 4, c=(.105, .038, c+H/2-.115)), vl(dam(m1, .8), .3, .3), False); [B.uon(dat(xoay_tron([(.027, 0), (.027, .010), (.021, .013), (.02, .009)], 22), (x, .047, z), Rx(-pi/2)), vl((.03, .035, .05), .08, phu=1.), False) for x, z in ((.075, c+H/2-.085), (.135, c+H/2-.085), (.075, c+H/2-.145), (.135, c+H/2-.145))]
        return dict(tren=ZD+H, vai=(.20, ZD+.33), mat=ZD+.53, R=.070, nhan=(ZD+.20, .32, .22), sau=(ZD+.33, .33, .4))
    @staticmethod
    def quyen_sach(B, m1, m2):
        H = .66; c = ZD+H/2; W = .48; v, f = bo_hop((W, .115, H), .008, 2, (3, 1, 18), (.012, 0, c)); B.uon((v*(1, 1, 1), f), vl((.95, .91, .80), .8), False)
        for y in (-.066, .066): B.uon(bo_hop((W+.04, .020, H+.045), .009, 4, (4, 1, 18), (.004, y, c)), vl(m1, .5, phu=.25))
        B.uon(bo_hop((.032, .152, H+.045), .015, 4, (1, 1, 18), (-W/2-.012, 0, c)), vl(dam(m1, .75), .5, phu=.25)); [B.uon(bo_hop((W*.985, .0045, .012), .002, 2, (4, 1, 1), (.02, -.0768, z)), vl(m2, .35, .5), False) for z in (c-H/2+.035, c+H/2-.035)]
        B.uon(tam_day([(-.028, 0), (.028, 0), (.028, -.20), (0, -.165), (-.028, -.20)], .006), vl(m2, .5), False); B.mem[-1]['v'] = B.mem[-1]['v']+A((.12, 0, ZD+.02)); B.mem[-1]['w'] = B.cot(B.mem[-1]['v']); return dict(tren=ZD+H+.02, vai=(.24, ZD+.29), mat=ZD+.44, R=.068, nhan=(ZD+.155, .38, .18), sau=(ZD+.33, .38, .36))
    @staticmethod
    def hop_qua(B, m1, m2):
        a = .46; h = .46; c = ZD+h/2; M = vl(m2, .35, phu=.5); B.uon(bo_hop((a, a*.86, h), .02, 4, (4, 4, 14), (0, 0, c)), vl(m1, .5, phu=.2)); B.uon(bo_hop((a+.045, a*.86+.045, .115), .02, 4, (4, 4, 4), (0, 0, ZD+h+.015)), vl(dam(m1, 1.12), .5, phu=.2), False)
        for sx, sy, o in ((.080, a*.86+.012, 0), (a+.012, .080, 0)): B.uon(bo_hop((sx, sy, h-.02), .006, 2, (1, 1, 14), (0, 0, c)), M, False); B.uon(bo_hop((sx if sx < .1 else a+.055, sy if sy < .1 else a*.86+.055, .125), .008, 3, c=(0, 0, ZD+h+.016)), M, False)
        z = ZD+h+.09
        for sg in (-1, 1): B.uon(dat(vong_xuyen(.066, .030, 28, 12, 'y', 1.), (sg*.090, -.01, z+.045), Ry(sg*.55)@np.diag([1.25, 1.1, .85])), M, False); B.uon(dat(la(.17, .035, .012, -.9), (sg*.02, -.03, z), Ry(sg*1.5)@Rx(.35)), M, False)
        B.uon(cau((.040, .042, .036), (0, -.01, z+.022), 20), M, False); return dict(tren=ZD+h+.2, vai=(.215, ZD+.20), mat=ZD+.285, R=.072, nhan=(ZD+.075, .34, .10), sau=(ZD+.22, .36, .3), mieng_dz=.105)
    @staticmethod
    def goi_mi(B, m1, m2):
        H = .62; W = .52; c = ZD+H/2; n, m = 44, 46; V = []
        for sg in (-1, 1):
            for x in np.linspace(-1, 1, n):
                for t in np.linspace(-1, 1, m): e = max(0., 1-abs(x)**5)**.5*max(0., 1-(abs(t)/.86)**4 if abs(t) < .86 else 0)**.6; V.append((x*W/2*(1-.035*(1-t*t)), sg*(.004+.095*e+.0045*e*sin(17*x+5*t)*(1-e)), c+t*H/2+(.010*(1 if int((x+1)*17) % 2 else -1) if abs(t) > .999 else 0)))
        F = [q for q in o_luoi(n, m)]+[[i+n*m for i in q[::-1]] for q in o_luoi(n, m)]; vm = [i*m for i in range(n)]+[(n-1)*m+j for j in range(1, m)]+[i*m+m-1 for i in range(n-2, -1, -1)]+list(range(m-2, 0, -1)); F += [(a, b, b+n*m, a+n*m) for a, b in zip(vm, vm[1:]+vm[:1])]; v = A(V); 
        song = lambda p, t=0.: -((p[:, 2]-c)/(H/2)+.14+.08*np.sin(p[:, 0]*10)-t); vach = lambda p: abs((p[:, 2]-c)/(H/2))-.87
        B.uon_van((v, F), vl_dinh(.28, .7), m1, [(1, .88, .45), m2, lambda p: pha(tron_mau(len(p), dam(m1, .80)), dam(m1, .55), .5*(np.sin(p[:, 2]*520) > 0))], [lambda p: song(p, .055), song, vach]); return dict(tren=ZD+H, vai=(.235, ZD+.26), mat=ZD+.40, R=.068, nhan=(ZD+.155, .36, .16), sau=(ZD+.31, .38, .36))
    @staticmethod
    def to_pho(B, m1, m2):
        z1 = ZD+.33; bd = muot_bd([(.13, ZD), (.15, ZD+.02), (.27, ZD+.12), (.335, ZD+.24), (.355, z1)], 5); B.uon(xoay_tron(bd+[(.335, z1+.004), (.32, z1-.03)], 56, dz=.024), vl(m1, .18, phu=.9)); B.uon(dat(vong_xuyen(.343, .012, 56, 8), (0, 0, z1)), vl(m2, .2, phu=.8), False); B.uon(xoay_tron([(.325, z1-.05), (.325, z1-.028)], 48), vl((.72, .36, .10), .1, phu=1.), False); rd_ = np.random.RandomState(5)
        for i in range(26): a, r_ = rd_.uniform(0, 6.3), rd_.uniform(.05, .21); q = A((cos(a)*r_, sin(a)*r_, z1-.014)); d = A((cos(a+1.7), sin(a+1.7), 0))*.09; B.uon(ong_dan([q-d, q+A((0, 0, .032+.02*rd_.rand())), q+d], .0125, 6, 3), vl((.98, .93, .78), .45, phu=.3), False)
        for a, d in ((.4, .20), (1.3, .17), (2.4, .20)): B.uon(dat(cau((.085, .055, .011), n=22), (cos(a)*d, sin(a)*d*.8, z1+.030), Rx(.35)@Rz(a)), vl((.42, .15, .10), .5, phu=.3), False)
        for i in range(15): a, r_ = rd_.uniform(0, 6.3), rd_.uniform(.02, .24); B.uon(dat(xoay_tron([(.012, -.006), (.018, -.006), (.018, .006), (.012, .006)], 12), (cos(a)*r_, sin(a)*r_, z1+.030), Rx(rd_.uniform(-.6, .6))), vl((.22, .62, .10), .5), False)
        for sg, a in ((1, .0), (1, .16)): B.uon(ong_dan([(.12+a*.2, .16, z1-.03), (.24+a, .30, z1+.36)], .0115, 10), vl((.45, .16, .06), .4, phu=.4), False)
        return dict(tren=z1+.06, vai=(.285, ZD+.17), mat=ZD+.205, R=.060, nhan=(ZD+.07, .24, .08), sau=(ZD+.18, .4, .18), mieng_dz=.088, mieng=.95)
    @staticmethod
    def cam(B, m1, m2): return _qua_tron(B, m1, m2, (.315, .305, .295), 'la')
    @staticmethod
    def tao(B, m1, m2):
        bd = muot_bd([(.0, ZD+.045), (.07, ZD+.012), (.15, ZD+.004), (.245, ZD+.12), (.315, ZD+.33), (.29, ZD+.49), (.17, ZD+.575), (.06, ZD+.535), (.0, ZD+.515)], 6); g = ngoai(tien(bd, 52, 'z')); g = (g[0]*(1, .96, 1), g[1]); v = g[0]; q = pha(tron_mau(len(v), m1), lat_mau(m1, (1., .80, .15), .65), buoc(.25, .75, nhieu(v*(3, 3, .7), 5, 4)+.4*buoc(ZD+.35, ZD+.55, v[:, 2]))*.45); B.uon(g, vl_dinh(.2, .8), True, np.c_[q, np.ones(len(v))]); _cuong(B, (0, 0, ZD+.52), m2, .12); return dict(tren=ZD+.575, vai=(.27, ZD+.245), mat=ZD+.36, R=.076, nhan=(ZD+.10, .30, .12), sau=(ZD+.3, .4, .28))
    @staticmethod
    def dau_tay(B, m1, m2):
        bd = muot_bd([(.0, ZD-.01), (.055, ZD+.0), (.155, ZD+.11), (.255, ZD+.31), (.285, ZD+.45), (.22, ZD+.56), (.08, ZD+.59), (.0, ZD+.585)], 6); g = ngoai(tien(bd, 52, 'z')); B.uon(g, vl(m1, .22, phu=.7)); b = B.bvh()
        for i in range(8):
            for j in range(12):
                a = 2*pi*(j+.5*(i % 2))/12; z = ZD+.07+.058*i; q = b.ray_cast(Vector((cos(a), sin(a), z)), Vector((-cos(a), -sin(a), 0)))
                if q[0] is None or (sin(a) < -.35 and .19 < z-ZD < .54): continue
                B.uon(dat(cau((.0045, .0085, .013), n=7), A(q[0]), khung(A(q[1]))), vl((1., .80, .30), .4), False)
        for i in range(9): a = 2*pi*i/9; B.uon(dat(la(.21, .062, .014, .45), (0, 0, ZD+.578), Rz(a+pi/2)@Rx(-1.25)), vl(m2, .55), False)
        _cuong(B, (0, 0, ZD+.57), m2, .09, False); return dict(tren=ZD+.59, vai=(.225, ZD+.27), mat=ZD+.405, R=.072, nhan=(ZD+.14, .22, .10), sau=(ZD+.35, .36, .24))
    @staticmethod
    def dua_hau(B, m1, m2):
        r = (.335, .325, .325); c = A((0, 0, ZD+.31)); g = cau(r, c, 60)
        def F(v): v = v-c; a = np.arctan2(v[:, 0], -v[:, 1]); return (np.cos(a*7+.40*np.sin(v[:, 2]*26)+.22*np.sin(v[:, 2]*61+a*3))-.38-.9*buoc(.88, 1., abs(v[:, 2])/r[2]))*np.hypot(v[:, 0], v[:, 1])
        B.uon_van(g, vl_dinh(.25, .7), m1, m2, F); _cuong(B, c+A((0, 0, r[2]-.015)), (.25, .42, .08), .10, False); return dict(tren=ZD+.63, vai=(.285, ZD+.25), mat=ZD+.38, R=.080, nhan=(ZD+.12, .30, .12), sau=(ZD+.32, .42, .3))
    @staticmethod
    def thanh_long(B, m1, m2):
        r = (.265, .255, .325); c = A((0, 0, ZD+.31)); B.uon(cau(r, c, 52), vl(m1, .35, phu=.5)); b = B.bvh()
        for i, z in enumerate(np.linspace(.05, .60, 6)):
            for j in range(6):
                a = 2*pi*(j+.5*(i % 2))/6+.26; q = b.ray_cast(Vector((cos(a), sin(a), ZD+z)), Vector((-cos(a), -sin(a), 0)))
                if q[0] is None or (sin(a) < -.45 and .13 < z < .56): continue
                g = la(.15, .050, .018, .35); v = g[0]; R = khung(A(q[1])+A((0, 0, .001))); up = A((0, 0, 1.)); n = A(q[1]); t = up-n*(up@n); t /= np.linalg.norm(t); d = t*.72+n*.69; x = np.cross(t, n); x /= np.linalg.norm(x); y = np.cross(d, x); B.uon(dat(g, A(q[0])-n*.012, np.stack([x, y, d], 1)), vl_dinh(.45, .2), False, np.c_[pha(tron_mau(len(v), m1), m2, buoc(.03, .13, v[:, 2])), np.ones(len(v))])
        for a in np.arange(7)*2*pi/7: B.uon(dat(la(.19, .042, .014, .4), c+A((0, 0, r[2]-.03)), Rz(a)@Rx(-.55)), vl(m2, .5), False)
        return dict(tren=ZD+.64, vai=(.225, ZD+.25), mat=ZD+.385, R=.074, nhan=(ZD+.12, .26, .11), sau=(ZD+.3, .34, .28))
    @staticmethod
    def dua(B, m1, m2):
        r = (.225, .22, .30); c = A((0, 0, ZD+.285)); g = cau(r, c, 84); v = g[0]-c; a = np.arctan2(v[:, 1], v[:, 0]); t = v[:, 2]/r[2]; h = np.arcsin(np.clip(t, -1, 1)); k = abs(np.sin(6*a+5.2*h))*abs(np.sin(6*a-5.2*h)); k = np.where((v[:, 1] < -.05) & (abs(v[:, 0]) < .19) & (t > -.42) & (t < .72), .5+0*k, k); w = g[0]+v/np.linalg.norm(v, axis=1)[:, None]*(.016*(np.minimum(k, .55)/.55)**.6)[:, None]; B.uon((w, g[1]), vl_dinh(.45, .2), True, np.c_[pha(tron_mau(len(v), dam(m1, .50)), m1, buoc(.02, .22, k)), np.ones(len(v))])
        for i, (n, L, ng) in enumerate(((7, .15, 1.05), (7, .22, .70), (6, .27, .36), (4, .30, .10))): [B.uon(dat(la(L, .040, .014, .45), c+A((0, 0, r[2]-.02)), Rz(2*pi*(j+.5*(i % 2))/n)@Rx(-ng)), vl(dam(m2, 1-.1*i), .5), False) for j in range(n)]
        return dict(tren=ZD+.585, vai=(.19, ZD+.23), mat=ZD+.355, R=.070, nhan=(ZD+.11, .24, .10), sau=(ZD+.3, .3, .26))
    @staticmethod
    def chuoi(B, m1, m2):
        P = A([(.10, 0, ZD+.0), (.035, .0, ZD+.12), (-.012, 0, ZD+.32), (-.012, 0, ZD+.52), (.045, 0, ZD+.70), (.095, .0, ZD+.80)]); m = (len(P)-1)*7+1; t = np.linspace(0, 1, m); r = np.interp(t, [0, .05, .16, .34, .62, .84, .93, 1], [.040, .075, .135, .172, .165, .095, .042, .036]); g = ngoai(ong(P, r, 30, chia=7)); g = (g[0]*(1, .95, 1), g[1]); v = g[0]; B.uon(g, vl_dinh(.4, .3), True, np.c_[pha(pha(tron_mau(len(v), m1), m2, buoc(ZD+.745, ZD+.785, v[:, 2])), (.16, .09, .03), buoc(ZD+.045, ZD+.02, v[:, 2])), np.ones(len(v))])
        return dict(tren=ZD+.80, vai=(.125, ZD+.32), mat=ZD+.50, R=.060, nhan=(ZD+.26, .24, .14), sau=(ZD+.36, .24, .24), chan=.075)
    @staticmethod
    def banh_mi(B, m1, m2):
        N = Nan(); N.them(lambda p: cap(p*(1, 1.12, 1), (0, 0, ZD+.20), (0, 0, ZD+.55), .195, .175), 'than', m1); g = duc(N.f, [truc_luoi(-.24, .24, .014), truc_luoi(-.24, .24, .014), truc_luoi(ZD-.02, ZD+.76, .014)]); v = g[0].copy(); C = tron_mau(len(v), m1); sau = v[:, 1] > .02
        for z in (.18, .34, .50):
            u = v[:, 2]-ZD-z-.42*v[:, 0]; k = np.exp(-(u/.024)**2)*buoc(.03, .09, v[:, 1])*buoc(.17, .11, abs(v[:, 0])); C = pha(C, m2, np.clip(k*1.3, 0, 1)); v[:, 1] += .014*k; v[:, 1] -= .016*np.exp(-((u-.036)/.014)**2)*buoc(.03, .09, v[:, 1])*buoc(.17, .11, abs(v[:, 0]))
        C = pha(C, dam(m1, .62), buoc(ZD+.66, ZD+.75, v[:, 2])*.8+buoc(ZD+.10, ZD, v[:, 2])*.6); B.uon((v, g[1]), vl_dinh(.45, .35), True, np.c_[C, np.ones(len(v))]); return dict(tren=ZD+.725, vai=(.165, ZD+.28), mat=ZD+.45, R=.068, nhan=(ZD+.17, .30, .16), sau=(ZD+.33, .28, .3))
    @staticmethod
    def banh_kem(B, m1, m2):
        n = 96; bd = [(.15, ZD), (.168, ZD+.01), (.262, ZD+.335), (.252, ZD+.345)]; g = xoay_tron(bd, n, dz=.05); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); g = (v*np.c_[(1+.028*np.sign(np.sin(a*24))*(np.hypot(v[:, 0], v[:, 1]) > .1))[:, None]*[1, 1], np.ones(len(v))], g[1]); B.uon(g, vl(m2, .6)); N = Nan()
        for z, R_, r_ in ((.355, .195, .092), (.445, .148, .084), (.525, .090, .072)): N.them(lambda p, z=z, R_=R_, r_=r_: np.hypot(np.hypot(p[:, 0], p[:, 1])-R_, p[:, 2]-ZD-z-.012*np.arctan2(p[:, 1], p[:, 0])/pi)-r_, 'than', m1, .012)
        N.them(lambda p: cap(p, (0, 0, ZD+.37), (0, 0, ZD+.67), .13, .018), 'than', m1, .03); g = duc(lambda p: N.f(p*1.), [truc_luoi(-.30, .30, .019), truc_luoi(-.30, .30, .019), truc_luoi(ZD+.22, ZD+.72, .017)], 2); B.uon(g, vl(m1, .45, phu=.35)); b = B.bvh([ngoai(g)]); rd_ = np.random.RandomState(8); C = [(1., .25, .10), (1., .75, .05), (.10, .60, .95), (.35, .85, .25), (1., 1., 1.)]
        for i in range(46):
            a, z = rd_.uniform(0, 6.3), ZD+.36+.26*rd_.rand(); q = b.ray_cast(Vector((cos(a), sin(a), z)), Vector((-cos(a), -sin(a), 0)))
            if q[0] is None: continue
            B.uon(dat(nang(.022, .0055, n=6, m=1, giua=1), A(q[0]), khung(np.cross(A(q[1]), rd_.normal(size=3)))@Ry(pi/2)), vl(C[i % 5], .4), False)
        B.uon(cau(.050, (0, -.005, ZD+.705), 24), vl((.75, .02, .04), .12, phu=1.), False); B.uon(ong_dan([(0, 0, ZD+.74), (.02, 0, ZD+.80), (.06, .01, ZD+.85)], .006, 8), vl((.20, .30, .05), .5), False); return dict(tren=ZD+.73, vai=(.195, ZD+.18), mat=ZD+.200, R=.058, nhan=(ZD+.04, .22, .055), sau=(ZD+.17, .32, .2), mieng_dz=.098, mieng=.95)
    @staticmethod
    def banh_quy(B, m1, m2):
        R_ = .325; c = ZD+R_; a = np.arange(80)*2*pi/80; r = R_*(1+.012*np.sin(9*a)+.010*np.sin(14*a+1)); B.uon(dat(tam_day(np.c_[r*np.cos(a), r*np.sin(a)], .16), (0, 0, c)), vl(m1, .75)); b = B.bvh(); P = []; rd_ = np.random.RandomState(12)
        for _ in range(400):
            x, z = rd_.uniform(-.29, .29, 2); s_ = rd_.choice([-1, 1])
            if np.hypot(x, z) > .28 or (s_ < 0 and abs(x) < .20 and -.17 < z < .19) or any(np.hypot(x-p[0], z-p[1]) < .085 and p[2] == s_ for p in P): continue
            q = b.ray_cast(Vector((x, s_, c+z)), Vector((0, -s_, 0))); P.append((x, z, s_)); B.uon(cau((.036, .022, .032), A(q[0]), 14), vl(m2, .35, phu=.3), False)
        return dict(tren=ZD+2*R_, vai=(.265, ZD+.27), mat=ZD+.41, R=.080, nhan=(ZD+.14, .28, .11), sau=(c, .4, .36))
    @staticmethod
    def banh_chung(B, m1, m2):
        a = .54; c = ZD+a/2; g = bo_hop((a, .22, a), .045, 5, (18, 4, 18), (0, 0, c)); v = g[0]; q = pha(tron_mau(len(v), m1), dam(m1, .70), .6*(np.sin(v[:, 0]*60+4*np.sin(v[:, 2]*8)) > .5)*1.); q = pha(q, dam(m1, 1.35), 1.*(abs(v[:, 0]+.35*(v[:, 2]-c)-.05) < .012)); B.uon(g, vl_dinh(.5, .25), True, np.c_[q, np.ones(len(v))]); Mm = vl(m2, .6)
        for k in (-.165, .165): B.uon(bo_hop((.016, .232, a+.012), .006, 2, (1, 2, 18), (k, 0, c)), Mm, False); B.uon(bo_hop((a+.012, .232, .016), .006, 2, (12, 2, 1), (0, 0, c+k)), Mm, False)
        for sg in (-1, 1): B.uon(ong_dan([(.165, -.115, c+.165), (.165+sg*.055, -.145, c+.20), (.165+sg*.045, -.14, c+.13)], .007, 8), Mm, False)
        return dict(tren=ZD+a, vai=(.25, ZD+.21), mat=ZD+.315, R=.074, nhan=(ZD+.062, .30, .085), sau=(c, .4, .36), mieng_dz=.115)
    @staticmethod
    def kem_oc_que(B, m1, m2):
        n = 60; g = xoay_tron([(.045, ZD-.02), (.06, ZD-.01), (.225, ZD+.33), (.232, ZD+.345), (.232, ZD+.375)], n, dz=.018); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); r_ = np.hypot(v[:, 0], v[:, 1]); k = np.minimum(abs(np.sin(6*a+20*v[:, 2])), abs(np.sin(6*a-20*v[:, 2]))); B.uon(g, vl_dinh(.7), True, np.c_[pha(tron_mau(len(v), dam(m2, .62)), m2, buoc(.05, .35, k)), np.ones(len(v))])
        N = Nan(); N.them(lambda p: ell(p, (0, 0, ZD+.52), (.255, .245, .225)), 'than', m1); [N.them(lambda p, a=a: ell(p, (.205*cos(a), .20*sin(a), ZD+.375), (.075, .075, .055)), 'than', m1, .03) for a in np.linspace(-pi/2, pi/2, 6)]; g = duc(N.f, [truc_luoi(-.3, .3, .020), truc_luoi(-.3, .3, .020), truc_luoi(ZD+.28, ZD+.78, .020)]); B.uon(g, vl(m1, .4, phu=.4)); B.uon(cau(.045, (.06, .02, ZD+.765), 22), vl((.80, .02, .04), .12, phu=1.), False)
        B.uon(dat(xoay_tron([(.022, 0), (.022, .20)], 18), (-.10, .06, ZD+.66), Ry(-.45)), vl((.45, .20, .07), .6), False); return dict(tren=ZD+.75, vai=(.195, ZD+.27), mat=ZD+.55, R=.070, nhan=(ZD+.24, .22, .12), sau=(ZD+.54, .3, .2), chan=.055)
    @staticmethod
    def ngoi_sao(B, m1, m2): c = ZD+.33; B.uon(dat(tam_day(_sao(5, .40, .235, 9), .19), (0, 0, c)), vl(m1, .3, phu=.6)); return dict(tren=c+.34, vai=(.235, c-.015), mat=c+.045, R=.072, nhan=(c-.155, .24, .07), sau=(c, .3, .24), mieng_dz=.112, chan=.12, mieng=.9)
    @staticmethod
    def trai_tim(B, m1, m2):
        t = np.linspace(0, 2*pi, 90, endpoint=False); P = np.c_[16*np.sin(t)**3, 13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t)]/16*.345
        for _ in range(3): P = .25*np.roll(P, 1, 0)+.5*P+.25*np.roll(P, -1, 0)
        c = ZD+.335; B.uon(dat(tam_day(P, .24), (0, 0, c)), vl(m1, .22, phu=.8)); return dict(tren=c+.26, vai=(.27, c-.03), mat=c+.075, R=.078, nhan=(c-.17, .2, .08), sau=(c+.02, .4, .24), chan=.06)
    @staticmethod
    def but_chi(B, m1, m2):
        def lang(bd, m): v, f = tien([(max(r, 1e-5), z) for r, z in bd], 48, 'z'); a = np.arctan2(v[:, 1], v[:, 0]); k = np.cos(((a+pi/2+pi/6) % (pi/3))-pi/6); v = v*np.c_[(cos(pi/6)/k*1.04)[:, None]*[1, 1], np.ones(len(v))]; return ngoai((v, f)), m
        z = lambda a, b: np.linspace(a, b, max(2, int((b-a)/.025))); B.uon(*lang([(0, ZD)]+[(.155, q) for q in z(ZD, ZD+.12)]+[(0, ZD+.12)], vl(lat_mau(m2, (1, .5, .55), .5), .7))); B.uon(xoay_tron([(.165, ZD+.115), (.172, ZD+.125), (.172, ZD+.185), (.165, ZD+.195)], 48), vl((.78, .79, .80), .25, .9)); g, m = lang([(0, ZD+.19)]+[(.160, q) for q in z(ZD+.19, ZD+.68)]+[(0, ZD+.68)], vl(m1, .3, phu=.6)); B.uon(g, m); B.uon(xoay_tron([(.166, ZD+.68), (.052, ZD+.875)], 48, dz=.02), vl((.90, .66, .38), .7)); B.uon(xoay_tron([(.054, ZD+.872), (.012, ZD+.945), (.004, ZD+.95)], 32), vl((.05, .05, .06), .4), False); return dict(tren=ZD+.95, vai=(.135, ZD+.33), mat=ZD+.52, R=.058, nhan=(ZD+.29, .22, .13), sau=(ZD+.43, .2, .4), chan=.07)
    @staticmethod
    def tui_mua_sam(B, m1, m2):
        H = .56; c = ZD+H/2; g = bo_hop((2, 2, 2), .10, 4, (4, 4, 16)); v = g[0]; B.uon((np.c_[v[:, 0]*.245, v[:, 1]*.125*(1-.12*(v[:, 2]+1)), c+v[:, 2]*H/2], g[1]), vl(m1, .55, phu=.2)); B.uon(bo_hop((.47, .175, .03), .008, 3, c=(0, 0, ZD+H-.006)), vl(dam(m1, .75), .6), False)
        for y in (-.085, .085): B.uon(ong_dan([(-.12, y, ZD+H-.05), (-.115, y*.9, ZD+H+.10), (0, y*.8, ZD+H+.19), (.115, y*.9, ZD+H+.10), (.12, y, ZD+H-.05)], .012, 10), vl(m2, .5), False)
        return dict(tren=ZD+H+.03, vai=(.225, ZD+.23), mat=ZD+.365, R=.070, nhan=(ZD+.13, .36, .16), sau=(c, .36, .36))
    @staticmethod
    def bong_den(B, m1, m2):
        B.uon(xoay_tron(muot_bd([(.105, ZD+.17), (.135, ZD+.24), (.235, ZD+.38), (.275, ZD+.53), (.22, ZD+.70), (.10, ZD+.785), (.0, ZD+.80)], 6), 52, dz=.026), vl(m1, .15, sang=.45, phu=1.)); M_ = vl((.72, .73, .75), .3, .9); B.uon(xoay_tron([(.05, ZD-.02), (.075, ZD+.0), (.115, ZD+.02), (.115, ZD+.185), (.10, ZD+.19)], 40, dz=.03), M_); [B.uon(dat(vong_xuyen(.116, .013, 40, 8), (0, 0, ZD+.045+.04*i)), M_, False) for i in range(4)]; return dict(tren=ZD+.80, vai=(.17, ZD+.30), mat=ZD+.545, R=.072, nhan=(ZD+.34, .24, .09), sau=(ZD+.53, .32, .26), chan=.06)
    # ---- rau củ, thiên nhiên, đồ dùng hay gặp trong truyện
    @staticmethod
    def ca_rot(B, m1, m2):
        bd = [(.0, ZD-.03), (.045, ZD+.0), (.10, ZD+.14), (.165, ZD+.36), (.205, ZD+.55), (.19, ZD+.64), (.10, ZD+.675), (.0, ZD+.67)]; g = xoay_tron(muot_bd(bd, 4), 40, dz=.03); B.uon(g, vl(m1, .45, phu=.2)); [B.uon(dat(ong_dan([(r_*sin(t), -r_*cos(t), 0) for t in np.linspace(a-.35, a+.35, 5)], [.001, .006, .007, .006, .001], 8), (0, 0, ZD+z)), vl(dam(m1, .72), .5), False) for z, a, r_ in ((.10, .5, .083), (.19, -.4, .113), (.27, .8, .137), (.41, -1.1, .178), (.37, 1.5, .168))]
        for i in range(9): a = 2*pi*i/9; B.uon(dat(la(.30-.05*(i % 2), .045, .014, .35), (.02*cos(a), .02*sin(a), ZD+.65), Rz(a+pi/2)@Rx(-.30-.35*(i % 2))), vl(dam(m2, 1-.15*(i % 2)), .5), False)
        return dict(tren=ZD+.68, vai=(.145, ZD+.33), mat=ZD+.505, R=.064, nhan=(ZD+.24, .18, .11), sau=(ZD+.42, .26, .28), chan=.062, ngam=.16)
    @staticmethod
    def qua_ot(B, m1, m2):
        P = A([(.10, 0, ZD+.0), (.05, 0, ZD+.10), (.0, 0, ZD+.28), (-.01, 0, ZD+.48), (.0, 0, ZD+.62), (.0, 0, ZD+.68)]); t = np.linspace(0, 1, 36); r_ = np.interp(t, [0, .10, .35, .62, .85, 1], [.018, .055, .125, .165, .160, .07]); g = ngoai(ong(P, r_, 30, chia=7)); B.uon(g, vl(m1, .15, phu=1.)); B.uon(xoay_tron(muot_bd([(.165, ZD+.60), (.155, ZD+.665), (.07, ZD+.70), (.0, ZD+.705)], 4), 30), vl(m2, .4, phu=.3), False); B.uon(ong_dan([(0, 0, ZD+.69), (.01, 0, ZD+.77), (.06, 0, ZD+.84)], [.028, .020, .026], 12), vl(m2, .5), False)
        return dict(tren=ZD+.72, vai=(.125, ZD+.32), mat=ZD+.49, R=.062, nhan=(ZD+.24, .2, .11), sau=(ZD+.40, .24, .26), chan=.062, ngam=.10)
    @staticmethod
    def bap_ngo(B, m1, m2):
        n = 72; bd = muot_bd([(.0, ZD), (.10, ZD+.01), (.175, ZD+.12), (.195, ZD+.34), (.175, ZD+.56), (.11, ZD+.70), (.0, ZD+.745)], 7); g = xoay_tron(bd, n, dz=.014); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); h = np.abs(np.sin(a*13/2+pi/4))**.5*np.abs(np.sin((v[:, 2]-ZD)*pi/.052))**.5; mat_ = (v[:, 1] < -.05)*(abs(v[:, 0]) < .15)*(v[:, 2] > ZD+.36)*(v[:, 2] < ZD+.62); h = np.where(mat_, .8, h); rr = np.hypot(v[:, 0], v[:, 1]); k = 1+np.where(rr > .03, .012*h/np.maximum(rr, .03), 0); C = pha(tron_mau(len(v), dam(m1, .62)), m1, buoc(.15, .65, h)); B.uon((v*np.c_[k, k, np.ones(len(v))], g[1]), vl_dinh(.25, .6), True, np.c_[C, np.ones(len(v))])
        for i, (a, L) in enumerate(((.15, .46), (1.15, .42), (2.0, .44), (3.0, .46), (-.75, .34), (-2.4, .34))): B.uon(dat(la(L, .125, .016, .10), (.135*cos(a), .135*sin(a), ZD-.005), Rz(a+pi/2)@Rx(.17)), vl(dam(m2, 1-.1*(i % 2)), .55), False)
        return dict(tren=ZD+.745, vai=(.185, ZD+.28), mat=ZD+.50, R=.064, nhan=(ZD+.20, .2, .11), sau=(ZD+.45, .24, .26), chan=.085)
    @staticmethod
    def ca_chua(B, m1, m2):
        g = cau((.325, .315, .275), (0, 0, ZD+.275), 56); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); k = 1+.020*np.cos(6*a+pi/2)*buoc(.02, .2, np.hypot(v[:, 0], v[:, 1])); d_ = .05*np.exp(-(np.hypot(v[:, 0], v[:, 1])/.07)**2)*(v[:, 2] > ZD+.3); B.uon((v*np.c_[k, k, np.ones(len(v))]-np.c_[0*d_, 0*d_, d_], g[1]), vl(m1, .15, phu=1.))
        for i in range(6): a = 2*pi*i/6+.25; B.uon(dat(la(.19, .030, .014, .50), (0, 0, ZD+.525), Rz(a+pi/2)@Rx(-1.15)), vl(m2, .5), False)
        _cuong(B, (0, 0, ZD+.52), m2, .08, False); return dict(tren=ZD+.56, vai=(.28, ZD+.23), mat=ZD+.335, R=.078, nhan=(ZD+.10, .28, .10), sau=(ZD+.28, .4, .26))
    @staticmethod
    def bi_ngo(B, m1, m2):
        g = cau((.37, .35, .275), (0, 0, ZD+.275), 72); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); mui = abs(np.sin(5*(a+pi/2)+pi/2)); q = np.hypot(v[:, 0], v[:, 1]); k = 1-.075*(1-mui)**2*buoc(.03, .2, q); d_ = .06*np.exp(-(q/.09)**2)*(v[:, 2] > ZD+.3); C = pha(tron_mau(len(v), dam(m1, .74)), m1, buoc(.05, .55, mui)); B.uon((v*np.c_[k, k, np.ones(len(v))]-np.c_[0*d_, 0*d_, d_], g[1]), vl_dinh(.45, .3), True, np.c_[C, np.ones(len(v))]); B.uon(ong_dan([(0, 0, ZD+.48), (.01, 0, ZD+.60), (.07, 0, ZD+.66)], [.05, .032, .036], 12), vl(m2, .6), False); B.uon(dat(la(.20, .08, .012, .3), (.01, 0, ZD+.54), Ry(1.2)@Rz(.4)), vl(m2, .5), False)
        return dict(tren=ZD+.56, vai=(.325, ZD+.22), mat=ZD+.335, R=.080, nhan=(ZD+.10, .28, .10), sau=(ZD+.28, .4, .26))
    @staticmethod
    def cay_nam(B, m1, m2):
        B.uon(xoay_tron(muot_bd([(.0, ZD-.005), (.13, ZD), (.185, ZD+.06), (.165, ZD+.24), (.150, ZD+.42)], 5), 44, dz=.028), vl((.97, .91, .80), .6)); g = xoay_tron(muot_bd([(.0, ZD+.37), (.16, ZD+.365), (.33, ZD+.375), (.365, ZD+.41), (.345, ZD+.52), (.25, ZD+.65), (.11, ZD+.715), (.0, ZD+.725)], 6), 60); c = [(a, z, r_) for a, z, r_ in ((-1.57, .60, .066), (-.55, .53, .058), (-2.60, .53, .058), (.5, .56, .066), (1.57, .52, .062), (2.6, .56, .062), (0, .71, .07), (-1.05, .66, .034), (2.05, .66, .038), (3.1, .645, .035))]; Q = []
        for a, z, r_ in c:
            o = A((cos(a)*.02, sin(a)*.02, ZD+.50)) if z < .70 else A((0, 0, ZD+.6)); d = A((cos(a), sin(a), (z-.50)*2.4)) if z < .70 else A((0, 0, 1.)); t = np.linspace(0, .6, 240); p = o+t[:, None]*d/np.linalg.norm(d); rr = np.interp(p[:, 2], [ZD+.37, ZD+.41, ZD+.52, ZD+.65, ZD+.715, ZD+.725], [.33, .365, .345, .25, .11, 0]); j = np.flatnonzero((np.hypot(p[:, 0], p[:, 1]) > rr)); Q.append((p[j[0]] if len(j) else p[-1], r_))
        B.uon_van(g, vl_dinh(.25, .7), m1, TRANG, lambda p: np.max([r_-np.linalg.norm(p-q, axis=1) for q, r_ in Q], 0)); return dict(tren=ZD+.725, vai=(.155, ZD+.20), mat=ZD+.275, R=.060, nhan=(ZD+.06, .2, .07), sau=(ZD+.55, .3, .2), chan=.085, mieng_dz=.095)
    @staticmethod
    def qua_trung(B, m1, m2): B.uon(xoay_tron(muot_bd([(.0, ZD), (.13, ZD+.02), (.245, ZD+.15), (.270, ZD+.29), (.215, ZD+.49), (.115, ZD+.62), (.0, ZD+.66)], 6), 52, dz=.03), vl(m1, .35, phu=.5)); return dict(tren=ZD+.66, vai=(.235, ZD+.25), mat=ZD+.375, R=.072, nhan=(ZD+.14, .26, .12), sau=(ZD+.3, .34, .28))
    @staticmethod
    def cai_cay(B, m1, m2):
        B.uon(xoay_tron(muot_bd([(.0, ZD-.005), (.17, ZD), (.145, ZD+.07), (.125, ZD+.24), (.135, ZD+.44)], 5), 36, dz=.03), vl(m2, .7)); N = Nan()
        for c, q in (((0, 0, .70), .27), ((.20, 0, .56), .185), ((.10, -.12, .80), .17), ((.14, .13, .66), .20), ((0, .02, .90), .19), ((.17, -.02, .78), .16), ((0, -.14, .58), .17)): N.them(lambda p, c=c, q=q: np.linalg.norm(p-A((c[0], c[1], ZD+c[2])), axis=1)-q, 'than', m1, .028)
        g = duc(N.f, [truc_luoi(-.42, .42, .023), truc_luoi(-.36, .36, .023), truc_luoi(ZD+.32, ZD+1.12, .023)]); v = g[0]; B.uon(g, vl_dinh(.65), True, np.c_[pha(tron_mau(len(v), dam(m1, .66)), m1, buoc(ZD+.38, ZD+.85, v[:, 2])), np.ones(len(v))]); return dict(tren=ZD+1.08, vai=(.115, ZD+.24), mat=ZD+.72, R=.082, nhan=(ZD+.12, .2, .12), sau=(ZD+.7, .34, .24), chan=.072)
    @staticmethod
    def dam_may(B, m1, m2):
        N = Nan()
        for c, q in (((0, 0, .30), .245), ((.24, 0, .25), .185), ((.13, 0, .44), .195), ((.37, .0, .19), .125), ((0, .03, .17), .17), ((.18, .02, .14), .135)): N.them(lambda p, c=c, q=q: ell(p, (c[0], c[1], ZD+c[2]), (q, q*.86, q)), 'than', m1, .035)
        g = duc(N.f, [truc_luoi(-.54, .54, .024), truc_luoi(-.28, .28, .024), truc_luoi(ZD-.03, ZD+.70, .024)]); v = g[0]; B.uon(g, vl_dinh(.8), True, np.c_[pha(tron_mau(len(v), m2), m1, buoc(ZD, ZD+.38, v[:, 2])), np.ones(len(v))]); return dict(tren=ZD+.63, vai=(.43, ZD+.19), mat=ZD+.33, R=.078, nhan=(ZD+.105, .36, .10), sau=(ZD+.28, .5, .24))
    @staticmethod
    def mat_troi(B, m1, m2):
        c = A((0, 0, ZD+.36)); B.uon(cau((.265, .20, .265), c, 52), vl(m1, .35, sang=.35, phu=.4)); n = 12
        for i in range(n):
            a = 2*pi*(i+.5)/n; L = .125 if i % 2 else .165; B.uon(dat(xoay_tron([(.060, -.02), (.052, L*.45), (.022, L*.88), (.0, L)], 16), c+A((cos(a), 0, sin(a)))*.262, Ry(pi/2-a)@np.diag([1, .55, 1])), vl(m2, .4, sang=.3), False)
        return dict(tren=ZD+.78, vai=(.245, ZD+.30), mat=ZD+.43, R=.078, nhan=(ZD+.19, .26, .09), sau=(c[2], .34, .28), chan=.085, ngam=.10)
    @staticmethod
    def mat_trang(B, m1, m2):
        c = A((.150, 0, ZD+.36))      # khuyết sang bên trái nhân vật, mặt nằm ở phần đầy
        f = lambda p: -smin(.03, -ell(p, c+A((-.03, 0, 0)), (.36, .15, .36)), np.hypot(p[:, 0]-.395, p[:, 2]-c[2]-.03)-.235); g = duc(f, [truc_luoi(-.27, .55, .019), truc_luoi(-.18, .18, .019), truc_luoi(ZD-.03, ZD+.75, .019)]); v = g[0]; B.uon(g, vl_dinh(.45, .3), True, np.c_[pha(tron_mau(len(v), m1), m2, buoc(.26, .33, nhieu(v, 9, 6))*(v[:, 1] > -.02)), np.ones(len(v))]); return dict(tren=ZD+.72, vai=(.17, ZD+.17), mat=ZD+.42, R=.060, nhan=(ZD+.16, .2, .08), sau=(c[2], .2, .2), chan=.08, ngam=.10, mieng=.9)
    @staticmethod
    def dong_ho(B, m1, m2):
        c = A((0, 0, ZD+.33)); X_ = Rx(-pi/2); B.uon(dat(xoay_tron([(.27, -.085), (.305, -.07), (.315, 0), (.305, .07), (.27, .085)], 60), c, X_), vl(m1, .25, phu=.7)); B.uon(dat(xoay_tron([(.258, 0), (.258, .010), (.25, .013)], 60), c-A((0, .083, 0)), Rx(pi/2)), vl(TRANG, .4), True)
        for i in range(12): a = 2*pi*i/12; L = .034 if i % 3 == 0 else .018; B.uon(dat(bo_hop((.014 if i % 3 == 0 else .009, .005, L), .002, 2), c+A((sin(a)*.222, -.0985, cos(a)*.222)), Ry(a)), vl((.08, .08, .10), .5), False)
        for a, L, w in ((-.95, .10, .016), (.62, .135, .012)): B.uon(dat(bo_hop((w, .005, L), .002, 2, c=(0, 0, L/2)), c+A((0, -.1, .0)), Ry(a)), vl((.10, .10, .13), .4), False)
        B.uon(dat(cau((.017, .008, .017), n=16), c-A((0, .102, 0))), vl(m2, .3), False)
        for sg in (-1, 1): B.uon(dat(xoay_tron([(.11*cos(t), .085*sin(t)) for t in np.linspace(0, pi/2, 8)], 28), c+A((sg*.20, 0, .245)), Ry(sg*.65)), vl(m2, .2, .7), False)
        B.uon(ong_dan([(-.20, 0, c[2]+.30), (-.13, 0, c[2]+.385), (0, 0, c[2]+.415), (.13, 0, c[2]+.385), (.20, 0, c[2]+.30)], .013, 10), vl(m2, .2, .7), False); return dict(tren=ZD+.72, vai=(.28, ZD+.27), mat=ZD+.415, R=.070, nhan=(ZD+.155, .26, .08), sau=(c[2], .34, .3), mieng_dz=.135)
    @staticmethod
    def qua_bong(B, m1, m2):
        c = A((0, 0, ZD+.31)); ph = (1+sqrt(5))/2; I = A([(0, s1, s2*ph) for s1 in (-1, 1) for s2 in (-1, 1)]+[(s1, s2*ph, 0) for s1 in (-1, 1) for s2 in (-1, 1)]+[(s2*ph, 0, s1) for s1 in (-1, 1) for s2 in (-1, 1)], float); I /= np.linalg.norm(I, axis=1)[:, None]; I = I@Rx(.94).T; B.uon_van(cau(.31, c, 64), vl_dinh(.3, .6), m1, m2, lambda p: np.max((p-c)@I.T, 1)-.31*.935); return dict(tren=ZD+.62, vai=(.265, ZD+.25), mat=ZD+.375, R=.078, nhan=(ZD+.13, .3, .11), sau=(c[2], .36, .28))
    @staticmethod
    def bong_bay(B, m1, m2):
        B.uon(xoay_tron(muot_bd([(.0, ZD+.03), (.04, ZD+.05), (.16, ZD+.17), (.285, ZD+.40), (.27, ZD+.60), (.15, ZD+.735), (.0, ZD+.77)], 6), 52, dz=.03), vl(m1, .10, phu=1.)); B.uon(xoay_tron([(.055, ZD-.012), (.022, ZD+.02), (.03, ZD+.055)], 24), vl(dam(m1, .8), .3, phu=.4), False); B.uon(dat(cau((.030, .012, .065), n=18), (-.14, -.205, ZD+.60), Ry(-.35)), vl((1, 1, 1), .2, sang=.3), False); return dict(tren=ZD+.77, vai=(.21, ZD+.27), mat=ZD+.485, R=.076, nhan=(ZD+.27, .26, .11), sau=(ZD+.45, .36, .28), chan=.06, ngam=.14)
    @staticmethod
    def am_tra(B, m1, m2):
        B.uon(xoay_tron(muot_bd([(.0, ZD), (.15, ZD+.005), (.29, ZD+.12), (.315, ZD+.25), (.24, ZD+.40), (.14, ZD+.45)], 6), 56, dz=.03), vl(m1, .15, phu=.9)); B.uon(xoay_tron(muot_bd([(.165, ZD+.435), (.16, ZD+.455), (.10, ZD+.505), (.0, ZD+.52)], 5), 40), vl(m2, .2, phu=.8), False); B.uon(cau(.040, (0, 0, ZD+.55), 20), vl(m2, .2, phu=.8), False); B.uon(dat(vong_xuyen(.158, .011, 44, 8), (0, 0, ZD+.437)), vl(m2, .2, phu=.8), False)
        B.uon(ong_dan([(.24, 0, ZD+.30), (.36, 0, ZD+.33), (.43, 0, ZD+.44), (.49, 0, ZD+.52)], [.072, .052, .036, .034], 18), vl(m1, .15, phu=.9), False); B.uon(ong_dan([(-.22, 0, ZD+.38), (-.37, 0, ZD+.43), (-.45, 0, ZD+.30), (-.38, 0, ZD+.17), (-.27, 0, ZD+.15)], .026, 14), vl(m2, .2, phu=.8), False); return dict(tren=ZD+.59, vai=(.265, ZD+.15), mat=ZD+.285, R=.068, nhan=(ZD+.075, .26, .085), sau=(ZD+.24, .34, .2), mieng_dz=.108)
    @staticmethod
    def den_long(B, m1, m2):
        n = 72; g = xoay_tron(muot_bd([(.13, ZD+.05), (.24, ZD+.14), (.305, ZD+.31), (.24, ZD+.48), (.13, ZD+.57)], 6), n); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); k = 1-.05*abs(np.cos(6*a))**6*(np.hypot(v[:, 0], v[:, 1]) > .05); C = pha(tron_mau(len(v), m1), dam(m1, .7), buoc(.7, 1., abs(np.cos(6*a)))); B.uon((v*np.c_[k, k, np.ones(len(v))], g[1]), vl_dinh(.45, .3), True, np.c_[C, np.ones(len(v))]); M_ = vl(m2, .3, .5)
        for z in (.045, .575): B.uon(xoay_tron([(.135, ZD+z-.025), (.145, ZD+z-.018), (.145, ZD+z+.018), (.135, ZD+z+.025)], 40), M_, False)
        B.uon(dat(vong_xuyen(.04, .008, 24, 8, 'y'), (0, 0, ZD+.64)), M_, False); [B.uon(ong_dan([(.085*cos(a), .085*sin(a), ZD+.03), (.095*cos(a), .095*sin(a), ZD-.06)], .008, 6), vl(m2, .5), False) for a in np.arange(14)*2*pi/14]; return dict(tren=ZD+.66, vai=(.25, ZD+.25), mat=ZD+.375, R=.074, nhan=(ZD+.165, .28, .10), sau=(ZD+.31, .36, .24), chan=.06)
    @staticmethod
    def ban_chai(B, m1, m2):
        B.uon(bo_hop((.19, .15, .80), .070, 6, (1, 1, 24), (0, 0, ZD+.40)), vl(m1, .25, phu=.7)); B.uon(bo_hop((.235, .155, .25), .070, 6, (1, 1, 7), (0, 0, ZD+.70)), vl(m1, .25, phu=.7), False)
        for i in range(4):
            for j in range(5): B.uon(dat(xoay_tron([(.019, 0), (.020, .085), (.016, .098)], 10), (-.066+.044*i, -.070, ZD+.625+.040*j), Rx(pi/2)), vl(TRANG if (i+j) % 2 else m2, .5), False)
        return dict(tren=ZD+.83, vai=(.085, ZD+.25), mat=ZD+.455, R=.046, nhan=(ZD+.22, .15, .13), sau=(ZD+.45, .15, .3), chan=.055)
    @staticmethod
    def ba_lo(B, m1, m2):
        H = .60; c = ZD+H/2; B.uon(bo_hop((.48, .28, H), .12, 6, (2, 2, 14), (0, 0, c)), vl(m1, .6)); B.uon(bo_hop((.36, .10, .22), .045, 5, (2, 1, 5), (0, -.145, ZD+.135)), vl(m2, .6), True); B.uon(dat(bo_hop((.055, .012, .020), .004, 2), (0, -.199, ZD+.215)), vl((.8, .8, .82), .3, .8), False); B.uon(ong_dan([(-.07, 0, ZD+H-.02), (-.06, 0, ZD+H+.07), (.06, 0, ZD+H+.07), (.07, 0, ZD+H-.02)], .016, 10), vl(m2, .6), False)
        for sg in (-1, 1): B.uon(ong_dan([(sg*.13, .12, ZD+H-.06), (sg*.16, .21, ZD+.42), (sg*.16, .20, ZD+.20), (sg*.14, .12, ZD+.08)], .028, 10), vl(m2, .6), False)
        return dict(tren=ZD+H+.02, vai=(.22, ZD+.26), mat=ZD+.42, R=.070, nhan=(ZD+.12, .28, .12), sau=(c, .24, .3), mieng_dz=.110)
    @staticmethod
    def ngoi_nha(B, m1, m2):
        w, d, h = .52, .40, .46; B.uon(bo_hop((w, d, h), .012, 3, (3, 3, 12), (0, 0, ZD+h/2)), vl(m1, .7)); z = ZD+h-.01; a, b, t = w/2+.07, d/2+.06, .27; v = A([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z), (-a*.62, 0, z+t), (a*.62, 0, z+t)]); q = v.copy(); B.uon((v, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)]), vl(m2, .55, phu=.2), False); B.uon(bo_hop((.085, .085, .20), .008, 2, c=(.17, .05, z+.17)), vl(dam(m2, .7), .7), False); B.uon(bo_hop((.10, .10, .03), .008, 2, c=(.17, .05, z+.275)), vl(TRANG, .6), False)
        B.uon(bo_hop((.13, .02, .145), .008, 3, c=(0, -d/2-.004, ZD+.073)), vl((.42, .22, .10), .5), False); B.uon(cau(.010, (.04, -d/2-.018, ZD+.075), 10), vl((1., .75, .2), .3, .8), False)
        for sg in (-1, 1): B.uon(bo_hop((.014, .11, .11), .006, 2, c=(sg*w/2, .02, ZD+.26)), vl((.55, .82, 1.), .1, phu=1.), False)
        return dict(tren=z+t, vai=(.235, ZD+.19), mat=ZD+.345, R=.070, nhan=(ZD+.07, .34, .1), sau=(ZD+.24, .36, .26), mieng_dz=.112)
    @staticmethod
    def cay_o(B, m1, m2):
        n = 64; g = xoay_tron([(.0, ZD+.50), (.20, ZD+.495), (.415, ZD+.455), (.425, ZD+.465)]+[(.425*cos(a), ZD+.465+.27*sin(a)) for a in np.linspace(.05, pi/2, 16)], n); v = g[0]; a = np.arctan2(v[:, 1], v[:, 0]); q = np.hypot(v[:, 0], v[:, 1]); v = v+np.c_[0*a, 0*a, .035*abs(np.sin(4*a))*buoc(.25, .42, q)*(v[:, 2] < ZD+.60)]; B.uon_van((v, g[1]), vl_dinh(.35, .4), m1, m2, lambda p: np.cos(4*np.arctan2(p[:, 0], -p[:, 1]))*-1.*np.hypot(p[:, 0], p[:, 1])); B.uon(cau(.018, (0, 0, ZD+.745), 14), vl(m2, .3), False); B.uon(xoay_tron(muot_bd([(.0, ZD), (.13, ZD+.01), (.165, ZD+.12), (.155, ZD+.30), (.13, ZD+.50)], 5), 44, dz=.03), vl(lat_mau(m1, (1, .96, .9), .65), .5)); return dict(tren=ZD+.76, vai=(.145, ZD+.22), mat=ZD+.325, R=.058, nhan=(ZD+.10, .22, .09), sau=(ZD+.25, .24, .2), chan=.075, mieng_dz=.098)
    @staticmethod
    def nguoi_tuyet(B, m1, m2):
        N = Nan(); N.them(lambda p: ell(p, (0, 0, ZD+.24), (.285, .27, .25)), 'than', m1); N.them(lambda p: ell(p, (0, 0, ZD+.60), (.225, .215, .20)), 'than', m1, .03); g = duc(N.f, [truc_luoi(-.31, .31, .020), truc_luoi(-.31, .31, .020), truc_luoi(ZD-.03, ZD+.84, .020)]); B.uon(g, vl(m1, .6, phu=.2)); B.uon(dat(vong_xuyen(.195, .034, 44, 10), (0, 0, ZD+.435)), vl(m2, .7), False); B.uon(dat(bo_hop((.075, .03, .17), .012, 3), (.10, -.235, ZD+.345), Ry(.18)@Rx(-.15)), vl(m2, .7), False)
        b = B.bvh([ngoai(g)])
        for z in (.33, .22, .12): q = b.ray_cast(Vector((0, -3, ZD+z)), Vector((0, 1, 0)))[0]; B.uon(cau(.020, A(q), 14), vl((.05, .05, .06), .3), False)
        for g_ in (xoay_tron([(.21, ZD+.765), (.215, ZD+.775), (.21, ZD+.79)], 40), xoay_tron([(.14, ZD+.78), (.145, ZD+.95), (.135, ZD+.96)], 40)): B.uon(g_, vl((.05, .05, .07), .5), False)
        B.uon(xoay_tron([(.1435, ZD+.79), (.147, ZD+.80), (.147, ZD+.835), (.1435, ZD+.845)], 40), vl(m2, .6), False); B.uon(dat(xoay_tron([(.026, 0), (.018, .07), (.004, .135)], 14), (0, -.205, ZD+.575), Rx(pi/2-.1)), vl((1., .42, .05), .5), False); return dict(tren=ZD+.96, vai=(.235, ZD+.32), mat=ZD+.645, R=.050, nhan=(ZD+.16, .24, .12), sau=(ZD+.24, .34, .24), mieng_dz=.125)

def _bo_goc_xz(g, W, H, c, r):
    """Bo bốn góc của tấm phẳng nhìn từ trước."""
    v = g[0].copy(); x, z = abs(v[:, 0])-(W/2-r), abs(v[:, 2]-c)-(H/2-r); i = (x > 0) & (z > 0); d = np.hypot(x, z); k = np.where(i, np.minimum(1, r/np.maximum(d, 1e-9)), 1); v[:, 0] = np.where(i, np.sign(v[:, 0])*(W/2-r+x*k), v[:, 0]); v[:, 2] = np.where(i, c+np.sign(v[:, 2]-c)*(H/2-r+z*k), v[:, 2]); return v, g[1]

def _cuong(B, P, m, L=.1, la_=True):
    P = A(P, float); B.uon(ong_dan([P-A((0, 0, .02)), P+A((.005, 0, L*.6)), P+A((.03, .0, L))], [.017, .013, .017], 12), vl((.22, .12, .04), .7), False)
    if la_: B.uon(dat(la(.21, .062, .012, .35), P+A((.005, -.005, L*.45)), Ry(1.15)@Rz(.45)), vl(m, .45, phu=.2), False)

def _qua_tron(B, m1, m2, r, kieu):
    c = A((0, 0, ZD+r[2])); n = 60; g = cau(r, c, n); v = g[0]; B.uon((v-(v-c)*(.05*np.exp(-(np.hypot(v[:, 0], v[:, 1])/.07)**2)*(v[:, 2] > c[2]))[:, None], g[1]), vl(m1, .38, phu=.45)); _cuong(B, c+A((0, 0, r[2]*.95)), m2, .07); rd_ = np.random.RandomState(2)
    return dict(tren=ZD+2*r[2], vai=(r[0]*.84, ZD+r[2]*.80), mat=ZD+r[2]*1.24, R=.080, nhan=(ZD+r[2]*.40, .30, .11), sau=(c[2], .4, .3))

DO_MAU = {  # món: (màu chính, màu phụ)
    'ly_tra_sua': ('#d9a066', '#ff5c8a'), 'ly_ca_phe': ('#b5793f', '#5a3420'), 'chai_nuoc': ('#58b9f2', '#1f6fe0'), 'lon_nuoc': ('#ff7a1a', '#ffd23f'), 'hop_sua': ('#ffffff', '#2f9bff'), 'dien_thoai': ('#4b5bff', '#59c8ff'), 'quyen_sach': ('#d8402f', '#ffc83d'), 'hop_qua': ('#ff5a7a', '#ffe066'),
    'goi_mi': ('#ff8a1f', '#e2321f'), 'to_pho': ('#fbfbf7', '#3b7dd8'), 'cam': ('#ff9a1f', '#3fae3a'), 'tao': ('#e8322b', '#4bb33a'), 'dau_tay': ('#f0263c', '#3fae3a'), 'dua_hau': ('#6cc644', '#1f6b2c'), 'thanh_long': ('#f0357f', '#7fd13b'), 'dua': ('#ffb822', '#3f9a35'), 'chuoi': ('#ffd92e', '#7fae3a'),
    'banh_mi': ('#e0963f', '#ffe3a8'), 'banh_kem': ('#ffb3d1', '#8ed1fc'), 'banh_quy': ('#d99a4e', '#4a2412'), 'banh_chung': ('#3f8f3a', '#f3dc8c'), 'kem_oc_que': ('#ff9ec4', '#e8a552'), 'ngoi_sao': ('#ffcf24', '#ff8a1f'), 'trai_tim': ('#f8324f', '#ff9ab0'), 'but_chi': ('#ffc21f', '#ff7f9a'), 'tui_mua_sam': ('#ff7ab8', '#ffffff'), 'bong_den': ('#ffe88a', '#c0c4cc'),
    'ca_rot': ('#ff8a1f', '#4fb03a'), 'qua_ot': ('#e8261f', '#3f9a35'), 'bap_ngo': ('#ffd028', '#6fb83f'), 'ca_chua': ('#f0352b', '#3f9a35'), 'bi_ngo': ('#ff8c1f', '#5a8f2f'), 'cay_nam': ('#e8352b', '#ffffff'), 'qua_trung': ('#ffe9cf', '#ffc83d'), 'cai_cay': ('#5fbf45', '#8a5a33'), 'dam_may': ('#ffffff', '#b9d8f5'), 'mat_troi': ('#ffc928', '#ff9a1f'), 'mat_trang': ('#ffe27a', '#f0c24a'),
    'dong_ho': ('#ff5a5a', '#ffc83d'), 'qua_bong': ('#ffffff', '#2a2d38'), 'bong_bay': ('#ff4d6d', '#ffffff'), 'am_tra': ('#5fb7e8', '#ffffff'), 'den_long': ('#e8261f', '#ffc83d'), 'ban_chai': ('#3fb8ff', '#8fe3c0'), 'ba_lo': ('#3f7dff', '#ffc83d'), 'ngoi_nha': ('#ffe3b0', '#e2553f'), 'cay_o': ('#ff5a8a', '#ffe066'), 'nguoi_tuyet': ('#f4f8ff', '#e2321f')}

def lam_do(B, ct, g):
    k = g['mon']; d = DO_MAU[k]; m1, m2 = mau(g['mau_chinh'] or d[0]), mau(g['mau_phu'] or d[1]); f = .185*g['chan_to']; h = .160*g['tay_to']; tl = g['tay_dai']; B.cot = lambda v: {'hong': np.ones(len(v))}; s = getattr(Do, k)(B, m1, m2); vx, vz = s['vai']; Lt, Lc = .135*tl, .125*tl; x1 = s.get('chan', .105); zd = min(vz-.03, ZD+.23)
    B.xuong(ZD+.035, ZD+.035+(zd-ZD-.035)*.36, ZD+.035+(zd-ZD-.035)*.68, zd-.012, zd, (vx-.02, 0, vz), Lt+.02, Lc, h, (x1, 0, ZD+.045), (x1+.003, -.003, (ZD+.045+.55*f)/2+.01), (x1+.008, 0, .55*f), (x1+.02, -.42*f, .15*f)); B.H0 = max(s['tren'], .86); K = B.khop
    B.cot = chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [K['lung'], K['nguc'], K['co'], K['dau']], [(0, 0, 1)]*4, [.05, .05, .05, .05])
    for q in B.mem: q['w'] = B.cot(q['v'])
    B.k = g['cao']/B.H0; mc = mau(g['mau_tay_chan']) if g['mau_tay_chan'] else (.03, .026, .03); mg = mau(g['mau_gang']); mgi = mau(g['mau_giay']); rt = .031*g['tay_map']; _tay_chan_do(B, g, mc, mg, mgi, rt, .036*g['tay_map'], h, f, g['giay'], -.038 if k in ('dien_thoai', 'goi_mi') else s.get('ngam', dict(trai_tim=.10, dau_tay=.09, ngoi_sao=.06, tao=.04).get(k, .02)))
    # mặt
    zm, R = s['mat'], s['R']*g['mat_to']; be = BeMat(B.bvh(), 0, zm-R*.6, .25, -1, 76); da = {'dien_thoai': m2, 'to_pho': m1, 'kem_oc_que': m1, 'ly_ca_phe': TRANG, 'but_chi': m1, 'goi_mi': m1}.get(k, m1); x0 = {'chuoi': 0.}.get(k, 0.); dz = s.get('mieng_dz', s['R']*1.62)
    gg = dict(g, trang=None); gg['mieng_to'] = g['mieng_to']*s.get('mieng', 1.)*s['R']/R*(.82 if (g['chu'] or g['nhan_anh']) and g['nhan_cho'] == 'truoc' else 1); return_ = bo_mat(B, be, gg, zm, R, da, sep=max(R*1.18, s['R']*1.28), zm=zm-dz-(R-s['R'])*.4, mat_day=.46, noi_=.0065)
    n_ = s['nhan']; B.vung = dict(ca=(*n_, 'truoc'), nhan=(n_[0]+n_[2]*.17, n_[1], n_[2]*.66, 'truoc'), chu=(n_[0]-n_[2]*.36, n_[1], n_[2]*.30, 'truoc'), sau=(*s['sau'], 'sau')); return return_


# ───────────────────────── nhân vật ghép tự do và khối thêm ─────────────────────────
def lam_tu_do(B, ct, g):
    """Bộ khớp trống, chỉ có tay chân (nếu muốn) và mặt; thân do ct['khoi'] ghép nên."""
    zh = .22+.30*g['chan_dai']; zn = zh+.40*g['than_dai']; d = zn+.06; m = mau(g['mau_chinh']); h = .15; f = .18; x1, vx = .10*g['than_rong'], .19*g['than_rong']; Lt = .19*g['tay_dai']; B.xuong(zh, zh+(zn-zh)*.33, zh+(zn-zh)*.62, zn, d, (vx, 0, zn-.07), Lt, Lt*.95, h, (x1, 0, zh-.01), (x1, -.004, (zh+.1)/2), (x1+.005, 0, .55*f), (x1+.02, -.42*f, .15*f)); B.H0 = d+.34*g['dau_to']; K = B.khop; B.cot = chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [K['lung'], K['nguc'], K['co'], K['dau']], [(0, 0, 1)]*4, [.05, .05, .03, .03]); B.k = g['cao']/B.H0
    if g['tay_chan']: _tay_chan_do(B, g, m, mau(g['mau_gang']), mau(g['mau_giay']), .040, .044, h, f)
    return None

def lam_nan_mau(B, ct, g):
    if ct.get('tep'): import nv_tep; return nv_tep.lam(B, ct, g)
    import nan_mau; return nan_mau.lam(B, ct, g)

HINH = ('hop', 'cau', 'tru', 'non', 'nang', 'vong')
def _so3(x, md, nho=-9., lon=9.):
    x = [x]*3 if isinstance(x, (int, float)) and not isinstance(x, bool) else x
    try: x = [float(q) for q in x]; return np.clip(A(x), nho, lon) if len(x) == 3 and np.isfinite(x).all() else A(md, float)
    except (TypeError, ValueError): return A(md, float)

def _mot_khoi(q, H):
    """Khối cơ bản ở gốc toạ độ."""
    x, y, z = _so3(q.get('co'), (.1, .1, .1), .002, 3.)*H; h = q.get('hinh'); s = lambda k, md, a, b: float(np.clip(q[k], a, b)) if isinstance(q.get(k), (int, float)) and not isinstance(q.get(k), bool) and np.isfinite(q[k]) else md
    uon_ = s('cong', 0., -300, 300); chia = 10 if uon_ else 3
    if h == 'cau': g = cau((x/2, y/2, z/2), n=28)
    elif h == 'tru': b = min(.12, .5*z/max(min(x, y), 1e-6)); g = xoay_tron([(1-b, -.5), (1, -.5+b*min(x, y)/2/z), (1, .5-b*min(x, y)/2/z), (1-b, .5)], 32, dz=1/chia); g = (g[0]*(x/2, y/2, z), g[1])
    elif h == 'non': g = xoay_tron([(.93, -.5), (1, -.47), (.05, .48), (.02, .5)], 32, dz=1/chia); g = (g[0]*(x/2, y/2, z), g[1])
    elif h == 'nang': r = min(x, y)/2; L = max(z-2*r, 1e-3); v, f = nang(L, r, n=24, giua=chia); g = ((v-A((0, 0, L/2)))*(x/2/r, y/2/r, 1), f)
    elif h == 'vong': r = min(y, x*.9, z*.9)/2; v, f = vong_xuyen(x/2-r, r, 44, 12, 'y'); g = (v*(1, y/2/r, (z/2-r)/max(x/2-r, 1e-6) if abs(z-x) > 1e-6 else 1), f)
    else: g = bo_hop((x, y, z), max(.004, s('bo', .25, 0, 1)*min(x, y, z)/2), 5, (1, 1, chia))
    v = A(g[0]); t = v[:, 2]/z+.5; k = 1+(s('thon', 1., .02, 5)-1)*np.clip(t, 0, 1); v = v*np.c_[k, k, np.ones(len(v))]
    if abs(uon_) > .5: a = rad(uon_); R_ = z/a; w = a*t; v = np.c_[v[:, 0], -(R_-(R_+v[:, 1])*np.cos(w)), (R_+v[:, 1])*np.sin(w)-z/2]
    return ngoai((v, g[1]))

def them_khoi(B, ct):
    """Ghép các khối của ct['khoi'] và khớp phụ ct['khop_them']."""
    H = B.H0; K = B.khop
    for q in (ct.get('khop_them') or ())[:40]:
        t, c = str(q.get('ten', '')), str(q.get('cha', 'dau')); t = t if t.startswith('phu_') else 'phu_'+t
        if c not in K: raise ValueError(f'khớp phụ {t}: không có khớp cha {c!r}')
        P = A(K[c])+_so3(q.get('vi_tri'), (0, 0, 0))*H; K[t] = tuple(P); B.cha[t] = c
        if q.get('doi_xung') and ben(t) != t: K[ben(t)] = tuple(P*(-1, 1, 1)); B.cha[ben(t)] = ben(c)
    ds = ct.get('khoi') or (); ra = []
    if len(ds) > 200: raise ValueError('nhiều nhất 200 khối ghép')
    for i, q in enumerate(ds):
        if q.get('hinh') not in HINH: raise ValueError(f"khối {i+1}: hinh phải là một trong {', '.join(HINH)}")
        if q.get('hoa') and q['hinh'] in ('cau', 'nang') and ct.get('loai') in ('quai_vat', 'ngoai_hanh_tinh'): continue      # đã nặn liền vào da
        j = str(q.get('khop', 'dau'))
        if j not in K: raise ValueError(f"khối {i+1}: không có khớp {j!r}; đang có {', '.join(sorted(K))}")
        g = _mot_khoi(q, H); a = np.radians(_so3(q.get('xoay'), (0, 0, 0), -720, 720)); R = Rz(a[2])@Ry(a[1])@Rx(a[0]); g = dat(g, R=R); vt = _so3(q.get('vi_tri'), (0, 0, 0))*H if q.get('diem') is None else _so3(q['diem'], K[j])*H-A(K[j]); P = A(K[j])+vt; than = j in ('hong', 'lung', 'nguc', 'co', 'dau')
        if q.get('be_mat') and np.linalg.norm(vt) > 1e-6:
            d = vt/np.linalg.norm(vt); ds_ = B.than+[(v, f) for v, f, _ in B.cung_.get(j, ())]
            if ds_:
                c = B.bvh(ds_).ray_cast(Vector(A(K[j])+d*3*H), Vector(-d))[0]
                if c is not None: P = A(c)+d*float((g[0]@d).max())*(1-2*float(np.clip(q.get('chim', .15), 0, 1)))
        so = lambda k, md, lon: float(np.clip(q[k], 0, lon)) if isinstance(q.get(k), (int, float)) and np.isfinite(q[k]) else md
        m = vl(mau(q['mau']) if _la_mau(q.get('mau')) else (.8, .8, .8), so('nham', .4, 1), so('kim_loai', 0., 1), so('sang', 0., 5), .3); g = dat(g, P)
        for l, (jj, gg) in enumerate(((j, g), (ben(j), guong(g)))[:2 if q.get('doi_xung') else 1]):
            if q.get('mem') and than: B.uon(gg, m)
            else: B.cung(jj, gg, m, than and l == 0 and bool(q.get('than', ct.get('loai') == 'tu_do')))
            if q.get('ten') == 'mat_o_day' and l == 0: B.mat_khoi = gg
    return ra


# ───────────────────────── cổng vào ─────────────────────────
def dung(ct, cot=None):
    """Dựng nhân vật từ công thức; xem đầu tệp."""
    if isinstance(ct, str): ct = MAU[ct]
    loai, ma, ten, g = du(ct); ct = dict(ct, loai=loai); goc_bo = cot or bpy.context.scene.collection; col = bo_suu_tap(f'MM_{ma}', goc_bo); B = Ban(ma, col); B.goc = None; B.vung = {}; B.ghim = None
    M = dict(robot=lam_robot, quai_vat=lam_quai, ngoai_hanh_tinh=lambda *a: lam_quai(*a, alien=True), do_vat=lam_do, tu_do=lam_tu_do, nan_mau=lam_nan_mau)[loai](B, ct, g); them_khoi(B, ct)
    if loai == 'tu_do':
        d = A(B.khop['dau']); z = d[2]+.17*g['dau_to']+g['mat_z']*B.H0
        if g['co_mat'] and B.than: be = BeMat(B.bvh(), 0, z-.05, .28, -1, 72); M = bo_mat(B, be, dict(g, trang=None), z, .075*g['mat_to'], mau(g['mau_mi'] or g['mau_chinh']), mat_day=.5)
        else: M = Mat(B, None, None)
        zc = (B.khop['lung'][2]+B.khop['nguc'][2])/2; B.vung = {k: (zc, .26, .2, p) for k, p in (('ca', 'truoc'), ('nhan', 'truoc'), ('chu', 'truoc'), ('sau', 'sau'))} if B.than else {}
    them = nhan_va_chu(B, ct, g, B.vung, B.ghim) if B.vung and (g.get('chu') or g.get('nhan_anh')) else []
    r = B.xong(None); [r[a].append(o) for a, o in them]; r['mat'] = M.root; M.root['ten_nhan_vat'] = ten
    lien = loai == 'do_vat' or (loai in ('quai_vat', 'ngoai_hanh_tinh') and g['dang'] not in ('hai_khuc', 'dau_to', 'dau_thon')) or (loai == 'robot' and g['dau'] == 'lien')
    if lien: r['he_so'] = {'dau': .40, 'co': .40, 'nguc': .70, 'lung': .70}
    K = r['khop']; r['loai_than'] = getattr(B, 'loai_than', 'hai_chan'); r['so_do'] = dict(cao=g['cao'], chan=K['hang_T'][2]-K['co_chan_T'][2], hong=K['hong'][2], tay=K['co_tay_T'][0]-K['vai_T'][0], vai=K['vai_T'][0], ban_chan=K['co_chan_T'][1]-K['mui_chan_T'][1], mat_lien_than=lien); r['ten'] = ten; r['cot'] = col; return r


def _mau(loai, ma, ten, khoi=(), khop_them=(), **g): return ma, dict(loai=loai, ma=ma, ten=ten, gia_tri=g, **({'khoi': list(khoi)} if khoi else {}), **({'khop_them': list(khop_them)} if khop_them else {}))
MAU = dict([
    _mau('robot', 'rb_ti_tach', 'Bé Tí Tách'),
    _mau('robot', 'rb_tho_han', 'Bác Thợ Hàn', than='phieu', dau='tru', mat='ong_kinh', mieng='rang', tay='khop', ban_tay='kep', mau_chinh='#f2a51f', mau_phu='#3b4252', mau_den='#ff7a1a', ang_ten='oc', den_nguc='nut', beo=.75, cao=1.65, net='tinh', long_may=True),
    _mau('robot', 'rb_tivi', 'Tivi Tám', than='tru', dau='tivi', mau_chinh='#ff6f61', mau_phu='#ffe3b0', mau_den='#7dffb2', led='vuong', ang_ten='hai', tay='ong', chan='ong', den_nguc='vach', cao=1.35),
    _mau('robot', 'rb_lan_banh', 'Cô Lăn Bánh', than='trung', dau='trung', chan='banh', mau_chinh='#ffffff', mau_phu='#ff8fc0', mau_den='#ff6fb5', led='oval', ang_ten='tai_nghe', den_nguc='tim', ma_hong=True, cao=1.25),
    _mau('robot', 'rb_mot_mat', 'Lính Gác Một Mắt', than='hop', dau='tron', mat='mot_mat', mieng='loa', mau_chinh='#5f6f86', mau_phu='#2b3140', mau_den='#ff3b3b', ban_tay='kep', ang_ten='mot', den_nguc='tron', beo=.7, cao=1.7, net='du'),
    _mau('robot', 'rb_dua_hau', 'Rô Bốt Bí Ngòi', than='cau', dau='dau_dua', mau_chinh='#58c26b', mau_phu='#ffe066', mau_den='#fff27a', led='tron', ang_ten='canh_quat', tay='ong', den_nguc='khong', chu='NO. 9', cao=1.15),
    _mau('quai_vat', 'qv_bong_xu', 'Bông Xù', dang='tron', kieu_long='xu', so_mat=2, sung='nho', rang='nanh_duoi', mau_da='#38b6e8', mau_bung='#bdeeff', mau_sung='#ffe3a1'),
    _mau('quai_vat', 'qv_mot_mat', 'Chú Tròn Một Mắt', dang='le', kieu_long='khong', so_mat=1, sung='cong', rang='mot', mau_da='#8fd13f', mau_bung='#e4f7b0', mau_van='#5fa328', hoa_van='dom', mau_mat='#ff8a1f'),
    _mau('quai_vat', 'qv_bon_tay', 'Tư Tay Nhanh', dang='cao', kieu_long='ngan', so_tay=4, so_mat=3, rang='rang_cua', mau_da='#9a5cf0', mau_bung='#e2ccff', mau_van='#ff8fd0', tai='tron', duoi='xu'),
    _mau('quai_vat', 'qv_sung_bo', 'Hùng Sừng Bò', dang='vuong', kieu_long='vua', sung='bo', rang='nanh_duoi', mau_da='#e8573f', mau_bung='#ffd0a8', net='du', beo=.8, duoi='nhon', cao=1.5),
    _mau('quai_vat', 'qv_khung_long', 'Bé Gai Lưng', dang='hai_khuc', kieu_long='khong', gai=True, duoi='nhon', sung='khong', rang='mot', mau_da='#35c49a', mau_bung='#fff0b8', mau_sung='#ff9f43', hoa_van='dom', mau_van='#1f9a78', mui='lo'),
    _mau('quai_vat', 'qv_nui_gam', 'Núi Gầm', dang='khong_lo', kieu_long='khong', hoa_van='nut', bung=False, sung='khong', gai=True, rang='quai', net='du', mat_kieu='khe', mieng_to=1.3, tay_dai=1.25, tay_to=1.25, chan_to=1.3, mau_da='#6d6a73', mau_van='#ff7a18', mau_mat='#ffb020', mau_sung='#4a4750', beo=.75, cao=4.8),
    _mau('quai_vat', 'qv_rong_lua', 'Rồng Vai Đỏ', dang='khong_lo', kieu_long='khong', sung='bo', gai=True, duoi='nhon', rang='quai', net='du', mat_kieu='khe', mieng_to=1.3, tay_dai=1.15, tay_to=1.2, mau_da='#b81f24', mau_bung='#f6b04c', mau_sung='#f2e2bd', mau_mat='#ffd21f', hoa_van='chuyen', mau_van='#5e0d16', cao=4.6),
    _mau('quai_vat', 'qv_vuc_sau', 'Vực Sâu', dang='le', kieu_long='khong', tai='vay', sung='khong', ang_ten='mot', rang='quai', net='du', mat_kieu='khe', mat_to=.85, mieng_to=1.45, duoi='nhon', tay_dai=1.3, mau_da='#15406f', mau_bung='#8be6d6', hoa_van='chuyen', mau_van='#0d2547', mau_mat='#d8ff3a', beo=.8, cao=4.2),
    _mau('quai_vat', 'qv_tuyet_ru', 'Tuyết Rú', dang='khong_lo', kieu_long='xu', long=1.4, bung=False, sung='xoan', rang='quai', net='du', mieng_to=1.25, tay_to=1.15, mau_da='#cde8ff', mau_bung='#7fa9d6', mau_sung='#3b4a66', mau_mat='#2fb7ff', cao=4.9),
    _mau('quai_vat', 'qv_tho_ma', 'Tai Dài Tím Mộng', dang='giot', kieu_long='ngan', tai='dai', sung='khong', rang='nanh_tren', mau_da='#f59ad1', mau_bung='#fff0f8', duoi='xu', mau_van='#ffffff', ma_hong=True, mat_kieu='hat_dau'),
    _mau('ngoai_hanh_tinh', 'nh_sao_xanh', 'Su Sao Xanh'),
    _mau('ngoai_hanh_tinh', 'nh_ba_mat', 'Cụ Tổ Ba Mắt', dang='dau_thon', so_mat=3, ang_ten='khong', tai='vay', mau_da='#b07cf2', mau_van='#ffd23f', mau_do='#ff8a3d', bo_do=True, so_tay=4),
    _mau('ngoai_hanh_tinh', 'nh_phi_hanh', 'Phi Hành Gia Dưa Gang', dang='dau_to', mu_kinh=True, mau_da='#ff9b6b', mau_do='#f4f6fb', ang_ten='mot', mat_kieu='hat_dau', ma_hong=True),
    _mau('do_vat', 'dv_tra_sua', 'Trân Châu Trà Sữa', mon='ly_tra_sua', chu='BUBBLE TEA', ma_hong=True),
    _mau('do_vat', 'dv_ca_phe', 'Ông Cà Phê Sáng', mon='ly_ca_phe', net='tinh', chu='COFFEE', mau_chu='#ffffff', long_may=True),
    _mau('do_vat', 'dv_nuoc', 'Chai Nước Mát', mon='chai_nuoc', chu='WATER', mau_chu='#1f6fe0', mau_giay='#1f6fe0'),
    _mau('do_vat', 'dv_lon', 'Lon Sủi Bọt', mon='lon_nuoc', chu='FRESH SODA', mau_chu='#ffffff', net='vui'),
    _mau('do_vat', 'dv_sua', 'Hộp Sữa Tươi', mon='hop_sua', chu='MILKSHAKE', mau_chu='#ffffff', mat_kieu='hat_dau', ma_hong=True),
    _mau('do_vat', 'dv_dien_thoai', 'Điện Thoại Lanh Lợi', mon='dien_thoai', net='vui', mau_giay='#ff5c8a'),
    _mau('do_vat', 'dv_sach', 'Thầy Sách Hay', mon='quyen_sach', chu='STORIES', mau_chu='#ffe9a8', long_may=True),
    _mau('do_vat', 'dv_qua', 'Hộp Quà Bất Ngờ', mon='hop_qua', net='ngo_ngac'),
    _mau('do_vat', 'dv_mi', 'Mì Gói Cay Cay', mon='goi_mi', chu='SPICY', mau_chu='#fff2b0', net='tinh', long_may=True),
    _mau('do_vat', 'dv_pho', 'Tô Phở Nóng', mon='to_pho', mat_kieu='hat_dau', ma_hong=True, net='vui'),
    _mau('do_vat', 'dv_cam', 'Cam Mọng Nước', mon='cam', ma_hong=True), _mau('do_vat', 'dv_tao', 'Táo Đỏ Giòn', mon='tao'), _mau('do_vat', 'dv_dau', 'Dâu Tây Điệu Đà', mon='dau_tay', mau_giay='#ffffff', ma_hong=True),
    _mau('do_vat', 'dv_dua_hau', 'Dưa Hấu Tròn Vo', mon='dua_hau', net='vui'), _mau('do_vat', 'dv_thanh_long', 'Thanh Long Bình Thuận', mon='thanh_long', mat_kieu='hat_dau'), _mau('do_vat', 'dv_dua', 'Dứa Ngố', mon='dua', net='ngo_ngac'), _mau('do_vat', 'dv_chuoi', 'Chuối Lêu Nghêu', mon='chuoi', net='tinh'),
    _mau('do_vat', 'dv_banh_mi', 'Bánh Mì Giòn Rụm', mon='banh_mi', net='vui', long_may=True), _mau('do_vat', 'dv_banh_kem', 'Bánh Kem Ngọt', mon='banh_kem', mat_kieu='hat_dau', ma_hong=True), _mau('do_vat', 'dv_banh_quy', 'Bánh Quy Vụn', mon='banh_quy'), _mau('do_vat', 'dv_banh_chung', 'Bánh Chưng Ngày Tết', mon='banh_chung', net='vui', mau_giay='#e2321f'),
    _mau('do_vat', 'dv_kem', 'Kem Ốc Quế', mon='kem_oc_que', ma_hong=True), _mau('do_vat', 'dv_sao', 'Ngôi Sao May Mắn', mon='ngoi_sao', net='vui', ma_hong=True), _mau('do_vat', 'dv_tim', 'Trái Tim Thương', mon='trai_tim', mat_kieu='hat_dau'),
    _mau('do_vat', 'dv_but', 'Bút Chì Chăm Học', mon='but_chi'), _mau('do_vat', 'dv_tui', 'Túi Mua Sắm', mon='tui_mua_sam', chu='SALE', mau_chu='#ffffff', net='vui'), _mau('do_vat', 'dv_den', 'Bóng Đèn Ý Tưởng', mon='bong_den', net='ngo_ngac', long_may=True),
    _mau('do_vat', 'dv_ca_rot', 'Cà Rốt Nhanh Nhảu', mon='ca_rot', net='vui'), _mau('do_vat', 'dv_ot', 'Ớt Đỏ Cay Xè', mon='qua_ot', net='tinh', long_may=True), _mau('do_vat', 'dv_ngo', 'Bắp Ngô Nếp', mon='bap_ngo', ma_hong=True), _mau('do_vat', 'dv_ca_chua', 'Cà Chua Mũm Mĩm', mon='ca_chua', mat_kieu='hat_dau', ma_hong=True), _mau('do_vat', 'dv_bi_ngo', 'Bí Ngô Tròn Trịa', mon='bi_ngo', net='vui', rang='mot'),
    _mau('do_vat', 'dv_nam', 'Nấm Chấm Bi', mon='cay_nam', mat_kieu='hat_dau', ma_hong=True), _mau('do_vat', 'dv_trung', 'Trứng Gà Ta', mon='qua_trung', net='ngo_ngac'), _mau('do_vat', 'dv_cay', 'Cây Xanh Bóng Mát', mon='cai_cay', mau_tay_chan='#8a5a33', mau_gang='#8a5a33', mau_giay='#6b4426', giay=False), _mau('do_vat', 'dv_may', 'Mây Trắng Bồng Bềnh', mon='dam_may', mat_kieu='hat_dau', ma_hong=True, mau_tay_chan='#b9d8f5', mau_giay='#7db8f0'),
    _mau('do_vat', 'dv_mat_troi', 'Ông Mặt Trời', mon='mat_troi', net='vui', ma_hong=True, mau_tay_chan='#ff9a1f'), _mau('do_vat', 'dv_mat_trang', 'Chị Trăng Khuyết', mon='mat_trang', net='buon_ngu', mau_tay_chan='#f0c24a', mau_giay='#6f7fd6'), _mau('do_vat', 'dv_dong_ho', 'Đồng Hồ Báo Thức', mon='dong_ho', net='ngo_ngac'), _mau('do_vat', 'dv_bong', 'Bóng Đá Tung Tăng', mon='qua_bong', net='vui'), _mau('do_vat', 'dv_bong_bay', 'Bóng Bay Đỏ', mon='bong_bay', mat_kieu='hat_dau', mau_tay_chan='#c92a4a'),
    _mau('do_vat', 'dv_am_tra', 'Ấm Trà Bà Nội', mon='am_tra', ma_hong=True), _mau('do_vat', 'dv_den_long', 'Đèn Lồng Trung Thu', mon='den_long', net='vui', mau_mat='#5a2a12'), _mau('do_vat', 'dv_ban_chai', 'Bàn Chải Siêu Sạch', mon='ban_chai', net='vui'), _mau('do_vat', 'dv_ba_lo', 'Ba Lô Đi Học', mon='ba_lo'), _mau('do_vat', 'dv_nha', 'Ngôi Nhà Nhỏ', mon='ngoi_nha', long_may=True), _mau('do_vat', 'dv_o', 'Cây Ô Che Mưa', mon='cay_o', ma_hong=True), _mau('do_vat', 'dv_nguoi_tuyet', 'Người Tuyết Quàng Khăn', mon='nguoi_tuyet', mat_kieu='hat_dau', net='vui', mau_tay_chan='#6b4426', mau_gang='#e2321f'),
    _mau('tu_do', 'td_noi_com', 'Nồi Cơm Biết Đi', mau_mi='#f3f5f8', mau_chinh='#e9edf2', mau_gang='#ff6f61', mau_giay='#ff6f61', than_dai=.55, chan_dai=.35, tay_dai=.8, dau_to=.95, mat_z=-.12, mat_to=1.05, cao=1.05, khoi=[
        dict(hinh='tru', co=[.62, .58, .52], khop='dau', vi_tri=[0, 0, -.06], mau='#f3f5f8', mem=True), dict(hinh='tru', co=[.635, .595, .06], khop='dau', vi_tri=[0, 0, .19], mau='#ff6f61'), dict(hinh='cau', co=[.60, .56, .24], khop='dau', vi_tri=[0, 0, .21], mau='#f3f5f8'),
        dict(hinh='nang', co=[.05, .05, .22], xoay=[0, 90, 0], khop='dau', vi_tri=[0, 0, .355], mau='#ff6f61'), dict(hinh='tru', co=[.05, .05, .06], khop='dau', vi_tri=[.07, 0, .325], mau='#ff6f61', doi_xung=True), dict(hinh='hop', co=[.17, .06, .07], bo=.6, khop='nguc', vi_tri=[0, -.3, -.03], mau='#3b4252', be_mat=True), dict(hinh='cau', co=[.03, .03, .03], khop='nguc', vi_tri=[0, -.36, -.03], mau='#7dffb2', sang=2, be_mat=True, chim=0.)]),
    _mau('tu_do', 'td_ong_vang', 'Ong Vàng Chăm Chỉ', mau_mi='#ffc93c', mau_chinh='#2b2420', mau_gang='#ffffff', mau_giay='#ffb300', than_dai=.75, chan_dai=.45, cao=1.1, khop_them=[dict(ten='phu_canh_T', cha='nguc', vi_tri=[.05, .14, .06], doi_xung=True), dict(ten='phu_rau_T', cha='dau', vi_tri=[.06, 0, .30], doi_xung=True)], khoi=[
        dict(hinh='cau', co=[.42, .40, .40], khop='dau', vi_tri=[0, 0, .155], mau='#ffc93c'), dict(hinh='cau', co=[.34, .32, .36], khop='nguc', vi_tri=[0, 0, -.04], mau='#ffc93c', mem=True), dict(hinh='vong', co=[.355, .055, .335], xoay=[90, 0, 0], khop='nguc', vi_tri=[0, 0, -.06], mau='#2b2420', mem=True), dict(hinh='vong', co=[.31, .05, .29], xoay=[90, 0, 0], khop='nguc', vi_tri=[0, 0, -.15], mau='#2b2420', mem=True),
        dict(hinh='cau', co=[.30, .025, .17], xoay=[0, -28, 20], khop='phu_canh_T', vi_tri=[.15, .04, .08], mau='#dff4ff', doi_xung=True), dict(hinh='nang', co=[.018, .018, .15], cong=50, xoay=[0, 18, 0], khop='phu_rau_T', vi_tri=[.02, 0, .07], mau='#2b2420', doi_xung=True), dict(hinh='cau', co=[.05, .05, .05], khop='phu_rau_T', vi_tri=[.045, -.035, .145], mau='#ff8a1f', doi_xung=True), dict(hinh='non', co=[.07, .07, .13], xoay=[-105, 0, 0], khop='hong', vi_tri=[0, .19, .05], mau='#2b2420')]),
])
if __name__ == '__main__':
    print('\n'.join(f"{k}: {v['ten']}" for k, v in MAU.items()))
