"""Người hoạt hình đủ tay chân, nặn hoàn toàn bằng công thức (không tệp mẫu ngoài, không giống ai có thật).

    dung(ct, cot) -> dict(khop, cha, da, cung, mat, so_do, nam_tay)     ct: công thức JSON, thiếu trường nào thì tự có mặc định
    MAU: các mẫu dựng sẵn {mã: công thức}.  Trường và giá trị: nguon/tuy_chon_nguoi.json

Mét, đứng ở gốc toạ độ, mặt nhìn về -Y, +X là bên TRÁI của nhân vật, dáng gốc chữ T lòng bàn tay úp.
Cách làm: thân là một trường khoảng cách; áo quần là chính trường đó phồng thêm rồi cắt gọn theo đường gấu, da nằm dưới áo thì bỏ hẳn.
Trọng số khớp tính theo chỗ đứng trong không gian nên da và áo luôn gập cùng nhau, áo không lòi da.
Mặt, tóc, mũ, kính nằm trong `cung` theo khớp dau, đều là con của `mat` (rỗng ở gốc toạ độ): kéo `mat` theo khớp dau là đủ cả đầu."""
import sys, os, json, math, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
from thu import ell, cap, smin, doi, buoc, nhieu, ong, tien, hop, noi, lai_theo, vl_mat, pha, A
from skimage.measure import marching_cubes
from scipy import sparse
from math import pi, sin, cos, radians as rad
from types import SimpleNamespace as NS

BEN = (('T', 1), ('P', -1))
NUT = dict(may=(0, -1, 1), cuoi=(.35, -1, 1), ham=(0, 0, 1), tron=(0, 0, 1), nham_mat=(0, 0, 1), nhin_x=(0, -1, 1), nhin_z=(0, -1, 1), buon=(0, 0, 1))
NGON = ('ngon_cai', 'ngon_tro', 'ngon_giua', 'ngon_nhan', 'ngon_ut')

# ───────── màu, vật liệu ─────────
def tt(c):
    """'#rrggbb' hoặc bộ ba 0..1 (sRGB) -> tuyến tính."""
    if isinstance(c, str): c = [int(c.lstrip('#')[i:i+2], 16)/255 for i in (0, 2, 4)]
    c = A(c[:3], float); return tuple(np.where(c < .04045, c/12.92, ((c+.055)/1.055)**2.4))
def dam(c, k): return tuple(min(1., x*k) for x in c)
def lai_mau(a, b, k): return tuple(x*(1-k)+y*k for x, y in zip(a, b))
def vl(c, nham=.6, kim=0., bong=0., sang=0.):
    c = tuple(round(float(x), 4) for x in c); return vat_lieu(f'NG_{zlib.crc32(repr((c, nham, kim, bong, sang)).encode()):08x}', c, nham, kim, sang, phu_bong=bong)
def vl_dinh(ten='NG_da', nham=.44, bong=.16): return vat_lieu(ten, nham=nham, thuoc_tinh='Mau', phu_bong=bong)

# ───────── lưới từ trường khoảng cách ─────────
def khoi(f, lo, hi, h, lan=3, truc=None):
    """Lưới mặt f = 0. Tính thô trước, chỉ tính mịn gần mặt. truc: ba dãy toạ độ thay cho lưới đều."""
    ax = truc or [np.arange(-np.ceil(b/h), np.ceil(b/h)+1)*h if abs(a+b) < 1e-9 and i == 0 else np.arange(a, b+h, h) for i, (a, b) in enumerate(zip(lo, hi))]; K = 4; n = [len(a) for a in ax]
    ch = [np.unique(np.r_[np.arange(0, k, K), k-1]) for k in n]; o = max(np.diff(a[c]).max() for a, c in zip(ax, ch))
    G = lambda x: np.stack(np.meshgrid(*x, indexing='ij'), -1).reshape(-1, 3)
    T = f(G([a[c] for a, c in zip(ax, ch)])).reshape([len(c) for c in ch]); V = T
    for i in range(3): V = np.take(V, np.abs(np.arange(n[i])[:, None]-ch[i][None]).argmin(1), i)
    V = V.astype(float).copy(); gan = np.abs(V) < 2.1*o; i = np.nonzero(gan); V[gan] = f(np.stack([a[k] for a, k in zip(ax, i)], 1))
    v, t, _, _ = marching_cubes(V, 0, gradient_direction='ascent'); v = np.stack([np.interp(v[:, i], np.arange(len(a)), a) for i, a in enumerate(ax)], 1)
    if np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() < 0: t = t[:, ::-1]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); W = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),)*2); W = W+W.T; W = sparse.diags(1/np.maximum(A(W.sum(1)).ravel(), 1))@W
    for _ in range(lan): v = v+.5*(W@v-v); v = v-.52*(W@v-v)
    return v, t

def phap(v, t):
    n = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); j = t.ravel(); n = n.repeat(3, 0); N = np.stack([np.bincount(j, n[:, i], len(v)) for i in range(3)], 1); return N/np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]

def che(*a): return che_(*a)[:3]
def che_(v, t, f, muc=0.):
    """Chẻ lưới theo đường f = muc. Trả (v, t, phía âm của từng tam giác). Đỉnh sát đường thì dời hẳn lên đường, khỏi sinh mảnh dăm."""
    v = v.copy(); f = f-muc; e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0); a, b = e.T
    q = (f[a] < 0) != (f[b] < 0); a, b = a[q], b[q]; k = f[a]/(f[a]-f[b]); dich = {}
    for x, y, r in ((a, b, k), (b, a, 1-k)):
        for i in np.flatnonzero(r < .22):
            if r[i] < dich.get(x[i], (9,))[0]: dich[x[i]] = (r[i], v[x[i]]+(v[y[i]]-v[x[i]])*r[i])
    for i, (_, p) in dich.items(): v[i] = p; f[i] = 0.
    s = np.sign(f).astype(int); e = e[(s[e[:, 0]]*s[e[:, 1]]) < 0]; k = f[e[:, 0]]/(f[e[:, 0]]-f[e[:, 1]]); P = v[e[:, 0]]+(v[e[:, 1]]-v[e[:, 0]])*k[:, None]
    n = len(v); moi = {(int(x), int(y)): n+i for i, (x, y) in enumerate(e)}; v = np.concatenate([v, P]); s = np.r_[s, np.zeros(len(P), int)]; ra, ph = [], []; S = s[t]
    cat = (S.min(1) < 0) & (S.max(1) > 0); nguon = [np.flatnonzero(~cat)]; ra = [t[~cat]]; ph = [S[~cat].sum(1) < 0]; m = []; g = lambda x, y: moi[(min(x, y), max(x, y))]
    for hang, tr in zip(np.flatnonzero(cat), t[cat]):
        n0 = len(m)
        x = [int(i) for i in tr]; sx = [s[i] for i in x]
        if 0 in sx: i = sx.index(0); a, b, c = x[i], x[(i+1) % 3], x[(i+2) % 3]; d = g(b, c); m += [((a, b, d), s[b] < 0), ((a, d, c), s[c] < 0)]
        else: i = next(i for i in range(3) if sx[i] != sx[(i+1) % 3] and sx[i] != sx[(i+2) % 3]); a, b, c = x[i], x[(i+1) % 3], x[(i+2) % 3]; d, u = g(a, b), g(a, c); m += [((a, d, u), s[a] < 0), ((d, b, c), s[b] < 0), ((d, c, u), s[b] < 0)]
        nguon.append([hang]*(len(m)-n0))
    if m: ra.append(A([q[0] for q in m])); ph.append(A([q[1] for q in m]))
    return v, np.concatenate(ra).astype(int), np.concatenate(ph), np.concatenate(nguon).astype(int)

def gon(v, t, *kem):
    """Bỏ đỉnh thừa."""
    d, k = np.unique(t, return_inverse=True); return (v[d], k.reshape(-1, 3), *[x[d] for x in kem])

def mep(t):
    """Cạnh hở (đúng chiều)."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); s = np.sort(e, 1); _, i, c = np.unique(s, axis=0, return_index=True, return_counts=True); return e[i[c == 1]]

class Mieng:
    """Một mảnh lưới đang ghép: v, tam giác t, chỉ số vật liệu m, màu đỉnh c, chỗ lấy trọng số w (mặc định chính v)."""
    def __init__(s, v, t, m=0, c=None, w=None):
        s.v, s.t = A(v, float), A([q for f in t for q in ([f] if len(f) == 3 else [(f[0], f[i], f[i+1]) for i in range(1, len(f)-1)])], int).reshape(-1, 3) if not isinstance(t, np.ndarray) else t
        s.m = np.full(len(s.t), m) if np.ndim(m) == 0 else A(m); s.c = None if c is None else np.broadcast_to(A(c, float), (len(s.v), 3)).copy(); s.w = s.v.copy() if w is None else A(w, float)
def gop(ds):
    n = 0; T = []
    for d in ds: T.append(d.t+n); n += len(d.v)
    return Mieng(np.concatenate([d.v for d in ds]), np.concatenate(T), np.concatenate([d.m for d in ds]), np.concatenate([d.c if d.c is not None else np.ones((len(d.v), 3)) for d in ds]), np.concatenate([d.w for d in ds]))

SANG_MIN = .68      # phần ánh trời ít nhất còn tới: bóng che nướng theo một dáng, cử động rồi thì cổ, nách, ống quần không được loang đen
def hinh(ten, M, vls, cot, sac=None, N=None):
    d = mesh(ten, M.v, M.t, vls, M.m, None if M.c is None else np.c_[M.c, np.ones(len(M.v))])
    if sac:
        try: d.set_sharp_from_angle(angle=rad(sac))
        except Exception: pass
    if N is not None: d.normals_split_custom_set_from_vertices(N.tolist())
    k = np.full(len(M.v), SANG_MIN)
    if ten.endswith('khuon_mat'):      # trong miệng vẫn tối
        k[np.unique(M.t[np.isin(M.m, (3, 4))])] = 0
        if M.c is not None: k[M.c@A((.3, .59, .11)) < .12] = 0
    d.attributes.new('sang_min', 'FLOAT', 'POINT').data.foreach_set('value', k.astype('f'))
    return vat_the(ten, d, cot)

# ───────── số đo ─────────
TUOI = [1, 4, 8, 13, 18, 30, 60, 80]
def _b(t, ds): return float(np.interp(t, TUOI, ds))
MA_TUOI = dict(em_be=1, mau_giao=4, nhi_dong=8, thieu_nien=13, thanh_nien=24, trung_nien=45, ong_ba=72)

def so_do(ct):
    t = ct['tuoi']; t = float(MA_TUOI.get(t, 24) if isinstance(t, str) else t); nu = 1. if ct['gioi'] == 'nu' else 0.; lon = float(np.clip((t-9)/8, 0, 1)); nul = nu*lon; nam = (1-nu)*lon
    H = _b(t, [.80, 1.04, 1.27, 1.52, 1.74, 1.75, 1.71, 1.64])*(1-.055*nul)*ct['cao']; u = H/1.7
    m = NS(ct=ct, tuoi=t, nu=nu, lon=lon, nul=nul, nam=nam, H=H, u=u, nho=float(np.clip((14-t)/12, 0, 1)), gia=float(np.clip((t-50)/25, 0, 1)))
    m.hd = _b(t, [.262, .288, .300, .302, .302, .302, .302, .300])*(1-.02*nul)*ct['dau_to']*ct['cao']**.4*_b(t, [1.03, 1.08, 1.15, 1.23, 1.28, 1.28, 1.26, 1.26]);      # đầu to kiểu hoạt hình
    m.hs = m.hd/.29; b = m.beo = float(ct['beo']); co = m.co_bap = float(ct['co_bap'])
    kw = _b(t, [1.42, 1.22, 1.06, .97, 1., 1.02, 1.05, 1.]); m.kw = kw; U = m.U = u*kw; f = 1+.20*max(b, 0)+.13*min(b, 0); m.f = f
    m.cam = H-m.hd; m.zs = m.cam-.074*u*(1-.25*m.nho); m.zh = H*_b(t, [.335, .385, .43, .46, .485, .485, .478, .472]); m.xh = (.0725+.0125*nul+.022*max(b, 0))*U; m.zg = m.zh*.53; m.zc = .080*u*(1+.3*m.nho)
    m.xs = U*(.150+.012*nam-.015*nul+.020*co*lon+.035*max(b, 0)); tay = H*_b(t, [.118, .130, .140, .146, .150, .150, .150, .150]); m.xk = m.xs+tay; m.xt = m.xk+tay*.93; m.ys = .012*u; m.hk = m.hd/.302*_b(t, [.62, .74, .84, .93, 1., 1., 1., 1.])*(1-.07*nul)*(1+.05*max(b, 0))
    m.fk = u*_b(t, [1.22, 1.15, 1.1, 1.06, 1., 1., 1., 1.])*(1-.06*nul)      # bàn chân
    m.zw = m.zh+(m.zs-m.zh)*.42; m.zn = m.zs-.105*u; m.ho = [m.zh+.045*u, m.zh+(m.zs-m.zh)*.34, m.zh+(m.zs-m.zh)*.62, m.zs+.018*u, m.cam+.004*m.hs]; m.zd = m.cam-.003*u
    m.r_co = U*((.0425-.0065*nul+.005*nam+.006*co*lon+.007*max(b, 0))*1.08+.007); m.tam = A((0, -.004*u, m.cam+m.hd/2))      # tâm đầu
    return m

def ngoai_co(m, p):
    """Khoảng cách ra ngoài ống cổ (âm là trong ống). Chỉ da trong ống mới xoay theo đầu, cơ vai đứng yên cùng áo."""
    return np.hypot(p[:, 0], p[:, 1]-.010*m.u)-m.r_co

def noi_co(m, y):
    """Độ cao đường nối da đầu với da thân theo y: giấu dưới cằm, hạ xuống ở phía trước để không cắt vào cằm."""
    return m.zd-1.3*np.maximum(-.053*m.u-y, 0)

def khop_goc(m):
    k = dict(zip(('hong', 'lung', 'nguc', 'co', 'dau'), [(0, y*m.u, z) for y, z in zip((.004, .010, .012, .010, .006), m.ho)])); h = m.hk
    for b, s in BEN:
        x = m.xt; k.update({f'vai_{b}': (s*m.xs, m.ys, m.zs), f'khuyu_{b}': (s*m.xk, m.ys, m.zs), f'co_tay_{b}': (s*x, m.ys, m.zs), f'ban_tay_{b}': (s*(x+.045*h), m.ys, m.zs)})
        for t, ds in ngon_tay(m).items():
            k[f'ngon_{t}_{b}_1'], k[f'ngon_{t}_{b}_2'] = [(s*q[0], q[1], q[2]) for q in ds[0][:2]]
        k.update({f'hang_{b}': (s*m.xh, .006*m.u, m.zh), f'goi_{b}': (s*m.xh, 0, m.zg), f'co_chan_{b}': (s*m.xh, .012*m.u, m.zc), f'mui_chan_{b}': (s*m.xh, -.098*m.fk, .026*m.fk)})
    return {t: tuple(float(q) for q in p) for t, p in k.items()}

CHA = {'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co'}
for _b_ in 'TP':
    for _a, _c in (('vai', 'nguc'), ('khuyu', 'vai'), ('co_tay', 'khuyu'), ('ban_tay', 'co_tay'), ('hang', 'hong'), ('goi', 'hang'), ('co_chan', 'goi'), ('mui_chan', 'co_chan')): CHA[f'{_a}_{_b_}'] = _c if _c in ('nguc', 'hong') else f'{_c}_{_b_}'
    for _n in NGON: CHA[f'{_n}_{_b_}_1'], CHA[f'{_n}_{_b_}_2'] = f'ban_tay_{_b_}', f'{_n}_{_b_}_1'

def ngon_tay(m):
    """{ngón: ([gốc, đốt giữa, đầu], bán kính)} của tay trái."""
    h, x, y, z = m.hk, m.xt, m.ys, m.zs; map_ = 1+.10*max(m.beo, 0)+.12*m.nho; q = lambda a, b, c: A((x+a*h, y+b*h, z+c*h)); r = {}
    for t, b, dai, xoe, x0 in (('tro', -.0315, .066, -.10, .088), ('giua', -.0105, .073, -.02, .092), ('nhan', .0105, .067, .05, .089), ('ut', .0305, .053, .14, .083)): r[t] = [q(x0, b, 0), q(x0+dai*.48, b+dai*.48*xoe, -.001), q(x0+dai, b+dai*xoe, -.004)], .0104*h*map_*(.88 if t == 'ut' else 1)
    r['cai'] = [q(.034, -.030, -.004), q(.064, -.060, -.009), q(.092, -.076, -.012)], .0122*h*map_; return r

# ───────── thân ─────────
def truc(p, a, b, ds):
    """Ống dọc a -> b, bán kính nội suy theo ds = [(phần dài, bán kính)]."""
    a, b = A(a, float), A(b, float); d = b-a; t = np.clip((p-a)@d/(d@d), 0, 1); k = A(ds, float); s = np.linspace(0, 1, 60); r = np.interp(s, k[:, 0], k[:, 1]); r = np.convolve(np.pad(r, 4, 'edge'), np.ones(9)/9, 'valid'); return np.linalg.norm(p-a-t[:, None]*d, axis=1)-np.interp(t, s, r)

def than(m, p0, rong_=0.):
    """Trường khoảng cách của thân (cổ, mình, tay tới cổ tay, chân tới cổ chân)."""
    p = doi(p0); u, U, f, nu, na, b = m.u, m.U, m.f, m.nul, m.nam, m.beo; bu = max(b, 0); ct = m.co_bap*m.lon; x, y, z = p.T
    zz = [m.zh-.075*u, m.zh-.01*u, m.zw, m.zn, m.zs-.005*u, m.zs+.03*u, m.zs+.055*u]
    rx = A([.094+.016*nu, .116+.021*nu, .110-.014*nu+.004*na-.004*ct+.035*bu, .128+.012*na-.010*nu+.016*ct+.018*bu, .112+.012*na-.008*nu+.012*ct, .070+.01*ct, .045])*U*f
    ry = A([.082, .094+.008*nu, .078-.004*nu+.035*bu, .088+.007*na+.008*ct+.018*bu, .066+.006*ct, .050, .042])*U*f; cy = A([.012, .012, .002-.022*bu, .004, .014, .014, .012])*u
    s = np.linspace(zz[0], zz[-1], 80); em = lambda q: np.convolve(np.pad(np.interp(s, zz, q), 5, 'edge'), np.hanning(13)[1:-1]/np.hanning(13)[1:-1].sum(), 'valid'); Z = np.clip(z, zz[0], zz[-1]); X, Y, C = (np.interp(Z, s, em(q)) for q in (rx, ry, cy))
    k = np.sqrt((x/X)**2+((y-C)/Y)**2+1e-9); d = np.hypot(np.maximum((k-1)*np.minimum(X, Y), 0), z-Z)+np.minimum((k-1)*np.minimum(X, Y), 0)
    if nu: d = smin(.035*u, d, ell(p, (.047*U, -.056*U, m.zn+.012*u), (.050*U, .046*U, .046*U)))
    if bu > .15 or m.nho > .5: q = max(bu, .45*m.nho); d = smin(.06*u, d, ell(p, (0, -.030*U, m.zw-.02*u), (.105*U*f, (.066+.048*q)*U*f, .10*u*(1+.2*q))))
    rt = U*(1+.16*max(b, 0)+.10*min(b, 0))*(1-.14*nu)*(1-.05*(1-m.lon))*(1+.05*na); cb = 1+.22*ct
    tay = truc(p, (m.xs-.02*u, m.ys, m.zs), (m.xk, m.ys, m.zs), [(0, .050*rt*cb), (.35, .043*rt*cb), (.6, .040*rt*cb), (1, .0335*rt)]); tay = np.minimum(tay, truc(p, (m.xk, m.ys, m.zs), (m.xt+.02*u, m.ys, m.zs), [(0, .0335*rt), (.28, .036*rt*cb), (.8, .0255*rt), (1, .0235*rt)]))
    d = smin(.045*u, d, tay, cap(p, (.028*u, m.ys, m.zs+.052*u), (m.xs-.012*u, m.ys, m.zs+.012*u), .026*U, .036*rt*cb))
    rc = U*(.0425-.0065*nu+.005*na+.006*ct+.007*bu); d = smin(.028*u, d, cap(p, (0, .016*u, m.zs+.01*u), (0, .008*u, m.cam+.05*m.hs), rc*1.08, rc))
    rl = U*(1+.17*max(b, 0)+.12*min(b, 0)); chan = np.minimum(truc(p, (m.xh, .008*u, m.zh-.01*u), (m.xh, 0, m.zg), [(0, (.0705+.0115*nu)*rl), (.4, (.066+.005*nu)*rl*(1+.06*ct)), (.8, .054*rl), (1, .0495*rl)]), truc(p, (m.xh, 0, m.zg), (m.xh, .012*u, m.zc-.02*u), [(0, .0495*rl), (.28, .051*rl*(1+.08*ct)), (.8, .035*rl), (1, .034*rl)]))
    chan = np.maximum(chan, (.0025*u-x)*buoc(m.zh-.06*u, m.zh-.10*u, z)); return smin(.030*u, d, chan)-rong_

def ban_tay(m, p):
    h = m.hk; x, y, z = m.xt, m.ys, m.zs; o = lambda a, b, c: (x+a*h, y+b*h, z+c*h); k = 1+.15*m.nho; q = doi(p)
    return smin(.018*h, than(m, p), ell(q, o(.052, 0, -.001), (.052*h, .0405*h, .0175*h*k)), ell(q, o(.076, .001, 0), (.030*h, .042*h, .0150*h*k)), cap(q, o(.022, -.018, -.006), o(.052, -.047, -.009), .0165*h*k, .0125*h*k))

# ───────── trọng số khớp theo chỗ đứng ─────────
TEN_KHOP = ['hong', 'lung', 'nguc', 'co', 'dau']+[f'{a}_{b}' for b in 'TP' for a in ('vai', 'khuyu', 'co_tay', 'ban_tay', 'hang', 'goi', 'co_chan', 'mui_chan')]
CS = {t: i for i, t in enumerate(TEN_KHOP)}

def trong_so(m, p, xoe=.022, tay=True, vay=0., co=1.):
    """Ma trận (n, khớp). xoe: bề rộng chỗ hai chân nối vào nhau (vạt áo, váy thì rộng hơn). vay: 0..1, váy theo đầu gối ít dần. co: áo theo cổ ít hơn da để khỏi xoắn khi quay đầu."""
    u = m.u; x, y, z = p.T; ax = abs(x); W = np.zeros((len(p), len(TEN_KHOP))); tr = x >= 0
    T = [buoc(m.ho[1]-.055*u, m.ho[1]+.055*u, z), buoc(m.ho[2]-.055*u, m.ho[2]+.055*u, z), co*buoc(m.zs-.004*u, m.zs+.036*u, z-.30*y), buoc(-.036*u, -.004*u, z-noi_co(m, y))]; trong_ = buoc(.020*m.U, 0, ngoai_co(m, p)); T[2], T[3] = T[2]*trong_, T[3]*trong_; than_ = [1-T[0], T[0]*(1-T[1]), T[1]*(1-T[2]), T[2]*(1-T[3]), T[3]]
    a = np.zeros(len(p))
    if tay: a = buoc(m.xs-.055*u, m.xs+.045*u, ax); g = buoc(m.zs-.150*u, m.zs-.045*u, z); g = g+(1-g)*buoc(m.xs+.005*u, m.xs+.055*u, ax); a = a*g*buoc(m.zs-.30*u, m.zs-.17*u, z)*(1-buoc(m.zs+.05*u, m.zs+.085*u, z)*(ax < m.xs*.7))
    l = buoc(m.zh+.055*u, m.zh-.075*u, z+.35*np.clip(y, -.1, .1)*(1-vay))*(1-a); 
    for i in range(5): W[:, i] = than_[i]*(1-a)*(1-l)
    k, c, h = buoc(m.xk-.045*u, m.xk+.045*u, ax), buoc(m.xt-.028*u, m.xt+.018*u, ax), buoc(m.xt+.02*m.hk, m.xt+.06*m.hk, ax)
    for i, w in enumerate((a*(1-k), a*k*(1-c), a*k*c*(1-h), a*k*c*h)):
        for b in 'TP': W[:, CS[TEN_KHOP[5+i]]+(8 if b == 'P' else 0)] = w*(tr == (b == 'T'))
    xo = xoe*u if vay else .001*u+(xoe*u)*buoc(m.zh-.16*u, m.zh-.05*u, z); s = buoc(-1, 1, x/xo); k = buoc(m.zg+.055*u, m.zg-.055*u, z)*(1-.25*vay); c = buoc(m.zc+.03*u, m.zc-.012*u, z)*(1-vay); q = buoc(-.080*m.fk, -.116*m.fk, y)*(1-vay)
    for b, sw in (('T', s), ('P', 1-s)):
        i = CS['hang_'+b]
        for j, w in enumerate((1-k, k*(1-c), k*c*(1-q), k*c*q)): W[:, i+j] = l*sw*w
    return W

def ts_dict(W, ten):
    """Giữ 4 khớp nặng nhất mỗi đỉnh, tổng 1."""
    if W.shape[1] > 4: n = np.sort(W, 1)[:, -4][:, None]; W = np.where(W >= np.maximum(n, 1e-9), W, 0)
    W = np.where(W < .004, 0, W); W = W/W.sum(1, keepdims=True); return {t: W[:, i].astype('f4') for i, t in enumerate(ten) if W[:, i].any()}

# ───────── đầu và mặt (đơn vị đầu chuẩn cao .29, gốc ở tâm đầu) ─────────
def so_mat(m):
    ct, n, nu, na, g = m.ct, m.nho, m.nul, m.nam, m.gia; b = m.beo; F = NS(); dm = ct['dang_mat']; F.dm = dm
    F.w = {'tron': 1.05, 'trai_xoan': .98, 'vuong': 1.05, 'dai': .95, 'trai_tim': 1.02}.get(dm, 1.)+.05*max(b, 0)+.05*n-.02*nu
    F.r = (.0398+.0028*n+.0016*nu)*ct['mat_to']; F.xe = (.0425+.0030*n)*(1+.10*(ct['mat_xa'])); F.xe = max(F.xe, F.r*1.17); F.ze = .004-.022*n
    F.Eu, F.El, F.Ea = {'tron': (40, 32, 52), 'hanh_nhan': (34, 27, 56), 'mot_mi': (29, 25, 55), 'cup': (33, 30, 53), 'hiep': (23, 21, 55), 'xech': (33, 26, 56)}[ct['mat_dang']]; F.Eu += 3*n+2*nu-5*g; F.El += 2*n
    F.ng = {'cup': -.10, 'xech': .16, 'hanh_nhan': .07, 'mot_mi': .08, 'tron': .02, 'hiep': .02}[ct['mat_dang']]-.05*g
    F.zm = -.0735-.007*n+.002*na; F.W = (.0295-.002*n-.001*nu)*ct['mieng_rong']; F.md = ct['moi_day']*(1.15 if nu else .85 if na else .95); F.zn = -.030-.010*n; return F

def dau_goc(m, F, q0, tai=True):
    """Trường khoảng cách của đầu, đơn vị đầu chuẩn."""
    q = doi(q0); n, nu, na, b = m.nho, m.nul, m.nam, m.beo; bu = max(b, 0); w = F.w; dm = F.dm; ma = m.ct['ma_phinh']+.25*bu
    cx, cz, cr = {'vuong': (.026, -.104, .036), 'trai_tim': (.0, -.112, .026), 'dai': (.006, -.115, .032)}.get(dm, (.004, -.109, .032)); cz += .006*n-.004*na
    ds = [ell(q, (0, .016, .036), (.099*(.5+.5*w), .117, .108)), ell(q, (0, -.020, -.040+.004*n), (.0775*w*(1-.05*(dm == 'trai_tim')), .087, .085)), ell(q, (cx, -.064+.006*n, cz), (cr*(1+.15*na), .034, .030)), ell(q, (.045*w, -.056, -.050), (.034+.007*ma, .037+.007*ma, .034+.007*ma))]
    if na > .5 or dm == 'vuong': e = 1. if dm == 'vuong' else 0.; ds.append(ell(q, ((.041+.008*e)*w, -.014, -.084), (.025+.004*e, .044, .029)))
    if bu > .3: ds.append(ell(q, (0, -.026, -.116), (.056, .052, .016+.022*bu)))
    d = smin(.045, *ds); k, to = m.ct['mui'], m.ct['mui_to']*(1-.14*n)*(1+.06*na-.05*nu+.08*m.gia); zn = F.zn
    ng, yb = {'nho': (.0100, .000), 'tron': (.0140, .002), 'cao': (.0112, .004), 'to': (.0150, .003), 'hech': (.0105, .002), 'khoam': (.0125, .006)}[k]; y0 = -.1000-.003*n
    dn = [ell(q, (0, y0-.011*to-yb, zn+(.004 if k == 'hech' else -.002*(k == 'khoam'))), (ng*to, .0125*to, .0100*to)), ell(q, (.0088*to*(1.25 if k == 'to' else 1), y0-.004, zn-.0025), (.0068*to, .0095*to, .0066*to))]
    if n < .75: dn.append(cap(q, (0, y0+.004, zn+.040), (0, y0-.005*to-yb*.8, zn+.008), .0062, .0085*to))
    else: dn.append(cap(q, (0, y0+.006, zn+.028), (0, y0-.003, zn+.006), .006, .008*to))
    d = smin(.012, d, smin(.010, *dn))
    if na: d = smin(.016, d, cap(q, (.012, -.090, F.ze+.040), (.056, -.074, F.ze+.040), .0075, .006))
    if tai:
        T = m.ct['tai_to']; c = A((.098*(.5+.5*w)+.002, .016, F.ze-.012)); e = q-c; e = np.stack([e[:, 0]*cos(.42)-e[:, 1]*sin(.42), e[:, 0]*sin(.42)+e[:, 1]*cos(.42), e[:, 2]], 1)
        te = np.maximum(smin(.008, ell(e, (.006, .008, .005), (.0095*T, .0195*T, .0265*T)), ell(e, (.003, .001, -.017*T), (.0075*T, .0105*T, .0125*T))), -ell(e, (.0150*T, .004, .006), (.0085*T, .0115*T, .0165*T))); d = smin(.013, d, te, ell(q, (c[0]-.013, .010, c[2]), (.012, .017*T, .021*T)))      # lấp kẽ giữa tai và má
    return d

def dau(m, F, p):
    """Đầu nối liền cổ, toạ độ thật."""
    return smin(.020*m.u, dau_goc(m, F, (p-m.tam)/m.hs)*m.hs, than(m, p))

def mat_truoc(f, x, z, y0=-.17, y1=.03, n=81):
    """y của mặt trước tại (x, z)."""
    x, z = np.broadcast_arrays(A(x, float), A(z, float)); s = x.shape; Y = np.linspace(y0, y1, n); P = np.stack([np.repeat(x.ravel(), n), np.tile(Y, x.size), np.repeat(z.ravel(), n)], 1); h = f(P).reshape(-1, n); i = np.clip((h < 0).argmax(1), 1, n-1); r = np.arange(len(h)); a, b = h[r, i-1], h[r, i]
    return np.where((h < 0).any(1), Y[i-1]+(Y[1]-Y[0])*np.clip(a/np.where(a == b, 1, a-b), 0, 1), y1).reshape(s)

def bang(m, n, kin=True, doi_=False):
    """Tam giác của m vòng, mỗi vòng n đỉnh."""
    k = n if kin else n-1; i, j = np.meshgrid(np.arange(m-1), np.arange(k), indexing='ij'); a = i*n+j; b = i*n+(j+1) % n; t = np.concatenate([np.stack([a, b, b+n], -1).reshape(-1, 3), np.stack([a, b+n, a+n], -1).reshape(-1, 3)]); return t[:, ::-1] if doi_ else t

def ong_theo(P, R, n=6, bep=1., len_=None):
    """Ống theo dãy điểm P (k,3), bán kính R, dẹt theo phương trước sau (bep). Số đỉnh không đổi nên dùng được cho khoá hình."""
    T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]; tr = np.broadcast_to(A((0, -1., 0)) if len_ is None else len_, P.shape); u = np.cross(T, tr); u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]; w = np.cross(u, T)
    a = 2*pi*np.arange(n)/n; return (P[:, None]+np.broadcast_to(R, len(P))[:, None, None]*(np.cos(a)[None, :, None]*u[:, None]+bep*np.sin(a)[None, :, None]*w[:, None])).reshape(-1, 3)

KHOA = ('ham', 'cuoi', 'buon', 'tron', 'nham', 'nham_giua', 'may_len', 'may_xuong', 'mi_len', 'mi_xuong', 'mi_buon', 'mi_cuoi')
LAI = dict(ham=('a', dict(a='ham')), cuoi=('max(a,0)', dict(a='cuoi')), buon=('min(max(b,0)+max(-a,0),1)', dict(a='cuoi', b='buon')), tron=('a', dict(a='tron')), nham=('a', dict(a='nham_mat')), nham_giua=('4*a*(1-a)', dict(a='nham_mat')), may_len=('max(a,0)', dict(a='may')), may_xuong=('max(-a,0)', dict(a='may')),
           mi_len=('max(a,0)*(1-b)', dict(a='may', b='nham_mat')), mi_xuong=('max(-a,0)*(1-b)', dict(a='may', b='nham_mat')), mi_buon=('min(max(b,0)+max(-a,0),1)*(1-c)', dict(a='cuoi', b='buon', c='nham_mat')), mi_cuoi=('max(a-.3,0)*(1-b)', dict(a='cuoi', b='nham_mat')))

def dung_mat(m, F, mau, che_toc=None):
    """Các mảnh của khuôn mặt, đơn vị đầu chuẩn: [(Mieng, hàm nét -> đỉnh, có lấy pháp tuyến theo trường không)]."""
    ct = m.ct; f = lambda q: dau_goc(m, F, q); fk = lambda q: dau_goc(m, F, q, False); da = A(mau['da']); ra = []
    zl = lambda x: F.zm+.0030*np.clip(abs(x)/F.W, 0, 1.3)**2; J = .034*(1-.05*m.nho); W = F.W; RX, RU, RD = W+.021, .0205, .0265      # vùng miệng
    mt = lambda x, z: mat_truoc(fk, x, z)
    def net(q, k):
        """Độ dời của da mặt cho từng nét, là hàm trơn của chỗ đứng."""
        x, y, z = q.T; ax, sg = abs(x), np.sign(x); v = z-zl(x); d = np.zeros_like(q); tr = buoc(.015, -.045, y)
        if k == 'ham': w = buoc(.035, -.050, y)*buoc(.011, -.023, v)*buoc(-.165, -.120, z)*(1-buoc(-.118, -.148, z)*buoc(-.078, -.048, y)); d[:, 2] = -J*w; d[:, 1] = .30*J*w
        elif k in ('cuoi', 'buon', 'tron'):
            g = np.exp(-(v/.030)**2)*tr
            if k == 'cuoi': e = buoc(.15*W, 1.05*W, ax)*buoc(W+.050, W+.004, ax); d[:, 2] = g*(.0125*e-.0015); d[:, 0] = sg*g*.0095*buoc(0, W, ax)*buoc(W+.050, W+.004, ax); c = np.exp(-((ax-.048)/.024)**2-((z+.040)/.020)**2)*tr; d[:, 2] += .0045*c; d[:, 1] -= .0035*c
            elif k == 'buon': e = buoc(.15*W, 1.05*W, ax)*buoc(W+.045, W+.004, ax); d[:, 2] = g*(-.0125*e+.0030*(1-e)); d[:, 0] = -sg*g*.002*e
            else: gg = g*buoc(W+.045, W, ax); d[:, 0] = -x*.44*gg; d[:, 1] = -.0085*gg*buoc(W*1.2, 0, ax)
        return d
    def dich(q, ds, phu=None):
        """Dời theo các nét rồi áp lại vào mặt cong (giữ độ nhô cũ)."""
        q1 = q.copy()
        for k, a in ds.items(): q1 = q1+a*(phu(k) if phu else net(q, k))
        if any(ds.get(k) for k in ('cuoi', 'buon', 'tron')):
            g = (q[:, 1] < -.03) & (abs(q1-q).max(1) > 1e-5)
            if g.any() and not ds.get('ham'): q1[g, 1] += np.clip(mt(q1[g, 0], q1[g, 2])-mt(q[g, 0], q[g, 2]), -.02, .02)*buoc(-.040, -.075, q[g, 1])      # bên má mặt da gần song song hướng nhìn: tắt dần, khỏi gãy nếp
        return q1
    nm = lambda c: {k: c[k] for k in ('ham', 'cuoi', 'buon', 'tron') if c.get(k)}

    # da đầu: lưới mịn phía trước, thưa phía sau; khoét chỗ mắt và miệng
    lo, hi = A((-.140, -.155, -.24)), A((.140, .155, .160)); h = .0076; Y = np.r_[np.arange(lo[1], -.045, h), np.arange(-.045, .046, .0088), np.arange(.053, hi[1]+.012, .0135)]; X = np.r_[np.arange(0, .066, .0074), np.arange(.0735, .145, .0074)]; X = np.r_[-X[:0:-1], X]; Z = np.r_[np.arange(lo[2], -.070, .0105), np.arange(-.068, .030, .0074), np.arange(.038, hi[2]+.012, .0115)]
    ft = lambda q: dau(m, F, q*m.hs+m.tam)/m.hs
    v, t = khoi(ft, lo, hi, h, 2, (X, Y, Z)); v, t, a = che(v, t, v[:, 2]-(noi_co(m, v[:, 1]*m.hs+m.tam[1])-.002*m.u-m.tam[2])/m.hs); t = t[~a]
    oc = lambda q, s: np.where(q[:, 1] < -.02, np.hypot((s*q[:, 0]-F.xe)/np.where(s*q[:, 0] > F.xe, F.r*1.50, F.r*1.06), (q[:, 2]-F.ze)/np.where(q[:, 2] > F.ze, F.r*1.42, F.r*1.38))-.94, 9)
    om = lambda q: np.where(q[:, 1] < -.02, np.hypot(q[:, 0]/RX, (q[:, 2]-zl(q[:, 0]))/np.where(q[:, 2] > zl(q[:, 0]), RU, RD))-.94, 9)
    for o in (lambda q: oc(q, 1), lambda q: oc(q, -1), om): v, t, a = che(v, t, o(v)); t = t[~a]
    vai_ = (dau_goc(m, F, v)*m.hs > .010*m.u) & (ngoai_co(m, v*m.hs+m.tam) > 0); t = t[~vai_[t].any(1)]
    if che_toc: v, t = gon(v, t); t = t[~(che_toc(v) < -.0075)[t].all(1)]
    v, t = gon(v, t)
    def to_da(q):
        x, y, z = q.T; ax = abs(x); c = np.tile(da, (len(q), 1)); hong = mau['hong']
        c = pha(c, hong, min(1., ct['ma_hong']*.95+.10)*np.exp(-((ax-.053)/.024)**2-((z-F.ze+.046)/.019)**2)*(y < -.02)); c = pha(c, hong, .28*np.exp(-(x/.014)**2-((z-F.zn)/.010)**2)*(y < -.100)); c = pha(c, hong, .35*buoc(.097, .106, ax)*(abs(z-F.ze) < .05)*(y > -.01))
        if ct['rau'] == 'lun_phun': c = pha(c, lai_mau(mau['da'], mau['toc'], .5), .55*buoc(-.040, -.062, z+.55*np.clip(y+.05, 0, .06))*buoc(.03, -.01, y)*(z > -.135)*buoc(.9, 1.15, np.hypot(x/(W+.006), (z-F.zm)/.014)))
        return c
    ra.append((Mieng(v, t, 0, to_da(v)), lambda c: dich(v, nm(c)), 1))

    # mí mắt
    N = 40; th = 2*pi*np.arange(N)/N; r = F.r; ye = float(mt(F.xe, F.ze))+r*.84; F.ye = ye; C = A((F.xe, ye, F.ze)); ca, sa = np.cos(th), np.sin(th); tr_ = sa > 0
    moc = [0, .03, .12, .24, .38, .55, .76, 1.0]
    def mi(Eu, El, ng, tr=0., duoi=None):
        """Đỉnh mí mắt bên trái. Eu, El: độ mở trên, dưới (độ); ng: nghiêng khoé; tr: mí trên thấp dần về phía mũi (+) hay phía ngoài (-)."""
        az = F.Ea*ca; e = np.where(tr_, Eu*np.abs(sa)**.80*(1-tr*np.where(ca < 0, -ca, -.35*ca)), -El*np.abs(sa)**.85)+ng*az
        ex, ez = r*1.03*np.sin(np.radians(az)), r*1.03*np.sin(np.radians(e)); ox, oz = np.where(ca > 0, r*1.52, r*1.08)*ca, np.where(tr_, r*1.44, r*1.40)*sa; ds = []
        for j, q in enumerate(moc):
            x, z = ex+(ox-ex)*q, ez+(oz-ez)*q; k = 1.012 if j == 0 else 1.10; ys = -np.sqrt(np.maximum((r*np.where(tr_ | (j < 1), k, 1.055))**2-x*x-z*z, (r*.30)**2)); yf = mt(F.xe+x, F.ze+z)-ye; s = 0 if j < 2 else buoc(.10, 1., q)
            y = np.where(j < 2, ys, np.minimum(ys*(1-s)+yf*s, np.where(s < .5, ys*.985+(yf-ys)*s*.9, 9)) if j < 7 else yf)
            if j >= 2 and True:
                R_ = r*np.where(tr_, 1.075, 1.05); q2 = np.hypot(x, z)/R_; cx_ = -R_*np.where(q2 < .8, np.sqrt(np.maximum(1-q2*q2, 0)), .6-1.3333*(q2-.8)); kh = r*np.where(tr_, .22, .62); a_, b_ = yf, cx_; hh = np.clip(.5+.5*(b_-a_)/kh, 0, 1); ym = b_*(1-hh)+a_*hh-kh*hh*(1-hh); y = ym*(1-buoc(.74, 1., q))+yf*buoc(.74, 1., q)+(np.where(tr_, .0016*np.maximum(sa, 0)*(1 if j == 3 else .3 if j == 4 else 0), 0)*(1. if ct['mat_dang'] != 'mot_mi' else .15))
            if j >= 2: h2 = np.where(tr_, r*1.075, r*1.045)**2-x*x-z*z; y = np.where(h2 > 0, np.minimum(y, -np.sqrt(np.maximum(h2, 0))), y)
            if j in (3, 4): y = y+np.where(tr_, .0016*sa*(1 if j == 3 else .3), 0)*(1. if ct['mat_dang'] != 'mot_mi' else .15)
            ds.append(np.stack([x, y, z], 1))
        return np.concatenate(ds)+C
    E0 = (F.Eu, F.El, F.ng); dong = (-F.El*.45, F.El*.45, F.ng*.5); nua = lambda a, b: tuple((x+y)/2 for x, y in zip(a, b))
    def net_mi(c):
        g = mi(*E0); d = np.zeros_like(g); them = lambda k, *a: c.get(k) and d.__iadd__((mi(*a)-g)*c[k])
        if c.get('nham') or c.get('nham_giua'): kin = mi(*dong); d += (kin-g)*c.get('nham', 0); d += (mi(*nua(E0, dong))-(g+kin)/2)*c.get('nham_giua', 0)
        them('mi_len', F.Eu+10, F.El+5, F.ng); them('mi_xuong', F.Eu-9, F.El-5, F.ng, .55); them('mi_buon', F.Eu-5, F.El-2, F.ng-.05, -.42); them('mi_cuoi', F.Eu-3, F.El-17, F.ng); return g+d
    tm = bang(len(moc), N); lat = lambda q: q*A((-1., 1, 1)); g = mi(*E0); bong_ = mau['bong_mat']; cm = to_da(g); s_ = np.tile(np.maximum(sa, 0), len(moc)); qj = np.repeat(moc, N)
    cm = pha(cm, bong_, np.clip(s_*1.5, 0, 1)*(qj > .02)*(qj < .5)*np.interp(qj, [0, .1, .24, .5], [.9, .9, .75, 0])*(.95 if ct['trang_diem'] else .38)); cm = pha(cm, lai_mau(mau['da'], mau['hong'], .6), (qj < .02)*1.)
    for sg in (1, -1):
        w = (lambda q: q) if sg > 0 else lat; tt_ = tm if sg > 0 else tm[:, ::-1]
        if np.cross(w(g)[tt_[60*0+N*4, 1]]-w(g)[tt_[N*4, 0]], w(g)[tt_[N*4, 2]]-w(g)[tt_[N*4, 0]])[1] > 0: tt_ = tt_[:, ::-1]
        ra.append((Mieng(w(g), tt_, 0, cm), lambda c, w=w: w(net_mi(c)), 1))
        # viền mi: nét đậm chạy theo mép mí trên, nữ và em bé dày hơn, có đuôi vểnh
        iv = np.r_[np.flatnonzero(tr_ | (np.arange(N) == 0))]; iv = np.r_[iv, [N//2]] if N//2 not in iv else iv; kv = np.linspace(0, 1, len(iv)); day = (.0011+.0011*m.nu+.0003*m.nho)*(1+.4*ct['trang_diem'])*np.interp(kv, [0, .10, .35, .8, 1], [.5, 1.25, 1.1, .75, .25])
        def vien(c, w=w, iv=iv, day=day):
            P = net_mi(c)[N+iv].copy(); P = np.concatenate([P[:1]+(P[:1]-P[2:3])*(.75 if m.nu else .25)+A((0, .001, .0035 if m.nu else .0008)), P]); P[:, 1] -= .0006; return w(ong_theo(P, np.r_[.0002, day], 6, 1.3))
        q = vien({}); tv = bang(len(iv)+1, 6); ra.append((Mieng(q, tv if sg > 0 else tv[:, ::-1], 1), vien, 0))
        if m.nu or m.nho > .5:      # hàng mi cong
            ii = np.linspace(1, len(iv)*.62, 6).astype(int) if m.nu else np.array([1, 3])
            def lmi(c, w=w, iv=iv, ii=ii):
                P = net_mi(c)[N+iv]; D = []
                for i in ii: d = P[i]-C; d = d/np.linalg.norm(d); o = A((.45*d[0]/abs(d[0]+1e-9)*abs(ca[iv[i]]), -.75, .42+.3*sa[iv[i]])); L = r*(.20 if m.nu else .13)*(1+.35*abs(ca[iv[i]])); D.append(ong_theo(A([P[i], P[i]+L*.5*o, P[i]+L*(o+A((.15*np.sign(o[0]), .15, .45)))]), A([.0011, .0008, .0001]), 4))
                return w(np.concatenate(D))
            q = lmi({}); tv = bang(3, 4); tv = np.concatenate([tv+12*i for i in range(len(ii))]); ra.append((Mieng(q, tv if sg > 0 else tv[:, ::-1], 1), lmi, 0))
        # lông mày
        kieu = ct['may_kieu']; dd = ct['may_day']*(.78 if m.nul else 1.15 if m.nam else .85); K = 13; kk = np.linspace(0, 1, K); cong = {'cong': .0070, 'ngang': .0030, 'xech': .0055, 'dam': .0055, 'manh': .0095}[kieu]; dd *= {'dam': 1.45, 'manh': .60}.get(kieu, 1.); dxm = {'xech': .009, 'ngang': .001}.get(kieu, .002)
        def may(c, w=w):
            x = F.xe-r*.72+r*2.02*kk; z = F.ze+r*1.52+cong*np.sin(pi*np.clip(kk*1.05, 0, 1)**1.25)+dxm*(kk-.4)-.004*kk**3+.0042*(1-kk)**2; L, X_, B_ = c.get('may_len', 0), c.get('may_xuong', 0), max(c.get('buon', 0), 0)
            z = z+L*(.0125+.002*np.sin(pi*kk))+X_*(-.0145*(1-kk)**1.1+.0035*kk)+B_*(.0115*(1-kk)**1.3-.0045*kk); x = x-X_*.0045*(1-kk)-B_*.002*(1-kk); y = mt(x, z)-.0012
            return w(ong_theo(np.stack([x, y, z], 1), .0050*dd*np.interp(kk, [0, .12, .5, 1], [.55, 1, .9, .18]), 8, .52))
        q = may({}); tv = bang(K, 8); ra.append((Mieng(q, tv if sg > 0 else tv[:, ::-1], 2), may, 0))

    # miệng: từ họng ra môi, tới da quanh miệng, một tấm liền
    NM = 44; th = 2*pi*np.arange(NM)/NM; cu, su = np.cos(th), np.sin(th); tren = su >= 0; ho = (1-np.abs(cu)**2.6); mu, md = .0068*F.md, .0088*F.md; cung_ = 1-.22*np.exp(-(cu/.10)**2)+.12*np.exp(-((np.abs(cu)-.24)/.13)**2)
    X0 = W*cu; Z0 = zl(X0); cao_ = np.where(tren, mu*ho**.75*cung_, -md*ho**.8); nh = np.where(tren, .0036, .0046)*F.md*ho; vong, dlt, lop = [], [], []
    def them_v(x, y, z, sau, k): vong.append(np.stack(np.broadcast_arrays(x, y, z), 1)); dlt.append(sau); lop.append(k)
    y0 = mt(X0, Z0); them_v(X0*.10, y0+.052, Z0-.010+.002*su, .15, 'hong'); them_v(X0*.80, y0+.044, Z0+.004*su, .55, 'hong'); them_v(X0*1.02, y0+.022, Z0+.005*su, .95, 'hong'); them_v(X0*.99, y0+.0050, Z0+.0010*su, 1., 'trong')
    them_v(X0, y0-.0002-.35*nh, Z0+.0002*su, 1., 'moi'); them_v(X0*1.005, y0-nh, Z0+cao_*.42, 1., 'moi'); x, z = X0*1.03, Z0+cao_+.0006*su; them_v(x, mt(x, z)-.0006-.25*nh, z, .95, 'moi_ria')
    ox, oz = RX*cu, zl(RX*cu)+np.where(tren, RU, RD)*su
    for q in (.12, .34, .66, 1.): xx, zz = x+(ox-x)*q, z+(oz-z)*q; them_v(xx, mt(xx, zz)-.0002*(1-q), zz, np.interp(q, [0, .34, 1], [.93, .72, 0]), 'da')
    V = np.concatenate(vong); so = np.repeat(np.asarray(dlt), NM); uu = np.tile(np.clip(1-np.abs(cu)**2.2, 0, 1)**.55, len(vong)); tr2 = np.tile(tren, len(vong)); goc_ = np.stack([X0*1.0, y0, Z0], 1); G_ = np.tile(goc_, (len(vong), 1)); trong_ = np.repeat(A([k in ('hong', 'trong') for k in lop]), NM)
    ks = net(np.stack([np.sign(X0)*W, y0*0-.085, zl(W*np.ones(NM))], 1), 'ham')[:, 2]; ks = np.tile(ks, len(vong))
    def net_moi(k):
        n0 = net(V, k)
        if k != 'ham': return n0*np.where(trong_, .8, 1)[:, None] if k != 'tron' else np.where(trong_[:, None], net(G_, k)*A((1.1*0+1, 1, 1)), n0)+np.stack([0*so, 0*so, np.where(tr2, .0028, -.0028)*uu*so*0], 1)
        dz = np.where(tr2, ks*(1-uu)+.0050*uu, ks*(1-uu)-J*uu); d = np.stack([0*dz, np.where(tr2, 0, .30*J*uu), dz], 1); return d*so[:, None]+n0*(1-so[:, None])
    def mieng(c):
        q1 = V.copy(); ds = nm(c)
        for k, a in ds.items(): q1 = q1+a*net_moi(k)
        if ds and not ds.get('ham'):
            g = np.abs(q1-V).max(1) > 1e-5; dy = np.clip(mt(q1[g, 0], q1[g, 2])-mt(V[g, 0], V[g, 2]), -.02, .02); q1[g, 1] += dy
        return q1
    mmoi = A(mau['moi']); col = np.concatenate([np.tile({'hong': A((.13, .012, .016)), 'trong': mmoi*.42, 'moi': mmoi, 'moi_ria': da*.45+mmoi*.55, 'da': da}[k], (NM, 1)) for k in lop]); i = np.repeat(np.arange(len(lop)), NM) == 4; col[i] = col[i]*.62; cl = to_da(V); i = np.repeat(A([k == 'da' for k in lop]), NM); col[i] = cl[i]
    tb = bang(len(vong), NM); q = V[tb[NM*8]]; tb = tb[:, ::-1] if np.cross(q[1]-q[0], q[2]-q[0])[1] > 0 else tb; ra.append((Mieng(V, tb, 0, col), mieng, 2))

    ra += rau_mat(m, F, mau, net, mt)

    # răng, lưỡi
    a = np.linspace(-1, 1, 17); rx = W*.86*a; ry = mt(rx*1.0, zl(rx))+.0085+.012*np.abs(a)**3; zt = zl(rx)
    def rang(tr):
        rx_ = rx*(1 if tr else .62); ry_ = mt(rx_, zl(rx_))+.0112+.012*np.abs(a if tr else a*.62)**3; zt_ = zl(rx_); ds = [np.stack([rx_, ry_, zt_+(.0085 if tr else -.0105)], 1), np.stack([rx_, ry_-.0012, zt_+(-.0052 if tr else -.0022)], 1), np.stack([rx_, ry_+.0030, zt_+(-.0056 if tr else -.0018)], 1)]; R = np.concatenate(ds)
        def h(c): d = np.zeros_like(R); d[:, 2] = (.0015 if tr else -J*.93+.002)*c.get('ham', 0)+.004*c.get('cuoi', 0)*np.tile(a*a, 3); d[:, 1] = 0 if tr else .30*J*c.get('ham', 0); d[:, 0] = -R[:, 0]*.42*c.get('tron', 0)+R[:, 0]*.12*c.get('cuoi', 0); return R+d
        t = bang(3, 17, False); return (Mieng(R, t if not tr else t[:, ::-1], 3), h, 0)
    if m.tuoi > 1.5: ra.append(rang(True)); ra.append(rang(False))
    lv, lt = tien([(max(sin(q), 1e-6), cos(q)) for q in np.linspace(0, pi, 9)], 14, 'z'); lt = [x[::-1] for x in lt]; lv = lv*A((W*.62, .017, .0065))+A((0, float(mt(0, F.zm))+.030, F.zm-.010)); lv[:, 2] -= .003*np.exp(-(lv[:, 0]/.004)**2)
    ra.append((Mieng(lv, lt, 4), lambda c: lv+A((0, .25*J, -J*.80))*c.get('ham', 0), 0))

    # tàn nhang, nốt ruồi, nếp nhăn
    dia, dt = tien([(1e-6, 0), (1., 0)], 7, 'z'); dv, dt = dia[:, [0, 2, 1]], dt; ds = []
    def cham(x, z, r_, c_):
        f0 = lambda x, z: A((x, float(mt(x, z)), z)); p = f0(x, z); a_, b_ = f0(x+.003, z)-p, f0(x, z+.003)-p; a_ /= np.linalg.norm(a_); b_ -= a_*(a_@b_); b_ /= np.linalg.norm(b_); n_ = np.cross(a_, b_); n_ = n_ if n_[1] < 0 else -n_
        v_ = p+r_*(dv[:, :1]*a_+dv[:, 2:]*b_)+n_*.0007; t_ = A([q for f_ in dt for q in ((f_[0], f_[1], f_[2]), (f_[0], f_[2], f_[3]))]); ds.append(Mieng(v_, t_, 0, c_))
    if ct['tan_nhang']:
        rs = np.random.RandomState(5)
        for i in range(int(26*ct['tan_nhang'])): s = -1 if i % 2 else 1; cham(s*(.022+.044*rs.rand()), F.ze-r*1.30-.024*rs.rand(), rs.uniform(.0010, .0019), lai_mau(mau['da'], (.30, .09, .03), .34))
    if ct['not_ruoi']: cham(W*.95, F.zm-.016, .0021, (.05, .02, .015))
    if m.gia > .15:
        nep = lai_mau(mau['da'], (.25, .07, .04), .42*m.gia)
        def neph(P, r_): P = A(P); y = mt(P[:, 0], P[:, 1]); q = ong_theo(np.stack([P[:, 0], y+.0002, P[:, 1]], 1), r_*np.sin(pi*np.linspace(.04, .96, len(P))), 5, .7); t = bang(len(P), 5); ds.append(Mieng(q, t, 0, nep))
        uk = np.linspace(-1, 1, 11)
        for z, w_ in ((F.ze+r*2.45, .040), (F.ze+r*2.80, .032)): neph(np.stack([w_*uk, z+.002*np.cos(uk*3)], 1), .0010)
        for s in (1, -1):
            for e in (-.35, 0, .35): uk = np.linspace(0, 1, 5); neph(np.stack([s*(F.xe+r*1.10+.009*uk), F.ze-.002+.012*e*uk+.004*e], 1), .0009)
            uk = np.linspace(0, 1, 9); neph(np.stack([s*(.0215+.0165*np.sin(uk*1.35)), F.zn-.002-.034*uk], 1), .0010)
            pass
    if ds: M = gop(ds); ra.append((M, lambda c, v=M.v: dich(v, nm(c)), 0))
    return ra, net, mt

def tao_mat(m, F, mau, cot, T, che_toc=None):
    """Dựng mặt thành lưới có khoá hình, cộng hai mắt. Trả (gốc mat, [vật])."""
    g = vat_the(T('mat'), None, cot); g.empty_display_size = .1
    for k, (x, a, b) in NUT.items(): g[k] = float(m.ct.get('net_mat', {}).get(k, x)); g.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b)
    ds, net, mt = dung_mat(m, F, mau, che_toc); M = gop([d[0] for d in ds]); that = lambda q: q*m.hs+m.tam; ft = lambda q: dau(m, F, q*m.hs+m.tam)/m.hs
    N = phap(M.v, M.t); n = 0; e = .0012
    for d, _, k in ds:
        i = np.arange(n, n+len(d.v)); n += len(d.v)
        if k:      # pháp tuyến theo trường: chỗ nối các tấm da không thấy vết
            q = M.v[i]; G = np.stack([ft(q+x)-ft(q-x) for x in np.eye(3)*e], 1); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]
            if k == 1 and len(d.v) > 400: w = np.ones(len(q))
            else: v0 = 8 if len(d.v) != 44*11 else 11; w = np.repeat(np.linspace(0, 1, v0)**2 if v0 == 8 else np.r_[np.zeros(7), .25, .6, .9, 1], len(d.v)//v0)
            w = w*buoc(.25, .75, (N[i]*G).sum(1))      # chỗ khe hẹp trường và lưới nhìn hai hướng khác nhau: tin lưới
            N[i] = N[i]*(1-w[:, None])+G*w[:, None]; N[i] /= np.linalg.norm(N[i], axis=1)[:, None]
    vls = [vl_dinh(), vl(mau['mi'], .5), vl(mau['may'], .8), vl((.93, .92, .88), .25, bong=.5), vl((.72, .16, .17), .4, bong=.3), vl_dinh('NG_toc', .46, .22)]
    o = hinh(T('khuon_mat'), Mieng(that(M.v), M.t, M.m, M.c), vls, cot, N=N); o.parent = g; o.shape_key_add(name='Goc'); goc = M.v
    for k in KHOA:
        q = np.concatenate([d[1]({k: 1.}) for d in ds])
        if np.abs(q-goc).max() < 1e-6: continue
        s = o.shape_key_add(name=k); s.data.foreach_set('co', that(q).ravel()); s.slider_min, s.slider_max = -1, 2; lai_theo(s, 'value', None, LAI[k][0], g, **LAI[k][1])
    ra = [o]; r = F.r*m.hs; ma = NS(cm=T('mat_nguoi'), mat=dict(r=r, iris=tt(m.ct['mau_mat']), dong_tu=1., trong=1.06+.10*m.nho, nguoi=1.35)); vm = vl_mat(ma); bd = [(r*sin(x), -r*cos(x)) for x in np.linspace(0, .58*pi, 12)]; cv, cf = tien(bd, 24, 'y')
    dg = []
    for d, k in ((A((-.27, -.86, .36)), .17), (A((.24, -.92, -.24)), .08)):
        d = d/np.linalg.norm(d); x = np.cross((0, 0, 1), d); x /= np.linalg.norm(x); R = np.stack([x, np.cross(d, x), d], 1); v, f = tien([(max(sin(q), 1e-6), cos(q)) for q in np.linspace(0, pi/2, 4)], 12, 'z'); dg.append((v*A((r*k, r*k, r*.025))@R.T+d*r, [q[::-1] for q in f]))
    dv, df, _ = noi(dg)
    for b, s in BEN:
        for ten, vv, ff, vat in (('mat', cv, cf, vm), ('dom_mat', dv, df, vl((1, 1, 1), .2, sang=1.1))):
            e = vat_the(T(f'{ten}_{b}'), mesh(T(f'{ten}_{b}'), vv, ff, [vat]), cot, g, vi_tri=that(A((s*F.xe, F.ye, F.ze)))); ra.append(e)
            lai_theo(e, 'rotation_euler', 2, f'{s*.05}+a*.42', g, a='nhin_x'); lai_theo(e, 'rotation_euler', 0, '-a*.30', g, a='nhin_z')
    return g, ra, mt
# ───────── gom mảnh có trọng số ─────────
class Bo:
    """Gom mọi mảnh da, áo quần thành một lưới; mỗi mảnh kèm ma trận trọng số."""
    def __init__(s, m): s.m, s.ds, s.vls, s.phu, s.cha = m, [], [], {}, {}
    def vl(s, v):
        if v not in s.vls: s.vls.append(v)
        return s.vls.index(v)
    def khop_phu(s, ten, cho, cha): s.phu[ten] = tuple(float(x) for x in cho); s.cha[ten] = cha
    def them(s, M, vls, W=None, phu=None, **k):
        """phu: {khớp phụ hoặc khớp chính: phần} chen thêm; phần còn lại theo W."""
        W = trong_so(s.m, M.w, **k) if W is None else W; s.ds.append((Mieng(M.v, M.t, A([s.vl(v) for v in vls])[M.m], M.c, M.w), W, phu or {})); return M
    def xong(s, ten, cot):
        n = sum(len(d[0].v) for d in s.ds); tk = TEN_KHOP+list(s.phu); W = np.zeros((n, len(tk))); i = 0
        for M, w, phu in s.ds:
            k = slice(i, i+len(M.v)); i += len(M.v); con = 1-sum(phu.values()) if phu else 1.; W[k, :len(TEN_KHOP)] = w*np.reshape(con, (-1, 1))
            for t, x in phu.items(): W[k, tk.index(t)] += x
        o = hinh(ten, gop([d[0] for d in s.ds]), s.vls, cot, 50); return o, ts_dict(W, tk)

def chieu(f, P, len_=0., lan=6):
    """Đưa điểm về mặt f = len_."""
    P = P.copy(); e = .001
    for _ in range(lan): h = f(P)-len_; G = np.stack([f(P+x)-f(P-x) for x in np.eye(3)*e], 1)/(2*e); P -= .9*h[:, None]*G/np.maximum((G**2).sum(1), .2)[:, None]
    return P

def truc_thua(m, lo, hi, h):
    """Ba dãy toạ độ: dày quanh khớp khuỷu, vai, gối, háng; thưa ở đoạn ống giữa hai khớp, nơi không gập."""
    u = m.u; Hx = lambda x: np.interp(x, [m.xs+.055*u, m.xs+.085*u, m.xk-.085*u, m.xk-.055*u, m.xk+.055*u, m.xk+.085*u, m.xt-.060*u, m.xt-.040*u], [1, 1.75, 1.75, 1, 1, 1.75, 1.75, 1]); Hz = lambda z: np.interp(z, [m.zc+.02*u, m.zc+.06*u, m.zg-.095*u, m.zg-.065*u, m.zg+.065*u, m.zg+.095*u, m.zh-.135*u, m.zh-.105*u], [1.2, 1.75, 1.75, 1, 1, 1.75, 1.75, 1])
    x = [0.]
    while x[-1] < hi[0]: x.append(x[-1]+h*float(Hx(x[-1]+.5*h)))
    z = [lo[2]]
    while z[-1] < hi[2]: z.append(z[-1]+h*float(Hz(z[-1]+.5*h)))
    x = A(x); return np.r_[-x[:0:-1], x], np.arange(lo[1], hi[1]+h, h), A(z)

def may_lop(m, f, cat, vls, h=.0165, to=(), day=.005, sau=.03, hop_=None, lan=3):
    """Một lớp áo quần: mặt f = 0, cắt bỏ phía dương của từng hàm trong cat, may mép gấp vào trong.
    to = [(hàm, chỉ số vật liệu)]: phía âm của hàm mang vật liệu đó (đường ranh cắt sắc)."""
    lo, hi = hop_; v, t = khoi(f, lo, hi, 0, lan, truc_thua(m, lo, hi, h*max(m.u, .62)))
    for c in cat:
        v, t, a = che(v, t, c(v)); t = t[a]
    v, t = gon(v, t); vat = np.zeros(len(t), int)
    for c, i in to:
        if isinstance(c, (list, tuple)):      # dải hẹp: chẻ theo từng mép rồi mới tô phần nằm trong mọi mép, không sót khi dải nhỏ hơn ô lưới
            for x in c: v, t, a, g = che_(v, t, x(v)); vat = vat[g]
            k = v[t].mean(1); vat[np.all([x(k) < 0 for x in c], 0)] = i
        else: v, t, a, g = che_(v, t, c(v)); vat = vat[g]; vat[a] = i
    N = phap(v, t); e = mep(t); M = [Mieng(v, t, vat)]
    if len(e):
        khoa = {tuple(sorted(x)): vat[k] for k, q in enumerate(t) for x in ((q[0], q[1]), (q[1], q[2]), (q[2], q[0]))}; d, k = np.unique(e, return_inverse=True); k = k.reshape(-1, 2); n = len(d); huong = np.zeros((n, 3)); c = np.cross(N[e[:, 0]], v[e[:, 1]]-v[e[:, 0]]); c /= np.maximum(np.linalg.norm(c, axis=1), 1e-9)[:, None]
        for j in (0, 1): np.add.at(huong, k[:, j], c)
        huong /= np.maximum(np.linalg.norm(huong, axis=1), 1e-9)[:, None]; q = v[d]; trong = q-N[d]*day; V = np.concatenate([q, trong, trong+huong*sau-N[d]*.002]); a, b = k.T
        T = np.concatenate([np.stack([b, a, a+n], 1), np.stack([b, a+n, b+n], 1), np.stack([b+n, a+n, a+2*n], 1), np.stack([b+n, a+2*n, b+2*n], 1)]); vm = A([khoa[tuple(sorted(x))] for x in e]); M.append(Mieng(V, T, np.tile(vm, 4), None, np.tile(q, (3, 1))))
    return gop(M)

def an(M, cs, du):
    """Bỏ các tam giác nằm sâu dưới lớp phủ (mọi đỉnh có vùng phủ < -du)."""
    giu = np.ones(len(M.t), bool)
    for c in cs: giu &= ~((c(M.w) < -du)[M.t].all(1))
    v, t, w = gon(M.v, M.t[giu], M.w); c = None if M.c is None else M.c[np.unique(M.t[giu])]; return Mieng(v, t, M.m[giu], c, w)

def da_giac(f, vien, len_=.003, o=.012, sau_=False, y=(-.40, .05)):
    """Miếng dán hình đa giác (x, z) nằm trên mặt trước (hoặc sau) của f."""
    from scipy.spatial import Delaunay
    V = A(vien, float); d = np.linalg.norm(np.roll(V, -1, 0)-V, axis=1); P = np.concatenate([V[i]+(V[(i+1) % len(V)]-V[i])*np.linspace(0, 1, max(1, int(np.ceil(x/o))), endpoint=False)[:, None] for i, x in enumerate(d)]); a, b = V.min(0), V.max(0)
    def trong(q):
        r = np.zeros(len(q), bool); x, z = q.T
        for i in range(len(V)):
            (x1, z1), (x2, z2) = V[i-1], V[i]; c = (z1 > z) != (z2 > z); r ^= c & (x < (x2-x1)*(z-z1)/np.where(z2 == z1, 1e-9, z2-z1)+x1)
        return r
    G = np.stack(np.meshgrid(np.arange(a[0], b[0]+o, o), np.arange(a[1], b[1]+o, o)), -1).reshape(-1, 2)+o*.31; G = G[trong(G)]; G = G[np.linalg.norm(G[:, None]-P[None], axis=2).min(1) > o*.45] if len(G) else G; Q = np.concatenate([P, G]); t = Delaunay(Q).simplices; t = t[trong(Q[t].mean(1))]; s = -1. if sau_ else 1.
    g = (lambda q: f(q*A((1, -1, 1)))) if sau_ else f; yy = mat_truoc(g, Q[:, 0], Q[:, 1], y[0], y[1], 120)*s; v = np.stack([Q[:, 0], yy, Q[:, 1]], 1); e = .004
    n = np.stack([-(mat_truoc(g, Q[:, 0]+e, Q[:, 1], y[0], y[1], 120)-mat_truoc(g, Q[:, 0]-e, Q[:, 1], y[0], y[1], 120))/(2*e), 0*yy+1, -(mat_truoc(g, Q[:, 0], Q[:, 1]+e, y[0], y[1], 120)-mat_truoc(g, Q[:, 0], Q[:, 1]-e, y[0], y[1], 120))/(2*e)], 1); n = np.clip(n, -1.5, 1.5); n /= -np.linalg.norm(n, axis=1)[:, None]; n[:, 1] *= s
    p = v+n*len_; c = np.cross(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])[:, 1]*s > 0; t = np.where(c[:, None], t[:, ::-1], t); return Mieng(p, t, 0, None, v)

def net_ve(P, r):
    """Đường gấp khúc (x, z) có bề rộng -> đa giác."""
    P = A(P, float); d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.stack([-d[:, 1], d[:, 0]], 1); k = np.concatenate([n[:1], (n[1:]+n[:-1])/np.maximum(1+(n[1:]*n[:-1]).sum(1), .5)[:, None], n[-1:]]); return np.concatenate([P+k*r, (P-k*r)[::-1]])
SO_HINH = {'0': [(-.3, .5), (.3, .5), (.3, -.5), (-.3, -.5), (-.3, .42)], '1': [(-.18, .30), (.05, .5), (.05, -.5)], '2': [(-.3, .5), (.3, .5), (.3, .02), (-.3, -.02), (-.3, -.5), (.35, -.5)], '3': [(-.3, .5), (.3, .5), (.02, .06), (.3, -.06), (.3, -.5), (-.35, -.5)], '5': [(.32, .5), (-.3, .5), (-.3, .06), (.3, .04), (.3, -.5), (-.35, -.5)], '7': [(-.33, .5), (.3, .5), (-.08, -.5)], '9': [(.3, .02), (-.3, .02), (-.3, .5), (.3, .5), (.3, -.5), (-.3, -.5)]}
def sao(r, n=5, k=.45, x=0, z=0): a = pi/2+pi*np.arange(2*n)/n; q = np.where(np.arange(2*n) % 2, r*k, r); return np.stack([x+q*np.cos(a), z+q*np.sin(a)], 1)
def tim(r, x=0, z=0): t = np.linspace(0, 2*pi, 28, endpoint=False); return np.stack([x-r*np.sin(t)**3, z+r*(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t))/16], 1)
def tron(r, x=0, z=0, n=18, bz=1.): t = 2*pi*np.arange(n)/n; return np.stack([x+r*np.cos(t), z+bz*r*np.sin(t)], 1)
def soi_set(r, x=0, z=0): return A([(.15, 1), (-.55, -.10), (-.08, -.10), (-.25, -1), (.55, .22), (.08, .22), (.42, 1)])*r+A((x, z))

def vong_quanh(f, z, y0, goc, xa=.45, trong=.0):
    """Bán kính mặt f quanh trục (0, y0) ở độ cao z theo các góc (0 = phía trước, + sang bên trái)."""
    k = np.linspace(xa, .004, 130); d = np.stack([np.sin(goc), -np.cos(goc)], 1); P = np.stack([(d[:, None, 0]*k[None]).ravel(), y0+(d[:, None, 1]*k[None]).ravel(), np.full(len(goc)*len(k), z)], 1); h = f(P).reshape(len(goc), -1); i = np.clip((h < 0).argmax(1), 1, len(k)-1); r = np.arange(len(goc)); a, b = h[r, i-1], h[r, i]
    return np.where((h < 0).any(1), k[i-1]+(k[1]-k[0])*np.clip(a/np.where(a == b, 1, a-b), 0, 1), .02)

def vay_loe(m, f, z0, z1, xoe_, xep=0, bien=.0, n=60, hang=12, goc=(0, 2*pi), ho=.010, y0=.006, dai_sau=0., day=.004):
    """Tấm vải quây quanh người từ z0 xuống z1: ôm sát f ở trên, loe dần xoe_ (m) ở gấu, gợn sóng bien (m), xep nếp. goc khác một vòng thì là tà áo."""
    kin = abs(goc[1]-goc[0]-2*pi) < 1e-6; a = np.linspace(*goc, n, endpoint=not kin); y0 = y0*m.u; R = []; Z = z0+(z1-z0)*np.linspace(0, 1, hang)**.9
    for z in Z: R.append(vong_quanh(f, max(z, m.zh*.35), y0, a))
    R = A(R); q = np.linspace(0, 1, hang); tb = np.minimum(R, .5)
    for i in range(hang):      # vải căng: không lọt vào khe giữa hai chân, không hẹp lại khi xuống dưới
        x, y = tb[i]*np.sin(a), -tb[i]*np.cos(a); L = np.linspace(0, 2*pi, 73)[:-1]; ho_ = (x[None]*np.sin(L)[:, None]-y[None]*np.cos(L)[:, None]).max(1); g = np.cos(a[:, None]-L[None]); g = np.where(g > .2, ho_/np.maximum(g, .2), 9); tb[i] = np.minimum(g.min(1), 9)
        if i: tb[i] = np.maximum(tb[i], tb[i-1]*(1. if xoe_ > .03 else .985))
    V = []
    for i in range(hang): r = tb[i]+ho*m.u+xoe_*m.u*q[i]**1.15+bien*m.u*q[i]**.8*(np.cos(xep*a) if xep else 0); V.append(np.stack([r*np.sin(a), y0-r*np.cos(a), np.full(n, Z[i])-dai_sau*m.u*q[i]*np.clip(-np.cos(a), 0, 1)], 1))
    c = A([0, y0, 0]); ngoai = np.concatenate(V); tr = []
    for i in (hang-1, hang-2, hang-3): d = V[i]-c; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1)[:, None]; tr.append(V[i]-d*day*m.u*(1 if i == hang-1 else 1.4))
    if kin: P = np.concatenate([ngoai, *tr]); w = np.concatenate([ngoai, V[-1], V[-2], V[-3]]); t = bang(hang+3, n)
    else:      # tà áo hai mặt
        P = np.concatenate([ngoai]+[V[i]-np.stack([np.sin(a), -np.cos(a), 0*a], 1)*day*m.u for i in range(hang-1, -1, -1)]); w = np.concatenate([ngoai]+[V[i] for i in range(hang-1, -1, -1)]); t = bang(2*hang, n, False); mm = 2*hang-1; ben = []
        for i in range(hang-1):
            for j, dao in ((0, 0), (n-1, 1)): p_, q_, r_, s_ = i*n+j, (i+1)*n+j, (mm-i-1)*n+j, (mm-i)*n+j; u_ = [(p_, q_, r_), (p_, r_, s_)]; ben += [x[::-1] for x in u_] if dao else u_
        t = np.concatenate([t, A(ben)])
    e = P[t[n]]; ra = (e.mean(0)-c)*A((1, 1, 0)); 
    if np.cross(e[1]-e[0], e[2]-e[0])@ra < 0: t = t[:, ::-1]
    return Mieng(P, t, 0, None, w), (Z, a, V)

# ───────── tay, chân ─────────
def dung_tay_chan(b, da, mong, gang=None):
    """Bàn tay năm ngón mỗi bên; ngón là ống có nhiều vòng ở khớp. gang: màu găng."""
    m = b.m; h = m.hk; o = (m.xt, m.ys, m.zs); f = lambda p: ban_tay(m, p)-(.0015 if gang else 0); lo, hi = A((m.xt-.020*h, m.ys-.075*h, m.zs-.045*h)), A((m.xt+.125*h, m.ys+.062*h, m.zs+.042*h)); v, t = khoi(f, lo, hi, .0098*h, 2)
    v, t, a = che(v, t, m.xt-.004*m.u-v[:, 0]); t = t[a]; v, t = gon(v, t); hong = lai_mau(da, (.80, .20, .14), .22); c0 = gang or da; vd = [vl_dinh()]
    for s, bn in ((1, 'T'), (-1, 'P')):
        S = A((s, 1., 1.)); W = trong_so(m, v*S); b.them(Mieng(v*S, t if s > 0 else t[:, ::-1], 0, c0), vd, W)
        for ten, (P, r) in ngon_tay(m).items():
            cai = ten == 'cai'; L1, L2 = np.linalg.norm(P[1]-P[0]), np.linalg.norm(P[2]-P[1]); q = np.r_[-.35*L1, 0, .35*L1, .72*L1, .88*L1, L1, L1+.12*L2, L1+.28*L2, L1+.62*L2]; L = L1+L2; cong = r*np.sin(np.linspace(.15, 1, 4)*pi/2); q = np.r_[q, L-r+cong]
            rr = r*np.r_[np.interp(q[:-4], [0, L1*.5, L1, L1+L2*.5, L], [1.03, .97, 1.0, .95, .92]), .92*np.cos(np.linspace(.15, .985, 4)*pi/2)]; d1, d2 = (P[1]-P[0])/L1, (P[2]-P[1])/L2; X = np.where(q[:, None] < L1, P[0]+q[:, None]*d1, P[1]+(q[:, None]-L1)*d2); w = ong_theo(X, rr, 8, 1., A((0, 0, 1.))); n = len(X); tt_ = bang(n, 8)
            w = np.concatenate([w, X[-1:]+d2*r*.02]); i = np.arange(8)+8*(n-1); tt_ = np.concatenate([tt_, np.stack([i, np.roll(i, -1), np.full(8, 8*n)], 1)]); e = w[tt_[40]]; tam = X[4]
            if np.cross(e[1]-e[0], e[2]-e[0])@(e.mean(0)-tam) < 0: tt_ = tt_[:, ::-1]
            u = np.r_[np.repeat(q, 8), q[-1]]; c = pha(np.tile(A(c0), (len(w), 1)), hong if not gang else c0, .5*buoc(L-1.4*r, L-.2*r, u)+.25*np.exp(-((u-L1)/(.5*r))**2)); g1, g2 = buoc(-.45*r, .75*r, u), buoc(L1-.75*r, L1+.75*r, u); phu = {}
            W0 = np.zeros((len(w), len(TEN_KHOP))); W0[:, CS['ban_tay_'+bn]] = 1
            for tn, k in ((ten, 1.),): phu[f'ngon_{tn}_{bn}_1'] = k*g1*(1-g2); phu[f'ngon_{tn}_{bn}_2'] = k*g1*g2
            for k in phu: b.phu.setdefault(k, (0, 0, 0))
            b.them(Mieng(w*S, tt_ if s > 0 else tt_[:, ::-1], 0, c), vd, W0, phu)
            if not gang:      # móng tay
                up = A((0, 0, 1.)) if not cai else A((.1, -.45, .9)); up -= d2*(up@d2); up /= np.linalg.norm(up); ng = np.cross(up, d2); tam = X[-4]-d2*r*.12; k = 7; aa = 2*pi*np.arange(k)/k; vien_ = tam+(np.cos(aa)[:, None]*d2*r*.72+np.sin(aa)[:, None]*ng*r*.62); vien_ += up*(r*.93-.22*r*np.abs(np.sin(aa)))[:, None]*.90; P_ = np.concatenate([vien_, [tam+up*r*.985]]); tm = A([(j, (j+1) % k, k) for j in range(k)]); tm = tm if np.cross(P_[1]-P_[0], P_[k]-P_[0])@up > 0 else tm[:, ::-1]
                Wm = {x: np.full(k+1, float(np.interp(L-r, q, y.reshape(-1)[:-1:8]))) for x, y in phu.items()}; W0 = np.zeros((k+1, len(TEN_KHOP))); W0[:, CS['ban_tay_'+bn]] = 1; b.them(Mieng(P_*S, tm if s > 0 else tm[:, ::-1], 0), [vl(mong, .3, bong=.4)], W0, Wm)

def giay_f(m, kieu):
    """Trường khoảng cách của giày hoặc bàn chân trần (cả hai bên)."""
    k = m.fk; u = m.u; beo = 1+.08*max(m.beo, 0); X = m.xh; co = {'bot': .165, 'ung': .27, 'sieu_nhan': .30}.get(kieu, .088 if kieu != 'cao_co' else .118)*(u if kieu in ('ung', 'sieu_nhan') else k)
    def f(p):
        q = doi(p); x = (q[:, 0]-X-.010*k*buoc(0, -.15*k, q[:, 1]))/beo; x = np.where(x < 0, x*1.06, x); q = np.stack([x, q[:, 1], q[:, 2]], 1)/k; to = .0045 if kieu in ('the_thao', 'cao_co', 'bot', 'ung') else 0.
        if kieu in ('tran', 'sandal', 'dep'):
            d = smin(.022, ell(q, (0, .042, .030), (.031, .036, .033)), cap(q, (0, .010, .070), (-.002, -.070, .026), .033, .024), ell(q, (.000, -.092, .021), (.040, .044, .021)), ell(q, (.004, -.030, .022), (.030, .075, .021))); d = np.maximum(d, -q[:, 2]+(.012 if kieu != 'tran' else 0))
            nn = [cap(q, (x_, y_+.03, .017), (x_*1.04, y_, .013), r_, r_) for x_, y_, r_ in ((-.026, -.150, .0125), (-.005, -.148, .0088), (.011, -.142, .0084), (.025, -.133, .0080), (.037, -.121, .0076))]; d = smin(.006, d, *nn)
            return smin(.012, d, np.maximum(than(m, p-A((0, 0, 1))*np.minimum(p[:, 2:]-m.zc, 0))/k, .055-q[:, 2]))*k
        mui = -.100 if kieu != 'da' else -.112; ds = [ell(q, (0, .036, .038), (.037+to, .043+to, .044)), cap(q, (0, .000, .068), (0, -.070, .034), .037+to, .030+to), ell(q, (0, -.030, .032), (.036+to, .080, .031)), ell(q, (0, mui, .030), (.0435+to, .064+to*1.6 if kieu != 'da' else .068, .034+to))]
        d = smin(.022, *ds); d = np.maximum(d, (.040-q[:, 2]-.04)); de = np.hypot(np.maximum(np.maximum(ell(q*A((1, 1, 0))+A((0, 0, .03)), (0, .034, .030), (.043+to, .049+to, .2)), 0)*0, 0), 0)
        de = smin(.03, ell(q*A((1, 1, 0)), (0, .030, 0), (.0425+to, .052+to, .5)), ell(q*A((1, 1, 0)), (0, -.095, 0), (.0495+to, .076+to, .5)), cap(q*A((1, 1, 0)), (0, .02, 0), (0, -.09, 0), .036+to, .042+to)); day_ = .0205 if to else .0165; de = np.maximum(de, np.maximum(q[:, 2]-day_, -q[:, 2])); d = smin(.003, d, de)
        rong = {'ung': .022, 'bot': .012, 'sieu_nhan': .0125, 'cao_co': .011, 'the_thao': .012, 'da': .008}.get(kieu, .010); cao = co/k; g = than(m, p*A((1, 1, 1))-A((0, 0, 1))*np.minimum(p[:, 2:]-m.zc, 0))/k-rong; g = np.maximum(np.maximum(g, q[:, 2]-cao), .045-q[:, 2]); return smin(.018, d, g)*k*.95
    return f, co

def luoi_giay(lo, hi, k, xh):
    n = np.ceil(hi[0]/(.0125*k)); return np.arange(-n, n+1)*.0125*k, np.arange(lo[1], hi[1]+.014*k, .0145*k), np.r_[np.array([-.008, 0, .008, .016, .024, .033, .043, .053, .064])*k, np.arange(.076*k, hi[2]+.014*k, .0165*k)]

def dung_giay(b, ct, da):
    m = b.m; k = ct['giay']; f, co = giay_f(m, k); kk = m.fk; u = m.u; c1, c2 = tt(ct['mau_giay']), tt(ct['mau_giay2']); lo, hi = A((-m.xh-.085*kk, -.215*kk, -.01)), A((m.xh+.085*kk, .11*kk, co+.03*u)); v, t = khoi(f, lo, hi, 0, 1, luoi_giay(lo, hi, kk, m.xh))
    v[:, 2] = np.where(v[:, 2] < .0035*kk, 0, v[:, 2]); vat = np.zeros(len(t), int); vl_ = [vl(c1, .5 if k != 'da' else .28, bong=.25 if k in ('da', 'ung') else 0), vl(c2, .6), vl(da, .55), vl(dam(c1, .7), .6)]
    y = lambda: v[:, 1]; Z = lambda: v[:, 2]
    if k in ('tran', 'sandal', 'dep'):
        v, t, a = che(v, t, v[:, 2]-co); t = t[a]; v, t = gon(v, t); vat = np.zeros(len(t), int); vl_ = [vl_dinh()]
    c = [(lambda q: q[:, 2]-.019*kk, 1)] if k in ('the_thao', 'cao_co') else [(lambda q: q[:, 2]-(.021 if k in ('bot', 'ung') else .0165)*kk, 3)] if k in ('da', 'bot', 'ung') else []
    if k in ('the_thao', 'cao_co'): c += [(lambda q: np.maximum(np.abs(q[:, 1]+.030*kk+.45*(q[:, 2]-.04*kk))-.0085*kk, np.maximum(.024*kk-q[:, 2], q[:, 2]-.066*kk)), 1), (lambda q: q[:, 1]+.142*kk-.3*(q[:, 2]-.02*kk) if k == 'cao_co' else q[:, 2]*0+1, 1)]
    if k == 'sieu_nhan': c = [(lambda q: co-.030*u-q[:, 2]-.028*u*buoc(.05*u, 0, np.abs(np.abs(q[:, 0])-m.xh)), 1)]
    if k == 'ung': c.append((lambda q: co-.024*u-q[:, 2], 1))
    for g, i in c: v, t, a, n = che_(v, t, g(v)); vat = vat[n]; vat[a & (vat == 0)] = i
    b.them(Mieng(v, t, vat, da), vl_)
    if k in ('sandal', 'dep'):      # đế và quai
        de = lambda q: np.maximum(np.maximum(f(q*A((1, 1, 0))+A((0, 0, .018*kk)))-.005*kk, q[:, 2]-.0135*kk), -q[:, 2]); v2, t2 = khoi(de, lo, A((hi[0], hi[1], .03*kk)), .0085*kk, 0); b.them(Mieng(v2, t2, 0), [vl(c2, .7)])
        qf = lambda q: np.maximum(f(q)-.0045*kk, .010*kk-q[:, 2]); v2, t2 = khoi(qf, lo, hi, .0095*kk, 1); g = [lambda q: np.abs(q[:, 1]+.088*kk+(.3*(np.abs(q[:, 0])-m.xh)))-.017*kk] if k == 'dep' else [lambda q: np.minimum(np.abs(q[:, 1]+.095*kk)-.0085*kk, np.maximum(np.abs(q[:, 2]-.072*kk+.35*q[:, 1])-.0075*kk, q[:, 2]-.10*kk))]
        for c_ in g: v2, t2, a = che(v2, t2, c_(v2)); t2 = t2[a]
        v2, t2 = gon(v2, t2); b.them(Mieng(v2, t2, 0), [vl(c1, .5)])
    if k in ('the_thao', 'cao_co', 'bot', 'da'):      # dây giày
        tr = c2 if k != 'da' else dam(c1, .5); fx = lambda x, y_: chieu_len(f, x, y_, .20*kk)
        for s in (1, -1):
            for yy in np.linspace(-.066, -.018, 4)*kk:
                x = np.linspace(-.017, .017, 5)*kk+m.xh*s; z = fx(x, np.full(5, yy)); P = np.stack([x, np.full(5, yy), z+.0012*kk], 1); w = ong_theo(P, .0030*kk, 5, .7, A((0, 0, 1.))); b.them(Mieng(w, bang(5, 5), 0), [vl(tr, .7)])

def chieu_len(f, x, y, z0):
    """z mặt trên của f tại (x, y), dò từ z0 xuống."""
    Z = np.linspace(z0, 0, 90); P = np.stack([np.repeat(x, 90), np.repeat(y, 90), np.tile(Z, len(x))], 1); h = f(P).reshape(-1, 90); i = np.maximum((h < 0).argmax(1), 1); r = np.arange(len(x)); a, b = h[r, i-1], h[r, i]; return Z[i-1]+(Z[1]-Z[0])*np.clip(a/np.where(a == b, 1, a-b), 0, 1)

# ───────── áo quần ─────────
def truong_ao(m, day=.009, rong_=0., tay=.55, loe=0., nhan=1.):
    """Trường của áo: thân phồng thêm day, rộng thêm rong_ ở eo và nách, ống tay loe thêm loe ở cửa tay (tay = phần chiều dài tay 0..1)."""
    u, U = m.u, m.U; xc = m.xs+(m.xt-m.xs)*tay
    def f(p):
        q = doi(p); x, y, z = q.T; d = smin(.035*u, than(m, p), ell(q, (0, .010*u, m.zh-.015*u), ((.108+.010*m.nul)*U*m.f, .090*U*m.f, .085*u))); th = day*u+rong_*u*buoc(m.zs-.02*u, m.zw+.04*u, z)*buoc(m.xs+.12*u, m.xs, x)+rong_*.2*u*buoc(m.xs+.03*u, m.xs+.10*u, x)+loe*u*buoc(m.xs, xc, x)
        if nhan and m.tuoi > 1:
            g = np.sin((x-m.xk)*120/u+3*np.sin(y*40/u))*np.exp(-((x-m.xk)/(.05*u))**2)*(z > m.zs-.09*u)+.8*np.sin((z-m.zw)*85/u+x*30/u+2*np.sin(x*22/u))*np.exp(-((z-m.zw+.02*u)/(.055*u))**2)*(x < m.xs); ke = np.exp(-((x-.085*u-.5*(m.zs-.06*u-z))/(.030*u))**2)*buoc(m.zs-.02*u, m.zs-.07*u, z)*buoc(m.zw-.06*u, m.zw+.03*u, z)*(x < m.xs); g = g+.9*ke*np.sin((x+.9*z)*70/u); th = th+.0042*nhan*u*g
        if m.nul: d = smin(.03*u, d, cap(q, (0, -.070*U, m.zn+.010*u), (.035*U, -.070*U, m.zn+.010*u), .030*U, .030*U))
        return d-th
    return f

def truong_quan(m, day=.007, rong_=0., loe=0., nhan=1.):
    u = m.u
    def f(p):
        q = doi(p); x, y, z = q.T; k = np.clip((m.zh-z)/m.zh, 0, 1); th = day*u+rong_*u*buoc(m.zh+.02*u, m.zh-.10*u, z)+loe*u*buoc(m.zg, .05*u, z)
        if nhan and m.tuoi > 1: th = th+.0040*nhan*u*(np.sin((z-m.zg)*105/u+2*np.sin(x*30/u)+y*20/u)*np.exp(-((z-m.zg)/(.055*u))**2)+1.3*np.sin((z-.09*u)*125/u+2*np.sin(x*40/u))*np.exp(-((z-.085*u)/(.04*u))**2))
        return np.maximum(than(m, p)-th, np.minimum(.0022*u-x, m.zh-.080*u-z))
    return f

def vong_mep(v, t):
    """Các vòng mép hở của lưới, đỉnh theo thứ tự."""
    e = mep(t); nx = {int(a): int(b) for a, b in e}; ra = []
    while nx:
        a, b = nx.popitem(); l = [a]
        while b in nx: l.append(b); b = nx.pop(b)
        if len(l) > 5: ra.append(v[l])
    return ra

def vong_co(m, f, cat, n, ho=0., em_=3):
    """Đường quanh cổ nơi mặt f gặp chỗ khoét cat: n điểm đều nhau, từ giữa trước vòng qua bên trái, ra sau, về giữa trước. ho: chừa hở phía trước (m)."""
    u = m.u; v, t = khoi(f, A((-.135*u, -.150*u, m.zs-.085*u)), A((.135*u, .125*u, m.zs+.125*u)), .0120*u, 2); v, t, a = che(v, t, cat(v)); L = [l for l in vong_mep(v, t[a]) if abs(l[:, 0]).max() < .12*u and l[:, 2].min() > m.zs-.080*u and l[:, 0].min() < 0 < l[:, 0].max() and l[:, 1].max() > 0]
    if not L: a = np.linspace(0, 2*pi, 60, endpoint=False); L = [np.stack([.060*m.U*np.sin(a), .004*u-.060*m.U*np.cos(a), m.zs+.040*u-.02*u*np.cos(a)], 1)]
    l = max(L, key=len); l = l if np.sum(l[:, 0]*np.roll(l[:, 1], -1)-np.roll(l[:, 0], -1)*l[:, 1]) > 0 else l[::-1]
    for _ in range(em_): l = .5*l+.25*(np.roll(l, 1, 0)+np.roll(l, -1, 0))
    k = int(np.argmin(l[:, 1]+4*abs(l[:, 0])*(l[:, 1] < 0)+9*(l[:, 1] > 0))); l = np.roll(l, -k, 0); l = np.concatenate([l, l[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]; s = np.linspace(ho, d[-1]-ho, n); return np.stack([np.interp(s, d, l[:, i]) for i in range(3)], 1)

def co_ao(m, f, cat, kieu='so_mi', cao=.030, ho=.012, n=34, to=1., nam=.0085, nhon=1., truoc=False):
    """Cổ áo mọc từ đúng mép khoét cổ. 'so_mi': bẻ ra, hai ve nhọn; 'dung': cổ đứng (áo dài, đầu bếp)."""
    u = m.u; B = vong_co(m, f, cat, n, ho*u); d = B-A((0, .006*u, 0)); d[:, 2] = 0; d /= np.linalg.norm(d, axis=1)[:, None]; Z = A((0, 0, 1.)); s = np.linspace(0, 1, n)[:, None]; day_ = lambda P, x: np.where((f(P) < x)[:, None], chieu(f, P, x), P)
    if kieu == 'dung':
        dinh_ = B.copy(); dinh_[:, 2] = np.maximum(B[:, 2]+.010*u, m.zs+(.028+cao)*u-.014*u*np.clip(-d[:, 1], 0, 1)); r = vong_quanh(lambda p: than(m, p)-.0045*u, m.zs+.060*u, .006*u, np.arctan2(d[:, 0], -d[:, 1]), .12*u)[:, None]; r = np.minimum(r, .0485*m.U*(1+.10*max(m.beo, 0))+.003*u); g = np.stack([d[:, 0]*r[:, 0], .006*u+d[:, 1]*r[:, 0], dinh_[:, 2]], 1); V = [B+d*.0025*u-Z*.006*u, day_(B*.5+g*.5+d*.004*u, .0035*u), day_(g+d*.0035*u, .0025*u), day_(g, -.001*u), B-d*.002*u]
    else:
        nh = nhon*(np.exp(-(s/.11)**2)+np.exp(-((1-s)/.11)**2)); dung_ = B-d*.003*u+Z*cao*.70*u; gap = dung_+d*.0050*u+Z*.0015*u; to = to*(np.clip(-d[:, 1:2]*1.6, 0, 1) if truoc else 1.); ngoai = day_(gap+d*(.020+.004*nh)*to*u-Z*((cao*.72+.010)*(to if truoc else 1.)+.024*nh*to)*u, nam*u); giua = day_(gap*.45+ngoai*.55+d*.002*u, nam*u); V = [B+d*.0005*u-Z*.004*u, dung_, gap, giua, ngoai, day_(ngoai-d*.004*u, nam*.45*u)]
    k = len(V); V = np.concatenate(V); t = bang(k, n, False); i = n//2; e = V[t[2*0+n-1+i]]; huong = d[i] if kieu == 'dung' else -d[i]
    if np.cross(e[1]-e[0], e[2]-e[0])@huong < 0: t = t[:, ::-1]
    return Mieng(V, t, 0, None, np.tile(B, (k, 1)))

def nut(m, f, zs, mau, r=.0058, x=0.):
    ds = []
    for z in zs:
        y = float(mat_truoc(f, x, z, -.42, .05, 160)); v, t = tien([(r*m.u, 0), (r*m.u, .002*m.u), (r*.6*m.u, .0034*m.u), (1e-6, .0030*m.u)], 10, 'z'); n = A((0, -1, .0)); v = np.stack([v[:, 0]+x, y-v[:, 2], v[:, 1]+z], 1); ds.append(Mieng(v, t, 0, None, np.tile(A((x, y, z)), (len(v), 1))))
    M = gop(ds); e = M.v[M.t[0]]; M.t = M.t if np.cross(e[1]-e[0], e[2]-e[0])@(e.mean(0)-A((x, 0, zs[0]))) > 0 else M.t[:, ::-1]; M.c = None; return M

GON = dict(ao='ao_thun', quan='jean', giay='the_thao', mau_ao='#e4572e', mau_ao2='#ffffff', mau_quan='#34507a', mau_quan2='#ffffff', mau_giay='#f2f2f2', mau_giay2='#e4572e', mau_tat='#f4f4f4', hoa_tiet='tron', hinh_ao='khong', mau_hinh='#ffd23f', khoac='khong', mau_khoac='#2d3a55')

NAN = [0, 45, 90, 135, 180, -135, -90, -45]      # góc của tám nan váy quanh hông, độ: 0 là phía trước, dương là bên trái (+x)

def nan_vay(m, b, w, z1):
    """Khung váy: tám nan quanh hông, mỗi nan hai đoạn: váy dài gập ở gối, váy ngắn gập ở giữa đùi. Trả về phần của từng nan cho mỗi đỉnh; góc nan do xoay_vay tính theo đùi lúc diễn."""
    u = m.u; x, y, z = w.T; l = buoc(m.zh+.085*u, m.zh-.045*u, z+.75*np.clip(y, 0, .11*u)); dai_ = z1 < m.zg-.1*u; zk = m.zg if dai_ else m.zh-.42*(m.zh-z1); k = buoc(m.zg+.05*u, m.zg-.13*u, z) if dai_ else buoc(zk+.055*u, zk-.055*u, z); co2 = 'vay_0_2' not in b.phu or dai_; k = k*co2; g = np.degrees(np.arctan2(x, -(y-.006*u))) % 360/45; i0 = np.floor(g).astype(int) % 8; t = g-np.floor(g); t = t*t*(3-2*t); P = {}
    for i, a in enumerate(NAN):
        s = (a > 0)-(a < 0) if abs(a) != 180 else 0; q = l*((i0 == i)*(1-t)+((i0+1) % 8 == i)*t); b.khop_phu(f'vay_{i}_1', (s*m.xh, 0, m.zh), 'hong'); P[f'vay_{i}_1'] = q*(1-k)
        if co2: b.khop_phu(f'vay_{i}_2', (s*m.xh, -.01*u if dai_ else .0, zk), f'vay_{i}_1'); P[f'vay_{i}_2'] = q*k      # lớp váy phủ ngắn bên ngoài đầm dài thì dùng chung nan của đầm
    return P

def xoay_vay(khop, G, P, ten, gau=None):
    """Hướng của các nan váy để vải luôn nằm trên đùi, không bao giờ lật lên hay lọt giữa hai chân.
    khop: vị trí khớp lúc đứng; G: ma trận xoay của hông (..., 3, 3); P: vị trí khớp lúc diễn {tên: (..., 3)}. gau: gấu váy cao bao nhiêu lúc đứng; có thì lúc ngồi vải phủ hết đùi rồi rủ từ gối xuống che cẳng chân như váy thật. Trả về {nan: ma trận xoay, kèm độ giãn của vải}."""
    chuan_ = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); G = np.asarray(G, float); ve = lambda v: np.einsum('...ji,...j->...i', G, v); d, d0, c, c0 = {}, {}, {}, {}
    for t in 'TP': d[t], c[t] = chuan_(ve(P['goi_'+t]-P['hang_'+t])), chuan_(ve(P['co_chan_'+t]-P['goi_'+t])); d0[t], c0[t] = (chuan_(A(khop[a+t], float)-A(khop[b+t], float)) for a, b in (('goi_', 'hang_'), ('co_chan_', 'goi_')))
    def xoay(a, b):      # phép xoay ngắn nhất đưa a tới b
        a = np.broadcast_to(a, b.shape); v = np.cross(a, b); k = (a*b).sum(-1)[..., None, None]; K = np.zeros(b.shape+(3,)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]; return np.eye(3)+K+K@K/np.maximum(1+k, .02)
    def gap(a, b):      # gập quanh trục ngang trước rồi mới lệch sang bên, để co đùi sát ngực vẫn không vỡ
        g = np.arctan2(-b[..., 1], -b[..., 2]+1e-9)-np.arctan2(-a[1], -a[2]); k = np.hypot(b[..., 1], b[..., 2]); g = g*buoc(.02, .35, k); O, I = np.zeros(g.shape), np.ones(g.shape); M = np.stack([I, O, O, O, np.cos(g), np.sin(g), O, -np.sin(g), np.cos(g)], -1).reshape(g.shape+(3, 3)); return xoay(np.einsum('...ij,j->...i', M, a), b)@M
    goc = {t: np.arctan2(-d[t][..., 1], -d[t][..., 2]+1e-9) for t in 'TP'}; goc = {t: np.where(g < -2.2, g+2*pi, g) for t, g in goc.items()}; ra = {}      # góc đùi đưa ra trước
    ngang = np.arccos(np.clip((chuan_(d['T']*A((1, 1, .25)))*chuan_(d['P']*A((1, 1, .25)))).sum(-1), -1, 1)); nang = np.minimum(goc['T'], goc['P']); chung = (buoc(.35, 1.1, ngang)*buoc(.5, 1.1, nang))[..., None]      # hai đùi cùng nâng mà dạng ra: vải chùng xuống giữa hai gối như tấm rèm
    hai = (buoc(.6, 1.2, nang)*buoc(2.3, 1.8, nang))[..., None]      # cả hai đùi cùng nâng (ngồi): vải nằm xuống đùi, mép không vểnh
    def bot(h, h0, k): o = np.arccos(np.clip((h*h0).sum(-1, keepdims=True), -.999, 1)); q = np.maximum(np.sin(o), 1e-3); return np.where(o < .02, h, chuan_(np.sin((1-k)*o)/q*h+np.sin(k*o)/q*h0))      # hạ bớt về phía buông thẳng
    g = ve(np.broadcast_to(A((0, 0, -1.)), P['hang_T'].shape)); ngan = khop['vay_0_2'][2] > khop['goi_T'][2]+.02; xoe = .08 if ngan else .24      # g: phương rơi; xoe: độ loe của váy, chân nằm ngang thì vải xẹp bớt chừng này
    def xep(h, M, a):      # vải phía trên chân rơi sát xuống chân, phía dưới bị sàn hoặc ghế ép lại; hai bên vẫn xoè
        o = np.einsum('...ij,j->...i', M, A((sin(rad(a)), -cos(rad(a)), 0.))); q = (o*g).sum(-1, keepdims=True); return chuan_(h-np.tan(xoe*np.where(q < 0, -q, .7*q))*o)
    ngoi = None
    if gau is not None and ngan:      # váy dài vốn đã phủ tới cẳng chân. Váy ngắn: ngồi, quỳ một chân: hông hạ thấp, người còn thẳng, đùi đưa ra trước
        bap = {t: ve(P['goi_'+t]-P['hang_'+t]) for t in 'TP'}; cang = {t: ve(P['co_chan_'+t]-P['goi_'+t]) for t in 'TP'}; dai_c = {t: np.linalg.norm(bap[t], axis=-1)+np.linalg.norm(cang[t], axis=-1) for t in 'TP'}; cham = np.maximum(*(((bap[t]+cang[t])*g).sum(-1)/dai_c[t] for t in 'TP'))
        ngoi = {t: buoc(.88, .70, cham)*buoc(-.2, .05, cham)*buoc(.72, .95, -g[..., 2])*buoc(.7, 1.2, goc[t]) for t in 'TP'}; zk = float(khop['vay_0_2'][2]) if 'vay_0_2' in khop else gau; l1, l2 = max(1e-3, float(khop['vay_0_1'][2])-zk), max(1e-3, zk-gau)
        def phu(b, c):      # đùi, cẳng chân -> (hướng vải trên đùi, độ giãn, hướng vải rủ, độ giãn): rủ thẳng xuống, cẳng chân đưa ra trước thì nằm theo cẳng chân
            ben = chuan_(b-(b*g).sum(-1, keepdims=True)*g); tr = np.maximum((c*ben).sum(-1, keepdims=True), 0); x = (c*g).sum(-1, keepdims=True); e_ = chuan_(np.maximum(x, .02)*g+tr*ben); return chuan_(b), np.linalg.norm(b, axis=-1)*1.0/l1, e_, np.maximum(.90*(c*e_).sum(-1), .03)/l2
        PHU = {t: phu(bap[t], cang[t]) for t in 'TP'}; PHU[0] = phu((bap['T']+bap['P'])/2, (cang['T']+cang['P'])/2)
    gian = lambda M, k, om=0.: M*np.stack([np.ones(k.shape), np.ones(k.shape)*(1-om), k], -1)[..., None, :]      # giãn vải dọc theo nan; om: ép sát xuống chân
    lui = 1. if ngoi is None else 1-np.sqrt(ngoi['T']*ngoi['P'])*(1-np.clip(.92*np.minimum(*(((bap[t]+cang[t])*g).sum(-1) for t in 'TP'))/(l1+l2), .25, 1))      # ngồi sát đất: vải phía sau dồn lại trên sàn, không thò xuống dưới gấu trước
    for i, a in enumerate(NAN):
        if f'vay_{i}_1' not in ten: continue
        if a in (0, 180):      # nan giữa theo chân đưa xa hơn về phía nó, chân kia kéo lại một phần
            s = 1 if a == 0 else -1; wT = 1/(1+np.exp(np.clip(-4.5*s*(goc['T']-goc['P']), -30, 30)))[..., None]; h, h0 = chuan_(wT*d['T']+(1-wT)*d['P']), chuan_(d0['T']+d0['P']); e, e0 = chuan_(wT*c['T']+(1-wT)*c['P']), chuan_(c0['T']+c0['P'])
            h = bot(h, h0, np.maximum(chung*(.20 if ngan else .52), .10*hai) if a == 0 else np.maximum(chung*.45, .25*hai))
        else: t = 'T' if a > 0 else 'P'; h, h0, e, e0 = d[t], d0[t], c[t], c0[t]; h = bot(h, h0, .05*hai if abs(a) == 45 else .15*(buoc(.8, 1.6, goc[t])*buoc(2.3, 1.8, goc[t]))[..., None] if abs(a) == 135 else 0*hai)
        w = None
        if ngoi is not None and abs(a) <= 90:
            if a: w, (b1, k1, b2, k2) = ngoi[t], PHU[t]
            else:      # nan giữa: hai gối cùng cao thì phủ giữa hai gối, một gối thì theo gối đó
                w = np.maximum(ngoi['T'], ngoi['P']); le = np.clip(ngoi['T']-ngoi['P'], -1, 1)[..., None]; lT, lP = np.maximum(le, 0), np.maximum(-le, 0); b1, b2 = (chuan_(PHU[0][j]*(1-abs(le))+PHU['T'][j]*lT+PHU['P'][j]*lP) for j in (0, 2)); k1, k2 = (PHU[0][j]*(1-abs(le[..., 0]))+PHU['T'][j]*lT[..., 0]+PHU['P'][j]*lP[..., 0] for j in (1, 3))
            h = bot(h, b1, w[..., None])
        M = gap(h0, h); h2 = xep(h, M, a); M = xoay(h, h2)@M; ra[f'vay_{i}_1'] = G@(M if ngoi is None else gian(M, lui if abs(a) == 180 else np.maximum(lui, .7)) if w is None else gian(M, 1+(k1-1)*w, .30*w))
        if ngan: e = bot(h2, chuan_(g-.55*chuan_(h2-(h2*g).sum(-1, keepdims=True)*g)), {0: 1.}.get(a, 0)*chung); e = e if w is None else bot(e, b2, w[..., None]); M2 = xoay(h2, e)@M      # đoạn ngoài buông xuống
        else: e = e if w is None else bot(e, b2, w[..., None]); N_ = gap(e0, e); M2 = xoay(e, xep(e, N_, a) if w is None else bot(xep(e, N_, a), e, w[..., None]))@N_
        ra[f'vay_{i}_2'] = G@(M2 if ngoi is None else gian(M2, lui if abs(a) == 180 else np.maximum(lui, .7)) if w is None else gian(M2, 1+(k2-1)*w, .30*w))
    return ra

def dung_do(b, ct, da):
    """Mặc quần áo theo công thức. Trả hàm vùng phủ của các lớp để bỏ da nằm dưới."""
    m = b.m; u, U = m.u, m.U; ao, quan = ct['ao'], ct['quan']; hop_ao = (A((-m.xt-.06*u, -.36*u, m.zh*.45)), A((m.xt+.06*u, .30*u, m.zs+.14*u))); hop_q = (A((-.34*u, -.34*u, 0)), A((.34*u, .30*u, m.zw+.09*u))); h = .0150
    C = {k: tt(ct[k]) for k in ct if k.startswith('mau_') and ct[k]}; lop = []; phu = []      # lop: [(Mieng, vật liệu, vùng phủ, xoe)] từ trong ra ngoài
    vai = lambda q: np.abs(q[:, 0]); ong_tay = lambda x: (lambda q: vai(q)-x-.10*(m.zs-q[:, 2])*(vai(q) > m.xs)); gau = lambda z, cong=0.: (lambda q: z+cong*u*np.cos(q[:, 0]/(.13*U)*pi)-q[:, 2])
    def co_tr(r=.066, sau_=.026, y=-.018):      # khoét cổ: lòng chén phía trước, và ống trụ quanh cổ ở trên
        zc = m.zs+.050*u; zn = m.zs+(.044 if r > .06 else .052)*u
        def f_(q): d = np.hypot(q[:, 0]/((r+.012)*U), (q[:, 1]-.006*u)/((r+.018)*U)); return -np.minimum(ell(q, (0, y*u, zc), (r*U, (r+.004)*U, (.022+sau_)*u)), np.maximum((d-1)*r*U, zn-q[:, 2]))
        return f_
    def them(M, vls, vung=None, xoe=.03, vay=0., phu_=None, W=None): lop.append([M, vls, vung, xoe, vay, phu_, W])
    def cat_hoa(k, i):
        """Hoa tiết trên thân áo: hàm chẻ -> vật liệu i."""
        P = {'soc_ngang': [[(lambda q, z=z: q[:, 2]-z), (lambda q, z=z: z-.026*u-q[:, 2]), lambda q: vai(q)-m.xs-.02*u] for z in np.arange(m.zs-.02*u, z_nga, -.056*u)], 'soc_doc': [lambda q: np.sin(q[:, 0]*2*pi/(.045*u)+1.57)*.007*u], 'nua': [lambda q: q[:, 2]-m.zn+.02*u], 'tay': [lambda q: m.xs+.012*u-vai(q)-.35*(m.zs-q[:, 2])], 'vach_nguc': [[lambda q: q[:, 2]-m.zn-.018*u, lambda q: m.zn-.028*u-q[:, 2], lambda q: vai(q)-m.xs-.02*u]], 'hong': [lambda q: .085*U*m.f-vai(q)-9*(q[:, 2] > m.zs-.05*u)]}
        return [(g, i) for g in P.get(k, [])]
    # ---- quần
    nq = {'dai': (.012, 0., .052), 'jean': (.009, .004, .055), 'tay': (.010, .003, .045), 'the_thao': (.014, -.004, .075), 'ong_rong': (.012, .040, .038), 'bo': (.0035, 0, .06)}
    z_eo = m.zw-.030*u; quan_ = None; vd = 0
    if quan in nq or quan in ('short', 'short_the_thao', 'lung') or ao in ('yem', 'sieu_nhan', 'lien_quan'):
        r, l, zg = nq.get(quan, (.016, .010, 0)) if quan not in ('short_the_thao',) else (.020, .014, 0); k = quan
        if ao == 'ao_dai' and k == 'ong_rong': r, l = .001, .044      # dưới tà áo thì quần gọn, chỉ xoè ở ống
        if ao == 'sieu_nhan' and quan not in nq: k, (r, l, zg) = 'bo', nq['bo']
        fq = truong_quan(m, .0065 if k != 'bo' else .0035, r, l, 0 if k == 'bo' else 1.); c1_ = C['mau_ao'] if ao == 'lien_quan' else C['mau_quan']; zd = max(zg*u, giay_f(m, ct['giay'])[1]-.075*u if ct['giay'] in ('ung', 'sieu_nhan') else 0) if k in nq else m.zg+(.045 if k != 'lung' else -.10)*u; c1, c2 = c1_, C['mau_quan2']; to = []
        if quan in ('the_thao', 'short_the_thao'): to = [([lambda q: q[:, 1]-.016*u, lambda q: -.008*u-q[:, 1], lambda q: m.xh-vai(q)], 1)]
        if k in nq and k not in ('bo', 'the_thao', 'jean') or quan in ('short', 'lung'): to.append((lambda q: q[:, 2]-zd-.016*u, 3))
        if quan == 'jean': to = [(lambda q: q[:, 2]-zd-.020*u, 2)]
        cut = [lambda q: q[:, 2]-z_eo, lambda q: zd-q[:, 2]]; M = may_lop(m, fq, cut, 2, h, to, .004*u, .035*u, hop_q); R = lambda q, zd=zd: np.maximum(q[:, 2]-z_eo, zd-q[:, 2])
        if ao == 'ao_dai':      # phía trong đùi và gối luôn khuất giữa hai tà: bỏ, kẻo co gối thì đâm qua tà
            g = M.v[M.t].mean(1); giu = ~((abs(g[:, 0]) < .125*u) & (g[:, 1] < .03*u) & (g[:, 2] < m.zh+.01*u) & (g[:, 2] > .19*m.H+.03*u)); d, t_ = np.unique(M.t[giu], return_inverse=True); M = Mieng(M.v[d], t_.reshape(-1, 3), M.m[giu], None if M.c is None else M.c[d], M.w[d])
        them(M, [vl(c1, .8), vl(c2, .8), vl(lai_mau(c1, (1, 1, 1), .22), .8), vl(dam(c1, .84), .85)], R); quan_ = fq
        if quan in ('jean', 'tay', 'short', 'dai', 'lung') and ao not in ('yem', 'lien_quan'):      # thắt lưng
            v = vay_loe(m, lambda q: fq(q), z_eo+.002*u, z_eo-.026*u, 0, n=40, hang=3, ho=.0025)[0]; them(v, [vl(C.get('mau_day_lung') or (.05, .028, .018), .5)]); q = da_giac(lambda q: fq(q)-.0035*u, [(-.014*u, z_eo-.024*u), (.014*u, z_eo-.024*u), (.014*u, z_eo), (-.014*u, z_eo)], .0035*u, .012*u); them(q, [vl((.75, .62, .30), .3, .8)])
    co_vay = quan in ('vay_ngan', 'vay_dai', 'vay_xep') or ao in ('vay_lien', 'dam_cong_chua', 'ca_si_nu')
    if co_vay or quan == 'lot':
        fq = truong_quan(m, .0015, 0, 0, 0); zd = m.zh-.115*u if not co_vay else m.zg+.095*u      # mặc váy: quần trong dài gần gối, cùng màu váy, váy bay kiểu nào cũng kín
        M = may_lop(m, fq, [lambda q: q[:, 2]-z_eo, lambda q: zd-q[:, 2]], 1, .0220, (), .003*u, .02*u, hop_q); them(M, [vl(dam(C['mau_quan'] if quan.startswith('vay') else C['mau_ao2'] if ao == 'dam_cong_chua' else C['mau_ao'], .92 if co_vay else .75), .8)], lambda q, zd=zd: np.maximum(q[:, 2]-z_eo, zd-q[:, 2]), phu_={} if co_vay else None); quan_ = quan_ or fq      # phu_={}: không bị bỏ dù nằm khuất dưới váy
    def vay(f_, z0, z1, loe, mau, mau2, xep=0, bien=0., them_vien=True, hang=12):
        M, (Z, a, V) = vay_loe(m, f_, z0, z1, loe, xep, bien, 60 if xep < 9 else 72, hang, ho=.017 if z1 < m.zg-.2*(m.zh-m.zg) else .010); dai_ = max(0., min(1., (m.zg-z1)/(.25*u)+.3)); vls = [vl(mau, .75), vl(mau2, .75)]
        if them_vien: n = len(a); zz = M.w[M.t][:, :, 2].min(1); M.m[zz < Z[-1]+(Z[-3]-Z[-1])*.55] = 1
        them(M, vls, lambda q: np.maximum(z1+.16*u-q[:, 2], q[:, 2]-z0), .085, 1., nan_vay(m, b, M.w, z1)); m.gau_vay = min(getattr(m, "gau_vay", 9.), float(z1)); return M
    # ---- áo
    c1, c2 = C['mau_ao'], C['mau_ao2']; hinh_f = None; z_nga = m.zh-.015*u; vd1 = [vl(c1, .8), vl(c2, .8)]; ht = cat_hoa(ct['hoa_tiet'], 1); co_cao = False
    MV = {}
    def ao_thuong(tay, zg, day=.009, rong_=.010, loe=.010, cat_co=None, mau=None, to=(), vien=True, cong=0., nhan=1., h_=h, them_cat=(), xoe=.05, vung_them=None, vls=None):
        f_ = truong_ao(m, day, rong_, max(tay, .02), loe, nhan); xo = m.xs+(m.xt-m.xs)*tay+(.006*u if tay >= .98 else 0); cut = [gau(zg, cong), *([ong_tay(xo)] if tay > .05 else [lambda q: np.minimum(vai(q)-m.xs+.030*u-.10*(m.zs-q[:, 2]), q[:, 2]-m.zs+.16*u)]), cat_co or co_tr(), *them_cat]; T = list(to)
        if vien:
            if tay > .05: T.append((lambda q: xo-(.022 if tay < .98 else .034)*u-vai(q)-.10*(m.zs-q[:, 2])*0, 1))
        v_ = list(vls or vd1)
        if not vien and tay > .05: T.append((lambda q: xo-.014*u-vai(q), 2))      # đường may cửa tay và gấu
        if not vien or vls: T.append((lambda q: q[:, 2]-zg-.014*u+(cong*u*np.cos(q[:, 0]/(.13*U)*pi) if cong else 0)*-1, 2))
        v_ = v_[:2]+[vl(dam(MV.get('ma', c1), .86), .85)]+v_[3:]
        M = may_lop(m, f_, cut, 2, h_, T, .005*u, .03*u, hop_ao); R = lambda q: np.max([c(q) for c in cut], 0); them(M, v_, R, xoe); return f_, R
    if ao in ('ao_thun', 'the_thao', 'ba_lo', 'len', 'ao_ni', 'soc_thuy_thu'):
        tay = {'ao_thun': .40, 'the_thao': .36, 'ba_lo': 0., 'len': 1., 'ao_ni': 1., 'soc_thuy_thu': .40}[ao]; d_ = {'len': .014, 'ao_ni': .016}.get(ao, .009); hinh_f, R = ao_thuong(tay, z_nga-(.012*u if ao != 'ao_ni' else -.01*u), d_, .012 if ao != 'ba_lo' else .006, .012 if tay < .9 else .004, co_tr(.066 if ao != 'ba_lo' else .078, .026 if ao != 'ba_lo' else .045), to=ht+[(lambda q: q[:, 2]-z_nga-.018*u, 1)]*(ao in ('len', 'ao_ni')), vien=ao in ('the_thao', 'soc_thuy_thu', 'len', 'ao_ni') or ct['hoa_tiet'] == 'vien')
        r = .068 if ao != 'ba_lo' else .080
        if ao != 'ba_lo':      # bo cổ tròn
            q = vong_co(m, hinh_f, co_tr(.066, .026), 41)[:-1]; w = ong_theo(np.concatenate([q, q[:2]]), (.0065 if ao != 'len' else .010)*u, 6, 1., A((0, 0, 1.))); them(Mieng(w, bang(42, 6), 0, None, np.repeat(np.concatenate([q, q[:2]]), 6, 0)), [vl(c2 if ao in ('the_thao', 'len') or ct['hoa_tiet'] == 'vien' else dam(c1, .82), .8)])
        if ao == 'ao_ni':      # mũ trùm nằm sau gáy, dây rút, túi bụng
            fm = lambda q: np.maximum(smin(.03*u, ell(q, (0, .070*u, m.zs+.026*u), (.098*U, .060*u, .052*u)), np.abs(ell(q, (0, .012*u, m.zs+.030*u), (.090*U, .082*U, .040*u)))-.012*u), -ell(q, (0, .036*u, m.zs+.085*u), (.066*U, .068*u, .056*u))); v, t = khoi(fm, A((-.14*U, -.10*U, m.zs-.05*u)), A((.14*U, .16*u, m.zs+.11*u)), .0125*u, 3); them(Mieng(v, t, 0, None, np.c_[v[:, :2], np.minimum(v[:, 2], m.zs+.002*u)]), [vl(dam(c1, .93), .85)])
            for s in (1, -1): x = s*.026*u; z = np.linspace(m.zs+.004*u, m.zs-.095*u, 7); y = mat_truoc(hinh_f, np.full(7, x), z, -.36, .05); P = np.stack([np.full(7, x), y-.003*u, z], 1); them(Mieng(ong_theo(P, .0035*u, 5), bang(7, 5), 0), [vl(c2, .7)])
            a = [(-.075, .035), (.075, .035), (.100, -.045), (-.100, -.045)]; them(da_giac(hinh_f, [(x*U, m.zw-.035*u+z*u) for x, z in a], .005*u, .018*u), [vl(dam(c1, .86), .85)])
    if ao in ('bo_doi', 'canh_sat', 'so_mi', 'hoc_sinh', 'polo', 'bac_si', 'vest', 'so_mi_dai', 'ba_ba', 'dau_bep', 'cong_nhan', 'ca_si', 'phuc_vu'):
        dai = ao in ('bo_doi', 'canh_sat', 'vest', 'so_mi_dai', 'ba_ba', 'dau_bep', 'bac_si', 'ca_si', 'cong_nhan', 'phuc_vu'); trang = (.88, .89, .92)
        ma = {'vest': C.get('mau_so_mi', trang), 'bac_si': C.get('mau_so_mi', tt('#9cc7e8')), 'ca_si': C.get('mau_so_mi', (.03, .03, .035)), 'cong_nhan': c1, 'phuc_vu': C.get('mau_so_mi', trang)}.get(ao, c1); trong_quan = ao in ('canh_sat', 'hoc_sinh', 'vest', 'phuc_vu') and not ct.get('bo_ngoai'); nep = dam(ma, .80)
        tay = 1. if dai else .42; to = list(ht); MV['ma'] = ma
        hinh_f, R = ao_thuong(tay, (z_eo-.020*u) if trong_quan else z_nga-.030*u, .0085, .012 if ao not in ('ba_ba', 'dau_bep') else .016, .006 if dai else .013, co_tr(.056, .010, 0), vls=[vl(ma, .8), vl(c2 if ao in ('polo', 'dau_bep') else nep, .8)], to=to, vien=ao in ('polo', 'so_mi_dai', 'dau_bep', 'ba_ba'), cong=.010 if ao in ('so_mi', 'so_mi_dai') else 0)
        if ao not in ('dau_bep', 'ba_ba'): khoac_ = ao in ('vest', 'bac_si', 'ca_si', 'cong_nhan', 'phuc_vu') or ct['khoac'] != 'khong'; them(co_ao(m, hinh_f, co_tr(.056, .010, 0), **(dict(to=.42, nam=.0030, cao=.030, truoc=True) if khoac_ else {})), [vl(c2 if ao == 'polo' else dam(ma, .90), .8)])
        elif ao == 'dau_bep': them(co_ao(m, hinh_f, co_tr(.056, .010, 0), 'dung', .020, .009), [vl(c2, .8)])
        nep_z = (m.zs-.012*u, (z_eo if trong_quan else z_nga)-.020*u) if ao != 'polo' else (m.zs-.012*u, m.zn-.015*u)
        if ao == 'dau_bep':      # hai hàng nút, vạt chéo
            for x in (-.040*U, .040*U): them(nut(m, hinh_f, np.linspace(m.zs-.045*u, m.zw-.035*u, 5), 0, .0075, x), [vl(c2, .5)])
            P = [(.055*U, m.zs-.020*u), (.058*U, m.zw), (.050*U, z_nga)]; them(da_giac(hinh_f, net_ve(P, .0016*u), .0018*u, .014*u), [vl(nep, .8)])
        else:
            them(da_giac(hinh_f, net_ve([(0, nep_z[0]), (0, nep_z[1])], .0095*u), .0022*u, .016*u), [vl(dam(ma, .93), .8)])
            if ao not in ('vest', 'ca_si'): them(nut(m, lambda q: hinh_f(q)-.0022*u, np.linspace(nep_z[0]-.020*u, nep_z[1]+.022*u, 5 if ao != 'polo' else 3), 0), [vl(C.get('mau_nut') or (.85, .85, .82), .35)])
        if ao in ('bo_doi', 'canh_sat'):      # cầu vai trơn, không phù hiệu; thắt lưng da ngoài áo; cà vạt
            for s in (1, -1): them(cau_vai(m, hinh_f, s), [vl(c2, .6), vl(tt('#d9b24a'), .3, .4)])
            if ao == 'bo_doi': g_ = lambda q: np.minimum(hinh_f(q), quan_(q) if quan_ else 9); zb = m.zw-.004*u; them(vay_loe(m, g_, zb+.016*u, zb-.018*u, 0, n=44, hang=3, ho=.003)[0], [vl(tt('#5a3a20'), .5)]); them(da_giac(lambda q: g_(q)-.005*u, [(-.022*u, zb-.019*u), (.022*u, zb-.019*u), (.022*u, zb+.017*u), (-.022*u, zb+.017*u)], .004*u, .012*u), [vl(tt('#d9b24a'), .3, .4)])
            else: z0 = m.zs+.012*u; them(da_giac(lambda q: hinh_f(q)-.003*u, [(-.011*u, z0), (.011*u, z0), (.0075*u, z0-.022*u), (.018*u, m.zw+.050*u), (0, m.zw+.024*u), (-.018*u, m.zw+.050*u), (-.0075*u, z0-.022*u)], .004*u, .012*u), [vl(C.get('mau_ca_vat') or dam(c2, .8), .6)])
        if ao in ('so_mi', 'so_mi_dai', 'hoc_sinh', 'ba_ba', 'bo_doi', 'canh_sat'):
            for s in ((1,) if ao not in ('ba_ba', 'bo_doi', 'canh_sat') else (1, -1)): x, z = .060*U*s, (m.zn-.010*u if ao != 'ba_ba' else m.zw-.060*u); r = .024*u if ao != 'ba_ba' else .034*u; them(da_giac(hinh_f, [(x-r, z+r), (x+r, z+r), (x+r, z-r*.7), (x, z-r*1.15), (x-r, z-r*.7)], .0028*u, .012*u), [vl(dam(ma, .90), .8)])
        if ao == 'hoc_sinh':      # khăn quàng đỏ, phù hiệu
            do = vl(C.get('mau_khan') or tt('#d8202a'), .7); fk_ = lambda q: hinh_f(q)-.004*u; q = vong_co(m, lambda q: hinh_f(q)-.010*u, co_tr(.078, .040, -.030), 26, .004*u); q[:, 2] += .003*u; z0 = q[0, 2]+.017*u; them(da_giac(fk_, tron(.013*u, 0, z0-.020*u, 10), .008*u, .008*u), [do])
            for s in (1, -1): them(da_giac(fk_, [(s*.004*u, z0-.022*u), (s*.018*u, z0-.022*u), (s*.050*u, z0-.120*u), (s*.026*u, z0-.128*u)], .005*u, .012*u), [do])
            them(Mieng(ong_theo(q, .0095*u*np.interp(np.linspace(0, 1, 26), [0, .15, .85, 1], [.9, 1.1, 1.1, .9]), 7, 1., A((0, 0, 1.))), bang(26, 7), 0, None, np.repeat(q, 7, 0)), [do])
        if ao in ('vest', 'phuc_vu'):
            if ct.get('ca_vat', 'ca_vat') == 'no' or ao == 'phuc_vu':
                z0 = m.zs+.006*u; no = [(0, .004), (.030, .016), (.030, -.016), (0, -.004), (-.030, -.016), (-.030, .016)]; them(da_giac(lambda q: hinh_f(q)-.004*u, [(x*u, z0+z*u) for x, z in no], .009*u, .009*u), [vl(C.get('mau_ca_vat') or tt('#8b1e2d'), .5)])
            elif ct.get('ca_vat', 'ca_vat') != 'khong':
                z0 = m.zs+.012*u; them(da_giac(lambda q: hinh_f(q)-.003*u, [(-.011*u, z0), (.011*u, z0), (.0075*u, z0-.022*u), (.019*u, m.zw+.030*u), (0, m.zw+.002*u), (-.019*u, m.zw+.030*u), (-.0075*u, z0-.022*u)], .004*u, .012*u), [vl(C.get('mau_ca_vat') or tt('#8b1e2d'), .5)])
    khoac_ngoai = ao in ('vest', 'bac_si', 'ca_si', 'phuc_vu', 'cong_nhan') or ct['khoac'] != 'khong'
    if khoac_ngoai:      # áo khoác mở trước
        k = ct['khoac'] if ct['khoac'] != 'khong' else ao; ck = {'vest': c1, 'bac_si': (.90, .92, .95), 'ca_si': c1, 'cong_nhan': c2, 'phuc_vu': c1}.get(k, C.get('mau_khoac', c1)); khong_tay = k in ('cong_nhan', 'phuc_vu', 'ghi_le'); mo_ = {'vest': (m.zw-.005*u, .055), 'bac_si': (m.zw+.02*u, .060), 'cong_nhan': (m.zh*0, .030), 'phuc_vu': (m.zw+.045*u, .050), 'ca_si': (m.zh*0, .045), 'ao_khoac': (m.zh*0, .040), 'ghi_le': (m.zw+.045*u, .05)}.get(k, (m.zh*0, .040))
        zg = {'vest': z_nga-.055*u, 'bac_si': m.zg+.02*u, 'ca_si': z_nga-.01*u, 'cong_nhan': z_nga-.010*u, 'phuc_vu': z_eo-.035*u, 'ghi_le': z_eo-.035*u}.get(k, z_nga); zv, xv = mo_; zt = m.zs+.020*u
        def ho(q, k=k, zv=zv, zt=zt, xv=xv):      # khe mở phía trước: chữ V rồi hai vạt
            x, z = vai(q), q[:, 2]; r = np.where(z > zv, .004*u+(xv*U-.004*u)*np.clip((z-zv)/(zt-zv), 0, 1.2)**1. if zv > 0 else (xv*.55+.45*xv*buoc(m.zw, zt, z))*U, np.where(z < m.zw-.045*u, .030*u*np.clip((m.zw-.045*u-z)/(.10*u), 0, 1.6)*(k in ('vest', 'bac_si')), 0)-(.001*u if zv > 0 else 0)); return np.where(q[:, 1] < .01*u, r-x, -9.)
        day_ = .0150 if k != 'cong_nhan' else .0165; f0 = truong_ao(m, day_, .014, .99, .005 if k != 'ca_si' else .009, .8); fk = lambda q: f0(q)-.045*u*(k == 'bac_si')*buoc(m.zw, zg, q[:, 2])*1. if k != 'bac_si' else smin(.03*u, f0(q), ell(q, (0, .008*u, (m.zh+zg)/2), (.150*U*m.f, .115*U*m.f, (m.zh-zg)*.95)))-.004*u
        cut = [gau(zg), (lambda q: np.minimum(vai(q)-m.xs+.016*u-.10*(m.zs-q[:, 2]), q[:, 2]-m.zs+.16*u)) if khong_tay else ong_tay(m.xs+(m.xt-m.xs)*(.955 if k != 'ao_khoac' else .97)), co_tr(.060, .014, .004), ho]; vk = [vl(ck, .75 if k != 'ca_si' else .35, bong=.0 if k != 'ca_si' else .5), vl(dam(ck, .72), .7), vl((.80, .82, .84), .35, .2, sang=.12)]; to = []
        if k == 'cong_nhan': to = [([lambda q: q[:, 2]-m.zw-.027*u, lambda q: m.zw-.003*u-q[:, 2]], 2)]
        M = may_lop(m, fk, cut, 3, h*1.12, to, .005*u, .03*u, (A((hop_ao[0][0], hop_ao[0][1], zg-.03*u)), hop_ao[1])); R = lambda q: np.max([c(q) for c in cut], 0); them(M, vk, R, .06 if k != 'bac_si' else .085, .0 if k != 'bac_si' else .5)
        if k in ('vest', 'bac_si', 'ca_si', 'phuc_vu'):      # ve áo
            zd = max(zv, m.zw+.02*u); n1, n2 = zt-.030*u, zt-.066*u; r_ = lambda z: float(-ho(A([[0, -.05, z]]))[0])*-1; X = lambda z: float(np.interp(z, [zd, zt], [.004*u, xv*U])); 
            for s in (1, -1): P = [(X(zd)+.001*u, zd), (X(n1)+.001*u, n1), (X(n1)+.026*u, n1-.004*u), (X(n1)+.030*u, n1-.024*u), (X(n2)+.022*u, n2), (X(n2)+.040*u, n2+.004*u), (X(n2)+.036*u, n2-.020*u)] if zv > 0 else [(X(zd)+.016*u, zd), (X(n1)*.95, n1), (X(n1)+.040*u, n1-.014*u), (X(n2)+.046*u, n2-.02*u)]; them(da_giac(fk, [(s*x, z) for x, z in P], .0085*u, .011*u), [vl(dam(ck, .80) if k != 'bac_si' else dam(ck, .93), .8, bong=.3 if k == 'ca_si' else 0)])
            them(co_ao(m, fk, co_tr(.060, .014, .004), cao=.022, ho=.066, to=.95, nhon=.25), [vk[0]])
            if zv > 0: them(nut(m, fk, np.linspace(zv-.012*u, zv-.070*u, 2 if k != 'bac_si' else 3), 0, .0075, .012*u), [vl(dam(ck, .45) if k != 'bac_si' else (.6, .62, .66), .3)])
        if k == 'cong_nhan':
            for s in (1, -1): them(da_giac(fk, net_ve([(s*.086*U, m.zs-.030*u), (s*.082*U, m.zw+.030*u)], .0125*u), .0030*u, .011*u), [vk[2]])
        if k in ('bac_si', 'ao_khoac', 'vest'):
            for s in (1, -1): z = m.zw-(.075 if k != 'bac_si' else .095)*u; them(da_giac(fk, [(s*x*U, z+y*u) for x, y in ((.062, .016), (.108, .016), (.108, .002 if k == 'vest' else -.040), (.062, .002 if k == 'vest' else -.040))], .003*u, .014*u), [vl(dam(ck, .84 if k != 'bac_si' else .92), .6)])
        if k == 'bac_si': them(da_giac(fk, [(x*U, m.zn+z*u) for x, z in ((.066, .012), (.100, .012), (.100, -.026), (.066, -.026))], .003*u, .012*u), [vl(dam(ck, .92), .6)]); ong_nghe(m, fk, them)
        hinh_f = fk if k in ('cong_nhan',) else hinh_f
    if ao == 'lien_quan':      # áo liền quần em bé: nút bấm dọc thân, yếm dãi
        hinh_f, R = ao_thuong(1., z_eo-.040*u, .0085, .008, .004, to=ht); g_ = lambda q: np.minimum(hinh_f(q), quan_(q)); them(vay_loe(m, g_, z_eo+.004*u, z_eo-.020*u, 0, n=40, hang=3, ho=.004)[0], [vl(dam(c1, .96), .8)]); them(nut(m, hinh_f, np.linspace(m.zs-.085*u, m.zw+.01*u, 3), 0, .008), [vl(c2, .5)])
        w_ = vong_co(m, hinh_f, co_tr(.066, .026), 41)[:-1]; them(Mieng(ong_theo(np.concatenate([w_, w_[:2]]), .0075*u, 6, 1., A((0, 0, 1.))), bang(42, 6), 0, None, np.repeat(np.concatenate([w_, w_[:2]]), 6, 0)), [vl(c2, .8)])
        a = np.linspace(0, 2*pi, 22, endpoint=False); them(da_giac(hinh_f, np.stack([.056*U*np.sin(a), m.zs-.050*u+.046*u*np.cos(a)*(1-.25*(np.cos(a) > 0))], 1), .0045*u, .012*u), [vl(c2, .8)]); them(da_giac(hinh_f, tim(.020*u, 0, m.zs-.058*u), .0062*u, .010*u), [vl(C['mau_hinh'], .7)])
    if ao in ('ao_dai',):
        zt = m.zw+.010*u; hinh_f, R = ao_thuong(1., zt-.012*u, .0062, .001, .012, co_tr(.056, .006, 0), to=ht, vien=False, nhan=.5); them(co_ao(m, hinh_f, co_tr(.056, .006, 0), 'dung', .034, .005), [vl(c1, .7)]); co_cao = True
        fd = lambda q: np.minimum(hinh_f(q), (quan_(q) if quan_ else 9)+.0); zd = .19*m.H
        for ten, g in (('truoc', (-1.42, 1.42)), ('sau', (pi-1.42, pi+1.42))):
            M, (Z, a, V) = vay_loe(m, fd, zt, zd, .012, 0, 0, 27, 17, g, .0105); w = M.w; q = buoc(m.zh-.02*u, zd, w[:, 2]); M.v[:, 1] += (-1 if ten == 'truoc' else 1)*.022*u*np.exp(-(w[:, 0]/(.085*u))**2)*buoc(m.zh, m.zg+.10*u, w[:, 2]); tr = (w[:, 0] >= 0)*1.; ps = .30*buoc(m.zg-.02*u, zd, w[:, 2])*buoc(.11*u, .17*u, abs(w[:, 0])); s_ = -1 if ten == 'truoc' else 1; k2 = buoc(m.zg+.06*u, m.zg-.10*u, w[:, 2]); P = {}
            for bn, t_, sg in (('T', tr, 1), ('P', 1-tr, -1)):
                n1, n2 = f'phu_ta_{ten}_{bn}_1', f'phu_ta_{ten}_{bn}_2'; b.khop_phu(n1, (sg*m.xh, s_*.09*u, m.zh-.03*u), 'hang_'+bn); b.khop_phu(n2, (sg*m.xh, s_*.09*u, m.zg), 'goi_'+bn); P[n1], P[n2] = ps*t_*(1-k2), ps*t_*k2
            if ten == 'truoc':      # một chân co một chân thẳng thì vải xiên mạnh, lớp lót lật ra ngoài thành vết rách: bỏ lớp lót ở vùng khuất đó
                lot = (M.t >= len(w)//2).all(1); g_ = w[M.t].mean(1); M.t = M.t[~(lot & (abs(g_[:, 0]) < .125*u) & (g_[:, 2] < m.zh+.03*u) & (g_[:, 2] > zd+.05*u))]; M.m = np.zeros(len(M.t), int)
            Wt = trong_so(m, w, xoe=.11, vay=.001)      # vải chỉ uốn cong qua gối, không gập gắt như da. Mỗi đỉnh tối đa 4 khớp: giữa tà theo hai chân, hai bên mới có khớp đung đưa
            if ten == 'truoc': mem = buoc(m.zh-.10*u, m.zg+.10*u, w[:, 2])[:, None]; Wt = Wt*(1-mem)+mem*np.mean([trong_so(m, w+A((0, 0, d_*u)), xoe=.11, vay=.001) for d_ in np.linspace(-.13, .09, 9)], 0)
            them(M, [vl(c1, .7)], None, .078, .001, P, Wt)
        if ct['hoa_tiet'] == 'hoa':      # hoa thêu trên ngực và tà
            rs = np.random.RandomState(3); vh = [vl(c2, .7), vl(C['mau_hinh'], .7)]
            for x, z, r in ((.045, m.zn+.030*u, .020), (.070, m.zn-.012*u, .014), (.028, m.zn-.035*u, .012), (-.02, m.zw-.0*u, .013)): them(da_giac(hinh_f, sao(r*u, 5, .62, x*U, z), .0016*u, .010*u), vh[:1]); them(da_giac(hinh_f, tron(r*.3*u, x*U, z, 8), .0026*u, .010*u), vh[1:])
    if ao in ('vay_lien', 'dam_cong_chua', 'ca_si_nu', 'yem'):
        if ao == 'yem':      # áo trong và yếm liền quần
            hinh_f, R = ao_thuong(.42, z_eo-.03*u, .0085, .010, .011, vls=[vl(c2, .8), vl(dam(c2, .8), .8)], to=cat_hoa(ct['hoa_tiet'], 1)); fy = lambda q: np.minimum(hinh_f(q), quan_(q))-.0065*u; zy = m.zn-.012*u; cq = C['mau_quan']; X = .070*U
            M = may_lop(m, fy, [lambda q: q[:, 2]-zy, lambda q: z_eo-.045*u-q[:, 2], lambda q: np.minimum(q[:, 2]-m.zw-.015*u, np.maximum(vai(q)-X-.35*np.maximum(zy-.03*u-q[:, 2], 0), q[:, 1]))], 1, h, (), .004*u, .02*u, hop_ao); them(M, [vl(cq, .8)], None)
            for s in (1, -1):
                k = np.linspace(0, 1, 15); q = np.stack([s*(X*.80+.004*u*np.sin(pi*k)-.030*u*np.clip(k-.6, 0, 1)), np.interp(k, [0, .45, .55, 1], [-.13, -.02, .03, .12])*u, np.interp(k, [0, .45, .55, 1], [zy-.02*u, m.zs+.06*u, m.zs+.06*u, m.zw+.0*u])], 1); q = chieu(hinh_f, q, .0065*u, 12); T_ = np.gradient(q, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; e = .001; G = np.stack([hinh_f(q+x)-hinh_f(q-x) for x in np.eye(3)*e], 1); G /= np.linalg.norm(G, axis=1)[:, None]; B = np.cross(T_, G); r = .013*u; V = np.concatenate([q-B*r, q-B*r+G*.003*u, q+B*r+G*.003*u, q+B*r]).reshape(4, 15, 3).transpose(1, 0, 2).reshape(-1, 3); t = bang(15, 4); e_ = V[t[4*6+1]]; t = t if np.cross(e_[1]-e_[0], e_[2]-e_[0])@G[6] > 0 else t[:, ::-1]; them(Mieng(V, t, 0, None, np.repeat(q, 4, 0)), [vl(dam(cq, .92), .8)]); them(nut(m, fy, [zy-.016*u], 0, .0095, s*X*.80), [vl(tt('#f2c14e'), .3, .6)])
            them(da_giac(fy, [(x*U, m.zw+.03*u+z*u) for x, z in ((-.040, .030), (.040, .030), (.036, -.026), (-.036, -.026))], .004*u, .014*u), [vl(dam(cq, .85), .8)]); hinh_f = fy
        else:
            bo = ao == 'ca_si_nu'; tay = .0 if ao != 'dam_cong_chua' else .22; zt = m.zw-.004*u; hinh_f, R = ao_thuong(tay, zt-.030*u, .0085 if tay == 0 else .0075, .0, .034 if ao == 'dam_cong_chua' else 0, co_tr(.078, .040), to=ht, vien=ao == 'dam_cong_chua', nhan=.3)
            z1 = {'vay_lien': m.zg+.045*u, 'dam_cong_chua': .055*u, 'ca_si_nu': m.zg+.075*u}[ao]; xep, bien, loe = {'vay_lien': (12, .009, .105), 'dam_cong_chua': (9, .016, .215), 'ca_si_nu': (15, .010, .115)}[ao]; vay(hinh_f, zt, z1, loe*(1 if m.tuoi > 5 else .75), c1, c2, xep, bien, True, 15)
            if ao == 'dam_cong_chua': vay(lambda q: hinh_f(q)-.004*u, zt, m.zg+.02*u, .150, c2, c2, 7, .014, False, 9)
            v = vay_loe(m, lambda q: hinh_f(q)-.004*u, zt+.014*u, zt-.012*u, .002, n=44, hang=3, ho=.006)[0]; them(v, [vl(C.get('mau_day_lung') or c2, .6)]); no = [(0, .006), (.034, .022), (.034, -.018), (0, -.004), (-.034, -.018), (-.034, .022)]
            if ct.get('no_eo', ao != 'ca_si_nu'): them(da_giac(lambda q: hinh_f(q)-.012*u, [(x*u, zt+z*u) for x, z in no], .008*u, .010*u, True), [vl(C.get('mau_day_lung') or c2, .6)])
    if ao == 'sieu_nhan':
        hinh_f, R = ao_thuong(1., z_eo-.045*u, .0045, 0., 0., co_tr(.055, .004, 0), to=[(lambda q: m.xt-.075*u-vai(q), 1)], vien=False, nhan=0); them(da_giac(hinh_f, [(-.062*U, m.zn+.052*u), (.062*U, m.zn+.052*u), (.066*U, m.zn+.010*u), (0, m.zn-.066*u), (-.066*U, m.zn+.010*u)], .0022*u, .011*u), [vl(c2, .5)]); them(da_giac(hinh_f, {'sao': sao(.036*u, 5, .45, 0, m.zn+.004*u), 'tim': tim(.034*u, 0, m.zn+.004*u)}.get(ct['hinh_ao'], soi_set(.046*u, 0, m.zn-.002*u)), .0040*u, .010*u), [vl(C['mau_hinh'], .4)])
        v = vay_loe(m, lambda q: np.minimum(hinh_f(q), quan_(q)), z_eo+.006*u, z_eo-.026*u, 0, n=44, hang=3, ho=.004)[0]; them(v, [vl(C['mau_hinh'], .4)]); them(da_giac(lambda q: np.minimum(hinh_f(q), quan_(q))-.004*u, tron(.021*u, 0, z_eo-.010*u, 12), .004*u, .012*u), [vl(c2, .4)])
        ch = C.get('mau_khoac', c2); a = np.linspace(-1, 1, 15); hang = 15; Zc = np.linspace(m.zs+.022*u, m.zg-.02*u, hang); V = []
        for i, z in enumerate(Zc):
            q = i/(hang-1); r = (.105+.115*q**.8)*U*m.f; x = a*r; y0 = mat_truoc(lambda p: hinh_f(p*A((1, -1, 1))), np.clip(x, -.115*U, .115*U), np.full(15, min(max(z, m.zh), m.zs+.0*u)), -.4, .06)*-1; y = np.maximum(y0, .055*u if i > 1 else -1)+(.010+.115*q**1.1)*u+.014*u*q*np.cos(a*9.5); V.append(np.stack([x, y, np.full(15, z)], 1))
        V[0][:, 2] += .012*u*(1-a*a); P = np.concatenate(V); t = bang(hang, 15, False); e = P[t[40]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[1] > 0 else t[:, ::-1]; n_ = phap(P, t); q = np.repeat(np.linspace(0, 1, hang), 15); w = P.copy(); w[:, 2] = m.zs-.03*u; w[:, 0] *= .3
        W = np.zeros((2*len(P), len(TEN_KHOP))); W[:, CS['nguc']] = 1; ks = {}; cu = 'nguc'; z = [m.zs, m.zw+.03*u, m.zh-.02*u]
        for i in range(3): b.khop_phu(f'phu_choang_{i+1}', (0, .10*u, z[i]), cu); cu = f'phu_choang_{i+1}'
        g = [buoc(.05, .28, q), buoc(.28, .55, q), buoc(.60, .85, q)]; ks = {'phu_choang_1': g[0]*(1-g[1]), 'phu_choang_2': g[1]*(1-g[2]), 'phu_choang_3': g[2]}; b.them(Mieng(np.concatenate([P, P-n_*.004*u]), np.concatenate([t, t[:, ::-1]+len(P)]), np.r_[np.zeros(len(t), int), np.ones(len(t), int)]), [vl(ch, .6), vl(dam(ch, .7), .6)], W, {x: np.tile(y, 2) for x, y in ks.items()})
        for s in (1, -1): b.them(Mieng(*tien_o((s*.085*U, float(mat_truoc(hinh_f, s*.085*U, m.zs+.004*u, -.3, .05))-.002*u, m.zs+.004*u), .014*u)), [vl(C['mau_hinh'], .3, .5)])
    if quan in ('vay_ngan', 'vay_dai', 'vay_xep') and quan_:
        z1 = m.zg+(.05 if quan != 'vay_dai' else -.20)*u; xep, bien, loe = (16, .007, .060) if quan == 'vay_xep' else (8, .007, .075) if quan == 'vay_ngan' else (10, .012, .110); vay(lambda q: np.minimum(quan_(q), hinh_f(q)+.004*u) if hinh_f else quan_(q), z_eo+.006*u, z1, loe, C['mau_quan'], C['mau_quan2'], xep, bien, ct.get('vien_vay', True), 13)
        v = vay_loe(m, lambda q: np.minimum(quan_(q), hinh_f(q)+.004*u) if hinh_f else quan_(q), z_eo+.014*u, z_eo-.012*u, 0, n=44, hang=3, ho=.012)[0]; them(v, [vl(dam(C['mau_quan'], .8), .6)])
    # ---- tạp dề, hình trước ngực, số áo
    if ct.get('tap_de'):
        f_ = lambda q: np.minimum(hinh_f(q), quan_(q) if quan_ else 9)-.006*u; ck = C.get('mau_tap_de') or (.9, .9, .92); zt, zd = m.zn+.005*u, m.zg+.08*u
        M = may_lop(m, lambda q: smin(.05*u, f_(q), ell(q, (0, -.01*u, (m.zh+zd)/2), (.135*U*m.f, .10*U*m.f, .20*u)))-.002*u, [lambda q: q[:, 2]-zt, lambda q: zd-q[:, 2], lambda q: q[:, 1]-.012*u, lambda q: vai(q)-np.interp(q[:, 2], [m.zw-.02*u, m.zw+.03*u, zt], [.20, .100, .066])*U], 1, h, (), .004*u, .012*u, (A((-.3*u, -.36*u, zd-.03*u)), A((.3*u, .1*u, zt+.03*u)))); them(M, [vl(ck, .8)], None, .085, .3)
    hm = {'sao': sao(.048*u, 5, .46, 0, m.zn-.004*u), 'tim': tim(.046*u, 0, m.zn-.002*u), 'tron': tron(.044*u, 0, m.zn-.002*u), 'set': soi_set(.058*u, 0, m.zn-.006*u)}.get(ct['hinh_ao'])
    if hm is not None and hinh_f and ao not in ('sieu_nhan', 'vest', 'phuc_vu', 'bac_si', 'ca_si', 'dau_bep', 'hoc_sinh', 'cong_nhan', 'bo_doi', 'canh_sat', 'lien_quan'): them(da_giac(hinh_f, hm, .0022*u, .012*u), [vl(C['mau_hinh'], .7)])
    if ct.get('so_ao') not in (None, '') and hinh_f:
        ds = [c for c in str(ct['so_ao'])[:2] if c in SO_HINH]
        for sau_, H_ in ((False, .085*u), (True, .13*u)):
            for i, c in enumerate(ds): x = (i-(len(ds)-1)/2)*H_*.80*(-1 if sau_ else 1); P = A(SO_HINH[c])*A((-1 if sau_ else 1, 1))*H_*A((.85, 1)); P[:, 0] += -x if False else x; P[:, 1] += m.zn-(.0 if not sau_ else .02)*u; them(da_giac(hinh_f, net_ve(P, H_*.085), .0026*u, .011*u, sau_), [vl(C['mau_hinh'], .7)])
    # ---- khăn rằn, hoa cài áo, đồ đeo vai
    if ct.get('khan_co') == 'khan_ran' and hinh_f:
        n = 41; q = vong_co(m, lambda p: hinh_f(p)-.010*u, co_tr(.074, .034, -.026), n, .004*u); q[:, 2] += .004*u; M = Mieng(ong_theo(q, .0125*u, 8, 1., A((0, 0, 1.))), bang(n, 8), 0, None, np.repeat(q, 8, 0)); k = np.tile(np.add.outer(np.arange(n-1)//2, np.arange(8)//2).ravel() % 2, 2); M.m = k; cr = [vl(tt('#f3f1ea'), .85), vl(tt('#22242a'), .85)]; them(M, cr); z0 = q[0, 2]+.006*u
        for s in (1, -1):
            T_ = da_giac(lambda p: hinh_f(p)-.004*u, [(s*.002*u, z0), (s*.026*u, z0), (s*.062*u, z0-.150*u), (s*.022*u, z0-.160*u)], .006*u, .010*u); g = T_.v[T_.t].mean(1); T_.m = ((np.floor((g[:, 0]-s*.25*(z0-g[:, 2]))/(.011*u))+np.floor(g[:, 2]/(.014*u))) % 2).astype(int); them(T_, cr)
    if ct.get('hoa_cai') and hinh_f:
        x, z = .070*U, m.zn+.018*u; g_ = (lambda p: truong_ao(m, .0235, .014, .99, .005, 0)(p)) if khoac_ngoai else hinh_f
        for i in range(6): a = i*pi/3; them(da_giac(g_, tron(.0105*u, x+.0125*u*cos(a), z+.0125*u*sin(a), 9), (.004+.0008*(i % 2))*u, .012*u), [vl(tt('#ffffff') if i % 2 else tt('#ffd9e4'), .7)])
        them(da_giac(g_, tron(.0085*u, x, z, 9), .0068*u, .012*u), [vl(tt('#f2b632'), .6)]); them(da_giac(g_, [(x-.004*u, z-.012*u), (x+.004*u, z-.012*u), (x+.002*u, z-.046*u), (x-.003*u, z-.046*u)], .003*u, .012*u), [vl(tt('#3f8f3a'), .7)])
    if ct.get('deo') == 'ba_lo' and hinh_f: ba_lo(m, hinh_f, them, C.get('mau_deo') or tt('#3f5f3a'))
    # bỏ phần nằm khuất dưới lớp ngoài
    vung = [l[2] for l in lop]; ra = []
    for i, (M, v, R, xo, vy, ph, W_) in enumerate(lop):
        ngoai = [g for g in vung[i+1:] if g is not None] if R is not None else []; n0 = len(M.t)
        if ngoai and ph is None: M = an(M, ngoai, .035*u)
        if len(M.t): b.them(M, v, W_, ph, xoe=xo, vay=vy, co=.12)
    return [g for g in vung if g is not None], hinh_f, quan_

def cau_vai(m, f, s):
    """Cầu vai: dải vải nằm trên vai áo, một nút nhỏ phía cổ."""
    u = m.u; n = 9; x = np.linspace(.070*m.U, m.xs+.012*u, n); ds = []
    for dy in (-.016, -.005, .005, .016): y = np.full(n, m.ys+dy*u); z = chieu_len(f, x, y, m.zs+.14*u); ds.append(np.stack([x, y, z+.0050*u], 1))
    V = np.concatenate(ds); t = bang(4, n, False); e = V[t[2]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[2] > 0 else t[:, ::-1]; w = V.copy(); ria = V.copy(); ria[:, 2] -= .006*u; k = len(V); r_ = [*range(0, n), *range(2*n-1, 4*n, n), *range(4*n-2, 3*n-1, -1), *range(2*n, 0, -n)]; r_ = list(dict.fromkeys(r_)); b_ = A([q for i, a in enumerate(r_) for c in [r_[(i+1) % len(r_)]] for q in ((a, c, c+k), (a, c+k, a+k))]); P = np.concatenate([V, ria]); b2 = np.concatenate([b_, b_[:, ::-1]])
    nv, nt = tien_o((x[1], m.ys, ds[1][1][2]+.001*u), .0055*u, 8); M = gop([Mieng(P, np.concatenate([t, b2]), 0, None, np.tile(w, (2, 1))), Mieng(nv, A([q for z in nt for q in ((z[0], z[1], z[2]), (z[0], z[2], z[3]))]), 1)]); M.c = None; S_ = A((s, 1., 1.)); return Mieng(M.v*S_, M.t if s > 0 else M.t[:, ::-1], M.m, None, M.w*S_)

def quai_vai(m, f, X, z_truoc, z_sau, r, day=.006):
    """Hai quai vải vắt qua vai, từ trước ngực ra sau lưng."""
    u = m.u; ra = []
    for s in (1, -1):
        k = np.linspace(0, 1, 17); q = np.stack([s*np.full(17, X), np.interp(k, [0, .45, .55, 1], [-.13, -.02, .03, .12])*u, np.interp(k, [0, .45, .55, 1], [z_truoc, m.zs+.06*u, m.zs+.06*u, z_sau])], 1); q = chieu(f, q, day*u, 12); T_ = np.gradient(q, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; G = np.stack([f(q+x)-f(q-x) for x in np.eye(3)*.001], 1); G /= np.linalg.norm(G, axis=1)[:, None]; B = np.cross(T_, G); V = np.concatenate([q-B*r, q-B*r+G*.004*u, q+B*r+G*.004*u, q+B*r]).reshape(4, 17, 3).transpose(1, 0, 2).reshape(-1, 3); t = bang(17, 4); e = V[t[25]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])@G[6] > 0 else t[:, ::-1]; ra.append(Mieng(V, t, 0, None, np.repeat(q, 4, 0)))
    M = gop(ra); M.c = None; return M

def ba_lo(m, f, them, c):
    """Ba lô sau lưng, gắn theo ngực."""
    u = m.u*m.kw**.5; zt, zd = m.zs-.005*u, m.zw-.02*u; zg = (zt+zd)/2; y = -float(mat_truoc(lambda p: f(p*A((1, -1, 1))), 0., zg, -.4, .06)); g = A((0, y+.052*u, zg)); w = np.tile(A((0, .05*u, (m.ho[2]+m.zs)/2+.02*u)), (1, 1)); them(quai_vai(m, f, .078*m.U, m.zn-.05*m.u, m.zn, .014*m.u), [vl(dam(c, .7), .8)])
    for kt, lech, mau, vat in (((.235*u, .105*u, zt-zd), (0, 0, 0), c, .030*u), ((.185*u, .045*u, (zt-zd)*.42), (0, .062*u, -(zt-zd)*.22), dam(c, .85), .018*u), ((.240*u, .112*u, (zt-zd)*.26), (0, .004*u, (zt-zd)*.385), dam(c, .78), .026*u)): v, t = hop_(g+A(lech), kt, vat); them(Mieng(v, t, 0, None, np.repeat(w, len(v), 0)), [vl(mau, .8)])

def tien_o(c, r, n=10):
    v, t = tien([(max(sin(q), 1e-6)*r, -cos(q)*r) for q in np.linspace(0, pi, 7)], n, 'z'); return v+A(c), [x[::-1] for x in t]

def ong_nghe(m, f, them):
    """Ống nghe quàng cổ."""
    u = m.u; ds = []
    k = np.linspace(-1, 1, 25); x = .070*m.U*np.sin(k*pi*.62)*1.0; z = np.where(np.abs(k) > .45, m.zs+.02*u-(np.abs(k)-.45)*.26*u, m.zs+.03*u); y = np.where(np.abs(k) > .45, -.09*u, .06*u*np.cos(k/.45*pi/2)); q = np.stack([np.sign(k)*np.interp(np.abs(k), [0, .3, .5, 1], [0, .060, .066, .040])*m.U, np.interp(np.abs(k), [0, .3, .5, 1], [.075, .045, -.03, -.14])*u, np.interp(np.abs(k), [0, .3, .5, 1], [.03, .05, .035, -.125])*u+m.zs], 1); q = chieu(f, q, .006*u, 10); them(Mieng(ong_theo(q, .0050*u, 6, 1., A((0, 0, 1.))), bang(25, 6), 0, None, np.repeat(q, 6, 0)), [vl((.05, .06, .08), .4)]); e = q[-1]; v, t = tien_o((0, 0, 0), 1, 12); v = v*A((.016, .006, .016))*u+e+A((0, -.004*u, -.010*u)); them(Mieng(v, t, 0, None, np.tile(e, (len(v), 1))), [vl((.7, .72, .75), .25, .9)])

# ───────── tóc, râu ─────────
C0 = A((0, .012, .030))
def tren_so(az, el, len_=0.):
    """Điểm trên sọ theo góc: az 0 = trước mặt, + sang trái; el 90 = đỉnh đầu. Đơn vị độ."""
    a, e = np.radians(az), np.radians(el); d = np.stack(np.broadcast_arrays(np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)), -1); r = 1/np.sqrt((d**2/A((.099, .118, .113))**2).sum(-1)); return C0+d*(r+np.asarray(len_))[..., None]
def lon(P, R, chia=5):
    """Lọn tóc: danh sách đoạn (a, b, ra, rb) theo đường cong qua các điểm P."""
    P = A(P, float); R = A(R, float); n = len(P); q = np.linspace(0, n-1, (n-1)*chia+1); i = np.minimum(q.astype(int), n-2); t = (q-i)[:, None]; g = lambda k: P[np.clip(k, 0, n-1)]
    X = .5*(2*g(i)+(g(i+1)-g(i-1))*t+(2*g(i-1)-5*g(i)+4*g(i+1)-g(i+2))*t*t+(3*g(i)-g(i-1)-3*g(i+1)+g(i+2))*t**3); r = np.interp(q, np.arange(n), R); return [(X[k], X[k+1], r[k], r[k+1]) for k in range(len(X)-1)]
def truong_lon(q, ds, k=.010):
    """Hợp mềm nhiều lọn; trong một lọn thì lấy nhỏ nhất, giữa các lọn thì hoà nhẹ để còn rãnh."""
    return smin_ds(k, np.stack([mot_lon(q, l) for l in ds]))
def mot_lon(q, l, song=False):
    """Khoảng cách tới một lọn; mặt lọn có sợi chạy dọc theo chiều chải. song=True thì trả cả sóng sợi (-1..1) để tô màu."""
    D = np.stack([cap(q, *s) for s in l]); g = D.min(0); gan = np.abs(g) < .012; w = np.zeros(len(q))
    if gan.any() and np.linalg.norm(l[0][1]-l[0][0]) > .002:
        i = D[:, gan].argmin(0); a, b = A([s[0] for s in l])[i], A([s[1] for s in l])[i]; t = b-a; t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; r = a-C0; u = np.cross(t, r); u /= np.linalg.norm(u, axis=1)[:, None]+1e-9; v = np.cross(u, t); e = q[gan]-a; g1 = np.arctan2((e*u).sum(1), (e*v).sum(1)); w[gan] = .72*np.cos(5*g1)+.28*np.cos(9*g1+1.)
        R = A([max(s[2], s[3]) for s in l])[i]; g = g.copy(); g[gan] -= w[gan]*np.minimum(.0019, R*.13)
    return (g, w) if song else g
def smin_ds(k, D):
    """Hoà mềm nhiều trường mà không phồng dồn ở chỗ đông."""
    a = D.min(0); e = np.exp(-np.clip((D-a)/(k*.35), 0, 40)).sum(0); return a-np.minimum(k*.35*np.log(e), k*.30)

CHAN_TOC = dict(goc=[0, 25, 50, 66, 76, 86, 100, 114, 130, 180], cao=[.083, .080, .064, .030, -.016, .006, .026, -.020, -.066, -.080])
def kieu_toc(m, F, k, mai):
    """Trả dict: T(q) bề dày tóc sát sọ, lon: lọn trên đầu, k: độ hoà, dai: khối tóc dài [(tên khớp, [(cha, chỗ)], lọn)], chan: dời chân tóc."""
    r = np.random.RandomState(7); f = tren_so; T0 = lambda a, b, c: (lambda q: (lambda d: a*buoc(.2, .85, d[:, 2])+b*(1-buoc(.2, .85, d[:, 2]))*buoc(.55, -.1, d[:, 1])+c*(1-buoc(.2, .85, d[:, 2]))*buoc(-.1, .55, d[:, 1]))((q-C0)/np.maximum(np.linalg.norm(q-C0, axis=1), 1e-6)[:, None])); K = dict(T=T0(.010, .008, .010), lon=[], k=.010, dai=[], chan=0., ranh=.0012)
    L = K['lon']; W = F.w
    def mai_thua(kieu):
        if kieu == 'ngang':
            for a in np.linspace(-56, 56, 11): L.append(lon([f(a*.55, 72, .010), f(a*.85, 42, .013), f(a, 22+.10*abs(a), .0085)], [.017, .0165, .0075]))
        elif kieu == 'thua':
            for a in (-52, -36, -20, -4, 12, 28, 44, 56): L.append(lon([f(a*.6, 70, .010), f(a*.9+3, 44, .012), f(a+6, 25+.18*abs(a), .007)], [.016, .013, .003]))
        elif kieu == 'cheo':
            for i, a in enumerate((26, 14, 0, -16, -32, -48)): L.append(lon([f(34, 68-i*1.5, .008), f((34+a)/2, 58-i*2, .017), f(a-8, 42-i*2.2, .013), f(a-26, 27-i*2.6, .007)], [.014, .018, .014, .004]))
        elif kieu == 're_giua':
            for s in (1, -1):
                for i in range(4): L.append(lon([f(s*3, 66+i*5, .007), f(s*(26+i*4), 56+i*2, .016), f(s*(56+i*6), 34-i*2, .013), f(s*(72+i*5), 6-i*6, .009)], [.012, .017, .014, .006]))
    if k == 'hoi_cua': K.update(T=T0(.0062, .0040, .0045), ranh=0)
    elif k == 'ngan_re_ngoi':
        K['T'] = T0(.016, .0075, .009)
        for i, e in enumerate(np.linspace(62, 100, 6)): L.append(lon([f(36, e-4, .012), f(8, e-6+i, .026-.001*i), f(-28, e-14, .022), f(-64, e*.62-6, .012), f(-78, e*.45-8, .004)], [.012, .020, .019, .014, .005]))
        for i, e in enumerate((44, 62, 80)): L.append(lon([f(38, e+8, .010), f(60, e-4, .014), f(80, e-26, .006)], [.010, .014, .005]))
        L.append(lon([f(34, 56, .010), f(12, 52, .026), f(-16, 48, .022), f(-42, 38, .008)], [.011, .019, .016, .004]))
    elif k == 'vuot_nguoc':
        K['T'] = T0(.017, .008, .012)
        for a in np.linspace(-58, 58, 9): L.append(lon([f(a, 44-.10*abs(a), .004), f(a*.95, 60, .022), f(a*.9, 88, .024), f(180-a*.75, 62, .017), f(180-a*.7, 20, .008)], [.007, .015, .016, .015, .006]))
    elif k == 'dau_dinh':
        K['T'] = T0(.012, .007, .009); K['k'] = .006
        for a, e, d in [(a, 46, .040) for a in (-50, -25, 0, 25, 50)]+[(a, 66, .052) for a in (-75, -38, 0, 38, 75, 125, 180, 235)]+[(a, 88, .055) for a in (0, 180)]+[(a, 38, .034) for a in (105, 140, 180, 220, 255)]: a += r.uniform(-7, 7); p, q = f(a, e, .004), f(a, e, d); q = q+A((.006*r.normal(), -.008*(abs(a) < 60), .014)); L.append([(p, p*.45+q*.55, .021, .013), (p*.45+q*.55, q, .013, .0015)])
    elif k in ('xoan_ngan', 'afro', 'xoan_ba'):
        to, n, l0 = {'xoan_ngan': (.0195, 82, .008), 'afro': (.034, 70, .040), 'xoan_ba': (.0165, 110, .010)}[k]; K['T'] = (lambda q: np.full(len(q), l0*.8)); K['k'] = .005; i = np.arange(n)+.5; e = np.degrees(np.arcsin(1-1.55*i/n)); a = np.degrees(i*2.39996) % 360; a = np.where(a > 180, a-360, a)
        for x, y in zip(a, e):
            c = f(x, y, l0+.004*r.normal())
            if c[2] > np.interp(abs(x), CHAN_TOC['goc'], CHAN_TOC['cao'])+to*.35: s = to*r.uniform(.82, 1.15); L.append([(c, c+A((.0005, 0, 0)), s, s)])
    elif k == 'undercut':
        K['T'] = T0(.013, .0032, .0035); K['ranh'] = 0
        for i, e in enumerate(np.linspace(52, 104, 7)): L.append(lon([f(52, e*.9+6, .004), f(20, e-2, .024), f(-14, e-4, .034-.001*i), f(-48, e*.86, .026), f(-70, e*.62+4, .010)], [.010, .018, .019, .015, .004]))
    elif k == 'tom':
        K['T'] = T0(.016, .010, .012); mai_thua(mai or 'cheo')
        for s in (1, -1):
            for i in range(3): L.append(lon([f(s*(66+i*22), 46, .013), f(s*(74+i*24), 14, .014), f(s*(72+i*27), -14-6*i, .006)], [.015, .014, .003]))
        for a in (150, 170, 190, 210): L.append(lon([f(a, 40, .014), f(a, 0, .014), f(a, -38, .004)], [.018, .016, .004]))
    elif k == 'mai_ngo':
        K['T'] = T0(.018, .017, .016); mai_thua('ngang')
        for a in list(np.linspace(62, 298, 15)): L.append(lon([f(a, 50, .013), f(a, 18, .016), f(a, -10 if abs(a-180) > 90 else -16, .010)], [.018, .018, .008]))
    elif k in ('bob', 'bob_xoan'):
        K['T'] = T0(.016, .016, .016); mai_thua(mai or 'ngang'); cong = 1 if k == 'bob' else -1
        for i, a in enumerate(np.linspace(62, 298, 17)):
            p = f(a, 40, .014); q = f(a, 2, .020); s, c = sin(rad(a)), -cos(rad(a)); e = A((s*.108*W, .012+c*.116, -.085)); z = A((s*.092*W, .010+c*.098, -.128)) if cong > 0 else A((s*.126*W, .010+c*.128, -.126)); L.append(lon([p, q, e, z], [.018, .021, .021, .007 if cong > 0 else .012]))
    elif k in ('dai_thang', 'dai_xoan', 'dai_re_giua'):
        K['T'] = T0(.015, .013, .014); mai_thua(mai or {'dai_thang': 'thua', 'dai_xoan': 'cheo', 'dai_re_giua': 're_giua'}[k]); xo = k == 'dai_xoan'; D = []; zd = -.34 if not xo else -.31
        for i, a in enumerate(np.linspace(92, 268, 13)):
            s, c = sin(rad(a)), -cos(rad(a)); L.append(lon([f(a, 48, .012), f(a, 12, .016), A((s*.106*W, .016+c*.112, -.060))], [.019, .021, .021])); ph = i*1.9; w = lambda z: .013*sin(z*55+ph) if xo else 0
            y = lambda z: .016+max(c, .30)*.112+np.interp(-z, [.10, .22, .36], [0, .012, .004]); X = s*.108*W; D.append(lon([A((X, y(-.05) if c > .3 else .016+c*.112, -.045)), A((X*1.0+w(-.13), y(-.13)+.4*w(-.13), -.130)), A((X*.98+w(-.21), y(-.21), -.215)), A((X*.90+w(-.28), y(-.28), -.285)), A((X*.80, y(-.34), zd-.018*abs(cos(ph))))], [.021, .0215, .021, .017, .006]))
        for s in (1, -1): L.append(lon([f(s*62, 52, .011), f(s*76, 18, .014), A((s*.103*W, -.012, -.050)), A((s*.104*W, .010, -.120)), A((s*.100*W, .020, -.185))], [.014, .015, .013, .010, .0015]))
        K['dai'].append(('phu_toc', [('dau', (0, .10, -.105)), (None, (0, .115, -.20))], D, .010))
    elif k in ('duoi_ngua', 'duoi_ngua_thap', 'mot_bim', 'bui_cao', 'bui_thap', 'hai_chum', 'hai_bim', 'bui_doi'):
        K['T'] = T0(.0095, .0070, .0085); hai = k in ('hai_chum', 'hai_bim', 'bui_doi'); g = {'duoi_ngua': f(180, 42, .010), 'duoi_ngua_thap': f(180, -16, .010), 'mot_bim': f(180, -18, .010), 'bui_cao': f(180, 74, .012), 'bui_thap': f(180, -8, .014), 'hai_chum': f(112, 34, .010), 'hai_bim': f(122, -14, .008), 'bui_doi': f(100, 60, .010)}[k]; K['ranh'] = .0024; K['ve'] = [g, g*A((-1, 1, 1))] if hai else [g]
        mai_thua(mai or {'duoi_ngua': 'thua', 'hai_bim': 're_giua', 'hai_chum': 'ngang', 'bui_doi': 'thua', 'bui_cao': 'cheo'}.get(k, 'khong'))
        if k in ('duoi_ngua', 'bui_cao'):
            for s in (1, -1): L.append(lon([f(s*62, 46, .008), f(s*68, 16, .009), A((s*.092*W, -.045, -.030)), A((s*.090*W, -.050, -.065))], [.009, .0085, .006, .002]))
        for s in ((1, -1) if hai else (1,)):
            S = A((s, 1, 1)); G = g*S; bn = ('_T' if s > 0 else '_P') if hai else ''; ten = 'phu_toc'+bn
            if k in ('bui_cao', 'bui_thap', 'bui_doi'):
                R = {'bui_cao': .050, 'bui_thap': .044, 'bui_doi': .037}[k]; n = (G-C0)/np.linalg.norm(G-C0); c = G+n*R*.62; u = np.cross(n, (1, 0, .3)); u /= np.linalg.norm(u); v = np.cross(n, u); L.append([(c, c+n*.001, R*.86, R*.86)])
                for j in range(5): a0 = j*2*pi/5; L.append(lon([c+R*.62*(cos(a0+t)*u+sin(a0+t)*v)+n*R*(.42-.30*t) for t in np.linspace(0, 1.7, 5)], [.010, .016, .017, .015, .008]))
                K['day'] = K.get('day', [])+[(G+n*.006, n, R*.62)]
            elif k in ('duoi_ngua', 'duoi_ngua_thap', 'hai_chum'):
                cao = k == 'duoi_ngua'; dai = {'duoi_ngua': .27, 'duoi_ngua_thap': .20, 'hai_chum': .17}[k]; ra_ = A((.0, .058, .012)) if not hai else A((s*.050, .008, .014)); D = []; n = (G-C0)/np.linalg.norm(G-C0)
                for j in range(7):
                    a0 = j*2*pi/7+.3; o = A((cos(a0), sin(a0)*.75, 0))*(0 if j == 6 else 1); P = [G+n*.004, G+ra_+o*.012, G+ra_*1.45+A((0, 0, -dai*.36))+o*.024, G+ra_*1.30+A((0, 0, -dai*.72))+o*.021, G+ra_*1.15+A((0, 0, -dai*(1.0-.05*(j % 3))))+o*.008]; D.append(lon(P, [.011, .017, .020, .016, .003]))
                K['dai'].append((ten, [('dau', G), (None, G+ra_*1.4+A((0, 0, -dai*.42)))], D, .008)); K['day'] = K.get('day', [])+[(G+n*.010, n, .0165)]
            else:
                D = []; G2 = G+A((s*.012*hai, .014 if not hai else .004, -.030)); n = 6; buoc_ = .036
                for j in range(n):
                    z = -.034*j; kk = (1-.05*j)
                    for q_ in (1, -1): c = G2+A((q_*.0105*kk+(s*.010*min(j, 2) if hai else 0), (-.016*min(j, 3) if hai else .012*min(j, 2)), z)); D.append([(c+A((q_*.006, 0, .014)), c+A((-q_*.008, 0, -.014)), .0165*kk, .0140*kk)])
                e = G2+A(((s*.020 if hai else 0), (-.048 if hai else .024), -.034*n+.006)); D.append(lon([e, e+A((0, 0, -.022)), e+A((0, 0, -.048))], [.009, .016, .003])); K['dai'].append((ten, [('dau', G), (None, G2+A((s*.02*hai, -.03*hai, -.085)))], D, .004)); K['day'] = K.get('day', [])+[(e+A((0, 0, .004)), A((0, 0, 1.)), .013)]
    elif k == 'ba_chom':
        K['T'] = lambda q: np.full(len(q), -.004); K['ranh'] = 0
        L += [lon([f(0, 62, .0), f(-3, 52, .014), f(2, 36, .010), f(6, 26, .006)], [.024, .023, .015, .003]), lon([f(8, 60, .0), f(12, 48, .013), f(18, 34, .008)], [.018, .017, .003]), lon([f(-12, 60, .0), f(-14, 48, .013), f(-14, 32, .008)], [.018, .017, .003])]
        for s in (1, -1): L += [lon([f(s*84, 38, .0), f(s*86, 26, .010), f(s*82, 10, .006)], [.020, .018, .003]), lon([f(s*98, 38, .0), f(s*102, 24, .010), f(s*104, 10, .006)], [.018, .015, .003])]
    elif k == 'em_be':
        K['T'] = T0(.0038, .0016, .0024); K['ranh'] = 0
        for a, e in ((0, 78), (25, 74), (-25, 74), (170, 80)): L.append(lon([f(a, e, .0), f(a, e, .018), f(a*.6, e-12, .030), f(a*.4+4, e-22, .020)], [.009, .010, .0065, .0015]))
    elif k == 'hoi':
        K['T'] = lambda q: np.where(np.abs(q[:, 0]) > -1, .011*buoc(.050, .026, q[:, 2]+.10*np.clip(-q[:, 1]-.03, 0, 1))-.007*buoc(.022, .052, q[:, 2]+.10*np.clip(-q[:, 1]-.03, 0, 1)), 0)
        for s in (1, -1):
            for a, e in ((86, 12), (108, 10), (130, 8), (152, 6), (172, 4)): c = f(s*a, e, .006); L.append([(c, c+A((0, .004, -.022)), .014, .012)])
    elif k == 'mohican':
        K['T'] = T0(.002, .0032, .0032); K['ranh'] = 0; K['k'] = .006
        for t in np.linspace(38, 172, 11): a, e = (0, t) if t <= 90 else (180, 180-t); p, n = f(a, e, 0.), f(a, e, .066)-f(a, e, 0.); q = p+n*1.; q = q+A((0, .012, .006)); L.append([(p, p*.4+q*.6, .021, .017), (p*.4+q*.6, q, .017, .004)])
    return K

def dung_toc(m, F, mau, cot, T, b, mu=None):
    """Trả (hàm trường tóc để bỏ da đầu bị che, [vật gắn đầu]). Tóc dài đưa vào b với khớp phụ."""
    ct = m.ct; k = ct['toc']; that = lambda q: q*m.hs+m.tam
    if k == 'troc': return None, []
    K = kieu_toc(m, F, k, ct.get('mai') or ''); g_, c_ = CHAN_TOC['goc'], CHAN_TOC['cao']; toc = A(mau['toc']); lui = .012*m.gia*m.nam*(k not in ('hoi',)); ve = K.get('ve')
    def co_ban(q):
        d = q-C0; az = np.degrees(np.arctan2(np.abs(d[:, 0]), -d[:, 1])); g = q[:, 2]-np.interp(az, g_, c_)-lui*buoc(60, 0, az)-K['chan']; t = K['T'](q); a = buoc(-.004, .018, g); ra_ = 0.
        if K['ranh']:      # rãnh chải: sóng lớn chia lọn, sóng nhỏ ra sợi
            song = lambda w: np.sin(w)*1.15+.55*np.sin(w*2.7+1.3)+.35*np.sin(w*5.1+.4)
            if ve: G = min_kc(q, ve); ra_ = K['ranh']*1.35*song(G)*a
            else: ra_ = K['ranh']*1.35*song(np.degrees(np.arctan2(d[:, 0], d[:, 2]+.02))*.42+az*.10)*a
        if mu: t = np.minimum(t, .009+.05*buoc(mu['z']+.02, mu['z']-.03, q[:, 2]))
        return dau_goc(m, F, q, False)-(t*a-.006*(1-a)+ra_)
    def min_kc(q, ds):      # góc quanh chỗ buộc: rãnh chải chụm về đó
        d = np.min([np.linalg.norm(q-x, axis=1) for x in ds], 0); i = np.argmin([np.linalg.norm(q-x, axis=1) for x in ds], 0); r = np.zeros(len(q))
        for j, x in enumerate(ds): n = (x-C0)/np.linalg.norm(x-C0); u = np.cross(n, (0, .3, 1.)) if abs(n[2]) < .8 else np.cross(n, (0, 1., 0)); u /= np.linalg.norm(u); v = np.cross(n, u); e = q-x; r = np.where(i == j, np.arctan2(e@u, e@v)*17, r)
        return r
    f = lambda q: smin(K['k']*.7, co_ban(q), truong_lon(q, K['lon'], K['k'])) if K['lon'] else co_ban(q)
    X = [x for l in K['lon'] for s in l for x in (s[0]-s[2]-.004, s[0]+s[2]+.004, s[1]+s[3]+.004, s[1]-s[3]-.004)]; X = A(X+[A((-.125, -.135, -.115)), A((.125, .155, .165))]); lo, hi = X.min(0), X.max(0); v, t = khoi(f, lo, hi, .0070, 1); trong = dau_goc(m, F, v, False) < -.0035; t = t[~trong[t].all(1)]
    if mu: t = t[~(mu['trong'](v)[t].all(1))]
    v, t = gon(v, t)
    def mau_(q, ds=None):
        kh = 1.
        if ds and len(ds) > 1 and k not in ('xoan_ngan', 'afro', 'xoan_ba'):      # mỗi lọn một sắc, kẽ giữa hai lọn sậm lại
            DW = [mot_lon(q, l, True) for l in ds]; D = np.stack([x[0] for x in DW]); i = D.argmin(0); soi = np.take_along_axis(np.stack([x[1] for x in DW]), i[None], 0)[0]; D.sort(0); gan = buoc(.010, .0, D[0]); kh = 1+gan*(.16*soi+.10*np.sin(i*2.6)-.42*np.exp(-((D[1]-D[0])/.0035)**2))
        g_s = np.degrees(np.arctan2(q[:, 0], q[:, 2]+.03)); n = np.sin(g_s*.30)*.5+nhieu(q, 60, 4)*.5+.55*np.sin(g_s*1.15+.8)+.4*np.sin(g_s*2.3); s = 1+.15*n+.20*buoc(.02, .13, q[:, 2])-.16*buoc(.0, -.1, q[:, 2]); c = toc*(s*kh)[:, None]
        if ct.get('mau_toc2'): c = pha(c, tt(ct['mau_toc2']), buoc(-.02, -.20, q[:, 2]) if ct.get('toc_ombre', True) else buoc(.55, .75, n))
        return c
    vt = [vl_dinh('NG_toc', .46, .22)]; ra = [hinh(T('toc'), Mieng(that(v), t, 0, mau_(v, K['lon'])), vt, cot)]
    for ten, khop, D, kk in K['dai']:
        cu = 'dau'; ks = []
        for i, (_, p) in enumerate(khop): n = f'{ten}_{i+1}'; b.khop_phu(n, that(A(p)), cu); ks.append((n, A(p))); cu = n
        fd = lambda q: truong_lon(q, D, kk); X = A([x for l in D for s in l for x in (s[0]-s[2]-.006, s[0]+s[2]+.006, s[1]+s[3]+.006, s[1]-s[3]-.006)]); v, t = khoi(fd, X.min(0), X.max(0), .0100, 1); trong = dau_goc(m, F, v, False) < -.003; t = t[~trong[t].all(1)]; v, t = gon(v, t); W = np.zeros((len(v), len(TEN_KHOP))); W[:, CS['dau']] = 1
        z1, z2 = ks[0][1][2], ks[1][1][2]; a = buoc(z1+.02, z1-.05, v[:, 2]) if ten != 'phu_toc' or len(D) != 13 else buoc(-.07, -.15, v[:, 2]); c = buoc(z2+.035, z2-.035, v[:, 2]); b.them(Mieng(that(v), t, 0, mau_(v, D)), vt, W, {ks[0][0]: a*(1-c), ks[1][0]: a*c})
    cc = vl(tt(ct.get('mau_no') or '#e23b4e'), .5); ds = []
    for g, n, r in K.get('day', []):
        u = np.cross(n, (0, .3, 1.)) if abs(n[2]) < .8 else np.cross(n, (0, 1., 0)); u /= np.linalg.norm(u); w = np.cross(n, u); a = np.linspace(0, 2*pi, 17); P = g+r*(np.cos(a)[:, None]*u+np.sin(a)[:, None]*w); q = ong_theo(P, .0052, 6, 1., n); ds.append((q, bang(17, 6).tolist()))
    if ds and k not in ('hai_bim', 'mot_bim'): vv, ff, _ = noi(ds); ra.append(hinh(T('day_toc'), Mieng(that(vv), A(ff, int)), [cc], cot))
    elif ds:
        for i, (q, ff) in enumerate(ds): n = K['dai'][i][0]+'_2'; W = np.zeros((len(q), len(TEN_KHOP))); W[:, CS['dau']] = 1; b.them(Mieng(that(q), A(ff, int)), [cc], W, {n: np.ones(len(q))})
    return f, ra

def rau_mat(m, F, mau, net, mt):
    """Râu có khối, đi theo miệng: [(Mieng, hàm nét)] vật liệu 5."""
    k = m.ct['rau']; ra = []; W = F.W; toc = A(tt(m.ct['mau_rau']) if m.ct.get('mau_rau') else mau['toc'])
    if k in ('quai_non', 'rau_de', 'rau_dai'):
        def f(q):
            x, y, z = q.T; ax = abs(x); zl = F.zm+.003*(ax/W)**2; mieng = 1-buoc(.95, 1.45, np.hypot(x/(W+.004), (z-zl+.002)/.0135)); r = np.interp(ax, [0, .03, .055, .075, .10], [-.054, -.058, -.066, -.030, .010]); tr = buoc(r+.004, r-.014, z)*buoc(.012, -.012, y) if k != 'rau_de' else np.maximum(buoc(.030, .018, ax)*buoc(F.zm-.012, F.zm-.022, z), 0)*(y < -.02); tr = np.minimum(tr, 1-mieng)
            d = dau_goc(m, F, q, False)-(.0135*tr*(1+.18*np.sin(x*260+z*70))-.005*(1-tr))
            if k == 'rau_dai': d = smin(.018, d, truong_lon(q, [lon([(s*.030*a, -.088, -.112), (s*.024*a, -.098, -.160), (s*.013*a, -.088, -.215), (s*.003, -.080, -.255-.012*(1-a))], [.022, .020, .014, .003]) for s in (1, -1) for a in (.25, .95)], .008))
            return d
        v, t = khoi(f, A((-.115, -.145, -.275 if k == 'rau_dai' else -.165)), A((.115, .025, .030)), .0092, 2); t = t[~(dau_goc(m, F, v, False) < -.003)[t].all(1)]; v, t = gon(v, t); c = toc*(1+.18*np.sin(v[:, 0]*260+v[:, 2]*70))[:, None]
        def h(c_, v=v):
            q = v.copy(); z0 = np.maximum(v[:, 2], -.125); p = np.stack([v[:, 0], np.maximum(v[:, 1], -.10), z0], 1)
            for x in ('ham', 'cuoi', 'buon', 'tron'):
                if c_.get(x): q = q+net(p, x)*c_[x]*(1 if x == 'ham' else .7)
            return q
        ra.append((Mieng(v, t, 5, c), h, 0))
    if k in ('ria_mep', 'quai_non', 'rau_dai', 'ria_venh'):
        for s in (1, -1):
            n = 13; a = np.linspace(0, 1, n); dai = 1.18 if k != 'ria_venh' else 1.45; x = s*(.001+W*dai*a); z = F.zm+.0135-.0125*a**1.6*(1 if k != 'ria_venh' else .4)+(.016*np.clip(a-.6, 0, 1)*2 if k == 'ria_venh' else 0); R = .0068*np.interp(a, [0, .3, .7, 1], [.75, 1.1, .85, .15])*(1 if k != 'ria_mep' else .92)
            P = np.stack([x, mt(x, z)-.0025, z], 1)
            def h(c_, P=P, R=R):
                q = P.copy()
                for y in ('cuoi', 'buon', 'tron'):
                    if c_.get(y): q = q+net(P, y)*c_[y]*.8
                q[:, 2] += .004*c_.get('ham', 0); return ong_theo(q, R, 8, .7)
            q = h({}); t = bang(n, 8); e = q[t[40]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])@(e.mean(0)-P[2]) > 0 else t[:, ::-1]; ra.append((Mieng(q, t, 5, np.tile(toc*1.05, (len(q), 1))), h, 0))
    return ra

# ───────── mũ, kính, trang sức, vật cầm ─────────
def xoay_(v, truc_, g):
    c, s = cos(g), sin(g); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[truc_]; v = A(v, float).copy(); a, b = v[:, i].copy(), v[:, j].copy(); v[:, i], v[:, j] = a*c-b*s, a*s+b*c; return v
def tx(bd, n=28, truc_='z', dao=False):
    """Khối tròn xoay, mặt hướng ra ngoài. bd: (bán kính, cao) từ dưới lên."""
    v, f = tien(bd, n, truc_); t = A([q for x in f for q in ((x[0], x[1], x[2]), (x[0], x[2], x[3]))]); e = v[t]; s = np.einsum('ij,ij->i', np.cross(e[:, 1]-e[:, 0], e[:, 2]-e[:, 0]), e.mean(1)-v.mean(0)).sum(); t = t[:, ::-1] if (s < 0) != dao else t; return v, t
def cau(c, r, n=14, k=(1, 1, 1)): v, t = tx([(max(sin(q), 1e-6)*r, -cos(q)*r) for q in np.linspace(0, pi, max(5, n//2+1))], n); return v*A(k)+A(c), t
def ong_(P, r, n=8, dau_=True):
    v, f = ong([tuple(x) for x in P], r, n, chia=4); return v, A([q for x in f for q in ([(x[0], x[i], x[i+1]) for i in range(1, len(x)-1)])])
def hop_(c, s, vat=.0): v, f = hop(c, s, vat); return A(v), A([q for x in f for q in ([(x[0], x[i], x[i+1]) for i in range(1, len(x)-1)])])

class DoVat:
    """Gom các khối màu thành một vật."""
    def __init__(s): s.d, s.v = [], []
    def them(s, vt, mau, nham=.5, kim=0., bong=0., sang=0.):
        x = vl(tt(mau) if isinstance(mau, str) else mau, nham, kim, bong, sang) if not hasattr(mau, 'node_tree') else mau
        if x not in s.v: s.v.append(x)
        s.d.append(Mieng(vt[0], vt[1], s.v.index(x)))
    def xong(s, ten, cot, doi_=None):
        M = gop(s.d); M.c = None
        if doi_: M.v = doi_(M.v)
        e = None; return hinh(ten, M, s.v, cot, 42)

MU = {}
def dung_mu(m, F, cot, T):
    """Mũ đội khít sọ. Trả ([vật], dict(z=cao vành, trong=hàm điểm nằm trong mũ)) theo đơn vị đầu."""
    k = m.ct.get('mu') or 'khong'
    if k == 'khong': return [], None
    c1, c2 = m.ct.get('mau_mu') or '#d8343b', m.ct.get('mau_mu2') or '#ffffff'; D = DoVat(); that = lambda v: v*m.hs+m.tam; O = A((0, .013, 0)); el_ = lambda v, a=1.: v*A((.985, 1.17, 1))*A((a, a, 1))
    w = .985*(.5+.5*F.w); el_ = lambda v: v*A((w, 1.165, 1))+O; R = lambda z: .1045*np.sqrt(np.maximum(1-((z-.036)/.112)**2, 0)); z0 = .052; nghieng = 0.
    chop = lambda z0, d, dinh=.150, n=9: [(float(R(z))+d, z) for z in np.linspace(z0, .036+.108, n)]+[(.0001, dinh)]
    if k == 'luoi_trai':
        D.them((el_(tx(chop(.046, .0125, .160))[0]), tx(chop(.046, .0125, .160))[1]), c1, .75); v, t = cau((0, 0, .160), .008); D.them((v*A((1, 1, .6))+A((0, .013, .064)), t), c2, .7)
        a = np.linspace(-1, 1, 21); h = []; 
        for q in np.linspace(0, 1, 6): r = .108+.072*q*np.sqrt(np.maximum(1-a**2*.92, 0)); g = a*1.12; h.append(np.stack([np.sin(g)*.110*w*(1+.10*q), -np.cos(g)*.124*1.0+.013-(.074*q*np.cos(a*pi/2)**.7), .056-.012*q-.020*(a**2)*(.4+.6*q)], 1))
        P = np.concatenate(h); t = bang(6, 21, False); V = np.concatenate([P, P-A((0, 0, .005))]); e = P[t[50]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[2] > 0 else t[:, ::-1]; n = len(P); r_ = np.arange(20)+5*21; ben = np.concatenate([np.stack([r_, r_+n, r_+1], 1), np.stack([r_+1, r_+n, r_+n+1], 1)]); e = V[ben[10]]; ben = ben if np.cross(e[1]-e[0], e[2]-e[0])[1] < 0 else ben[:, ::-1]; D.them((V, np.concatenate([t, t[:, ::-1]+n, ben])), c2 if m.ct.get('mau_mu2') else c1, .75)
        v, t = tx([(.0165, 0), (.0165, .003), (.0001, .0036)], 20); D.them((xoay_(v, 'x', pi/2-.30)+A((0, -.128, .088)), t), c2, .6); z0 = .048
    elif k == 'non_la':
        v, t = tx([(.215, .046), (.214, .049), (.172, .080), (.130, .111), (.086, .144), (.043, .177), (.012, .200), (.0001, .205)], 40); D.them((v+O, t), c1 if m.ct.get('mau_mu') else '#ecd9a0', .7); v, t = tx([(.213, .044), (.128, .107), (.043, .171), (.0001, .198)], 40, dao=True); D.them((v+O, t), '#d9bf7c', .8)
        for q in np.linspace(.2, .96, 5): r = .215*q; z = .205-.158*q; a = np.linspace(0, 2*pi, 41); D.them((ong_theo(np.stack([r*np.cos(a), r*np.sin(a), 0*a+z+.0005], 1)+O, .0011, 4, 1., A((0, 0, 1.))), bang(41, 4)), '#c9a75c', .7)
        for s in (1, -1): D.them(ong_([(s*.100, .010, .100), (s*.104, -.010, .0), (s*.080, -.045, -.085), (s*.010, -.066, -.146)], .0030, 6), m.ct.get('mau_mu2') or '#e05a7a', .6)
        z0 = .100
    elif k in ('rom', 'phot', 'tai_beo'):
        ch, day_, vanh, xuong = {'rom': (c1 if m.ct.get('mau_mu') else '#e8c878', '#c0392b', .205, -.004), 'phot': (c1, '#1a1a1a', .165, -.004), 'tai_beo': (c1, dam(tt(c1), .8), .158, .014)}[k]; z = .050; pr = [(R(z)+.013, z), (R(.10)+.016, .100), (R(.12)+.020, .128), (.070, .150), (.0001, .150 if k != 'phot' else .138)]; v, t = tx(pr, 32); D.them((el_(v), t), ch, .85); r0 = float(R(z))+.012; pr = [(r0, z), ((r0+vanh)/2, z-.2*xuong), (vanh, z-xuong), (vanh, z-xuong-.004), ((r0+vanh)/2, z-.2*xuong-.005), (r0-.004, z-.005)]; v, t = tx(pr, 36); D.them((el_(v), t), ch, .85)
        v, t = tx([(r0+.0025, z+.001), (R(.075)+.0165, .072), (R(.075)+.013, .073)], 32); D.them((el_(v), t), m.ct.get('mau_mu2') or day_, .6); z0 = z
    elif k == 'mu_coi':      # mũ cối trơn, không huy hiệu
        v, t = tx([(R(.05)+.016, .050), (R(.08)+.022, .085), (R(.11)+.026, .118), (.066, .152), (.030, .166), (.0001, .169)], 32); D.them((el_(v), t), c1, .8); v, t = tx([(R(.05)+.014, .052), (.140, .036), (.166, .020), (.166, .016), (.140, .030), (R(.05)+.008, .046)], 36); D.them((el_(v), t), c1, .8); v, t = tx([(R(.055)+.018, .052), (R(.075)+.0235, .072), (R(.08)+.021, .073)], 32); D.them((el_(v), t), dam(tt(c1), .7), .7); v, t = cau((0, .013, .170), .007, 10); D.them((v, t), dam(tt(c1), .8), .6); z0 = .052
    elif k == 'mu_kepi':      # mũ kê pi trơn
        v, t = tx([(R(.05)+.012, .050), (R(.05)+.014, .086), (R(.05)+.010, .088)], 32); D.them((el_(v), t), c2 if m.ct.get('mau_mu2') else dam(tt(c1), .6), .6); v, t = tx([(R(.05)+.012, .086), (.136, .116), (.142, .128), (.128, .139), (.060, .142), (.0001, .141)], 36); v[:, 2] += .020*np.clip(-v[:, 1]/.14, -1, 1)*buoc(.09, .125, v[:, 2]); D.them((el_(v), t), c1, .75); v, t = tx([(.1365, .114), (.1445, .1205), (.1425, .1275)], 36); v[:, 2] += .020*np.clip(-v[:, 1]/.14, -1, 1)*buoc(.09, .125, v[:, 2]); D.them((el_(v), t), '#d9b24a', .35, .3)
        a = np.linspace(-1, 1, 19); h = [np.stack([np.sin(a*1.05)*(.108+.004*q)*w, -np.cos(a*1.05)*.124+.013-.052*q*np.cos(a*pi/2)**.7, .058-.030*q-.012*a**2*q], 1) for q in np.linspace(0, 1, 5)]; P = np.concatenate(h); t = bang(5, 19, False); e = P[t[40]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[2] > 0 else t[:, ::-1]; V = np.concatenate([P, P-A((0, 0, .004))]); D.them((V, np.concatenate([t, t[:, ::-1]+len(P)])), '#15161b', .2, bong=.8); D.them((ong_theo(np.stack([np.sin(a*1.02)*.112*w, -np.cos(a*1.02)*.1275+.011, .0635+0*a], 1), .0032, 6), bang(19, 6)), '#d9b24a', .3, .3); D.them((lambda v, t: (v*A((1, .35, 1.15))+A((0, -.1215, .078)), t))(*cau((0, 0, 0), .0125, 12)), '#d9b24a', .3, .3); z0 = .050
    elif k == 'vong_hoa':
        for i in range(15): a_ = i*2*pi/15; r_ = .0125+.0025*(i % 3); x_, y_ = .094*w*cos(a_), .112*sin(a_)+.012; z_ = .108+.006*(i % 2); q = ('#ffffff', '#ffd9e4', '#fff3c9')[i % 3]; [D.them(cau((x_+r_*.8*cos(j*2.1), y_+r_*.5*sin(j*2.1), z_+r_*.8*sin(j*2.1)), r_*.8, 8), q, .7) for j in range(3)]; D.them(cau((x_*1.10, y_*1.10, z_), .0055, 6), '#f2b632', .6)
        z0 = None
    elif k == 'bao_ho':
        v, t = tx(chop(.050, .020, .172), 32); D.them((el_(v), t), c1 if m.ct.get('mau_mu') else '#f7c21a', .35, bong=.4); v, t = tx([(.124, .048), (.139, .044), (.139, .048), (.122, .056)], 32); v[:, 1] = np.where(v[:, 1] < 0, v[:, 1]*1.12, v[:, 1]); D.them((el_(v), t), c1 if m.ct.get('mau_mu') else '#f7c21a', .35, bong=.4)
        for x in (-.030, 0, .030): a = np.linspace(.42, pi-.42, 15); P = np.stack([0*a+x*np.sin(a), -np.cos(a)*(.126), .036+np.sin(a)*(.134-abs(x)*.25)], 1); D.them((ong_theo(el_(P), .0062, 6), bang(15, 6)), c1 if m.ct.get('mau_mu') else '#f7c21a', .35, bong=.4)
        z0 = .050
    elif k == 'dau_bep':
        v, t = tx([(R(.05)+.012, .046), (R(.05)+.014, .100), (R(.05)+.012, .104)], 32); D.them((el_(v), t), c2 if m.ct.get('mau_mu2') else '#ffffff', .8); n = 40; pr = [(.112, .102), (.140, .130), (.150, .165), (.128, .200), (.070, .212), (.0001, .208)]; v, t = tx(pr, n); a = np.arctan2(v[:, 1], v[:, 0]); v[:, :2] *= (1+.05*np.sin(a*9)*buoc(.10, .15, v[:, 2])*buoc(0, .07, np.hypot(v[:, 0], v[:, 1])))[:, None]; D.them((el_(v), t), '#ffffff', .85); z0 = .050
    elif k == 'len':
        v, t = tx(chop(.052, .015, .164, 10), 40); a = np.arctan2(v[:, 1], v[:, 0]); D.them((el_(v), t), c1, .95); v, t = tx([(R(.05)+.012, .034), (R(.05)+.022, .040), (R(.05)+.022, .066), (R(.06)+.014, .070)], 40); a = np.arctan2(v[:, 1], v[:, 0]); v[:, :2] *= (1+.012*np.sin(a*20))[:, None]; D.them((el_(v), t), c2, .95); v, t = cau((0, .013, .182), .026, 16); v += .0022*np.sin(v*420); D.them((v, t), c2, .95); z0 = .048
    elif k == 'sinh_nhat':
        v, t = tx([(.066, .118), (.044, .175), (.022, .232), (.0001, .288)], 28); D.them((v+O, t), c1, .5)
        for i in range(9): a = i*2.4; q = .15+.09*i; r = .066*(1-q)+.001; v, t = cau((r*cos(a), r*sin(a)+.013, .118+.170*q), .0065, 8); D.them((v, t), ('#ffd23f', '#3fb7ff', '#ffffff')[i % 3], .5)
        v, t = cau((0, .013, .290), .015); D.them((v, t), c2, .8); z0 = None
    elif k == 'vuong_mien':
        n = 40; a = 2*pi*np.arange(n)/n; h = .034+.028*np.abs(np.cos((a+pi/2)*2.5))**1.5*(1 if m.nu == 0 else np.clip(-np.sin(a)*1.4, .15, 1)); r = .078; V = np.concatenate([np.stack([r*np.cos(a)*k_, r*np.sin(a)*1.12*k_, z], 1) for k_, z in ((1., .122+0*a), (1.07, .122+h), (1.04, .122+h), (.97, .122+0*a))]); t = bang(4, n); e = V[t[0]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])@(e.mean(0)*A((1, 1, 0))) > 0 else t[:, ::-1]; D.them((V+O, t), c1 if m.ct.get('mau_mu') else '#ffcf40', .25, .3, .5)
        for i in range(5): a_ = -pi/2+(i-2)*2*pi/5; hh = .034+.028*(1. if m.nu == 0 else min(1., max(.15, -sin(a_)*1.4))); D.them(cau((r*1.055*cos(a_), r*1.18*sin(a_)+.013, .124+hh), .0068, 10), ('#ff4d6d', '#4dc3ff')[i % 2], .15, bong=.8)
        z0 = None
    elif k == 'bang_do':
        v, t = tx([(R(.080)+.020, .072), (R(.080)+.025, .076), (R(.092)+.026, .094), (R(.098)+.020, .098)], 36); D.them((el_(v), t), c1, .8); z0 = None
    elif k == 'no_toc':
        for s in (1, -1): v, t = cau((0, 0, 0), .040, 18, (1, .50, .8)); v[:, 2] *= .55+.75*np.clip(v[:, 0]*s+.034, 0, .074)/.060; v[:, 0] = v[:, 0]*.85; D.them((v+A((s*.034+.045, -.045, .146)), t), c1, .5)
        v, t = cau((.045, -.050, .146), .013, 12); D.them((v, t), dam(tt(c1), .8), .5); z0 = None
    elif k == 'tai_tho':
        for s in (1, -1): v, t = cau((0, 0, 0), .024, 14, (1, .5, 3.0)); D.them((xoay_(v, 'y', s*.16)+A((s*.040, .010, .200)), t), c1, .8); v, t = cau((0, 0, 0), .015, 12, (1, .4, 3.4)); D.them((xoay_(v, 'y', s*.16)+A((s*.040, -.002, .198)), t), '#ff9db5', .8)
        a = np.linspace(-.1, pi+.1, 25); D.them((ong_theo(np.stack([.112*w*np.cos(a), 0*a+.005, .034+.112*np.sin(a)], 1), .0052, 6), bang(25, 6)), c1, .8); z0 = None
    o = D.xong(T('mu'), cot, that)
    if k == 'non_la': return [o], dict(z=.10, trong=lambda q: q[:, 2] > .194-np.hypot(q[:, 0], q[:, 1]-.013)*.74)
    return [o], (dict(z=z0, trong=lambda q: q[:, 2] > z0+.006) if z0 is not None else None)

def dung_voan(m, b):
    """Khăn voan cô dâu phủ sau tóc, buông tới giữa lưng, đung đưa theo khớp phụ."""
    that = lambda q: q*m.hs+m.tam; n, h = 23, 15; a = np.linspace(-1, 1, n); V = []
    for i in range(h): q = i/(h-1); z = .118-.02*a**2-q*.56+.0*q; ga = a*(1.15+.15*q); rx, ry = .100+.050*q**.7, .118+.045*q**.7; V.append(np.stack([rx*np.sin(ga)*1.08, .012+ry*np.cos(ga)*(1 if q > .1 else .35+.65*q/.1)+.010*q*np.cos(a*17), z], 1))
    P = np.concatenate(V); t = bang(h, n, False); e = P[t[n*6+n//2]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[1] > 0 else t[:, ::-1]; N = phap(P, t); M = Mieng(that(np.concatenate([P, P-N*.003])), np.concatenate([t, t[:, ::-1]+len(P)])); q = np.tile(np.repeat(np.linspace(0, 1, h), n), 2)
    b.khop_phu('phu_voan_1', that(A((0, .13, -.02))), 'dau'); b.khop_phu('phu_voan_2', that(A((0, .15, -.22))), 'phu_voan_1'); g1, g2 = buoc(.20, .40, q), buoc(.52, .78, q); W = np.zeros((len(M.v), len(TEN_KHOP))); W[:, CS['dau']] = 1; b.them(M, [vl((.97, .97, .99), .9, sang=.10)], W, {'phu_voan_1': g1*(1-g2), 'phu_voan_2': g2})

def quang_ganh(m, b, f):
    """Đòn gánh trên vai phải, hai thúng hoa quả treo hai đầu, mỗi bên một khớp phụ để đung đưa."""
    u = m.u; x = -.105*m.U; z0 = float(chieu_len(f, A([x]), A([m.ys]), m.zs+.16*u)[0])+.016*u; L = .78*u; k = np.linspace(-1, 1, 21); q = np.stack([0*k+x, k*L+m.ys, z0-.050*u*k**2], 1); W = lambda n: trong_so(m, np.tile(A((.01, 0, (m.ho[2]+m.zs)/2+.02*u)), (n, 1))); v = ong_theo(q, .0135*u*np.interp(abs(k), [0, .9, 1], [1.15, .9, .7]), 8, .6, A((0, 0, 1.))); i = np.array([[(20*8+j, 20*8+(j+1) % 8, 20*8) for j in range(1, 7)], [(j+1, j, 0) for j in range(1, 7)]]).reshape(-1, 3); b.them(Mieng(v, np.concatenate([bang(21, 8), i])), [vl(tt('#c49a5a'), .6)], W(len(v)))
    for ten, s, qua in (('truoc', -1, ('#f08a24', '#f5b52e', '#e2483d')), ('sau', 1, ('#57a639', '#8fc84a', '#f1e05a'))):
        g = A((x, s*L*.94+m.ys, z0-.046*u)); n = f'phu_ganh_{ten}'; b.khop_phu(n, g, 'nguc'); D = DoVat(); d = -.50*u
        for j in range(4): a = j*pi/2+pi/4; D.them(ong_([(0, 0, 0), (.150*u*cos(a), .150*u*sin(a), d+.07*u)], .0032*u, 5), '#b98d4f', .8)
        D.them(tx([(.0001, d-.055*u), (.110*u, d-.055*u), (.150*u, d+.010*u), (.165*u, d+.070*u), (.155*u, d+.070*u), (.140*u, d+.025*u)], 24), '#c9a15c', .85); D.them(tx([(.168*u, d+.058*u), (.174*u, d+.066*u), (.168*u, d+.076*u), (.155*u, d+.074*u)], 24), '#a97c3c', .8); D.them(tx([(.152*u, d+.034*u), (.0001, d+.044*u)], 20), '#6f8f3a', .8)
        for j in range(15): a = j*2.4; r_ = .034*u*(j**.5); D.them(cau((r_*cos(a), r_*sin(a), d+(.066+.030*(1-j/15))*u), .036*u, 10), qua[j % 3], .5, bong=.2)
        M = gop(D.d); M.c = None; M.v = M.v+g; M.w = np.tile(g, (len(M.v), 1)); b.them(M, D.v, np.zeros((len(M.v), len(TEN_KHOP))), {n: np.ones(len(M.v))})

def dung_kinh(m, F, cot, T):
    k = m.ct.get('kinh') or 'khong'
    if k == 'khong': return []
    D = DoVat(); r = F.r; y = F.ye-r*1.34; c = m.ct.get('mau_kinh') or ('#1c1c22' if k != 'kinh_vang' else '#d4a63a'); g = .0024 if k in ('tron', 'vuong') else .0030; X, Z = max(F.xe*1.04, r*1.24), F.ze-.001; n = 32; a = 2*pi*np.arange(n+1)/n
    def vien(s):
        e = {'tron': 2., 'vuong': 4., 'ram': 3., 'tim': 2., 'bao_ho': 4.}.get(k, 2.4); rx, rz = {'tron': (1.10, 1.10), 'vuong': (1.12, .92), 'ram': (1.22, 1.02), 'bao_ho': (1.30, 1.05)}.get(k, (1.12, 1.0)); x = np.sign(np.cos(a))*np.abs(np.cos(a))**(2/e)*r*rx; z = np.sign(np.sin(a))*np.abs(np.sin(a))**(2/e)*r*rz
        if k == 'tim': t = a; x = r*1.25*np.sin(t)**3; z = r*1.18*(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t))/16+.002
        return np.stack([s*(X+x), y+.25*np.maximum(x, 0)**2/r+.10*np.maximum(x, 0), Z+z], 1)
    for s in (1, -1):
        P = vien(s); D.them((lambda q, t: (q, t))(ong_theo(P, g, 6), bang(n+1, 6)), c, .3, .2 if k != 'tron' else .6, .3); v = np.concatenate([P[:-1], [P[:-1].mean(0)-A((0, .001, 0))]]); t = A([(i, (i+1) % n, n) for i in range(n)]); e = v[t[0]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[1] < 0 else t[:, ::-1]
        if k in ('ram', 'tim'): D.them((v, t), m.ct.get('mau_trong') or ('#15161c' if k == 'ram' else '#ff5c8a'), .06, .0, 1.)
        P = [(s*(X+r*1.10), y+r*.42, Z+r*.30), (s*(X+r*1.38), y+r*1.0, Z+r*.30), (s*.103*F.w, .000, Z+.004), (s*.100*F.w, .030, Z-.006)]; D.them(ong_(P, .0022, 6), c, .3, .2, .3)
    D.them(ong_([(-(X-r*1.06), y, Z+r*.18), (0, y-.003, Z+r*.36), (X-r*1.06, y, Z+r*.18)], .0022, 6), c, .3, .2, .3); return [D.xong(T('kinh'), cot, lambda v: v*m.hs+m.tam)]

def trang_suc(m, F, cot, T, b, f_ao):
    ds = m.ct.get('trang_suc') or []; ds = [ds] if isinstance(ds, str) else ds; ra = []; vang = '#e6b84a'; u = m.u; cm = m.ct.get('mau_trang_suc') or vang
    if 'hoa_tai' in ds or 'hoa_tai_dai' in ds:
        D = DoVat()
        for s in (1, -1):
            x, z = .098*(.5+.5*F.w)+.009, F.ze-.012-.031*m.ct['tai_to']; D.them(cau((s*x, .010, z), .0052, 10), cm, .2, .8)
            if 'hoa_tai_dai' in ds: D.them(ong_([(s*x, .010, z), (s*(x+.001), .010, z-.020)], .0012, 5), cm, .2, .8); D.them(cau((s*(x+.001), .010, z-.027), .0075, 10, (1, 1, 1.25)), m.ct.get('mau_da_quy') or '#ff5577', .1, bong=1.)
        ra.append((D.xong(T('hoa_tai'), cot, lambda v: v*m.hs+m.tam), 'dau'))
    if 'vong_co' in ds or 'chuoi_ngoc' in ds:
        n = 41; f = lambda p: np.minimum(than(m, p), f_ao(p))-.0025*u; zc = m.zs+.050*u
        def khoet(q): return -np.minimum(ell(q, (0, -.022*u, zc), (.074*m.U, .078*m.U, .066*u)), np.maximum(np.hypot(q[:, 0]/(.074*m.U), (q[:, 1]-.006*u)/(.080*m.U))-1, (m.zs+.046*u-q[:, 2])/(.07*u))*.07*u)
        q = vong_co(m, f, khoet, n, 0., 5); toa = np.stack([q[:, 0], q[:, 1]-.004*u, 0*q[:, 0]+.02*u], 1); nt = 'chuoi_ngoc' in ds
        if nt: d = DoVat(); [d.them(cau(p, .0068*u, 8), m.ct.get('mau_trang_suc') or '#fff4e6', .2, bong=.6) for p in q[:-1]]; M = gop(d.d); M.c = None; M.w = np.repeat(q[:-1], len(M.v)//(n-1), 0); b.them(M, d.v, co=.2)
        else: b.them(Mieng(ong_theo(q, .0022*u, 5, 1., toa), bang(n, 5), 0, None, np.repeat(q, 5, 0)), [vl(tt(cm), .2, .8)]); v, t = cau(q[n-1]+A((0, -.004, -.010))*u, .0085*u, 10, (1, .5, 1.2)); b.them(Mieng(v, t, 0, None, np.tile(q[0], (len(v), 1))), [vl(tt(m.ct.get('mau_da_quy') or '#38b6c9'), .1, bong=1.)])
    for ten, s, x_ in (('vong_tay', -1, .020), ('dong_ho', 1, .026)):
        if ten in ds:
            n = 21; a = np.linspace(0, 2*pi, n); x = m.xt-x_*u; r = vong_xy(m, x); P = np.stack([0*a+s*x, m.ys+(r+.004*u)*np.cos(a), m.zs+(r+.004*u)*np.sin(a)], 1); day_ = ten == 'dong_ho'; q = ong_theo(P, (.0042 if not day_ else .0030)*u, 6, 2.6 if day_ else 1., A((1., 0, 0))); b.them(Mieng(q, bang(n, 6), 0, None, np.repeat(P, 6, 0)), [vl(tt(cm) if not day_ else (.03, .03, .04), .25 if not day_ else .6, .8 if not day_ else 0)])
            if day_: v, t = tx([(.0001, 0), (.0155, 0), (.0155, .006), (.012, .0075), (.0001, .0075)], 18); v = v*u+A((s*x, m.ys, m.zs+r+.004*u)); w = np.tile(A((s*x, m.ys, m.zs)), (len(v), 1)); b.them(Mieng(v, t, 0, None, w), [vl(tt(cm), .2, .8)]); v2, t2 = tx([(.0118, .0078), (.0001, .0080)], 16); b.them(Mieng(v2*u+A((s*x, m.ys, m.zs+r+.004*u)), t2, 0, None, w[:len(v2)] if len(v2) <= len(w) else np.tile(w[:1], (len(v2), 1))), [vl((.9, .92, .95), .15, bong=.8)])
    return ra

def vong_xy(m, x):
    k = np.linspace(.0, .08*m.U, 80); h = than(m, np.stack([0*k+x, 0*k+m.ys, m.zs+k], 1)); return float(k[(h > 0).argmax()])

CAM = ('mic', 'dan_ghita', 'bong_da', 'bong_ro', 'o', 'ly_tra', 'tra_sua', 'hoa', 'sach', 'dien_thoai', 'vo_xeng', 'co_nho', 'long_den', 'gay', 'bua', 'cap', 'choi', 'gay_dieu_khien')
def vat_cam(m, k, tay, cot, T, f_ao=None):
    """Vật cầm: trục đứng của vật chạy dọc theo ngón cái (nắm tay lại, ngón cái lên trời thì vật đứng thẳng). Trả (vật, khớp)."""
    h = m.hk; D = DoVat(); s = 1 if tay == 'T' else -1; ct = m.ct; c1 = ct.get('mau_vat') or None; P0 = A((m.xt+.074*h, m.ys, m.zs-.031*h)); g = 1.
    dat = lambda v: np.stack([s*(P0[0]+v[:, 0]*h), P0[1]-v[:, 2]*h, P0[2]+v[:, 1]*h], 1)
    if k == 'mic': D.them(tx([(.0001, -.075), (.011, -.072), (.0135, .0), (.016, .055), (.0165, .060)], 16), c1 or '#26262c', .4, .3); D.them(tx([(.017, .058), (.0185, .062), (.0185, .068), (.017, .071)], 16), '#c9ccd4', .25, .9); D.them(cau((0, 0, .090), .0245, 16), '#9a9ea8', .45, .6)
    elif k in ('bong_da', 'bong_ro'):
        r = .098 if k == 'bong_da' else .110; R = r/h**.5; c = A((.01, -R-.004+.031-.012, 0)); v, t = cau((0, 0, 0), 1., 24)
        if k == 'bong_ro':
            D.them((v*R+c, t), '#e8762c', .75); a = np.linspace(0, 2*pi, 33); q = R*1.003
            for P in (np.stack([q*np.cos(a), q*np.sin(a), 0*a], 1), np.stack([q*np.cos(a), 0*a, q*np.sin(a)], 1), np.stack([0*a, q*np.cos(a), q*np.sin(a)], 1)): D.them((ong_theo(P+c, .0028, 5, 1., A((.37, .5, .77))), bang(33, 5)), '#2a1a12', .7)
        else:
            f = (1+5**.5)/2; I = A([(0, a, b*f) for a in (1, -1) for b in (1, -1)]+[(a, b*f, 0) for a in (1, -1) for b in (1, -1)]+[(b*f, 0, a) for a in (1, -1) for b in (1, -1)]); I /= np.linalg.norm(I[0]); v, t, _, _ = marching_cubes(np.linalg.norm(np.stack(np.meshgrid(*[np.linspace(-1.2, 1.2, 25)]*3, indexing='ij'), -1), axis=-1)-1, 0, gradient_direction='ascent'); v = v*.1-1.2; v /= np.linalg.norm(v, axis=1)[:, None]; t = t if np.cross(v[t[0, 1]]-v[t[0, 0]], v[t[0, 2]]-v[t[0, 0]])@v[t[0, 0]] > 0 else t[:, ::-1]; v, t, a = che(v, t, .92-(v@I.T).max(1)); v /= np.linalg.norm(v, axis=1)[:, None]; D.them((v*R+c, t[~a]), '#f5f5f2', .45, bong=.3); D.them((v*R+c, t[a]), c1 or '#22242c', .45, bong=.3)
    elif k == 'o':
        D.them(ong_([(0, 0, -.10), (0, 0, .70)], .0055, 8), '#c9ccd4', .3, .8); D.them(ong_([(0, 0, -.06), (0, 0, -.12), (.018, 0, -.145), (.038, 0, -.125)], .0095, 8), '#6b3f22', .5); n = 8; K_ = 64; a = 2*pi*np.arange(K_)/K_; ds = []; q = np.linspace(.02, 1, 9)
        for x in q: vien = 1-.045*x*(1-np.abs(np.cos(a*n/2)))*2; ds.append(np.stack([.50*x*vien*np.cos(a), .50*x*vien*np.sin(a), .74-.20*x**2.1+.018*x*(1-np.abs(np.cos(a*n/2)))], 1))
        V = np.concatenate(ds); t = bang(9, K_); e = V[t[5]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[2] > 0 else t[:, ::-1]; mui = (np.degrees(np.arctan2(V[t].mean(1)[:, 1], V[t].mean(1)[:, 0])) % 360//(360/n)).astype(int) % 2; W2 = V-A((0, 0, .004)); c_ = c1 or '#e2434f'
        for i, x in ((0, c_), (1, ct.get('mau_vat2') or '#fff3e0')): D.them((V, t[mui == i]), x, .6); D.them((W2, t[mui == i][:, ::-1]), dam(tt(x), .75), .7)
        D.them(ong_([(0, 0, .72), (0, 0, .775)], .005, 6), '#6b3f22', .5)
        for i in range(n): b_ = 2*pi*i/n; D.them(ong_([(0, 0, .60), (.24*cos(b_), .24*sin(b_), .675)], .0018, 4), '#aeb2ba', .4, .6)
    elif k in ('ly_tra', 'tra_sua'):
        if k == 'ly_tra': D.them(tx([(.0001, -.048), (.026, -.048), (.030, -.040), (.034, .045), (.031, .045), (.029, .030)], 22), c1 or '#f4f1ea', .25, bong=.5); D.them(tx([(.030, .031), (.0001, .0315)], 20), '#8a4b16', .1, bong=.9); a = np.linspace(-1.35, 1.35, 11); D.them((ong_theo(np.stack([.030+.024*np.cos(a), 0*a, .024*np.sin(a)*1.1], 1)*A((1, 1, 1)), .0045, 6, 1., A((0, 1., 0))), bang(11, 6)), c1 or '#f4f1ea', .25, bong=.5)
        else:
            D.them(tx([(.0001, -.075), (.027, -.075), (.037, .058)], 22), c1 or '#d9a877', .2, bong=.6); D.them(tx([(.039, .056), (.040, .062), (.030, .080), (.0001, .086)], 22), '#f7f7f7', .15, bong=.8); D.them(ong_([(.004, 0, .05), (.012, 0, .150)], .0052, 8), ct.get('mau_vat2') or '#ff6fa3', .4)
            for i in range(16): a = i*2.4; D.them(cau((.0285*cos(a), .0285*sin(a), -.066+.011*(i % 4)), .0062, 8), '#2b1710', .2, bong=.6)
    elif k == 'dien_thoai': D.them(hop_((.0, -.002, .020), (.066, .009, .135), .003), c1 or '#23252d', .25, bong=.6); D.them(hop_((0, -.0072, .020), (.058, .001, .122)), '#6fc3ff', .1, sang=.5)
    elif k == 'sach': D.them(hop_((.012, -.004, .035), (.125, .024, .170), .002), c1 or '#3a6ea5', .6); D.them(hop_((.016, -.004, .035), (.122, .018, .162)), '#fbf6e8', .8); D.them(hop_((.012, -.0165, .070), (.070, .0015, .026)), '#ffd23f', .5)
    elif k == 'hoa':
        for i in range(9):
            a = i*2.4; r = .010+.017*(i**.5); D.them(ong_([(0, 0, -.06), (r*.4*cos(a), r*.4*sin(a), .03), (r*1.5*cos(a), r*1.5*sin(a), .12+.012*(i % 3))], .0024, 5), '#3f8f3a', .7); c = A((r*1.6*cos(a), r*1.6*sin(a), .132+.014*(i % 3))); q = (c1 or '#ff6f91', '#ffd23f', '#ffffff')[i % 3]
            for j in range(5): b_ = j*2*pi/5; D.them(cau(c+A((.0125*cos(b_), .0125*sin(b_), .002)), .0105, 8, (1, 1, .6)), q, .7)
            D.them(cau(c+A((0, 0, .006)), .0075, 8), '#f7a72c' if i % 3 != 1 else '#a0522d', .7)
        v, t = tx([(.012, -.055), (.016, .0), (.046, .095)], 20); a = np.arctan2(v[:, 1], v[:, 0]); D.them((v, t), '#fbe3ec', .6); D.them((v*A((.97, .97, 1)), t[:, ::-1]), '#f3cbd9', .6); D.them(tx([(.0165, -.004), (.019, .0), (.0165, .006)], 16), '#e2434f', .4)
    elif k == 'co_nho': 
        D.them(ong_([(0, 0, -.08), (0, 0, .30)], .0040, 6), '#caa46a', .6); n = 13; x = np.linspace(0, 1, n); z = np.linspace(0, 1, 7); V = A([(.004+.19*a, .010*sin(a*6), .165+.125*b) for b in z for a in x]); t = bang(7, n, False); D.them((V, t), c1 or '#da251d', .7); D.them((V, t[:, ::-1]), c1 or '#da251d', .7); st = sao(.036, 5, .42, .100, .228); C = A([(.100, .228)]); q = np.concatenate([st, C]); t = A([(i, (i+1) % 10, 10) for i in range(10)])
        for s_ in (1, -1): v = np.stack([q[:, 0], .010*np.sin((q[:, 0]-.004)/.19*6)+s_*.0016, q[:, 1]], 1); e = v[t[0]]; o = np.cross(e[1]-e[0], e[2]-e[0])[1]*s_ > 0; D.them((v, t if o else t[:, ::-1]), '#ffe11a', .7)
    elif k == 'long_den':      # đèn ông sao
        D.them(ong_([(0, 0, -.12), (0, 0, .20)], .0048, 6), '#caa46a', .6); st = sao(.115, 5, .42, 0, .30); n = len(st); V = np.concatenate([np.stack([st[:, 0], 0*st[:, 0], st[:, 1]], 1), [(0, -.028, .30), (0, .028, .30)]]); t = []
        for i in range(n): t += [(i, (i+1) % n, n), ((i+1) % n, i, n+1)]
        t = A(t); e = V[t[0]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])[1] < 0 else t[:, ::-1]; D.them((V, t), c1 or '#ff4438', .4, sang=.35); a = np.linspace(0, 2*pi, 33); D.them((ong_theo(np.stack([.120*np.cos(a), 0*a, .30+.120*np.sin(a)], 1), .0035, 5), bang(33, 5)), '#ffd23f', .5)
        for i in range(0, n, 2): D.them(ong_([(st[i, 0], 0, st[i, 1]), (0, -.029, .30)], .0025, 4), '#ffd23f', .5)
    elif k == 'gay': H_ = m.zh*1.0/h; D.them(ong_([(0, 0, -H_*.92), (0, 0, .0), (0, 0, .05), (-.020, 0, .082), (-.050, 0, .072)], .0085, 8), c1 or '#7a4a26', .5, bong=.2); D.them(tx([(.0105, -H_*.92-.012), (.0115, -H_*.92+.012)], 10), '#2a2a2a', .8)
    elif k == 'choi':      # chổi cán dài: cán dựng dọc ngón cái, đầu chổi phía dưới
        L_ = m.zs*.66/h; D.them(ong_([(0, 0, -L_), (0, 0, .34)], .0095, 8), '#c49a5a', .6); D.them(tx([(.014, -L_+.03), (.022, -L_), (.018, -L_-.03)], 12), '#8a2f2f', .6); v, t = tx([(.018, -L_), (.050, -L_-.10), (.078, -L_-.22), (.0001, -L_-.22)], 20); g_ = np.arctan2(v[:, 1], v[:, 0]); v = v*A((1.35, .5, 1)); v[:, 0] *= 1+.05*np.sin(g_*9); D.them((v, t), c1 or '#d8b25a', .9)
    elif k == 'gay_dieu_khien':
        D.them(ong_([(0, 0, -.06), (0, 0, .07)], .0120, 8), '#22242a', .6)
        for j in range(5): D.them(tx([(.0001, .07+.058*j), (.0145, .07+.058*j), (.0145, .128+.058*j), (.0001, .128+.058*j)], 14), '#ffffff' if j % 2 else '#e03434', .4)
    elif k == 'bua': D.them(ong_([(0, 0, -.10), (0, 0, .16)], .0105, 8), '#b5793f', .6); D.them(hop_((0, 0, .170), (.115, .034, .034), .005), '#8d929c', .3, .8)
    elif k == 'vo_xeng': D.them(ong_([(0, 0, -.07), (0, 0, .20)], .0062, 8), '#c9ccd4', .25, .8); D.them(tx([(.0001, -.0), (.028, .004), (.043, .020), (.046, .036), (.043, .036), (.026, .010), (.0001, .006)], 20, 'y') if 0 else (lambda v, t: (xoay_(v, 'x', -.9)+A((0, .0, .20)), t))(*tx([(.0001, 0), (.030, .005), (.044, .022), (.046, .036), (.042, .035), (.026, .011), (.0001, .007)], 20)), '#d6d9e0', .2, .85); D.them(ong_([(0, 0, -.09), (0, 0, -.01)], .0098, 8), '#2a2a2a', .6)
    elif k == 'cap': D.them(hop_((0, 0, 0), (.02, .11, .018), .004), '#4a2c18', .5); v, t = hop_((0, 0, 0), (.080, .33, .24), .018); D.them((xoay_(v, 'x', 0)+A((0, 0, 0)), t), c1 or '#7a4526', .5, bong=.2)
    elif k == 'dan_ghita': return ghita(m, D, cot, T, f_ao)
    else: return None
    if k == 'cap': dat = lambda v: np.stack([s*(P0[0]+.005+(v[:, 2]*0+np.where(np.abs(v[:, 2]) >= 0, v[:, 2], 0))*h*1.0+.0*h), P0[1]+v[:, 1]*h, P0[2]-v[:, 0]*h], 1)
    v0 = dat(np.eye(3)); o = np.linalg.det(v0-dat(np.zeros((1, 3))))
    if o < 0:
        for d in D.d: d.t = d.t[:, ::-1]
    if k == 'cap':      # cặp treo dưới lòng bàn tay theo hướng ngón
        for i, d in enumerate(D.d[1:]): d.v = d.v+A((0, 0, .15))
    return D.xong(T('vat_'+tay), cot, dat), 'ban_tay_'+tay

def ghita(m, D, cot, T, f):
    """Đàn ghi ta đeo trước bụng, gắn theo ngực. Cần đàn hướng sang bên trái nhân vật."""
    u = m.u*.95; c1 = m.ct.get('mau_vat') or '#c9803a'; a = np.linspace(0, 2*pi, 48, endpoint=False); R = lambda a: .118*(1+.16*np.cos(a+pi)-.22*np.exp(-((np.abs(np.abs(a-pi)-pi/2+.18))/.32)**2)); r = R(a); X, Z = r*np.cos(a)*1.32, r*np.sin(a)*1.08; k = len(a); vo = np.concatenate([np.stack([X*q, 0*X+y, Z*q], 1) for q, y in ((.02, -.042), (.97, -.042), (1., -.038), (1., .034), (.97, .038), (.02, .038))]); t = bang(6, k); e = vo[t[k*2]]; t = t if np.cross(e[1]-e[0], e[2]-e[0])@(e.mean(0)*A((1, 0, 1))) > 0 else t[:, ::-1]; y_ = vo[t][:, :, 1].mean(1); g = y_ < -.040
    D.them((vo, t[g]), c1, .3, bong=.5); D.them((vo, t[~g]), dam(tt(c1), .45), .3, bong=.5); dia = lambda r, x, y, mau, n=22: D.them((lambda v, t: (np.stack([v[:, 0]+x, y-v[:, 2], v[:, 1]], 1), t))(*[q if i == 0 else q for i, q in enumerate(tx([(r, 0), (r, .0008), (.0001, .0010)], n))]), mau, .5); dia(.043, .035, -.0425, '#6b3a18'); dia(.036, .035, -.0435, '#1d120c')
    D.them(hop_((-.075, -.045, 0), (.016, .008, .072), .002), '#3a2012', .5); D.them(hop_((.255, -.046, 0), (.290, .018, .036), .003), '#4a2a16', .5); D.them(hop_((.432, -.040, 0), (.080, .014, .050), .004), dam(tt(c1), .45), .4)
    for i in range(6): z = (i-2.5)*.0052; D.them(ong_([(-.075, -.051, z*1.4), (.40, -.0575, z)], .0007, 3), '#e9e4d2', .3, .6); D.them(cau((.408+.022*(i % 3), -.036, (.032 if i < 3 else -.032)), .0062, 8), '#d9d9d9', .3, .8)
    for i in range(9): D.them(hop_((.395-.030*i, -.0555, 0), (.0022, .0012, .034)), '#d8d2c0', .3, .6)
    g = rad(24); O = A((-.035*u, 0, m.zw+.020*u)); y = float(mat_truoc(lambda p: f(p) if f else than(m, p), O[0], O[2], -.4, .05)); dat = lambda v: np.stack([v[:, 0]*cos(g)-v[:, 2]*sin(g), v[:, 1], v[:, 0]*sin(g)+v[:, 2]*cos(g)], 1)*u+O+A((0, y-.044*u, 0))
    o = D.xong(T('dan'), cot, dat); return o, 'nguc'

# ───────── công thức và dựng ─────────
MAC_DINH = dict(ten='Người', tuoi=24, gioi='nam', cao=1., beo=0., co_bap=.2, dau_to=1., mau_da='#f0c19c', dang_mat='tron', ma_phinh=.3, ma_hong=.5, mat_to=1., mat_xa=0., mat_dang='tron', mau_mat='#5a3418', trang_diem=0., mui='nho', mui_to=1., mieng_rong=1., moi_day=1., mau_moi='', may_kieu='cong', may_day=1., rau='khong', tan_nhang=0., not_ruoi=False, tai_to=1.,
                toc='ngan_re_ngoi', mau_toc='#2a1a12', **GON)

TRANG_SUC = ('hoa_tai', 'hoa_tai_dai', 'vong_co', 'chuoi_ngoc', 'vong_tay', 'dong_ho')
TU_CHON = dict(mau_deo='#3f5f3a', mau_moi='#b5504a', mau_mu='#d8343b', mau_mu2='#ffffff', mau_vat='#c9803a', mau_vat2='#fff3e0', mau_kinh='#1c1c22', mau_ca_vat='#8b1e2d', mau_tap_de='#e6e6eb', mau_toc2='#e0803a', mau_day_lung='#1c1008', mau_so_mi='#f1f2f5')      # còn để đúng màu này thì máy tự chọn màu hợp với món đồ

TU_KIN = ('vay_lien', 'dam_cong_chua', 'ca_si_nu', 'yem', 'lien_quan', 'sieu_nhan')      # áo đã liền quần hoặc váy

def day_du(ct):
    """Công thức người dùng -> đủ trường, giá trị lạ về mặc định hoặc về trong khoảng. Nhận cả dạng {gia_tri: {...}} của app."""
    ct = dict(ct or {}); v = {**{k: x for k, x in ct.items() if k != 'gia_tri'}, **(ct.get('gia_tri') or {})}
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuy_chon_nguoi.json'), encoding='utf-8') as f: bang_ = json.load(f)['loai']['nguoi']['truong']
    except (OSError, ValueError, KeyError): bang_ = []
    for t in bang_:
        k, x = t['ma'], v.get(t['ma'])
        if x is None: continue
        if t['kieu'] == 'so' and not (k == 'tuoi' and x in MA_TUOI):
            try: x = float(x); x = min(t['max'], max(t['min'], x)) if math.isfinite(x) else None
            except (TypeError, ValueError): x = None
        elif t['kieu'] == 'chon' and x not in [c['ma'] for c in t['chon']]: x = None
        elif t['kieu'] == 'mau' and x != '' and not (isinstance(x, str) and len(x) == 7 and x[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in x[1:])): x = None
        if x is None: del v[k]
        else: v[k] = x
    for k, x in TU_CHON.items():
        if str(v.get(k, '')).lower() == x: del v[k]
    if not v.pop('hai_mau_toc', True): v.pop('mau_toc2', None)
    if v.pop('co_gang', None) is False: v.pop('mau_gang', None)
    ds = v.get('trang_suc') or []; ds = [ds] if isinstance(ds, str) else list(ds); v['trang_suc'] = ds+[k for k in TRANG_SUC if v.pop(k, False) is True and k not in ds]; v = {**MAC_DINH, **v}
    if v['quan'] == 'khong' and v['ao'] not in TU_KIN: v['quan'] = 'ong_rong' if v['ao'] == 'ao_dai' else 'short'      # áo không che tới chân thì luôn phải có quần
    return v

def nam_tay(ben, k=1.):
    """Góc các khớp ngón để nắm vật cầm: {khớp: (x, y, z) độ}."""
    s = 1 if ben == 'T' else -1; return {**{f'ngon_{n}_{ben}_{i}': (0., s*(80 if i == 1 else 95)*k, 0.) for n in ('tro', 'giua', 'nhan', 'ut') for i in (1, 2)}, f'ngon_cai_{ben}_1': (0., s*35*k, s*30*k), f'ngon_cai_{ben}_2': (0., 0., s*45*k)}

def dung(ct, cot):
    """Dựng một người. Xem đầu tệp về cách dùng kết quả."""
    ct = day_du(ct); m = so_do(ct); F = so_mat(m); ten = str(ct.get('ma') or 'nguoi'); T = lambda x: f'{ten}_{x}'; c = bo_suu_tap('NG_'+ten, cot)
    da = tt(ct['mau_da']); toc = tt(ct['mau_toc']); moi = tt(ct['mau_moi']) if ct['mau_moi'] else lai_mau(da, (.62, .10, .10), .40+.22*m.nul)
    mau = dict(da=da, toc=toc, hong=lai_mau(dam(da, .95), (.85, .13, .10), .55), bong_mat=lai_mau(dam(da, .62), (.35, .10, .08), .25), moi=moi, mi=(.018, .012, .012), may=dam(toc, .75))
    b = Bo(m); mu, xm = dung_mu(m, F, c, T); f_toc, toc_ = dung_toc(m, F, mau, c, T, b, xm); g, cung, mt = tao_mat(m, F, mau, c, T, f_toc); cung += mu+toc_+dung_kinh(m, F, c, T)
    lo, hi = A((-m.xt-.03, -.30*m.u, 0)), A((m.xt+.03, .24*m.u, m.cam+.05*m.u)); v, t = khoi(lambda p: than(m, p), lo, hi, 0, 3, truc_thua(m, lo, hi, .0190*max(m.u, .62)))
    for cc in (lambda v: np.maximum(-.02*m.u, np.minimum(v[:, 2]-noi_co(m, v[:, 1]), -.004*m.u-ngoai_co(m, v))), lambda v: abs(v[:, 0])-m.xt, lambda v: .062*m.u-v[:, 2]): v, t, a = che(v, t, cc(v)); t = t[a]
    v, t = gon(v, t); v = v-phap(v, t)*(.0025*m.u*buoc(.008*m.u, 0, ngoai_co(m, v))*buoc(-.002*m.u, .003*m.u, v[:, 2]-noi_co(m, v[:, 1])))[:, None]      # dải chồng lên cổ của lưới đầu: thụt vào cho khỏi lấm chấm
    da_ = Mieng(v, t, 0, da); b2 = Bo(m); vung, f_ao, f_quan = dung_do(b2, ct, da); da_ = an(da_, vung, .017*m.u); tat = giay_f(m, ct['giay'])[1]
    if ct['giay'] in ('the_thao', 'cao_co', 'da', 'bot') and ct['mau_tat']: v, t, a = che(da_.v, da_.t, da_.v[:, 2]-tat-.045*m.u); da_ = Mieng(v, t, a.astype(int), da)
    dau_da = sum(len(d[0].v) for d in b.ds); b.them(da_, [vl_dinh(), vl(tt(ct['mau_tat'] or '#ffffff'), .8)]); gang = tt(ct['mau_gang']) if ct.get('mau_gang') else None; dung_tay_chan(b, da, lai_mau(da, (1, .72, .68), .28), gang); dung_giay(b, ct, da)
    for M, W, phu in b2.ds: b.them(Mieng(M.v, M.t, M.m, M.c, M.w), b2.vls, W, phu)
    cung = [(x, 'dau') for x in cung]+trang_suc(m, F, c, T, b, f_ao or (lambda p: than(m, p)))
    if ct.get('mu') == 'vong_hoa' and ct.get('voan', True): dung_voan(m, b)
    if ct.get('deo') == 'quang_ganh': quang_ganh(m, b, f_ao or (lambda p: than(m, p)))
    for tay, k in (('P', ct.get('cam_phai')), ('T', ct.get('cam_trai'))):
        x = vat_cam(m, k, tay, c, T, f_ao) if k and k != 'khong' else None
        if x: cung.append(x)
    for x, k in cung:
        if k == 'dau' and x.parent is None: x.parent = g
    b.phu.update(b2.phu); b.cha.update(b2.cha); khop = khop_goc(m); cha = dict(CHA)
    khop.update({k: x for k, x in b.phu.items() if k not in khop}); cha.update(b.cha); o, w = b.xong(T('than'), c)
    # da cổ của thân lấy pháp tuyến theo đúng trường của đầu để không lộ đường nối
    V, me = da_.v, o.data; q = V[:, 2]-noi_co(m, V[:, 1]); i = np.flatnonzero((abs(V[:, 0]) < .10*m.u) & (q > -.030*m.u))
    if len(i):
        e = .0012*m.hs; G = np.stack([dau(m, F, V[i]+x)-dau(m, F, V[i]-x) for x in np.eye(3)*e], 1); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; L = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', L); N = np.empty(len(L)*3, 'f'); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3).astype(float)
        doi_n = np.full(len(me.vertices), -1); doi_n[i+dau_da] = np.arange(len(i)); k = np.flatnonzero(doi_n[L] >= 0); a = doi_n[L[k]]; wn = (buoc(-.030*m.u, -.008*m.u, q[i])*buoc(.10*m.u, .08*m.u, abs(V[i, 0])))[a]*buoc(.25, .75, (N[k]*G[a]).sum(1)); N[k] = N[k]*(1-wn[:, None])+G[a]*wn[:, None]; N[k] /= np.maximum(np.linalg.norm(N[k], axis=1), 1e-9)[:, None]; me.normals_split_custom_set(N.tolist())
    return dict(khop=khop, cha=cha, da=[(o, w)], cung=cung, mat=g, vay=dict(gau_quan=m.zg+.095*m.u, gau=m.gau_vay) if 'vay_0_1' in khop else None, so_do=dict(cao=m.H, dai_chan=m.zh-m.zc, dai_tay=m.xt-m.xs, dau=m.hd, ban_chan=m.fk*.25, kieu='nguoi'), nam_tay={t: nam_tay(t) for t, k in (('T', ct.get('cam_trai')), ('P', ct.get('cam_phai'))) if k not in (None, 'khong', 'dan_ghita', 'bong_da', 'bong_ro')})
MAU = {
 'be_bong': dict(ten='Bé Bông', tuoi=1.3, gioi='nu', toc='em_be', mau_toc='#4a2c1a', ma_phinh=.9, ma_hong=.9, mat_to=1.05, ao='ao_thun', hoa_tiet='vien', mau_ao='#ffd6e0', mau_ao2='#ff8fab', hinh_ao='tim', mau_hinh='#ff5d8f', quan='the_thao', mau_quan='#ff8fab', mau_quan2='#ff8fab', giay='tran', mu='no_toc', mau_mu='#ff5d8f'),
 'cu_ti': dict(ten='Cu Tí', tuoi=5, toc='ba_chom', mau_da='#e3a878', ma_phinh=.8, ma_hong=.7, ao='yem', mau_ao2='#ffd23f', hoa_tiet='tron', quan='jean', mau_quan='#3f6fb0', giay='the_thao', mau_giay='#d8343b', mau_giay2='#ffffff', tan_nhang=.6),
 'be_na': dict(ten='Bé Na', tuoi=6, gioi='nu', toc='hai_chum', mau_no='#ffd23f', mau_toc='#3a2016', ma_phinh=.7, ma_hong=.9, ao='vay_lien', quan='khong', mau_ao='#ff7f9f', mau_ao2='#ffffff', giay='da', mau_giay='#c2354f', cam_phai='long_den'),
 'ban_bin': dict(ten='Bạn Bin học sinh', tuoi=9, toc='mai_ngo', mau_toc='#1c1412', ao='hoc_sinh', mau_ao='#ffffff', quan='lung', mau_quan='#27408b', giay='the_thao', mau_giay='#ffffff', mau_giay2='#2f6fdb', kinh='tron', ma_hong=.6, cam_trai='sach'),
 'ban_mai': dict(ten='Bạn Mai học sinh', tuoi=11, gioi='nu', toc='hai_bim', mau_no='#d8202a', mau_toc='#241712', ao='hoc_sinh', mau_ao='#ffffff', quan='vay_xep', mau_quan='#27408b', mau_quan2='#27408b', giay='da', mau_giay='#23232b', tan_nhang=.5),
 'co_lan': dict(ten='Cô giáo Lan', tuoi=27, gioi='nu', toc='dai_thang', mau_toc='#18100e', ao='ao_dai', mau_ao='#5fb8cf', mau_ao2='#ffffff', hoa_tiet='hoa', mau_hinh='#ffc94d', quan='ong_rong', mau_quan='#ffffff', giay='da', mau_giay='#f0dcd2', trang_suc=['hoa_tai'], mat_dang='hanh_nhan', dang_mat='trai_xoan', trang_diem=.4, mau_moi='#c94f5e'),
 'anh_tuan': dict(ten='Anh Tuấn', tuoi=24, toc='ngan_re_ngoi', mau_toc='#2a1a12', ao='ao_thun', mau_ao='#2a9d8f', hinh_ao='set', mau_hinh='#ffd23f', quan='jean', giay='cao_co', mau_giay='#e4572e', mau_giay2='#ffffff', mat_dang='hanh_nhan', trang_suc=['dong_ho']),
 'chi_linh': dict(ten='Chị Linh văn phòng', tuoi=28, gioi='nu', toc='bob', mau_toc='#4a2618', mai='cheo', ao='so_mi_dai', mau_ao='#cfe3f7', quan='vay_ngan', mau_quan='#2f3e63', mau_quan2='#2f3e63', giay='da', mau_giay='#23232b', kinh='vuong', mat_dang='hanh_nhan', dang_mat='trai_tim', trang_suc=['hoa_tai', 'dong_ho'], trang_diem=.3),
 'bac_si_minh': dict(ten='Bác sĩ Minh', tuoi=38, toc='vuot_nguoc', mau_toc='#1d1512', ao='bac_si', quan='tay', mau_quan='#3b4a63', giay='da', mau_giay='#2b1d16', kinh='vuong', mat_dang='hanh_nhan', mui='cao'),
 'dau_bep_tam': dict(ten='Đầu bếp Tám', tuoi=45, beo=.8, toc='hoi_cua', mau_toc='#231712', rau='ria_venh', ao='dau_bep', mau_ao='#ffffff', mau_ao2='#d8343b', quan='dai', mau_quan='#3a3f4c', giay='da', mau_giay='#22222a', mu='dau_bep', tap_de=True, mau_tap_de='#d8343b', cam_phai='vo_xeng', dang_mat='tron', mui='to', ma_hong=.8),
 'ca_si_vy': dict(ten='Ca sĩ Vy', tuoi=23, gioi='nu', toc='dai_xoan', mau_toc='#7a3b1e', mau_toc2='#e0803a', ao='ca_si_nu', mau_ao='#8a3ffc', mau_ao2='#ffcf40', quan='khong', giay='da', mau_giay='#ffcf40', trang_suc=['hoa_tai_dai', 'vong_co', 'vong_tay'], trang_diem=1., mat_dang='xech', mau_moi='#d23a5e', mau_mat='#4b3a8c', cam_phai='mic'),
 'nhac_cong_duy': dict(ten='Nhạc công Duy', tuoi=22, toc='xoan_ngan', mau_toc='#20140f', ao='ao_thun', mau_ao='#f3efe6', khoac='ao_khoac', mau_khoac='#a8452f', quan='jean', mau_quan='#2b3550', giay='bot', mau_giay='#6b4226', mau_giay2='#e9d9b8', cam_phai='dan_ghita', mat_dang='cup'),
 'cong_nhan_hung': dict(ten='Công nhân Hùng', tuoi=34, co_bap=.9, mau_da='#c98a5a', toc='hoi_cua', rau='lun_phun', ao='cong_nhan', mau_ao='#2d5fa8', mau_ao2='#ff7a1a', quan='jean', mau_quan='#4a5568', giay='bot', mau_giay='#b5793f', mau_giay2='#e9d9b8', mu='bao_ho', cam_phai='bua', dang_mat='vuong', mui='to', may_kieu='dam'),
 'cau_thu_long': dict(ten='Cầu thủ Long', tuoi=19, co_bap=.6, mau_da='#d79a68', toc='undercut', mau_toc='#1a1311', ao='the_thao', mau_ao='#e02b35', mau_ao2='#ffd23f', so_ao='10', mau_hinh='#ffffff', quan='short_the_thao', mau_quan='#ffffff', mau_quan2='#e02b35', giay='the_thao', mau_giay='#23c4b4', mau_giay2='#ffffff', mau_tat='#e02b35', cam_trai='bong_da', mu='bang_do', mau_mu='#ffd23f'),
 'sieu_nhan_lua': dict(ten='Siêu nhân Tia Nắng', tuoi=26, co_bap=1., toc='dau_dinh', mau_toc='#5a2c12', ao='sieu_nhan', mau_ao='#1f6fd6', mau_ao2='#ffffff', mau_hinh='#ffb81c', hinh_ao='sao', mau_khoac='#ff6a3d', quan='bo', mau_quan='#1a4f9c', giay='sieu_nhan', mau_giay='#ff6a3d', mau_giay2='#ffb81c', mau_gang='#ff6a3d', dang_mat='vuong', mat_dang='hanh_nhan', may_kieu='dam'),
 'chu_nam_nong_dan': dict(ten='Chú Năm nông dân', tuoi=52, mau_da='#b97a4c', toc='ngan_re_ngoi', mau_toc='#3a302c', rau='ria_mep', ao='ba_ba', mau_ao='#4b3a34', mau_ao2='#5c4840', quan='ong_rong', mau_quan='#2b2522', giay='dep', mau_giay='#5a3b26', mau_giay2='#2e2018', mu='non_la', mau_mu2='#4b3a34', mui='to', mat_dang='hiep'),
 'ba_ngoai': dict(ten='Bà ngoại', tuoi=74, gioi='nu', beo=.35, toc='bui_thap', mau_toc='#d9d6d2', mai='khong', ao='ba_ba', mau_ao='#8e5aa8', mau_ao2='#7a4a93', quan='ong_rong', mau_quan='#2a2430', giay='sandal', mau_giay='#6b4a3a', mau_giay2='#3a2820', kinh='tron', trang_suc=['hoa_tai', 'chuoi_ngoc'], mat_dang='cup', ma_hong=.7, may_day=.7),
 'ong_noi': dict(ten='Ông nội', tuoi=78, toc='hoi', mau_toc='#ececea', rau='quai_non', ao='len', mau_ao='#5b7f5a', mau_ao2='#e9d9b8', quan='tay', mau_quan='#6b5846', giay='da', mau_giay='#4a2f1e', kinh='vuong', cam_phai='gay', mat_dang='hiep', mui='to', may_day=1.3, ma_hong=.7),
 'giam_doc_khoa': dict(ten='Giám đốc Khoa', tuoi=46, beo=.25, toc='vuot_nguoc', mau_toc='#3c3430', ao='vest', mau_ao='#28324a', quan='tay', mau_quan='#28324a', giay='da', mau_giay='#1c1412', mau_ca_vat='#b3202e', cam_trai='cap', trang_suc=['dong_ho'], mat_dang='hanh_nhan', mui='cao'),
 'cong_chua_sen': dict(ten='Công chúa Sen', tuoi=16, gioi='nu', toc='dai_re_giua', mau_toc='#6b3a1c', ao='dam_cong_chua', quan='khong', mau_ao='#ff9ec4', mau_ao2='#fff1f6', mau_day_lung='#ffcf40', giay='da', mau_giay='#ffcf40', mu='vuong_mien', trang_suc=['hoa_tai_dai', 'vong_co'], mat_dang='tron', trang_diem=.4, mau_mat='#2f7d6b'),
 'chi_hoa_the_thao': dict(ten='Chị Hoà chạy bộ', tuoi=30, gioi='nu', co_bap=.5, mau_da='#d9a272', toc='duoi_ngua', mau_toc='#2c1a12', mai='khong', ao='ba_lo', mau_ao='#ff5d73', hoa_tiet='tron', quan='bo', mau_quan='#2b2d42', giay='the_thao', mau_giay='#ffffff', mau_giay2='#ff5d73', trang_suc=['dong_ho'], mu='bang_do', mau_mu='#ffffff'),
 'anh_kiet_da_mau': dict(ten='Anh Kiệt nhảy hiện đại', tuoi=21, mau_da='#7a4a2c', toc='afro', mau_toc='#1a100c', ao='ao_ni', mau_ao='#ffb703', mau_ao2='#ffffff', quan='the_thao', mau_quan='#23263a', mau_quan2='#ffb703', giay='cao_co', mau_giay='#ffffff', mau_giay2='#ffb703', kinh='ram', mui='to', moi_day=1.25),
 'chu_bo_doi_thang': dict(ten='Chú bộ đội Thắng', tuoi=27, co_bap=.6, mau_da='#d29a68', toc='hoi_cua', mau_toc='#1c1412', ao='bo_doi', mau_ao='#5b7346', mau_ao2='#4a5f38', quan='tay', mau_quan='#4f6540', giay='bot', mau_giay='#2b2119', mau_giay2='#4a3a2a', mu='mu_coi', mau_mu='#5f7a48', deo='ba_lo', mau_deo='#44573a', dang_mat='vuong', mat_dang='hanh_nhan'),
 'chi_canh_sat_ha': dict(ten='Chị cảnh sát Hà', tuoi=29, gioi='nu', toc='bui_thap', mau_toc='#1d1410', mai='khong', ao='canh_sat', mau_ao='#8fb3d9', mau_ao2='#27406b', quan='tay', mau_quan='#27406b', giay='da', mau_giay='#16171c', mu='mu_kepi', mau_mu='#27406b', mau_mu2='#16243f', cam_phai='gay_dieu_khien', mat_dang='hanh_nhan', dang_mat='trai_xoan'),
 'co_thom_ve_sinh': dict(ten='Cô Thơm vệ sinh môi trường', tuoi=46, gioi='nu', beo=.25, mau_da='#d9a272', toc='duoi_ngua_thap', mau_toc='#2c1e18', mai='khong', ao='cong_nhan', mau_ao='#2f8f6b', mau_ao2='#ff8a1e', quan='dai', mau_quan='#25604a', giay='ung', mau_giay='#22262b', mau_giay2='#3a4048', mu='tai_beo', mau_mu='#2f8f6b', co_gang=True, mau_gang='#ffd23f', cam_phai='choi', mat_dang='cup', ma_hong=.7),
 'di_bay_hang_rong': dict(ten='Dì Bảy hàng rong', tuoi=50, gioi='nu', mau_da='#c98d5e', toc='bui_thap', mau_toc='#33261f', mai='khong', ao='ba_ba', mau_ao='#b5546a', mau_ao2='#9a4458', quan='ong_rong', mau_quan='#26222a', giay='dep', mau_giay='#6b4a3a', mau_giay2='#3a2820', mu='non_la', khan_co='khan_ran', deo='quang_ganh', mat_dang='hiep', ma_hong=.7),
 'co_dau_ngoc': dict(ten='Cô dâu Ngọc', tuoi=25, gioi='nu', toc='bui_thap', mau_toc='#3a2016', mai='cheo', ao='dam_cong_chua', quan='khong', mau_ao='#ffffff', mau_ao2='#fdf6f0', mau_day_lung='#f3d9a4', giay='da', mau_giay='#f6efe8', mu='vong_hoa', trang_suc=['hoa_tai_dai', 'vong_co'], cam_phai='hoa', trang_diem=.7, mau_moi='#d2475e', mat_dang='hanh_nhan', dang_mat='trai_xoan', ma_hong=.7),
 'chu_re_phong': dict(ten='Chú rể Phong', tuoi=28, toc='ngan_re_ngoi', mau_toc='#1f1512', ao='vest', mau_ao='#f4efe6', quan='tay', mau_quan='#f4efe6', mau_day_lung='#c9a36a', ca_vat='no', mau_ca_vat='#8b1e2d', hoa_cai=True, giay='da', mau_giay='#6b4226', mat_dang='hanh_nhan'),
 'be_mit_tap_bo': dict(ten='Bé Mít tập bò', tuoi=1, toc='em_be', mau_toc='#3a241a', ma_phinh=1., ma_hong=.9, mat_to=1.05, ao='lien_quan', mau_ao='#8fd0f0', mau_ao2='#ffffff', mau_hinh='#ff8a5c', quan='dai', giay='tran'),
}
