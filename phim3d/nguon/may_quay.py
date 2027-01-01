"""Máy quay chuyên nghiệp: mỗi cú một dòng, máy tự tính khoảng cách, ống kính, bố cục, độ trễ, tránh vật cản.

    p.quay('day_vao', ho, tu=0, den=3)                    # tiến vào mặt hổ
    p.quay('qua_vai', ho, toi=te, tu=3)                   # qua vai hổ nhìn mặt tê; bỏ den: quay tới cú sau
    p.quay('ngang_mat', ho, co='can', mat=.5, may=(-.2, 0, 1.15))      # cover: mặt cao nửa hình, máy lia trái 0,2 bề ngang hình, phóng 1,15 lần
    p.rung_may(4.2, manh=1)                               # rung mạnh rồi tắt dần quanh giây 4,2
    p.dao_dien()                                          # hoặc để app tự dựng cả chuỗi cú theo lời thoại, hành động

Cách làm: p.quay chỉ ghi lại ý định và đặt vết cắt. Đường máy được giải khi cả phim đã diễn xong (hoan_tat, hoặc lúc có
người hỏi c['dat']). Mỗi cú: công thức kiểu quay -> khoảng cách, tiêu cự theo khối bao thật của nhân vật -> giá máy có quán
tính (lò xo tắt dần tới hạn) -> xếp bố cục -> thử vài phương án (cao hơn, xoay đi, gần lại, đổi phía) lấy bản không bị che.
Góc máy (goc): 0 là ngay trước mặt, 90 là ngang hông trái, 180 là sau lưng. Hệ của xe: -Y phía trước, +X bên trái.
"""
import bpy, chung, math, re, sys, zlib
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import mat_san

FPS = 24
LE = 24              # mỗi cú tính dư ngần này khung ở hai đầu, để hai cú hòa hình vào nhau được
# cỡ cảnh: (phần nhân vật phải nằm trọn, chiếm tối đa bao nhiêu phần bề cao, bề rộng khung, khẩu độ)
CO = {'dai_canh': ('than', .30, .40, 11.), 'toan': ('than', .68, .74, 5.6), 'trung': ('tren', .84, .80, 3.5), 'can': ('mat', .74, .72, 2.4), 'dac_ta': ('nhin', .62, .82, 1.8)}
BAC = list(CO)
CACH = dict(can=1.32, trung=1.35, toan=1.35, dai_canh=1.5)      # đầu ở cỡ gần hơn kế bên phải to hơn cỡ này ít nhất ngần ấy lần, loại nhân vật nào cũng vậy
# kiểu: góc đầu, góc cuối, độ nâng đầu, cuối (độ), cỡ đầu, cỡ cuối, tiêu cự, thêm
QUANH = {
    'ngang_mat':  (30, 23, 3, 3, 'trung', 'trung', 42, {}),
    'day_vao':    (36, 20, 6, 3, 'toan', 'can', 35, {}),
    'keo_ra':     (18, 36, 3, 10, 'can', 'toan', 32, {}),
    'vong_quanh': (78, -14, 7, 5, 'toan', 'toan', 28, {}),
    'cau_len':    (28, 40, 1, 30, 'toan', 'dai_canh', 28, {}),
    'cau_xuong':  (44, 24, 30, 4, 'dai_canh', 'toan', 28, {}),
    'bay':        (128, 28, 24, 5, 'dai_canh', 'toan', 24, {}),
    'bam_sau':    (162, 150, 13, 9, 'toan', 'toan', 24, dict(tre=2.6, rung='ruot_duoi', cy=-.16)),
    'bam_ngang':  (86, 42, 4, 1, 'toan', 'toan', 28, dict(tre=3., rung='ruot_duoi')),
    'sat_banh':   (52, 34, None, None, 'toan', 'toan', 20, dict(z=.42, rung='ruot_duoi', to=1.12)),
    'tren_cao':   (180, 172, 60, 68, 'dai_canh', 'toan', 28, {}),
    'nghieng':    (34, 22, -3, 0, 'trung', 'trung', 28, dict(lan=(10, 5))),
    'cam_tay':    (24, 30, 2, 3, 'trung', 'trung', 45, dict(rung='cam_tay')),
    'zoom_nhanh': (26, 24, 3, 3, 'toan', 'can', 30, {}),
    'chong_mat':  (14, 10, 2, 2, 'can', 'can', 80, {}),
    'lia_nhanh':  (28, 24, 3, 3, 'trung', 'trung', 34, {}),
    'hai_nguoi':  (30, 20, 5, 4, 'toan', 'toan', 40, {}),
    'doi_net':    (34, 30, 4, 4, 'toan', 'toan', 60, {}),
}
RIENG = ('vuot_dau', 'ne_xe', 'vut_qua', 'gan_xe', 'goc_nhin', 'qua_vai')
KIEU = (*QUANH, *RIENG)
TEN_KHAC = {'flycam': 'bay', 'orbit': 'vong_quanh', 'bay_vong': 'vong_quanh', 'dolly_zoom': 'chong_mat', 'pov': 'goc_nhin', 'tien_vao': 'day_vao', 'lui_ra': 'keo_ra', 'bam_duoi': 'bam_sau',
            'chay_ngang': 'bam_ngang', 'phong_to': 'zoom_nhanh', 'can_cau_len': 'cau_len', 'can_cau_xuong': 'cau_xuong', 'thap_sat_banh': 'sat_banh', 'nghieng_may': 'nghieng', 'whip': 'lia_nhanh'}
TEN_VIET = dict(ngang_mat='Máy ngang tầm mắt', day_vao='Máy tiến vào', keo_ra='Máy lùi ra', vong_quanh='Bay vòng quanh', cau_len='Máy nâng lên cao', cau_xuong='Máy từ cao hạ xuống', bay='Bay từ trên cao lượn tới', bam_sau='Đuổi theo phía sau',
                bam_ngang='Chạy song song bên cạnh', sat_banh='Máy thấp sát bánh xe', tren_cao='Nhìn từ trên cao', nghieng='Khung hình nghiêng', cam_tay='Máy cầm tay', zoom_nhanh='Phóng to thật nhanh', chong_mat='Tiến vào, nền giãn ra',
                lia_nhanh='Lia máy thật nhanh', hai_nguoi='Hai nhân vật cùng khung', doi_net='Chuyển nét giữa hai nhân vật', vuot_dau='Máy vượt lên đầu xe', ne_xe='Xe lao vào máy, máy né', vut_qua='Xe vút qua máy', gan_xe='Máy gắn trên xe', goc_nhin='Nhìn từ mắt nhân vật', qua_vai='Nhìn qua vai')
THAY = ('cam_tay', 'bam_ngang', 'cau_xuong', 'gan_xe')
DOI = ('hai_nguoi', 'doi_net', 'tren_cao', 'lia_nhanh')      # có toi thì khung hình tính cho cả hai
GAN = ('trung', 'can', 'dac_ta')
CA_HAI = ('cau_xuong', 'cau_len', 'bay', 'keo_ra', 'vong_quanh')      # cảnh rộng mà có xe chạy sát bên: lấy trọn cả hai
THEO_MUI = ('gan_xe', 'goc_nhin', 'qua_vai')      # máy gắn với xe: xe xoay thì máy xoay theo
CAN_HAI = ('hai_nguoi', 'doi_net', 'qua_vai')
HOP_NOI = {'ngang_mat', 'day_vao', 'cam_tay', 'nghieng', 'keo_ra', 'qua_vai', 'chong_mat', 'zoom_nhanh', 'gan_xe', 'hai_nguoi', 'doi_net', 'lia_nhanh', 'cau_xuong'}      # thấy mặt suốt cú
RUNG = {None: 0., 'khong': 0., 'chan_may': .03, 'cam_tay': .42, 'ruot_duoi': .20}      # độ, ở tiêu cự 35
AN_TOAN = .95
CAO_KHUNG = {'toan': .0, 'trung': .02, 'can': .05, 'dac_ta': .04, 'dai_canh': -.38}      # nhân vật nằm cao hay thấp trong khung; toàn cảnh để thấp cho thấy trời, phố


def _bao(s): print('CẢNH BÁO:', s, file=sys.stderr, flush=True)
def muot(k): k = np.clip(k, 0, 1); return k*k*k*(k*(6*k-15)+10)
def da_ham(u, troi=.30):
    """Lấy đà và hãm mềm, nhưng không đứng chết ở hai đầu cú; ngoài cú thì trôi tiếp đều."""
    return troi*np.asarray(u, float)+(1-troi)*muot(u)


def giat_minh(n): return sorted(t for (_, k), (_, _, d) in n.nut.items() if k == 'may' for t, v, _ in d.viec if t > .4 and v > .85)      # giây đổi sang mặt ngạc nhiên, sợ


def doi_toc(n):
    """[(giây bắt đầu, 'phanh' | 'vot')]"""
    m = sorted(dict(n.moc_toc).items()); hd = [(w['t'], {'phanh': 'phanh', 'tang_toc': 'vot'}[w['loai']]) for w in n.viec_hd if w['loai'] in ('phanh', 'tang_toc')]
    ra = [x for x in hd if x[0] not in dict(m)]+[(a, 'phanh' if vb < va else 'vot') for (a, va), (b, vb) in zip(m, m[1:]) if abs(vb-va)/max(b-a, .05) > 3.5]
    return ra if not lai(n) else [x for x in ra if not any(w['loai'] != 'nguoc' and w['t']-1.1 < x[0] < w['den']+.9 for w in lai(n))]      # app tự nắn tốc độ quanh khúc cua, không phải xe phanh hay vọt


def ti_le():
    """Rộng chia cao của khung phim: phim.TI_LE, app đặt trước khi dựng cảnh."""
    return float(getattr(sys.modules.get('phim'), 'TI_LE', 16/9))


def tan_khung(tc):
    """(tan nửa góc ngang, tan nửa góc dọc) của ống kính; Blender tính tiêu cự theo cạnh dài của khung."""
    a = ti_le(); t = 18/np.asarray(tc, float); return (t, t/a) if a >= 1 else (t*a, t)


def _mem(x, s):
    """Làm mượt Gauss theo thời gian, giữ nguyên độ dốc ở hai đầu."""
    x = np.asarray(x, float)
    if s <= 0 or len(x) < 3: return x
    r = int(s*3)+1; k = np.exp(-.5*(np.arange(-r, r+1)/s)**2); k /= k.sum(); c = x[:, None] if x.ndim == 1 else x
    i = np.arange(1, r+1); n = len(c); dau = 2*c[0]-c[np.minimum(i, n-1)][::-1]; cuoi = 2*c[-1]-c[np.maximum(n-1-i, 0)]
    y = np.concatenate([dau, c, cuoi]); y = np.stack([np.convolve(y[:, j], k, 'valid') for j in range(y.shape[1])], 1); return y[:, 0] if x.ndim == 1 else y


def lo_xo(X, w):
    """Vật nặng kéo theo X (mỗi hàng một khung) bằng lò xo tắt dần tới hạn: X đi đều thì theo kịp, X tăng tốc a thì tụt lại a/w²."""
    X = np.asarray(X, float); V = np.gradient(X, axis=0)*FPS; y, v = X[0].copy(), V[0].copy(); ra = np.empty_like(X); ra[0] = y; n = 4; dt = 1/FPS/n
    for f in range(1, len(X)):
        for i in range(n):
            k = (i+1)/n; x = X[f-1]+(X[f]-X[f-1])*k; u = V[f-1]+(V[f]-V[f-1])*k; v = v+dt*(w*w*(x-y)+2*w*(u-v)); y = y+dt*v
        ra[f] = y
    return ra


def xoay(h, v):
    """Xoay v quanh trục Z góc h; h (n,), v (3,), (n,3) hoặc (n,m,3)."""
    h = np.asarray(h, float); v = np.asarray(v, float)
    if v.ndim == 3: h = h[:, None]
    c, s = np.cos(h), np.sin(h); x, y, z = v[..., 0], v[..., 1], v[..., 2]; return np.stack(np.broadcast_arrays(x*c-y*s, x*s+y*c, z), -1)


def huong(goc, nang):
    g, e = np.radians(goc), np.radians(nang); return np.stack(np.broadcast_arrays(np.cos(e)*np.sin(g), -np.cos(e)*np.cos(g), np.sin(e)), -1)


def truc(huong_nhin):
    """Phải, trên của máy nhìn theo hướng cho trước, chân trời ngang."""
    f = huong_nhin; r = np.stack([f[..., 1], -f[..., 0], 0*f[..., 0]], -1); r /= np.maximum(np.linalg.norm(r, axis=-1, keepdims=True), 1e-9); return r, np.cross(r, f)


# ───────────────────────── khối bao thật của nhân vật ─────────────────────────
_g = np.arange(110)+.5
HUONG = np.stack([np.sin(np.arccos(1-2*_g/110))*np.cos(np.pi*(1+5**.5)*_g), np.sin(np.arccos(1-2*_g/110))*np.sin(np.pi*(1+5**.5)*_g), 1-2*_g/110], 1)
NET_MAT = re.compile(r'(_ham|ham_|voham|rang|luoi|_mi_|miduoi|mitren|nhancau|hocden|mieng|_mui|_ria|_may_[pt]|_mat_[pt])', re.I)
MAT_NHIN = re.compile(r'(_mi_|miduoi|mitren|nhancau|hocden|_may_[pt]|_mat_[pt])', re.I)


def _bao_loi(V):
    if len(V) > 3000: V = np.concatenate([V[::len(V)//1500], V[V.argmin(0)], V[V.argmax(0)]])      # thưa bớt: sai dưới 1 cm
    return V[np.unique((V @ HUONG.T).argmax(0))]


class Than:
    """Khối bao trong hệ của xe: than (cả con), tren (nửa trước, đầu), mat (mặt), nhin (vùng mắt); hop: hộp cả con."""
    def __init__(s, nv, xe):
        chung.cap_nhat(nv.p.cot); goc = nv.xe.matrix_world.inverted(); g = nv.mat if not xe else nv.xe
        cua_mat = {g, *g.children_recursive} if g is not nv.xe else {o for o in nv.xe.children_recursive if not (nv.thu and (o == nv.thu or o in nv.thu.children_recursive))}
        tat, mat, nhin, dau = [], [], [], []
        for o in nv.xe.children_recursive:
            if o.type != 'MESH' or not len(o.data.vertices) or o.hide_render: continue
            a = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', a); M = np.array(goc @ o.matrix_world); V = a.reshape(-1, 3).astype(float) @ M[:3, :3].T+M[:3, 3]
            H = _bao_loi(V); tat.append(H)
            if o in cua_mat:
                if NET_MAT.search(o.name): mat.append(H)
                if MAT_NHIN.search(o.name): nhin.append(H)
                dau.append(V[::7] if len(V) > 3000 else V)
        T = np.concatenate(tat); s.lo, s.hi = T.min(0), T.max(0); s.dai, s.rong, s.cao = s.hi[1]-s.lo[1], s.hi[0]-s.lo[0], s.hi[2]
        s.than = _bao_loi(T); D = np.concatenate(dau); M = np.concatenate(mat or [T]); N = np.concatenate(nhin or mat or [T])
        giua = N[:, 1].mean(); la_thu = g is not nv.xe
        if la_thu: M = np.concatenate([M, D[D[:, 1] < giua+.35*(N[:, 0].max()-N[:, 0].min())]])      # thú: thêm trán, tai
        s.mat, s.nhin = _bao_loi(M), _bao_loi(N); q = D if la_thu else T
        t = T[(T[:, 1] < (s.lo[1]+s.hi[1])/2) & (T[:, 2] > s.cao*.12)] if not la_thu else np.concatenate([D[(D[:, 1] < giua+1.6*(N[:, 0].max()-N[:, 0].min()))], M])
        s.tren = _bao_loi(t if len(t) > 8 else q); s.giua = lambda k: (getattr(s, k).min(0)+getattr(s, k).max(0))/2
        lo, hi = M.min(0), M.max(0); y = s.nhin[:, 1].min(); c = s.giua('nhin')      # điểm phải nhìn thấy: giữa mắt, hai mắt, miệng
        s.diem = np.array([(c[0], y, c[2]), (lo[0]*.5+c[0]*.5, y, c[2]), (hi[0]*.5+c[0]*.5, y, c[2]), (c[0], lo[1], lo[2]*.6+c[2]*.4)])

    def ra(s, tam, h):
        """Từ tam đi theo hướng h bao xa thì ra khỏi hộp."""
        with np.errstate(divide='ignore', invalid='ignore'): t = np.where(h > 0, (s.hi-tam)/h, np.where(h < 0, (s.lo-tam)/h, np.inf))
        return np.maximum(t.min(-1), 0)


def goc_ro(nv):
    """Góc quay cận lớn nhất mà sừng, mõm của chính thú chưa che mắt bên kia. Dò tia một lần rồi nhớ. Xe biết nói: không giới hạn."""
    if hasattr(nv, '_goc_ro'): return nv._goc_ro
    nv._goc_ro = 90.
    if not nv.thu: return 90.
    ds = [o for o in nv.mat.children_recursive if o.type == 'MESH' and len(o.data.polygons) and not o.hide_render]; mat = [o for k in 'PT' for o in ds if re.search(rf'_mat_{k}(\.\d+)?$', o.name)]
    if len(mat) < 2: return 90.
    dg = bpy.context.evaluated_depsgraph_get(); goc = nv.xe.matrix_world.inverted(); can_ = [(BVHTree.FromObject(o, dg), (goc @ o.matrix_world).inverted()) for o in ds if not MAT_NHIN.search(o.name)]
    X = []
    for o in mat: a = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', a); M = np.array(goc @ o.matrix_world); X.append(a.reshape(-1, 3).astype(float) @ M[:3, :3].T+M[:3, 3])
    for g in range(15, 66, 5):
        for ben in (1, -1):
            h = huong(float(g*ben), 5.)
            for V in X:
                k = (V-V.mean(0)) @ h; q = V[k > np.percentile(k, 60)]; q = q[::max(1, len(q)//24)]; ro = 0
                for v in q:
                    a = Vector(v+h*.03); ro += not any(c.ray_cast(m @ a, (m.to_3x3() @ Vector(h)).normalized(), 12)[0] is not None for c, m in can_)
                if ro < .5*len(q): nv._goc_ro = float(max(12, g-15)); return nv._goc_ro
    return nv._goc_ro


class Vet:
    """Đường chạy thật của nhân vật theo khung: P (n,3), h (n,), v. Ngoài phim thì nối thẳng tiếp."""
    def __init__(s, p, nv):
        s.dau, K = -60, p.so_khung+2+p._dau_duoi; F = np.arange(0, K+1); X = [(lambda q, c: (q[0]+Vector((0, 0, c)), *q[1:]) if c else q)(nv._vi_tri(f/FPS), nv._bay(f/FPS)) for f in F]
        v0 = (X[1][3]-X[0][3])*FPS; ln = nv._lan(0); truoc = []; nguoc = chieu(nv, 0.) < 0
        for f in range(s.dau, 0):
            P, h = p.duong(max(nv.s0+v0*f/FPS, -20.) if not nguoc else nv.s0-v0*f/FPS); truoc.append((P+Vector((math.cos(h), math.sin(h), 0))*ln, h+math.pi if nguoc else h, 0, v0*f/FPS))
        a, b, c = np.array(truoc[-1][0]), np.array(X[0][0]), np.array(X[1][0])      # người đứng quay lưng, đứng lệch đường, ngồi sẵn trên xe: trước giây 0 không ở chỗ đường nói
        if abs(math.remainder(truoc[-1][1]-X[0][1], 2*math.pi)) > math.radians(2) or np.linalg.norm((b-a)-(c-b)) > .15: truoc = [(X[0][0]+(X[1][0]-X[0][0])*f, X[0][1], 0, x[3]) for f, x in zip(range(s.dau, 0), truoc)]
        X = truoc+X; P = np.array([tuple(x[0]) for x in X]); h = np.unwrap([x[1] for x in X]); q = np.array([x[3] for x in X])
        m = np.arange(1, 61)[:, None]; P = np.concatenate([P, P[-1]+(P[-1]-P[-2])*m]); s.h = np.r_[h, np.repeat(h[-1], 60)]; s.P = P; s.v = np.r_[np.gradient(q)*FPS, np.repeat((q[-1]-q[-2])*FPS, 60)]

    def __getitem__(s, F): i = np.clip(np.asarray(F)-s.dau, 0, len(s.h)-1); return s.P[i], s.h[i], s.v[i]


# ───────────────────────── xe quay đầu, rẽ, chạy ngược ─────────────────────────
def lai(nv): return getattr(nv, 'viec_lai', ())


def chieu(nv, t):
    """+1 chạy cùng chiều mét đường, -1 ngược chiều. Đã vào đường nhánh thì tính theo chiều lúc sắp rẽ."""
    if not lai(nv): return 1
    return nv._chieu(t) or next((c for w in reversed(lai(nv)) if w['loai'] == 're' and w['t'] <= t and (c := nv._chieu(w['t']-.01))), 1)


def khuc_cua(nv, tu, den):
    """Các khúc cua có phần nằm trong khoảng tu..den; lạng nhẹ thì không kể."""
    return [c for c in nv._khuc_cua() if c[1] > tu+1e-6 and c[0] < den-1e-6 and abs(c[2]) > .5] if lai(nv) else []


def quay_lung(c): return c[3] != 're' and abs(c[2]) < 4.2      # khúc cua làm xe quay mặt lại


def _huong_cu(v, cua, tu, den, t, lung=False):
    """Hướng của giá máy ở các giây t. Quay đầu: đứng theo hướng sau khi quay, xe tự xoay mặt lại với máy (lung: theo hướng cũ, để máy bám đuôi vẫn ở sau lưng). Quay vòng: giữ hướng lúc đầu. Rẽ: xoay theo nhưng chậm hơn xe."""
    H = lambda x: np.interp(np.asarray(x, float)*FPS-v.dau, np.arange(len(v.h)), v.h); h = H(t)
    for a, b, g, loai in cua:
        tong, da = H(b)-H(a), H(np.clip(t, a, b))-H(a)
        if loai == 're': h = h-da+tong*muot((t-a+.15)/(b-a+.95))
        elif abs(g) > 4.2 or lung or abs(H(min(b, den))-H(a)) < .5*abs(tong): h = h-da
        else: h = h+tong-da
    return h


def huong_gia(nv, t, tu=0., den=None, lung=False):
    """Hướng chuẩn cho máy bám xe trong cú tu..den ở giây t. Xe không có khúc cua nào trong cú thì đúng bằng hướng mũi xe."""
    den = nv.p.giay if den is None else den; cua = khuc_cua(nv, tu, den)
    if cua: k0 = round(tu*FPS); den = min([den, *((m.frame-1)/FPS for m in bpy.context.scene.timeline_markers if m.camera and m.frame-1 > k0)]); cua = khuc_cua(nv, tu, den)      # cú không ghi den thì hết ở chỗ cắt kế tiếp
    return float(_huong_cu(vet(nv.p, nv), cua, tu, den, t, lung)) if cua else nv._vi_tri(t)[1]


# ───────────────────────── vật cản của bối cảnh ─────────────────────────
MAT_DAT = ('DiaHinh', 'PHO_Dat')      # cỏ, vỉa hè: một lưới trải tới chân trời nên to ngang núi


class Can:
    """Nhà, cây, đất... để dò tia. Mỗi lưới dựng một cây BVH khi cần; mỗi bản sao chỉ đổi hệ toạ độ."""
    def __init__(s, p):
        bpy.context.view_layer.update(); s.dg = bpy.context.evaluated_depsgraph_get(); nv = set(p.cot.all_objects); w = bpy.context.scene.world; s.bien = w.get('NTV_BIEN') if w else None; s.dh = None; s.o = []; T, R = [], []; kho = {}
        for o in bpy.context.scene.objects:
            if o.type != 'MESH' or o in nv or o.hide_render or not len(o.data.polygons) or not o.visible_shadow and o.name.startswith(('May', 'TT_Bien')): continue      # mặt biển không đỡ chân: lội trên đáy cát
            k = o.data.as_pointer()
            if k not in kho: b = np.array(o.bound_box); kho[k] = b.min(0)/2+b.max(0)/2, np.linalg.norm(b.max(0)-b.min(0))/2
            c, r = kho[k]; M = np.array(o.matrix_world); r = r*np.linalg.norm(M[:3, :3], axis=0).max()
            if r > 3000 and not o.name.startswith(MAT_DAT): continue      # núi ở chân trời
            T.append(M[:3, :3] @ c+M[:3, 3]); R.append(r); s.o.append(o)
        s.T, s.R = np.array(T).reshape(-1, 3), np.array(R); s.cay, s.nd = {}, {}; s.dat_may = np.flatnonzero(s.R > 60); s.dat = np.array([i for i in s.dat_may if s.o[i].name.startswith(mat_san.DAT)], int); s.cau = [[o, None] for o in s.o if o.name.startswith(mat_san.CAU)]; s.het = np.flatnonzero(s.R <= 3000); s.gan_ = s.het      # mặt đất rộng chỉ để đo độ cao, không tính là vật chắn

    def quanh(s, X, xa=6.):
        """Chỉ giữ vật gần đường máy và nhân vật trong cú."""
        X = np.asarray(X).reshape(-1, 3); lo, hi = X.min(0)-xa, X.max(0)+xa; s.gan_ = s.het[np.linalg.norm(np.maximum(np.maximum(lo-s.T[s.het], s.T[s.het]-hi), 0), axis=1) < s.R[s.het]]

    def _cua(s, i):
        o = s.o[i]; k = o.data.as_pointer()
        if k not in s.cay: s.cay[k] = BVHTree.FromObject(o, s.dg)
        if i not in s.nd: s.nd[i] = o.matrix_world.inverted()
        return s.cay[k], s.nd[i], o.matrix_world

    def tia(s, a, b):
        """Có vật nào chắn giữa a và b không."""
        d = b-a; L = np.linalg.norm(d)
        if L < 1e-3 or not len(s.gan_): return False
        T = s.T[s.gan_]-a; k = np.clip(T @ d/L/L, 0, 1); q = np.flatnonzero(((T-k[:, None]*d)**2).sum(1) < s.R[s.gan_]**2); A, B = Vector(a), Vector(b)
        for i in s.gan_[q]:
            c, n, _ = s._cua(i); x, y = n @ A, n @ B; h = y-x; l = h.length
            if l > 1e-6 and c.ray_cast(x, h/l, l*.995)[0] is not None: return True
        return False

    def cach(s, a, r):
        """Khoảng cách tới bề mặt gần nhất, tối đa r."""
        q = np.flatnonzero(((s.T[s.gan_]-a)**2).sum(1) < (s.R[s.gan_]+r)**2); g = r; A = Vector(a)
        for i in s.gan_[q]:
            c, n, M = s._cua(i); x = n @ A; k = c.find_nearest(x, r/max(M.median_scale, 1e-3)*1.5)
            if k[0] is not None: g = min(g, (M @ k[0]-A).length)
        return g

    def cao_may(s, x, y, z): g = s._do_xuong(s.dat_may, x, y, z); return g if s.bien is None else max(g, s.bien+.25)      # máy quay không chìm dưới biển

    def cao_dat(s, x, y, z):
        """Độ cao mặt đất cho chân người ở (x, y), dò từ độ cao z xuống; z cao hơn mặt đường 1,2 m. Chỉ tính các vật ghi trong mat_san.py."""
        g = s._do_xuong(s.dat, x, y, z)
        for c in s.cau:
            o = c[0]; K = o.matrix_world
            if (K.translation.x-x)**2+(K.translation.y-y)**2 > 1e6 or c[1] is False: continue
            if c[1] is None: c[1] = BVHTree.FromPolygons([K @ v.co for v in o.data.vertices], [f.vertices[:] for f in o.data.polygons])
            k = mat_san.mat_cau(c[1], x, y, z-1.2); g = g if k is None else max(g, k)
        return g

    def _do_xuong(s, dat, x, y, z):
        g = -1e9
        if s.bien is not None and 'DiaHinh' in bpy.data.objects:      # cảnh có biển: ra khỏi đường thì theo đất rừng, xuống tận đáy cát
            if s.dh is None: s.dh = BVHTree.FromObject(bpy.data.objects['DiaHinh'], s.dg)
            k = s.dh.ray_cast((x, y, z), (0, 0, -1)); g = k[0].z if k[0] is not None else g
        for i in dat:
            if (s.T[i, 0]-x)**2+(s.T[i, 1]-y)**2 > s.R[i]**2: continue
            c, n, M = s._cua(i); a = n @ Vector((x, y, z)); h = (n.to_3x3() @ Vector((0, 0, -1))).normalized(); k = c.ray_cast(a, h)
            if k[0] is not None: g = max(g, (M @ k[0]).z)
        return g


# ───────────────────────── nhiễu tay cầm ─────────────────────────
def _nhieu(t, hat, ds):
    r = np.random.default_rng(hat); return np.stack([sum(a*np.sin(2*np.pi*f*r.uniform(.85, 1.18)*t+r.uniform(0, 6.283)) for f, a in ds) for _ in range(3)], 1)


TAY = ((.23, .55), (.57, .42), (1.1, .25), (1.9, .10)); XOC = ((3.1, .35), (5.3, .25), (7.4, .16)); GIAT = ((4.7, .6), (7.3, .5), (9.1, .35))


# ───────────────────────── một cú máy ─────────────────────────
def _cung_xe(n0, n, s, i):
    """n0 đang ngồi trên xe n, hoặc ngược lại, hoặc hai người cùng xe."""
    if not getattr(n0, 'chuyen_xe', None) and not getattr(n, 'chuyen_xe', None): return False
    import len_xe; return len_xe.cung_xe(n0, n, int(s.F[i])/FPS)


def _vo_xe(n):
    """Lưới thật của xe trong hệ gốc xe: xe chở người thì phải dò qua ô cửa, không dùng hộp bao được."""
    if not hasattr(n, '_vo_bvh'):
        bpy.context.view_layer.update(); I = n.xe.matrix_world.inverted(); V, T, k = [], [], 0
        for o in n.xe.children_recursive:
            if o.type != 'MESH' or o.hide_render or not len(o.data.polygons) or '_BANH_' in o.name or (n.thu and (o == n.thu or o in n.thu.children_recursive)) or '_TAYLAI' in o.name: continue
            a = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', a); M = np.array(I @ o.matrix_world); V.append(a.reshape(-1, 3).astype(float) @ M[:3, :3].T+M[:3, 3]); T += [tuple(x+k for x in p.vertices) for p in o.data.polygons]; k += len(V[-1])
        n._vo_bvh = BVHTree.FromPolygons(np.concatenate(V).tolist(), T)
    return n._vo_bvh


def _qua_vo(n, a, b):
    """Đoạn a-b (hệ gốc xe n) có vướng vỏ xe không; bỏ 12 cm sát b cho tóc, lưng ghế."""
    d = b-a; l = float(np.linalg.norm(d)); return _vo_xe(n).ray_cast(Vector(a), Vector(d/l), max(l-.12, .01))[0] is not None


class Cu:
    def __init__(s, p, kieu, nv, tu, den, toi, co, ben, manh, tieu_cu, rung, cao, goc, nghieng, xe, phong=None, khop=None):
        s.p, s.kieu, s.nv, s.tu, s.den, s.toi, s.manh, s.tieu_cu, s.rung, s.cao, s.goc, s.nghieng, s.xe = p, kieu, nv, tu, den, toi, manh, tieu_cu, rung, cao, goc, nghieng, xe
        s.khop = khop; s.co, s.ben, s.xong, s.loi, s.tu_dong, s.phong, s.truot, s.ca = co, ben, False, [], False, phong, 0., None; s.cua, s.nguoc_nhau, s._qua_vai, s.L, s.ben_tu, s._lat, s.thay, s.va = [], False, kieu == 'qua_vai', None, False, 1., None, None; s.hat = zlib.crc32(f'{kieu}{tu:.2f}{nv.ten}'.encode()); s.o = p._may('May_'+kieu, 35); s.o['kieu'] = TEN_VIET[kieu]
        # khi phim ngắn hơn chỗ đặt thì cú không lên hình, vẫn giữ để thứ tự không đổi

    # ── bộ khung thời gian
    def _moc(s):
        cat = sorted(m.frame-1 for m in bpy.context.scene.timeline_markers if m.camera); s.k0 = max(0, round(s.tu*FPS)); sau = [f for f in cat if f > s.k0]; het = min([s.p.so_khung, *sau])
        s.k1 = max(s.k0+1, het); d = s.k1 if s.den is None else min(s.k1, max(s.k0+2, round(s.den*FPS))); le = max(LE, s.p._dau_duoi+2); s.F = np.arange(s.k0-LE, s.k1+le+1); s.t = s.F/FPS; s.cuoi = s.k1 >= s.p.so_khung
        if s.cuoi and d == s.k1 and s.kieu not in ('ne_xe', 'vut_qua', 'gan_xe', 'goc_nhin', 'qua_vai'): d -= round(min(.45*FPS, .25*(d-s.k0)))      # cú kết: tới nơi rồi giữ một nhịp, không hết phim giữa đà
        s.u = (s.F-s.k0)/max(d-s.k0, 1); s.trong = (s.F >= s.k0) & (s.F < s.k1); s.dai_giay = (d-s.k0)/FPS; s.d = d

    def _truoc(s):
        """Cú p.quay ngay trước cú này, đã giải."""
        q = max((c for c in s.p._cu_may if c is not s and c.tu < s.tu-1e-6), key=lambda c: c.tu, default=None); return q and q.giai()

    def _lech_toi(s):
        """toi đứng đâu so với nv ở giữa cú (hệ của nv: +x bên trái, -y phía trước)."""
        i = [(s.k0+s.k1)//2]; P, h, _ = vet(s.p, s.nv)[i]; return xoay(-h, vet(s.p, s.toi)[i][0]-P)[0]

    def _than(s, nv, xe=None): return than(nv, s.xe if xe is None and nv is s.nv else bool(xe))

    def _gia(s, w, F=None):
        """Giá máy: gốc và hướng của xe sau khi qua lò xo. Hai người thì ở giữa hai xe."""
        F = s.F if F is None else F; F0 = np.arange(F[0]-36, F[-1]+1); ds = [s.nv]+([s.toi] if s.kieu in DOI and s.toi else [])
        P = np.mean([vet(s.p, n)[F0][0] for n in ds], 0); h = np.mean([vet(s.p, n)[F0][1] for n in ds], 0) if not any(lai(n) for n in ds) else vet(s.p, s.nv)[F0][1]
        if s.cua and s.kieu not in THEO_MUI: h = _huong_cu(vet(s.p, s.nv), s.cua, s.k0/FPS, s.k1/FPS, F0/FPS, s.kieu == 'bam_sau')
        X = np.c_[P, h]
        return P[36:], h[36:], lo_xo(X, w)[36:] if w else X[36:]

    def _hai(s, ten, kia=None):
        """Khối bao của hai nhân vật trong hệ của giá máy, theo từng khung."""
        ra = []
        for n in (s.nv, kia or s.toi): P, h = s._cho(n, ten in ('mat', 'nhin', 'diem')); ra.append(xoay(-s.H0, xoay(h, np.repeat(getattr(s._than(n), ten)[None], len(h), 0))+P[:, None]-s.P0[:, None]))
        return ra

    def _theo_xe(s, X):
        """Khối (m,3) của nv trong hệ giá máy, theo từng khung; giá đứng đúng hướng xe thì một bản cho mọi khung."""
        return X[None] if s.L is None else xoay(s.L, np.repeat(X[None], len(s.L), 0))

    def _ra(s, T, A, h): return T.ra(A, h) if s.L is None else T.ra(xoay(-s.L, A), xoay(-s.L, h))

    # ── đường máy theo công thức
    def _nguon(s, co, tc, h, them=1., tho=False):
        """Tâm ngắm và khoảng cách để cỡ cảnh co vừa khung khi nhìn từ hướng h."""
        ten, sh, sw, mo = CO[co]; ca = s.ca if s.kieu in CA_HAI and co not in GAN and not tho else None; hai = not tho and s.kieu in DOI and s.toi or ca      # tho: chỉ tính riêng nhân vật, chưa xét thứ tự cỡ
        nhom = hai and not ca and s._nhom(co)      # mẫu quay cận cả nhóm: khung theo các khuôn mặt, chịu cắt thân, _vua_mat lo cỡ
        X = np.concatenate(s._hai('diem' if nhom else 'than' if co not in GAN else 'tren', ca), 1) if hai else s._theo_xe(getattr(s._than(s.nv), ten))
        if hai: sh, sw = (.76 if co == 'toan' else .34, .92) if ca else (1., 1.) if nhom else (min(sh, .6), .84)
        if ti_le() < 1: sw = min(.9, sw*1.15); sh *= .8
        A = (X.min(1)+X.max(1))/2; r = X-A[:, None]; R, U = truc(-h); th, tv = tan_khung(tc); th, tv = np.broadcast_to(th, len(h))[:, None], np.broadcast_to(tv, len(h))[:, None]
        t = lambda v: np.einsum('nmk,nk->nm', np.broadcast_to(r, (len(h), *r.shape[1:])), v); sau = t(h)
        d = np.maximum(np.abs(t(R))/(sw*them*th), np.abs(t(U))/(sh*them*tv))+sau; d = d.max(1)
        if not hai and not tho: d = d*s._bac(co, tc, h)
        if co == 'dai_canh': d = np.maximum(d, 2.8/(2*sh*tv[:, 0]))      # xe bọ tí hon cũng phải thấy được phố xá quanh nó
        return np.broadcast_to(A, (len(h), 3)), d, mo, X

    def _bac(s, co, tc, h):
        """Lùi ra hay lại gần thêm mấy lần để thứ tự cỡ cảnh luôn đúng. Con đầu to thì 'nửa người' cũng chỉ là cái đầu, con cá thì cả thân cũng là cái đầu:
        tính mỗi cỡ một mình sẽ ra trung to hơn cận. Mốc là cận; đặc tả to hơn cận nhưng hai mắt vẫn vừa bề ngang hình."""
        i = len(h)//2; h = h[i:i+1]; L = s.L
        if L is not None: h = xoay(-L[i:i+1] if i else -L[len(L)//2:len(L)//2+1], h)      # xe đang rẽ: nhìn trong hệ của chính chiếc xe
        tc = np.broadcast_to(tc, (1,)).astype(float); T = s._than(s.nv); th, tv = tan_khung(tc); R, U = truc(-h)
        def do(X, A, x, truc_, t): r = X[None]-(A+h*x); z = np.maximum(-np.einsum('nmk,nk->nm', r, h), .05); y = np.einsum('nmk,nk->nm', r, truc_)/z; return float((y.max()-y.min())/2/t[0])
        s.L = None; tho = {c: s._nguon(c, tc, h, tho=True)[:2] for c in BAC}; s.L = L; to = {c: do(T.mat, A, x[0], U, tv) for c, (A, x) in tho.items()}
        A, x = tho['dac_ta']; tran = to['dac_ta']*max(1., .93/max(do(T.nhin, A, x[0], R, th), do(T.nhin, A, x[0], U, tv), 1e-3)); moi = dict(to)      # to nhất mà hai mắt, miệng còn trong hình
        moi['dac_ta'] = min(max(to['dac_ta'], to['can']*1.25), tran); truoc = 'dac_ta'
        for c in ('can', 'trung', 'toan', 'dai_canh'): moi[c] = min(to[c], moi[truoc]/CACH[c]); truoc = c
        if abs(moi[co]/to[co]-1) < .005: return 1.
        A, x = tho[co]; a, b = x[0]*.2, x[0]*8      # dò khoảng cách: máy sát thì độ to không tỉ lệ đơn giản với khoảng cách
        for _ in range(30): g = (a*b)**.5; a, b = (g, b) if do(T.mat, A, g, U, tv) > moi[co] else (a, g)
        return (a*b)**.5/x[0]

    def _quanh(s, m):
        g0, g1, e0, e1, c0, c1, tc, th = QUANH[s.kieu]; n = len(s.F); k = da_ham(s.u, .12 if s.cuoi else .30); M = s.manh; dg = s.dai_giay; to1 = 1.10
        if s.kieu == 'cau_len' and not s.co and (s.cuoi or dg < 2.2): c1, e1, to1 = 'toan', 20, .70      # kết hoặc cú ngắn: dừng ở cỡ mặt còn đọc được
        if s.kieu == 'tren_cao' and s.cuoi: c0, c1, e0, e1, to1 = 'toan', 'toan', 52, 64, .75      # kết thì bay lên, vẫn còn nhìn ra ai với ai
        if s.truot: g0, g1, e0, e1 = 60, 32, 9, 6      # đổi làn: nhìn chếch trước, hơi cao mới thấy vạch đường và xe lách
        if s.co:
            c1 = s.co[-1]; c0 = s.co[0] if len(s.co) > 1 else c1 if c0 == c1 else BAC[min(max(0, BAC.index(c1)+BAC.index(c0)-BAC.index(CO_CUOI[s.kieu])), 4)]
        lon = max((c for c in s.cua if c[3] != 're'), key=lambda c: c[1], default=None)
        if lon and c0 in GAN: c0 = 'toan'
        lech = 0.
        if s.goc is None and not s.toi: c0, lech = s._khac_truoc(g0, c0, c1)
        if s.toi and s.kieu in ('hai_nguoi', 'doi_net', 'lia_nhanh'):      # xe trước xe sau: máy ở phía trước, hơi cao để thấy cả hai mà không ra khỏi lòng đường
            y = xoay(-s.H0, vet(s.p, s.toi)[s.F][0]-vet(s.p, s.nv)[s.F][0]); xa = np.abs(y[s.trong, 1]).mean(); noi = s.kieu == 'doi_net'
            g0, g1, e0, e1, tc = (24+4*noi, 17+4*noi, 12, 10, 40+8*noi) if xa > 6 else (17+22*noi, 9+24*noi, 5, 4, 36+14*noi)
            if s.nguoc_nhau: g0, g1, e0, e1, tc = (58, 46, 12, 9, 32) if xa > 14 else (86, 78, 10, 7, 24) if xa > 6 else (34, 26, 14, 11, 32)      # hai xe ngược chiều: đứng bên hông mới thấy cả hai, không để xe kia chắn ngay trước máy
        if s.goc is not None: d = (g1-g0)/2; g0, g1 = s.goc-d, s.goc+d
        else: g = (g0+g1)/2; g0, g1 = g+(g0-g)*M+lech, g+(g1-g)*M+lech
        if s.kieu == 'vong_quanh': g0 = g1+min(g0-g1, 37*max(M, 1)*dg)      # đỉnh 60 độ mỗi giây: cú ngắn thì thu cung lại, không quất
        if s.goc is None and not s.toi and not s.xe:      # cận mặt: sừng, mõm không che mắt bên kia
            x = goc_ro(s.nv) if c1 in GAN or c0 in GAN else 90
            if c1 in GAN: g1 = min(max(g1, -x), x); y = x+(c0 not in GAN)*12; g0 = min(max(g0, -y), y)
            elif c0 in GAN: g0 = min(max(g0, -x), x)
        if s.khop:      # đường máy lấy từ số đo: kiểu quay chỉ còn cho góc nhìn, không tự đi
            g0 = g1 = (g0+g1)/2; c0 = c1; to1 = 1.
            if e0 is not None: e0 = e1 = (e0+e1)/2
        tc = max((s.tieu_cu or tc)*m['tc'], 17 if ti_le() >= 1 else 14); goc = (g0+(g1-g0)*k)*m['goc_ti']+m['goc']; ben = s.ben*m['ben']; phi = goc*ben
        if e0 is None: nang = np.zeros(n)
        else: nang = e0+(e1-e0)*k+m['nang']+(s.cao or 0)
        h = huong(phi, nang); to = th.get('to', 1.)
        A0, d0, mo0, X0 = s._nguon(c0, tc, h, to); A1, d1, mo1, X = s._nguon(c1, tc, h, to*(to1 if c0 == c1 else 1.))
        i0, i1 = BAC.index(c0), BAC.index(c1); d0, d1 = (np.maximum(d0, 1.35*d1), d1) if i0 < i1 else (d0, np.maximum(d1, 1.35*d0)) if i0 > i1 else (d0, d1)      # khung dọc: trung cảnh có khi gần bằng cận, vẫn phải thấy máy tiến vào hay lùi ra
        kb = k if s.kieu not in ('zoom_nhanh', 'chong_mat') else 0*k; ve = lon and lon[0]+.6*(lon[1]-lon[0])
        if lon and c1 in GAN and c0 not in GAN and s.kieu not in ('zoom_nhanh', 'chong_mat'): kb = muot((s.t-ve)/max(s.tu+dg-ve, .9))      # xe còn đang quay thì giữ cỡ rộng cho trọn xe, mặt quay lại rồi mới vào gần
        kc = np.clip(kb, -.12, 1.12)
        A = A0+(A1-A0)*kc[:, None]; d = np.exp(np.log(d0)+(np.log(d1)-np.log(d0))*kc)*m['d']; lens = np.full(n, float(tc)); mo = mo0+(mo1-mo0)*np.clip(kb, 0, 1)
        if e0 is None:      # máy đặt ở độ cao cố định sát đất
            z = th['z']*max(.6, s._than(s.nv).cao/4); nang = np.degrees(np.arcsin(np.clip((z-A[:, 2])/np.maximum(d, 1), -.6, .6))); h = huong(phi, nang+m['nang']*.5)
        T = s._than(s.nv); hai = s.toi and s.kieu in DOI
        if hai and s._khoa(): t = s.trong; A = np.repeat((A[t].min(0)+A[t].max(0))[None]/2, n, 0); d = np.full(n, d[t].max()); X, X0 = [np.repeat(q[t].mean(0)[None], n, 0) for q in (X, X0)]
        if s.khop: d = d/m['d']*(s._do_co(A, h, d/m['d'], lens) if not hai else s._vua_mat(A, h, d/m['d'], lens, c1) if s._nhom(c1) else 1.)
        if not hai:
            tt = s._ra(T, A, h)+.9+.04*T.dai; dd = _mem(np.maximum(d, tt), 3); lens = lens*np.maximum(1, dd/d); d = dd
        if s.kieu == 'chong_mat':      # tiến vào mà cỡ mặt giữ nguyên: nền phía sau giãn ra
            kz = muot((s.u-.12)/.76); d2 = np.maximum(d*(1-.62*min(M, 1.2)), s._ra(T, A, h)+1.); dd = d*(d2/d)**kz; lens = lens*s._rong_goc(X, A, h, dd)/s._rong_goc(X, A, h, d); d = dd
        if s.kieu == 'zoom_nhanh':
            sh, sw = CO[c1][1:3]; giua = s._theo_xe(s._than(s.nv).giua(CO[c1][0])[None])[:, 0]; l1 = np.minimum(s._ong(s._theo_xe(getattr(s._than(s.nv), CO[c1][0])), giua, A+h*d[:, None], sh, sw), 135.); x = (s.t-s.tu-s._giay_phong())/.30
            z = muot(x)*(1+.05*np.exp(-np.maximum(x-1, 0)*1.6)*np.sin(np.minimum(np.maximum(x-1, 0)*2.6, np.pi))); lens = np.exp(np.log(lens)+(np.log(np.maximum(l1, lens*1.15))-np.log(lens))*z); kb = z; A = A+(giua-A)*z[:, None]; mo = mo0+(mo1-mo0)*muot(x)
        C = A+h*(d*(.62 if s.kieu == 'lia_nhanh' and s.toi else 1.))[:, None]; r = dict(C=C, A=A, lens=lens, mo=mo, phi=phi, X=X, X0=X0, kb=np.clip(kb, 0, 1), tre=th.get('tre', 4.6), rung=th.get('rung', 'chan_may'), cy=0. if s._nhom(c1) else th.get('cy'), lan=np.zeros(n), co=c1, co0=c0)
        if 'lan' in th: a, b = th['lan'] if not s.khop else [sum(th['lan'])/2]*2; r['lan'] = (a+(b-a)*k)*ben*min(M, 1.4)
        if s.kieu == 'lia_nhanh': s._lia(r, c1)
        if s.kieu == 'doi_net': r['doi'] = muot((s.u-.5)*s.dai_giay/.55+.5); r['mo'] = 0*mo+2.
        if hai and s.kieu in ('hai_nguoi', 'tren_cao'): r['mo'] = 0*mo+8.
        return r

    def _do_co(s, A, h, d, lens):
        """Máy ở A+h*d, ngắm thẳng vào A: phải lùi xa gấp mấy lần để đầu (mat) hoặc cả thân (than) cao đúng phần hình đã đo ở mẫu."""
        ten = 'mat' if s.khop['mat'] else 'than' if s.khop['than'] else None
        if not ten: return 1.
        C = A+h*d[:, None]; X = s._theo_xe(getattr(s._than(s.nv), ten))-C[:, None]; U = truc(-h)[1]; z = np.maximum(-np.einsum('nmk,nk->nm', X, h), .05); y = np.einsum('nmk,nk->nm', X, U)/z; return (y.max(1)-y.min(1))/2/tan_khung(lens)[1]/s.khop[ten]

    def _nhom(s, co): return bool(s.khop and s.toi and s.kieu in DOI and co in ('can', 'dac_ta'))      # mẫu quay cận mặt hai nhân vật

    def _vua_mat(s, A, h, d, lens, co):
        """Cận mặt hai nhân vật: lùi gấp mấy lần để mặt to trung bình đúng cỡ của mẫu (không đo được thì theo cỡ cảnh), mép mặt được tràn khung nhưng mắt, miệng cả hai phải còn trong hình."""
        R, U = truc(-h); th, tv = tan_khung(lens); i = int(np.flatnonzero(s.trong)[s.trong.sum()//2]); muon = s.khop['mat'] or (.5 if co == 'can' else .75); M, N = s._hai('mat'), s._hai('diem')
        def do(f):
            C = (A+h*(d*f)[:, None])[i]; x = lambda X, t, k: (lambda q: q @ t[i]/np.maximum(-(q @ h[i]), .05)/k[i])(X[i]-C); return np.mean([np.ptp(x(X, U, tv))/2 for X in M]), max(np.ptp(np.concatenate([x(X, t, k) for X in N]))/2 for t, k in ((R, th), (U, tv)))      # máy ngắm vào giữa hai mặt nên tính nửa bề trải
        a, b = .15, 4.
        for _ in range(26): g = (a*b)**.5; to, xa = do(g); a, b = (g, b) if to > muon or xa > .93 else (a, g)
        return b

    def _di_theo_mau(s, r):
        """Cho cả khung hình lia, ngẩng, phóng, xoay đúng như máy của video mẫu, tính từ giữa cú; mắt nhân vật vẫn phải ở trong hình."""
        k = s.khop; n = max(1, s.k1-1-s.k0); u = np.clip((s.F-s.k0)/n, -.4, 1.4)-.5; giua = int(np.flatnonzero(s.trong)[len(np.flatnonzero(s.trong))//2]); th, tv = tan_khung(r['lens']); di = []
        z0, z1 = k['phong']**-.5, k['phong']**.5; x, y, _ = s.chieu(r, s._khoi(s.nv, 'mat'))
        if (y[s.trong].max(1)-y[s.trong].min(1)).max()*max(z0, z1) > 1.2: x, y, _ = s.chieu(r, s._khoi(s.nv, 'nhin'))      # cận quá thì chỉ giữ mắt, còn lại giữ trọn đầu
        if s._nhom(r['co']): x, y = [np.concatenate(q, 1) for q in zip(*(s.chieu(r, s._khoi(n, 'diem'))[:2] for n in (s.nv, s.toi)))]
        tb = (z1-z0)/np.log(k['phong']) if abs(z1-z0) > .01 else 1.      # đầu cú, cuối cú to nhỏ khác nhau; tb: trung bình cả cú
        for q, v, le in ((x, -k['ngang'], .97), (y, -k['doc'], .95)):      # v: hình trôi bao nhiêu nửa khung về mỗi phía
            a, b = q[s.trong].min(1), q[s.trong].max(1); ga, gb = 2*z1/(z0+z1), 2*z0/(z0+z1); v = v/tb; kh = le/k['phong']**u[s.trong]      # đầu nào đang phóng to thì nhân vật lệch khỏi chỗ cũ ít hơn, trên hình hai đầu lệch bằng nhau
            di_ = lambda v, u: v*(ga+gb)*u+v*(gb-ga)/2
            def vua(v): w = di_(v, u[s.trong]); L = (-kh-a-w).max(), (kh-b-w).min(); return L, L[1]-L[0]+.2*(kh.min()-(b-a).mean()/2)
            v = next((v*f for f in np.linspace(1, 0, 101) if vua(v*f)[1] >= 0), 0.) or np.sign(v)*min(abs(v), .02)
            (lo, hi), _ = vua(v); o = np.clip(0., lo, hi) if hi > lo else (lo+hi)/2; di.append(o+di_(v, u))
        r['yaw'] = r['yaw']+np.arctan(di[0]*th); r['pitch'] = r['pitch']-np.arctan(di[1]*tv); r['lens'] = r['lens']*k['phong']**u; r['lan'] = r['lan']+np.radians(k['xoay'])*u

    def _giay_phong(s):
        """zoom_nhanh phóng ngay sau cú giật mình, rung máy hoặc phanh trong cú; không có thì phóng sớm."""
        dai = (s.k1-s.k0)/FPS
        if s.phong is not None: t = s.phong-s.tu
        else:
            ds = [*giat_minh(s.nv)], [x[0] for x in s.p._rung_sk], [t for t, k in doi_toc(s.nv) if k == 'phanh']; t = next((t-s.tu+.1 for q in ds for t in q if -.1 <= t-s.tu <= dai-.5), .3)
        return min(max(t, .1), max(dai-.35, .1))

    def _khac_truoc(s, g0, c0, c1):
        """Cú trước vừa quay đúng người này, cùng cỡ, gần cùng góc thì cắt sang trông như hình bị giật: vào cú chặt hơn, không được thì đổi góc."""
        ds = [c for c in s.p._cu_may if c is not s and c.tu < s.tu-1e-6]; q = max(ds, key=lambda c: c.tu, default=None)
        if q is None or q.nv is not s.nv or q.toi: return c0, 0.
        q.giai(); i = np.flatnonzero(q.trong)[-1]; g = abs(float(q.r['phi'][i])); gan = abs(g-g0) < 30 and q.r['phi'][i]*s.ben > -5
        if not gan or q.r['co'] != c0: return c0, 0.
        if BAC.index(c1) > BAC.index(c0)+(s.kieu == 'day_vao') and s.kieu != 'zoom_nhanh': return BAC[BAC.index(c0)+1], 0.
        x = goc_ro(s.nv) if c1 in GAN and not s.xe else 90
        return c0, (g+32-g0 if g+32 <= min(62 if c1 in GAN else 78, x) else g-32-g0 if g >= 32 else -min(x, 16)-g0)

    def _rong_goc(s, X, A, h, d):
        """Độ to của khối X nhìn từ A+h*d: tỉ lệ với (khoảng cách / bề rộng), dùng để suy tiêu cự."""
        R, U = truc(-h); r = X-A[:, None]; t = lambda v: np.einsum('nmk,nk->nm', np.broadcast_to(r, (len(h), *r.shape[1:])), v); s_ = d[:, None]-t(h); return 1/np.maximum((np.abs(t(U))/s_).max(1), 1e-6)

    def _ong(s, X, A, C, sh, sw):
        """Tiêu cự dài nhất mà khối X (tâm A) còn vừa khung khi máy ở C."""
        f = A-C; f = f/np.linalg.norm(f, axis=-1, keepdims=True); R, U = truc(f); r = X-C[:, None]; t = lambda v: np.einsum('nmk,nk->nm', np.broadcast_to(r, (len(C), *r.shape[1:])), v); s_ = np.maximum(t(f), .2)
        x0, y0 = t(R)/s_, t(U)/s_; x, y = (x0.max(1)-x0.min(1))/2, (y0.max(1)-y0.min(1))/2; a = ti_le(); return 18/np.maximum(np.maximum(x/sw, y*a/sh) if a >= 1 else np.maximum(x/a/sw, y/sh), 1e-6)

    def _lia(s, r, co):
        x = (s.u-.5)*s.dai_giay/.30+.5 if s.toi else (s.t-s.tu)/.34; ten, sh, sw, _ = CO[co]
        if not s.toi:      # lia tới: máy vút vào rồi hãm lại đúng nhân vật
            r['lech_ngang'] = np.radians(62*s.manh)*(1-muot(.5+.5*np.clip(x, -1, 1)))*2*s.ben; r['vut'] = x < 1; return
        a, b = s._hai(ten); Aa, Ab = [(q.min(1)+q.max(1))/2 for q in (a, b)]; la, lb = [_mem(np.clip(s._ong(q, Q, r['C'], sh*.88, sw*.88), 16, 95), 3) for q, Q in ((a, Aa), (b, Ab))]
        z = muot(x); r['A'] = Aa+(Ab-Aa)*z[:, None]; r['lens'] = np.exp(np.log(la)+(np.log(lb)-np.log(la))*z)*(1-.18*np.sin(np.pi*np.clip(x, 0, 1))); r['doi'] = z; r['kb'] = None; k = max(a.shape[1], b.shape[1]); a, b = [q[:, np.arange(k) % q.shape[1]] for q in (a, b)]; r['X'] = np.where((x < .5)[:, None, None], a, b); r['vut'] = (x > 0) & (x < 1)

    def _duong(s, m):
        """Các kiểu có đường đi riêng trong hệ của xe (hoặc đứng yên ngoài đường)."""
        if s.kieu in ('vuot_dau', 'ne_xe'): m = {**m, 'd': m['d']*(1.4 if ti_le() < 1 else 1.)*(1+.8*(m['xa']-1))}      # ống kính đã rộng hết cỡ thì phải đứng xa ra
        T = s._than(s.nv); n = len(s.F); ben = s.ben*m['ben']; u, k, M = s.u, da_ham(s.u), s.manh; co = (s.co or ('toan',))[-1]; A = np.repeat(s._theo_xe(T.giua('than')[None])[:, 0], n if s.L is None else 1, 0); tc = (s.tieu_cu or 26)*m['tc']; r = dict(tre=4.6, rung='ruot_duoi', cy=None, lan=np.zeros(n), co=co)
        e = T.rong/2; X = s._theo_xe(T.than); sh, sw = .74, .76; r['mo'] = np.full(n, 6.)
        if s.kieu == 'vuot_dau':      # từ sau vọt lên trước đầu xe, máy ngoái nhìn lại
            y1 = T.lo[1]-T.dai*.6-3.2; y0 = min(T.hi[1]+4.5, y1+2.6*(e+2.2+.10*T.dai)*s.dai_giay/1.74); y = y0+(y1-y0)*da_ham(u, .15); q = np.exp(-(y/(T.dai*.7))**2)      # cú ngắn thì xuất phát gần hơn, đỉnh khoảng 120 độ mỗi giây
            C = np.stack([ben*(e+1.5+(.7+.10*T.dai)*q)*max(m['d'], .9), y, T.cao*(.62+.42*q)+.4+m['nang']*.08], 1)
        elif s.kieu == 'ne_xe':      # xe lao thẳng vào ống kính, sát tới nơi máy mới né sang bên
            tn = min(1.1, .8*s.dai_giay); w = max(.2, 1-(.5*tn+.28)/s.dai_giay); xa = T.lo[1]-(7+.6*T.dai)*min(M, 1.3); X = T.mat[None]; A = np.repeat(T.giua('mat')[None], n, 0); sh, sw = .80, .80; r['cy'] = .10;      # lúc sát nhất chỉ giữ trọn mặt, thân xe tràn khung mới ra lực
            nv_ = s.nv
            for o in s.p.nv:      # có xe chạy ngay phía trước: đặt máy ở giữa hai xe, không nằm trong đuôi xe kia
                if o is nv_: continue
                q = xoay(-s.H0, vet(s.p, o)[s.F][0]-s.P0)[s.trong & (u < w)]; q = q[(np.abs(q[:, 0]) < e+s._than(o).rong/2+.6) & (q[:, 1] < 0)]
                if len(q): xa = max(xa, q[:, 1].max()+s._than(o).hi[1]+.9)
            xa = min(xa, T.lo[1]-(2.6+.1*T.dai))
            gan = T.lo[1]-(1.1+.07*T.dai)*m['d']; a = np.clip(u/w, -.2, 1); y = xa+(gan-xa)*np.maximum(a, 0)**1.45
            sau = np.maximum(u-w, 0)*s.dai_giay; y = _mem(y+T.dai*.22*muot(sau/.65), 2.5); ne = muot((u-w)*s.dai_giay/tn+.5)      # né xong thì hãm lại chếch trước mũi xe, còn chừng 0,3 giây yên trước vết cắt
            C = np.stack([ben*(.12*e+(e+(1.4+.20*T.dai)*m['d'])*ne), y, T.cao*.36+.15+.25*ne+m['nang']*.06], 1); r['lan'] = -9*ben*np.exp(-(((u-w)*s.dai_giay+.05)/.26)**2)*min(M, 1.3); tc = 22*m['tc']
        elif s.kieu == 'gan_xe':      # kẹp máy ngay trên xe, ngoái nhìn mặt
            ten, sh, sw, mo = CO[(s.co or ('trung',))[-1]]; X = getattr(T, ten)[None]; A = np.repeat(T.giua(ten)[None], n, 0); h = huong(np.full(n, (s.goc or 30)*ben+m['goc']*ben)-6*ben*k, np.full(n, 7.+m['nang'])); d = np.maximum(T.ra(A, h)+.75+.05*T.dai, s._nguon((s.co or ('trung',))[-1], 24, h)[1])
            C = A+h*d[:, None]; r.update(tre=None, rung='ruot_duoi', co=(s.co or ('trung',))[-1], mo=np.full(n, mo)); tc = (s.tieu_cu or 40)
        elif s.kieu == 'vut_qua':      # máy đứng yên bên đường, xe vút qua, máy lia theo
            h90 = huong(np.full(1, 90.*ben), np.zeros(1)); d = s._nguon('toan', tc, h90, 1.15)[1][0]*m['d']; f = int(round(s.k0+(s.d-s.k0)*(.66+m['goc']*.004))); P, h, _ = vet(s.p, s.nv)[[f]]; h = h if s.L is None else s.H0[[f-s.F[0]]]
            C = np.repeat(P+xoay(h, np.array([[ben*max(d, e+1.6), -.1*T.dai, max(.55, T.cao*.30)+m['nang']*.08]])), n, 0); C += np.linspace(0, .18, n)[:, None]*[0, 0, 1]; r['the_gioi'] = True; r['rung'] = 'cam_tay' if s.rung is None else s.rung
        elif s.kieu == 'goc_nhin':
            z = T.giua('nhin')[2]; toi = s.toi; r.update(rung='ruot_duoi', tre=9., tu_mat=True)
            if toi:
                P, h, _ = vet(s.p, toi)[s.F]; X = xoay(-s.H0, xoay(h, np.repeat(s._than(toi).than[None], n, 0))+P[:, None]-s.P0[:, None]); A = (X.min(1)+X.max(1))/2; q = A[s.trong].mean(0); sau = q[1] > 0 and q[1] > abs(q[0]); canh = not sau and abs(q[0]) > abs(q[1])*.6
            else: A = np.repeat(np.array([[0, T.lo[1]-26., z-1.3]]), n, 0); X = None; sau = canh = False
            C = np.repeat(np.array([[0, T.lo[1]-.3, z+.05]]) if not sau else np.array([[ben*T.rong*.36, T.hi[1]*.2, T.cao+.45]]), n, 0)
            if canh:      # người kia ở ngang hông: ngó sang mặt họ từ mũi xe mình
                C = np.repeat(np.array([[np.sign(q[0])*e*.5, T.lo[1]-.9, z+.15]]), n, 0); X = xoay(-s.H0, xoay(h, np.repeat(s._than(toi).tren[None], n, 0))+P[:, None]-s.P0[:, None]); A = (X.min(1)+X.max(1))/2; r['canh'] = True
            sh, sw = .62, .66; tc = s.tieu_cu or 26
        else:      # qua_vai: vai nv ở tiền cảnh, nhìn mặt toi
            P, h, _ = vet(s.p, s.toi)[s.F]; TB = s._than(s.toi); ten, sh, sw, mo = CO[(s.co or ('trung',))[-1]]; B = xoay(-s.H0, xoay(h, np.repeat(getattr(TB, ten)[None], n, 0))+P[:, None]-s.P0[:, None]); A = (B.min(1)+B.max(1))/2; X = B
            w = -A*[1, 1, 0]; w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-6); w = w-np.array([[0, 1, 0]])*(.5+1.9*np.abs(w[:, :1])); w /= np.linalg.norm(w, axis=1, keepdims=True); vuong = np.stack([-w[:, 1], w[:, 0], 0*w[:, 0]], 1)
            G = T.giua('than'); ra = T.ra(np.repeat(G[None], n, 0), w); ben_ = 1. if A[s.trong, 0].mean()*vuong[s.trong, 0].mean() >= 0 else -1.
            C = G*[1, 1, 0]+w*(ra+1.3+m['goc']*.05)[:, None]*m['d']+vuong*(ben_*ben*s.ben*(T.rong*.60+.35))+np.array([0, 0, 1])*(max(T.cao*.93, TB.giua('mat')[2]+.2)+m['nang']*.15); tc = s.tieu_cu or 75; r.update(co=(s.co or ('trung',))[-1], mo=np.full(n, 2.2), rung='cam_tay', nguoi=s.toi)
        r.update(C=C, A=A, X=X)
        if X is not None:
            Cg = C if not r.get('the_gioi') else xoay(-s.H0, C-s.P0); fit = s._ong(X, A, Cg, sh, sw)
            i = np.clip(np.arange(n)[:, None]+np.arange(-6, 7), 0, n-1); fit = fit[i].min(1)      # zoom ra trước khi xe tới sát, không đuổi theo sau
            r['lens'] = np.clip(np.exp(_mem(np.log(np.minimum(fit/m.get('xa', 1), tc)), 4)), 14 if ti_le() >= 1 else 10, 135)
        else: r['lens'] = np.full(n, float(tc))
        r['phi'] = np.degrees(np.arctan2(C[:, 0], -C[:, 1])) if not r.get('the_gioi') else np.degrees(np.arctan2(*(xoay(-s.H0, C-s.P0)[:, :2]*[1, -1]).T)); return r

    def _lech_huong(s):
        L = vet(s.p, s.nv)[s.F][1]-s.H0 if s.cua else None; s.L = L if L is not None and np.abs(L).max() > 1e-6 else None      # mũi xe lệch khỏi hướng giá máy bao nhiêu

    # ── ráp thành vị trí, hướng máy trong thế giới
    def _rap(s, m, tre=1., xa=1.):
        m = {**m, 'xa': xa, 'd': m['d']*(xa if s.kieu in QUANH else 1)}; s.P0, s.H0, _ = s._gia(None); khoa = s._khoa() and s.kieu in QUANH; n = len(s.F)
        if khoa:
            ds = [s._cho(q, False) for q in (s.nv, s.toi if s.kieu in DOI else None) if q]; di = np.mean([P for P, _ in ds], 0); t = s.trong; s.P0 = np.repeat((di[t].min(0)+di[t].max(0))[None]/2, n, 0); s.H0 = np.full(n, np.mean([np.median(h[t]) for _, h in ds]))
        s._lech_huong(); s.L = None if khoa else s.L
        r = s._quanh(m) if s.kieu in QUANH else s._duong(m); w = r['tre']
        if khoa: Y = Z = np.c_[s.P0+s._theo_bot(r, di-s.P0), s.H0]
        elif w: Y = s._gia(w)[2]; Z = s._gia(w*2.2)[2]; Y, Z = [np.c_[s.P0, s.H0]+(q-np.c_[s.P0, s.H0])*tre for q in (Y, Z)]
        else: Y = Z = np.c_[s.P0, s.H0]
        if s.truot:      # xe đổi làn: máy chỉ theo một phần, để thấy xe trượt ngang trong khung
            x = np.array([s.nv._lan(t) for t in s.t]); x = (s.truot*(-1 if lai(s.nv) and s.nv._chieu(s.tu) < 0 else 1)*(x-(x[s.trong].min()+x[s.trong].max())/2))[:, None]*np.stack([np.cos(s.H0), np.sin(s.H0)], 1); Y, Z = Y.copy(), Z.copy(); Y[:, :2] -= x; Z[:, :2] -= x
        C = r['C'] if r.get('the_gioi') else Y[:, :3]+xoay(Y[:, 3], r['C']); A = Z[:, :3]+xoay(Z[:, 3], r['A']); C = C.copy(); v = vet(s.p, s.nv)[s.F][2]; v = np.abs(v) if lai(s.nv) else v; f35 = 35/r['lens']
        ten = s.rung if s.rung is not None else 'khong' if s.khop else r['rung']; bien = RUNG[ten] if isinstance(ten, str) or ten is None else float(ten)
        N = _nhieu(s.t, s.hat, TAY)*bien; N = N+(_nhieu(s.t, s.hat+7, XOC)*bien*np.clip(v/14, 0, 1.2)[:, None] if ten == 'ruot_duoi' else 0)
        for t0, manh, trong in s.p._rung_sk: x = s.t-t0; N = N+(_nhieu(s.t, s.hat % 97+int(t0*100), GIAT)*(manh*.75*np.where(x < 0, np.exp(-(x/.03)**2), np.exp(-3.2*np.maximum(x, 0)/trong))[:, None])*(np.abs(x) < 4*trong+.2)[:, None])
        C += N[:, [2, 0, 1]]*.018
        # đất
        if s.can:
            i = np.unique(np.r_[np.arange(0, n, 6), n-1]); g = np.array([s.can.cao_may(*C[j, :2], max(s.P0[j, 2]+5, C[j, 2]+.5)) for j in i]); g = np.interp(np.arange(n), i, np.where(g < -1e8, C[i, 2]-9, g)); d = g+.34-C[:, 2]; C[:, 2] += _mem(np.maximum(d, 0), 2)+np.where(d > 0, .0, 0)
            C[:, 2] = np.maximum(C[:, 2], g+.28)
        # bố cục
        f = A-C; f /= np.linalg.norm(f, axis=1, keepdims=True); R, U = truc(f); th, tv = tan_khung(r['lens']); lx = ly = np.zeros(n)
        if r['X'] is not None:
            the = lambda X: Z[:, None, :3]+xoay(Z[:, 3], np.broadcast_to(X, (n, *X.shape[1:])))-C[:, None]
            ds = [(the(r['X']), 1.)] if r.get('kb') is None or r['kb'].min() > .99 else [(the(r['X0']), 1-r['kb']), (the(r['X']), r['kb'])]; doc = ti_le() < 1; lx = ly = np.zeros(n)
            c = CAO_KHUNG[r['co']] if r['cy'] is None else r['cy']
            if r['cy'] is None and r.get('co0') and r.get('kb') is not None: c = CAO_KHUNG[r['co0']]*(1-r['kb'])+c*r['kb']
            c += .08 if doc and not s._nhom(r['co']) else 0; m_ = 1.2 if s.kieu in ('ne_xe', 'vuot_dau', 'vut_qua') else 3
            for _ in range(4):      # ống kính rộng làm hình méo khi lệch tâm, nên ngắm, đo lại rồi chỉnh
                y, q = _ngam(f, lx, ly); g, R, U = truc_nhin(dict(yaw=y, pitch=q, lan=0*y)); K = 0
                for X, w in ds: z = np.maximum(np.einsum('nmk,nk->nm', X, g), .1); u, v = np.einsum('nmk,nk->nm', X, R)/z/th[:, None], np.einsum('nmk,nk->nm', X, U)/z/tv[:, None]; K = K+w*np.stack([(u.max(1)+u.min(1))/2, (v.max(1)+v.min(1))/2, (u.max(1)-u.min(1))/2, (v.max(1)-v.min(1))/2])
                bx, by, hw, hh = K; cx = .34*np.sin(np.radians(r['phi'])-(0 if s.L is None else s.L))*(1 if s.kieu not in ('goc_nhin', *DOI) else 0); lim = np.maximum(.86-hw, 0); cx = lim*np.tanh(cx/np.maximum(lim, 1e-3))      # chừa chỗ phía trước hướng chạy
                cy = np.clip(c, -(.88-hh).clip(0), (.84-hh).clip(0) if not doc else (.80-hh).clip(0)); cy = np.where(hh > .86, np.minimum(cy, 0), cy)
                if r.get('vut') is not None or r.get('nguoi'): cx = cx*0+(.12*np.sign(np.sin(np.radians(r['phi']))) if r.get('nguoi') else 0)
                lx, ly = _mem(np.clip(lx+(cx-bx)*th, -1.5, 1.5), m_), _mem(np.clip(ly+(cy-by)*tv, -1.2, 1.2), m_)
        if r.get('lech_ngang') is not None: q = r['lech_ngang']; lx = np.tan(np.clip(np.arctan(lx)+q, -1.3, 1.3))
        yaw, pitch = _ngam(f, lx, ly)
        lan = r['lan']+(np.interp(s.t, [s.tu, s.tu+s.dai_giay], s.nghieng) if s.nghieng is not None else 0)
        if ten == 'ruot_duoi' or s.kieu in ('bam_sau', 'vuot_dau'): lan = lan+_mem(np.clip(-np.degrees(np.gradient(np.unwrap(Y[:, 3]))*FPS)*.16, -4, 4), 6)      # nghiêng theo cua
        a = np.radians(N*f35[:, None]); yaw, pitch, lan = yaw+a[:, 0], pitch+a[:, 1], np.radians(lan)+a[:, 2]*.6
        r.update(C=C, yaw=np.unwrap(yaw), pitch=pitch, lan=lan)
        if s.khop: s._di_theo_mau(r)
        s._net(r); return r

    def _theo_bot(s, r, di):
        """Người đi quá xa chỗ máy nhắm (đã trừ phần máy lia theo mẫu) thì máy theo bớt, vừa đủ để còn trong hình."""
        f = xoay(s.H0, r['A']-r['C']); d = np.linalg.norm(f, axis=1); R = truc(f/d[:, None])[0]; t = s.trong; X = s._than(s.nv).mat; th = tan_khung(r['lens'])[0]; u = np.clip((s.F-s.k0)/max(1, s.k1-1-s.k0), 0, 1)-.5
        ngang = (di*R).sum(1)/(d*th); rong = np.ptp(X[:, 0])/(d*th).mean(); sau = (di*f).sum(1)/d
        giu = min(1., max(.3, 1.7-rong)/max(np.ptp((ngang-2*s.khop['ngang']*u)[t]), 1e-6), .6*d.mean()/max(np.ptp(sau[t]), 1e-6)); return _mem(di, 6)*(1-giu) if giu < 1 else 0*di

    def _giu_dau(s, r):
        """Diễn viên cúi, cõng, ngồi thì đầu không ở chỗ lúc đứng thẳng; đứng đông thì cuối cú con bên cạnh bị mép hình cắt ngang mắt. Có đầu bị cắt thật thì xoay và mở rộng ống kính vừa đủ; không thì để nguyên từng con số."""
        t = s.trong
        if s.khop or r.get('vut') is not None or r.get('the_gioi') or s.kieu in ('goc_nhin', 'qua_vai', 'lia_nhanh', 'doi_net') or not hasattr(s.nv, '_dung_san'): return r
        chinh = [n for n in (s.nv, s.toi if s.kieu in DOI else None) if n and hasattr(n, '_dung_san')]
        def hop(n, ten): P, h = s._cho(n, True, True); x, y, z = s.chieu(r, P[:, None]+xoay(h, np.repeat(getattr(s._than(n), ten)[None], len(h), 0))); return x.min(1), x.max(1), y.min(1), y.max(1), z.min(1)
        def lan(v, k): i = np.clip(np.arange(len(v))[:, None]+np.arange(-k, k+1), 0, len(v)-1); return _mem(v[i].min(1), k/2)      # nhỏ nhất quanh đó rồi làm mềm: máy mở ra trước, không giật
        H = [hop(n, 'nhin') for n in chinh]; cat = any((np.maximum(np.maximum(-a, b), np.maximum(-c, d))[t] > 1).any() for a, b, c, d, _ in H); f = np.ones(len(s.F))
        if cat: a, b, c, d = [g([h[i] for h in H], 0) for i, g in enumerate((np.min, np.max, np.min, np.max))]; f = np.minimum(1, .84/np.maximum(np.maximum(b-a, d-c)/2, 1e-3)); f[~t] = 1
        ben, khac, cu, them = lambda: [(n, hop(n, 'nhin')) for n in s.p.nv if n not in chinh and hasattr(n, '_dung_san')], 0, r, []
        for n, (a, b, c, d, z) in ben():
            xa = np.maximum(np.maximum(-a, b), np.maximum(-c, d)); vao = t & (z > .3) & (a < 1) & (b > -1) & (c < 1) & (d > -1) & (d-c > .08); xau = vao & (xa > 1) & (xa < 2); khac += int((vao & (xa > 1)).sum())
            if xau[t][-round(.5*FPS):].sum() > 5 or xau.sum() > .5*t.sum(): them.append(n); q = [g([h[i] for h in H]+[v], 0) for i, (g, v) in enumerate(zip((np.min, np.max, np.min, np.max), (a, b, c, d)))]; f = np.where(xau, np.minimum(f, .88/np.maximum(np.maximum(q[1]-q[0], q[3]-q[2])/2, 1e-3)), f); cat = True
        if not cat: return r
        chi_ben = not any((np.maximum(np.maximum(-a, b), np.maximum(-c, d))[t] > 1).any() for a, b, c, d, _ in H)
        f = np.maximum(lan(f, 8), .55); r = {**r, 'lens': r['lens']*f}; th, tv = tan_khung(r['lens'])
        for _ in range(4):      # làm mềm xong còn hụt chút ở chỗ đầu đi nhanh thì chỉnh nốt
            H, N, di = [hop(n, 'nhin') for n in chinh], [hop(n, 'nhin') for n in them], []
            for i in (0, 2):
                lo, hi = (-.9-np.min([h[i] for h in H], 0)), (.9-np.max([h[i+1] for h in H], 0)); o = np.where(lo < hi, np.clip(0., lo, hi), (lo+hi)/2)
                if N: a, b = (-.95-np.min([h[i] for h in H+N], 0)), (.95-np.max([h[i+1] for h in H+N], 0)); o = np.where(lo < hi, np.clip(np.where(a < b, np.clip(0., a, b), (a+b)/2), lo, hi), o)      # kéo con bên cạnh vào mà con chính vẫn trọn
                o[~t] = np.interp(np.flatnonzero(~t), np.flatnonzero(t), o[t]); di.append(_mem(o, 5))
            r['yaw'] = r['yaw']+np.arctan(di[0]*th); r['pitch'] = r['pitch']-np.arctan(di[1]*tv)
        if chi_ben and sum(int((t & (z > .3) & (a < 1) & (b > -1) & (c < 1) & (d > -1) & (d-c > .08) & (np.maximum(np.maximum(-a, b), np.maximum(-c, d)) > 1)).sum()) for _, (a, b, c, d, z) in ben()) >= khac: return cu      # mở rộng mà con bên cạnh vẫn bị cắt thì thôi
        s._net(r); return r

    def _net(s, r):
        """Khoảng nét: mặt nhân vật chính, hoặc chuyển từ người này sang người kia."""
        d = lambda n: np.einsum('nk,nk->n', s._diem(n)[:, 0]-r['C'], truc_nhin(r)[0])
        chinh = r.get('nguoi') or (s.toi if s.kieu == 'goc_nhin' and s.toi else s.nv); g = d(chinh)
        if r.get('tu_mat') and not s.toi: g = np.full(len(s.F), 24.)
        if r.get('doi') is not None and s.toi: g = 1/(1/np.maximum(g, .3)+(1/np.maximum(d(s.toi), .3)-1/np.maximum(g, .3))*r['doi'])
        r['net'] = np.maximum(g, .3)

    def _khoa(s):
        """Cú theo số đo của mẫu mà toàn diễn viên tay chân: máy đứng một chỗ, không chạy theo người nhảy múa, đi lại. Xe thì vẫn bám."""
        return bool(s.khop) and all(hasattr(n, '_dung_san') for n in (s.nv, s.toi if s.kieu in DOI else None) if n)

    def _cho(s, nv, dau, that=False):
        """(P, h) từng khung. Cú theo mẫu thì tính cả quãng hông (dau: đầu) dời đi trong động tác, chỗ mà vet không biết."""
        P, h, _ = vet(s.p, nv)[s.F]
        if not (s.khop or that) or not hasattr(nv, '_dung_san'): return P, h
        kho = s.__dict__.setdefault('_cho_nho', {}); k = id(nv), dau
        if k not in kho: q = nv._dung_san(); i = np.clip(s.F+1, 0, len(q['T'])-1); x = nv.X.vai_tro['dau' if dau else 'hong']; D = (q['R'].P[i, x]-nv.X.D[x])*nv.co; kho[k] = D if dau else D*[1, 1, 0]
        return P+xoay(h, kho[k]), h

    def _diem(s, nv): P, h = s._cho(nv, True); return P[:, None]+xoay(h, np.repeat(s._than(nv).diem[None], len(h), 0))

    def _khoi(s, nv, ten): P, h = s._cho(nv, ten != 'than'); return P[:, None]+xoay(h, np.repeat(getattr(s._than(nv), ten)[None], len(h), 0))

    def chieu(s, r, X):
        """Toạ độ -1..1 trong khung và độ sâu của các điểm X (n,m,3)."""
        f, R, U = truc_nhin(r); th, tv = tan_khung(r['lens']); q = X-r['C'][:, None]; z = np.einsum('nmk,nk->nm', q, f); w = np.maximum(z, .05); return np.einsum('nmk,nk->nm', q, R)/w/th[:, None], np.einsum('nmk,nk->nm', q, U)/w/tv[:, None], z

    def _chinh(s, r):
        """[(nhân vật, phần phải nằm trọn, các khung cần xét)]"""
        if s.khop: return [(n, ('diem' if s._nhom(r['co']) else 'nhin') if r['co'] in GAN else 'mat', s.trong.copy()) for n in (s.nv, s.toi if s.kieu in DOI else None) if n]
        t = s.trong.copy(); co = r['co']; ten = {'toan': 'than', 'dai_canh': 'than', 'trung': 'mat', 'can': 'mat', 'dac_ta': 'nhin'}[co]
        if s.kieu in ('zoom_nhanh', 'day_vao', 'keo_ra') and not (s.co and len(s.co) == 1 and s.co[0] in ('toan', 'dai_canh')): ten = 'mat' if co != 'dac_ta' else 'nhin'
        if s.kieu in ('hai_nguoi', 'doi_net') or s.kieu == 'tren_cao' and s.toi: return [(s.nv, ten, t), (s.toi, ten, t)]
        if s.kieu == 'lia_nhanh' and s.toi: return [(s.nv, 'mat', t & (r['doi'] <= 0)), (s.toi, 'mat', t & (r['doi'] >= 1))]
        if r.get('vut') is not None: t &= ~r['vut']
        if s.kieu == 'goc_nhin': return [(s.toi, 'mat' if r.get('canh') else 'than', t)] if s.toi else []
        if s.kieu == 'qua_vai': return [(s.toi, 'mat', t)]
        if s.kieu == 'ne_xe': return [(s.nv, 'mat', t)]
        if s.ca: return [(s.nv, ten, t), (s.ca, 'than', t & (r['kb'] > .9 if r.get('co0') in GAN else True))]
        return [(s.nv, ten, t)]

    def ra_ngoai(s, r):
        """Phần nhân vật lọt ra ngoài khung an toàn ở mỗi khung hình (0 là trọn vẹn)."""
        g = np.zeros(len(s.F))
        for nv, ten, t in s._chinh(r): x, y, z = s.chieu(r, s._khoi(nv, ten)); g = np.maximum(g, np.where(t, np.maximum(np.abs(x).max(1), np.abs(y).max(1))-AN_TOAN+(z.min(1) < .2)*9, 0))
        return np.maximum(g, 0)

    def che(s, r, buoc=3):
        """(khung đã xét, phần mặt bị che 0..1, máy có chạm vật nào)"""
        F = np.flatnonzero(s.trong)[::buoc]; che, cham = np.zeros(len(F)), np.zeros(len(F)); ds = s._chinh(r); C = r['C']
        if s.can: s.can.quanh(np.concatenate([C[F], s.P0[F], *(s._diem(n)[F, 0] for n, _, _ in ds)]))
        hop = [(n, *vet(s.p, n)[s.F][:2], s._than(n)) for n in s.p.nv]
        for j, i in enumerate(F):
            for n, P, h, T in hop:
                q = xoay(-h[i:i+1], (C[i]-P[i])[None])[0]
                if (q > T.lo-.22).all() and (q < T.hi+.22).all() and not (r.get('tu_mat') and n is s.nv):
                    if n is not s.nv and not getattr(n, 'la_nguoi', False) and _cung_xe(s.nv, n, s, i): cham[j] = max(cham[j], _vo_xe(n).find_nearest(Vector(q), .22)[0] is not None); continue      # quay người ngồi trên xe: máy được ở trên mui, trong lòng xe, miễn không chạm vỏ
                    cham[j] = 1
            if s.can and not cham[j] and s.can.cach(C[i], .4) < .4: cham[j] = 1
        for n0, _, t in ds:
            D = s._diem(n0)
            for j, i in enumerate(F):
                if not t[i]: continue
                k = 0
                for q in D[i]: k += (s.can.tia(C[i], q) if s.can else False) or any((_cat_hop if (c := not _cung_xe(n0, n, s, i)) else _qua_vo if not getattr(n, 'la_nguoi', False) else lambda *_: False)(*(() if c else (n,)), xoay(-h[i:i+1], (C[i]-P[i])[None])[0], xoay(-h[i:i+1], (q-P[i])[None])[0], *((T,) if c else ())) for n, P, h, T in hop if n is not n0 and not (r.get('tu_mat') and n is s.nv))
                che[j] = max(che[j], k/len(D[i]))
        return F, che, cham

    def huong_man(s, r):
        """Xe chạy về phía nào trên màn hình ở từng khung: âm sang trái, dương sang phải."""
        h = vet(s.p, s.nv)[s.F][1]; return np.einsum('nk,nk->n', np.stack([np.sin(h), -np.cos(h), 0*h], 1), truc_nhin(r)[1])

    def _dao(s, r):
        """Cắt sang cú này mà xe đang chạy sang trái lại thành sang phải: trông như quay đầu."""
        q = s._truoc()
        if q is None or q.o.name not in bpy.data.objects or not q.trong.any() or q.nv is not s.nv and (lai(q.nv) or lai(s.nv)): return False      # hai xe khác nhau mà có xe rẽ, chạy ngược: vốn khác hướng
        a, b = q.huong_man(q.r)[np.flatnonzero(q.trong)[-1]], s.huong_man(r)[np.flatnonzero(s.trong)[0]]; dong = vet(s.p, s.nv)[[s.k0]][2][0] > 2
        return bool(dong and a*b < 0 and min(abs(a), abs(b)) > .3)

    def khung(s, r):
        """Chấm bố cục: (điểm phạt, {lỗi: khung hình bắt đầu}). dao: đảo hướng chạy; cat: xe khác bị mép khung cắt; ngang: mặt quay đi; nho: mặt quá nhỏ; vai: không thấy vai; sung: sừng che mắt."""
        F = np.flatnonzero(s.trong); k = np.unique(np.r_[F[::4], F[-1]]); nang = np.where((k < F[0]+6) | (k > F[-1]-7), 2., 1.); loi, phat = {}, 0.
        if s._dao(r): loi['dao'] = F[0]; phat += .6
        chinh = s._chinh(r); hop_noi = s.kieu in HOP_NOI or s.kieu == 'goc_nhin' and s.toi
        def hop(n, ten):
            x, y, z = [q[k] for q in s.chieu(r, s._khoi(n, ten))]; g = z > .3; a = lambda q, v: np.where(g, q, v); return a(x, 9e9).min(1), a(x, -9e9).max(1), a(y, 9e9).min(1), a(y, -9e9).max(1), g.any(1)
        goc = {}; vao = lambda h: h[4] & (h[0] < 1) & (h[1] > -1) & (h[2] < 1) & (h[3] > -1)
        for n in s.p.nv: P, h, _ = vet(s.p, n)[s.F[k]]; d = r['C'][k]-s._diem(n)[k, 0]; d = xoay(-h, d); goc[id(n)] = np.degrees(np.arctan2(np.abs(d[:, 0]), -d[:, 1]))
        lon = np.zeros(len(k))
        for n, _, t in chinh:
            x0, x1, y0, y1, _ = hop(n, 'mat'); to = np.maximum(x1-x0, y1-y0)/2; lon = np.maximum(lon, np.where(t[k], to, 0)); q = t[k]
            noi = np.zeros(len(k), bool)
            for ds in n.loi.values():
                for l in ds: noi |= (s.t[k] >= l[0]) & (s.t[k] < l[1])
            xau = q & (goc[id(n)] > 62)
            if (noi & q).any() and (xau & noi).sum() > .5*(noi & q).sum(): loi['noi'] = k[(xau & noi).argmax()]; phat += .5
            elif hop_noi and s.goc is None and not s.cua and not s.nguoc_nhau and xau.sum() > .5*max(q.sum(), 1): loi['ngang'] = k[xau.argmax()]; phat += .4
            if s.kieu in HOP_NOI and q.any() and s.kieu not in ('cau_xuong', 'keo_ra') and not (s.co and s.co[-1] in ('toan', 'dai_canh')):
                m = to[q].max()
                if m < .15: phat += .5*(1-m/.15)
                if m < (.10 if ti_le() >= 1 else .07): loi['nho'] = k[0]
            if r['co'] in GAN and not s.xe and s.kieu != 'goc_nhin':
                x = goc_ro(n); xau = q[len(q)//2:] & (goc[id(n)][len(q)//2:] > x+8)
                if x < 90 and xau.any(): phat += .3*xau.mean()
        for n in s.p.nv:
            la_chinh = np.any([t[k] for c, _, t in chinh if c is n], 0) if any(c is n for c, _, _ in chinh) else np.zeros(len(k), bool)
            if n is s.nv and s.kieu in ('goc_nhin', 'qua_vai'):
                if s.kieu == 'qua_vai':
                    h = hop(n, 'than'); rong = np.where(vao(h), np.minimum(h[1], 1)-np.maximum(h[0], -1), 0)/2
                    if (rong > .06).mean() < .6: loi['vai'] = k[0]; phat += .4
                continue
            if any(_cung_xe(c, n, s, k[0]) for c, _, _ in chinh): continue      # đang quay người ngồi trong xe thì xe chỉ là khung cảnh
            h, m = hop(n, 'than'), hop(n, 'mat'); cao = np.where(vao(h), np.minimum(h[3], 1)-np.maximum(h[2], -1), 0)/2; cat = vao(h) & ((h[0] < -1) | (h[1] > 1) | (h[3] > 1)) & (cao > .25)
            mat = vao(m) & (np.maximum(np.maximum(-1-m[0], m[1]-1)/np.maximum(m[1]-m[0], .01), np.maximum(-1-m[2], m[3]-1)/np.maximum(m[3]-m[2], .01)) > .2) & (goc[id(n)] < 100) & (m[3]-m[2] > .16)
            muc = (.35*cat+.65*mat+.5*((m[3]-m[2])/2 > 1.25*np.maximum(lon, .1))*vao(m))*~la_chinh; phat += .40*min(1., 1.4*(muc*nang).sum()/nang.sum())
            q = mat & ~la_chinh
            if q.sum()*4/FPS > .5 or q[[0, -1]].any() and (m[3]-m[2])[[0, -1]].max() > .3: loi['cat'] = (k[q.argmax()], n)
        return phat, loi

    def _xet_cua(s):
        """Trong cú xe có cua không, hai xe có ngược chiều không; và giữ máy ở một bên đường suốt phim: xe đã quay đầu hay chạy ngược thì bên đó là hông kia của xe."""
        a, b = s.k0/FPS, s.k1/FPS; i = [(s.k0+s.k1)//2]
        s.nguoc_nhau = bool(s.toi and (lai(s.nv) or lai(s.toi)) and math.cos(vet(s.p, s.nv)[i][1][0]-vet(s.p, s.toi)[i][1][0]) < -.3)
        if s.nguoc_nhau and s.kieu in ('hai_nguoi', 'doi_net') and not s._qua_vai:      # hai xe còn cách xa, mặt hướng vào nhau: nhìn qua vai xe kia mới thấy mặt nv mà vẫn đủ cả hai
            q = xoay(-vet(s.p, s.nv)[[s.k0, s.k1]][1], vet(s.p, s.toi)[[s.k0, s.k1]][0]-vet(s.p, s.nv)[[s.k0, s.k1]][0])[:, 1]
            if q.mean() < -12 and q.max() < -(s._than(s.nv).dai+s._than(s.toi).dai)/2-1: s.nv, s.toi, s.kieu, s._qua_vai = s.toi, s.nv, 'qua_vai', True
        s.cua = khuc_cua(s.nv, a, b)
        if not s.ben_tu or not (lai(s.nv) or s.p._ben_chieu < 0): return
        V = vet(s.p, s.nv); t = a
        for c in s.cua:      # quay đầu: tính theo hướng giá máy, tức là hướng sau khi quay
            if quay_lung(c) and math.cos(float(_huong_cu(V, s.cua, a, b, c[0], s.kieu == 'bam_sau'))-V[[round(c[0]*FPS)]][1][0]) < 0: t = max(t, c[1]+.01)
        lat = float(chieu(s.nv, t)*s.p._ben_chieu); s.ben *= lat*s._lat; s._lat = lat

    def _sang_toi(s):
        """Hai xe chạy ngang nhau: đứng sau vai hay ngồi vào mắt nv đều chỉ thấy hông xe kia. Lấy thẳng mặt toi từ phía trước."""
        q, truoc = s._lech_toi(), s._truoc(); k = s.kieu; a, b = s.nv, s.toi
        if k == 'qua_vai' and not (truoc and truoc.kieu in ('hai_nguoi', 'doi_net')): s.kieu = 'hai_nguoi'; return
        s.nv, s.toi, s.kieu, s.xe = b, None, 'ngang_mat', False; s.ben_tu = s.ben_tu and k != 'goc_nhin'
        if k == 'goc_nhin': s.goc, s.ben = 15., -1. if q[0] > 0 else 1.      # lệch về phía người đang nhìn, vẫn không đảo hướng chạy

    def giai(s):
        if s.xong: return s
        thu = s.__dict__.pop('_thu_kieu', False); s.xong = True; s._moc(); s.can = can(s.p); nv_ = s.nv; s._xet_cua()
        if s.kieu in ('qua_vai', 'goc_nhin') and s.toi:
            q = s._lech_toi()
            if abs(q[0]) > 1.5 and abs(q[1]) < (s._than(s.nv).dai+s._than(s.toi).dai)/2+1: s._sang_toi(); s._xet_cua()
        if s.kieu == 'tren_cao' and not s.toi and not s.co:      # nhìn từ trên cao thì lấy luôn xe chạy gần đó cho trọn chuyện
            ds = [(np.linalg.norm(vet(s.p, n)[[s.k1]][0]-vet(s.p, s.nv)[[s.k1]][0]), i) for i, n in enumerate(s.p.nv) if n is not s.nv]
            if ds and min(ds)[0] < 18 and not (lai(s.nv) or lai(s.p.nv[min(ds)[1]])): s.toi = s.p.nv[min(ds)[1]]
        if s.kieu in CA_HAI and not s.co:
            for n in s.p.nv:
                P, h, _ = vet(s.p, s.nv)[s.F[s.trong]]; q = xoay(-h, vet(s.p, n)[s.F[s.trong]][0]-P)
                if n is not s.nv and not (getattr(n, 'chuyen_xe', None) or getattr(s.nv, 'chuyen_xe', None)) and (np.abs(q[:, 0]) < 5.5).all() and (np.abs(q[:, 1]) < (s._than(s.nv).dai+s._than(n).dai)/2+1.5).all(): s.ca = n
        if s.va and s.kieu in CA_HAI: s.ca = s.va
        if s.kieu == 'bam_ngang' and s.goc is None and not s.cua: x = [s.nv._lan(t) for t in s.t[s.trong]]; s.truot = .4*min(1., ti_le()/1.3) if np.ptp(x) > 1 else 0.
        if s.kieu in ('vut_qua', 'ne_xe') and vet(s.p, nv_)[s.F[s.trong]][2].mean() < 3: s.kieu = 'day_vao'      # xe gần như đứng yên thì không có gì để vút
        if s.cua and s.kieu in ('vuot_dau', 'ne_xe'): s.kieu = 'cau_xuong'      # giữa khúc cua thì không có đường thẳng nào để vượt hay lao tới
        if s.kieu == 'qua_vai' and not s.nguoc_nhau and xoay(-vet(s.p, s.nv)[[s.k0]][1], vet(s.p, s.toi)[[s.k0]][0]-vet(s.p, s.nv)[[s.k0]][0])[0, 1] < -1.5: s.kieu = 'hai_nguoi'      # toi ở phía trước thì qua vai chỉ thấy lưng
        goc = dict(ben=1, goc=0., goc_ti=1., nang=0., d=1., tc=1.); tot = None
        for phat, m in PHUONG_AN if not getattr(s.nv, 'chuyen_xe', None) else sorted(PHUONG_AN+TREN_XE, key=lambda x: x[0]):
            if tot and tot[0] <= phat+.02: break
            m = {**goc, **m}; r = s._rap(m); g = s.ra_ngoai(r); kh = s.khung(r)[0]
            if tot and phat+kh >= tot[0]: continue
            for buoc in (8, 3):      # xét thưa trước, thấy được mới xét kỹ
                F, c, v = s.che(r, buoc); x = phat+kh+c.mean()+.6*(c > .5).mean()+1.5*v.mean()+.5*v.any()+min(1., g.max())*.3
                if tot and x >= tot[0]: break
            else: tot = x, m
        s.m = m = tot[1]; nhat = None
        for tre, xa in ((1, 1), (.6, 1), (.3, 1), (.3, 1.08), (.2, 1.16), (.1, 1.26), (0, 1.4), (0, 1.6)):      # chưa vừa khung thì bớt trễ, rồi lùi ra
            r = s._rap(m, tre, xa); g = s.ra_ngoai(r)
            if nhat is None or g.max() < nhat[1].max()-1e-3: nhat = r, g, tre, xa
            if g.max() <= 1e-3: break
        r, g, s.tre, s.xa = nhat; s.r = r; F, c, v = s.che(r); s.do_che = F, c, v; kh, xau = s.khung(r); s.o['kieu'] = TEN_VIET[s.kieu]; luc = lambda f: f'giây {s.F[f]/FPS:.1f}: '
        if 'dao' in xau: s.loi.append(luc(xau['dao'])+'hướng chạy trên màn hình bị đảo so với cú trước, xe trông như quay đầu; bỏ ben, đổi kieu, hoặc xen bam_sau, tren_cao')
        if 'noi' in xau: s.loi.append(luc(xau['noi'])+f'{_ten(s._chinh(r)[0][0])} đang nói mà mặt quay ngang quá 60 độ so với máy, dùng ngang_mat, day_vao hoặc hai_nguoi'); s.o['da_nhac'] = 1
        if 'ngang' in xau: s.loi.append(luc(xau['ngang'])+f'cú {s.kieu} chỉ thấy hông xe, không đọc được mặt, đổi kieu')
        if 'vai' in xau: s.loi.append(luc(xau['vai'])+f'cú qua_vai không thấy vai {_ten(s.nv)}, dùng hai_nguoi hoặc ngang_mat')
        if s.trong.sum() >= 12:
            if 'nho' in xau: s.loi.append(luc(xau['nho'])+f'cú {s.kieu} làm mặt quá nhỏ, không đọc được, quay riêng từng người bằng ngang_mat hoặc cam_tay')
            if 'cat' in xau: s.loi.append(luc(xau['cat'][0])+f'mặt {_ten(xau["cat"][1])} bị mép khung cắt mất một phần ở cú {s.kieu}, dùng hai_nguoi hoặc đổi goc, co')
        if s.trong.sum() >= 12:
            dai = 3/FPS; bi = c > .5
            if bi.sum()*dai > .45: s.loi.append(f'giây {(s.F[F[bi.argmax()]])/FPS:.1f}: mặt {_ten(s._chinh(r)[0][0])} bị che khoảng {bi.sum()*dai:.1f} giây, đổi ben, goc hoặc kieu')
            if v.any(): s.loi.append(f'giây {(s.F[F[v.argmax()]])/FPS:.1f}: máy quay {s.kieu} chạm vật cản, đổi ben hoặc kieu')
            if g.max() > .02: s.loi.append(f'giây {s.F[g.argmax()]/FPS:.1f}: {_ten(s._chinh(r)[0][0])} lọt ra ngoài khung ở cú {s.kieu}, chọn co rộng hơn')
        s.diem_loi = 3*v.mean()+c.mean()+min(1., g.max())+kh; s.R = _ma_tran(r)
        if s.loi and (s.thay or (s.tu_dong or s.kieu == 'qua_vai') and s.kieu not in THAY and s.thay is not False):      # app tự chọn kiểu mà chỗ này vướng: đổi sang kiểu gọn hơn
            giu = {**s.__dict__}; thay, s.thay, nv0 = s.thay, False if s.thay else None, s.nv
            noi = any(l[0] < s.k1/FPS-.2 and l[1] > s.k0/FPS+.2 for l in s.nv.loi.get(s.nv.mat.name, ()))
            for k in [k for k, _ in thay] if thay else (('hai_nguoi',) if s.kieu == 'qua_vai' else [k for k in THAY if not (noi and k == 'bam_ngang')]):
                s.kieu, s.co, s.loi, s.xong, s.goc, s.toi = k, ((c := dict(thay)[k]) and (c,)) if thay else ('trung',) if k in ('cam_tay', 'gan_xe') else None, [], False, None, giu["toi"] if k == "hai_nguoi" else None
                if thay: s.nv = nv0
                s.o.pop('da_nhac', None); s._thu_kieu = True; s.giai()
                if s.diem_loi < giu['diem_loi']-.05: giu = {**s.__dict__}
                if not s.loi: break
            s.__dict__.update(giu); s.o['kieu'] = TEN_VIET[s.kieu]; s.o['da_nhac'] = int(any('đang nói mà' in l for l in s.loi))
        if not thu:      # kiểu quay đã chốt rồi mới chỉnh
            r = s._giu_dau(s.r)
            if r is not s.r: s.r = r; s.R = _ma_tran(r)
        return s

    def dat(s, t, het=None):
        """Đặt máy vào đúng chỗ của giây t."""
        s.giai(); i = min(len(s.F)-1, max(0, round(t*FPS)-s.F[0])); o = s.o; o.location = s.r['C'][i]; o.rotation_euler = Matrix(s.R[i]).to_euler(); d = o.data; d.lens = s.r['lens'][i]; d.dof.focus_distance = s.r['net'][i]; d.dof.aperture_fstop = s.r['mo'][i]


CO_CUOI = {k: v[5] for k, v in QUANH.items()}
# (điểm phạt, thay đổi): thử lần lượt, lấy bản sạch đầu tiên
PHUONG_AN = [(0, {}), (.02, dict(nang=6)), (.03, dict(goc=-10)), (.03, dict(goc=10)), (.05, dict(tc=.75)), (.06, dict(nang=12)), (.07, dict(goc_ti=.5, nang=4)), (.08, dict(d=.82, nang=6)), (.10, dict(tc=.55)), (.12, dict(tc=.6, nang=12)), (.24, dict(ben=-1)), (.25, dict(ben=-1, nang=7)), (.27, dict(ben=-1, tc=.7)),
             (.18, dict(tc=.5, goc_ti=.4, nang=9)), (.19, dict(goc=-32, d=.9)), (.21, dict(goc=-46, nang=6)), (.20, dict(nang=22)), (.24, dict(tc=.45, d=.8, nang=16)),
             (.045, dict(goc=-18)), (.055, dict(goc=18)), (.065, dict(d=.85)), (.075, dict(d=1.22)), (.085, dict(goc=-18, d=.85)), (.09, dict(goc=18, d=1.22)), (.095, dict(goc=-18, d=1.22)), (.105, dict(goc=30)), (.11, dict(goc=18, d=.85)), (.13, dict(nang=14, d=1.2))]
PHUONG_AN.sort(key=lambda x: x[0])
TREN_XE = [(p, dict(nang=-n, goc=g, d=d, tc=c)) for p, n, g, d, c in ((.025, 6, 0, 1, 1), (.035, 10, 0, 1, 1), (.04, 10, 14, 1, 1), (.04, 10, -14, 1, 1), (.045, 14, 0, 1, 1), (.06, 8, 0, .8, .8), (.07, 12, 25, .9, .8), (.07, 12, -25, .9, .8), (.1, 8, 40, .9, .8), (.1, 8, -40, .9, .8))]      # dưới mui xe: máy hạ ngang tầm mắt, nhìn qua cửa


def _ten(n): return n.ten if isinstance(n.ten, str) else ' trên '.join(n.ten)


def _cat_hop(a, b, T):
    """Đoạn a-b (hệ của xe) có xuyên qua thân xe T không; hộp thu nhỏ một chút vì xe không vuông thành sắc cạnh."""
    lo, hi = T.lo*[.86, .92, 1]+[0, 0, .15], T.hi*[.86, .92, .90]; d = b-a; d = np.where(np.abs(d) < 1e-9, 1e-9, d); x, y = (lo-a)/d, (hi-a)/d; return max(np.minimum(x, y).max(), 0) < min(np.maximum(x, y).min(), .999)


def truc_nhin(r):
    y, p, l = r['yaw'], r['pitch'], r['lan']; R = np.stack([np.cos(y), np.sin(y), 0*y], 1); f = np.stack([-np.sin(y)*np.cos(p), np.cos(y)*np.cos(p), np.sin(p)], 1); U = np.cross(R, f); c, s = np.cos(l)[:, None], np.sin(l)[:, None]; return f, R*c+U*s, U*c-R*s


def _ngam(f, lx, ly):
    """Góc quay, ngẩng để hướng f nằm ở chỗ (lx, ly) trên mặt phẳng ảnh, chân trời vẫn ngang."""
    e, L = np.hypot(ly, 1), np.sqrt(lx*lx+ly*ly+1); pitch = np.arcsin(np.clip(f[:, 2]*L/e, -1, 1))-np.arctan2(ly, 1); return np.arctan2(f[:, 1], f[:, 0])-np.arctan2(np.cos(pitch)-ly*np.sin(pitch), lx), pitch


def _ma_tran(r): f, R, U = truc_nhin(r); return np.stack([R, U, -f], 2)


# ───────────────────────── kho tính một lần cho cả phim ─────────────────────────
def than(nv, xe=False):
    k = '_than_xe' if xe and nv.thu else '_than_'
    if not hasattr(nv, k): setattr(nv, k, Than(nv, xe))
    return getattr(nv, k)


def vet(p, nv):
    k = (tuple(nv.moc_toc), tuple(nv.moc_lan), p.so_khung, p._dau_duoi, nv.s0, tuple(p._cham), str([(w['loai'], w['t']) for w in nv.viec_hd]), str([*lai(nv)]), str(nv.nut[nv.xe.name, 'bay'][2].viec) if (nv.xe.name, 'bay') in nv.nut else '')
    if getattr(nv, '_vet', (None,))[0] != k: nv._vet = k, Vet(p, nv)
    return nv._vet[1]


def can(p):
    if getattr(p, '_can', None) is None: p._can = Can(p)
    return p._can if len(p._can.o) else None


# ───────────────────────── lệnh cho cảnh (Phim kế thừa) ─────────────────────────
def _so(x, ten):
    if isinstance(x, bool) or not isinstance(x, (int, float, np.number)) or not math.isfinite(x): raise ValueError(f'{ten} phải là một số, đang là {x!r}')
    return float(x)


class MayQuay:
    def _bat_dau_may(s): s._cu_may, s._rung_sk, s._can, s.ben, s._ben_chieu = [], [], None, None, 1

    def quay(s, kieu, nv=None, tu=0., den=None, toi=None, co=None, ben=None, manh=1., tieu_cu=None, rung=None, cao=None, goc=None, nghieng=None, giay_phong=None, mat=None, than=None, may=None, _xe=False):
        """Một cú máy theo tên kiểu. nv: nhân vật (hoặc [a, b]); toi: nhân vật thứ hai. co: 'dai_canh' 'toan' 'trung' 'can' 'dac_ta', hoặc (đầu, cuối).
        ben: 'trai' 'phai' của xe, để trống thì theo cả phim. manh: 0,3 nhẹ tới 1,5 mạnh. Bỏ den thì quay tới cú sau.
        mat: cả đầu (đỉnh đầu tới cằm, không kể tai, sừng) cao bao nhiêu so với bề cao hình, 0,05 tới 1,3; than: cả người hay cả xe cao bao nhiêu. Ghi một trong hai là ra cỡ chính xác, co chỉ còn lo bố cục. may=(ngang, doc, phong, xoay): cả cú máy lia bao nhiêu bề ngang hình (phải dương),
        ngẩng bao nhiêu bề cao hình (lên dương), cuối cú phóng to gấp mấy lần đầu cú, hình xoay mấy độ; (0, 0, 1) là đứng yên hẳn. Có mat, than hoặc may thì kiểu quay chỉ quyết định góc nhìn.
        giay_phong: zoom_nhanh phóng ở giây nào của phim; để trống thì theo lúc giật mình, rung máy, phanh trong cú."""
        k = TEN_KHAC.get(kieu, kieu)
        if k not in KIEU: raise ValueError(f"không có kiểu quay {kieu!r}, chọn một trong: {', '.join(KIEU)}")
        if isinstance(nv, (list, tuple)):
            if len(nv) != 2: raise ValueError('nv là một nhân vật, hoặc đúng hai nhân vật [a, b]')
            nv, toi = nv
        khop = None
        if mat is not None or than is not None or may is not None:      # số đo từ video mẫu
            if mat is not None: mat = min(1.3, max(.05, _so(mat, 'mat')))
            if than is not None: than = min(3., max(.05, _so(than, 'than')))
            m = [_so(x, 'may') for x in (may if isinstance(may, (list, tuple)) else () if may is None else (may,))]
            if len(m) > 4: raise ValueError('may là (ngang, doc, phong, xoay), từ một tới bốn số')
            m += [0., 0., 1., 0.][len(m):]; khop = dict(mat=mat, than=than, ngang=min(1.5, max(-1.5, m[0])), doc=min(1.5, max(-1.5, m[1])), phong=min(4., max(.25, m[2])), xoay=min(45., max(-45., m[3])))
            if k not in QUANH or k in ('zoom_nhanh', 'chong_mat', 'lia_nhanh', 'doi_net'): k = 'hai_nguoi' if toi or isinstance(nv, (list, tuple)) else 'ngang_mat'
        nv = nv or (s.nv[0] if s.nv else None)
        for n in (nv, toi):
            if n is not None and n not in s.nv or n is nv and nv is None: raise ValueError('quay cần nhân vật do p.them(...) trả về')
        if toi is nv: toi = None
        if k in CAN_HAI and toi is None:
            if len(s.nv) < 2: raise ValueError(f"kiểu '{k}' cần hai nhân vật: thêm toi=...")
            toi = min((n for n in s.nv if n is not nv), key=lambda n: abs(n.s0-nv.s0))
        co = (co,) if isinstance(co, str) else tuple(co) if co else None
        if co and (len(co) > 2 or any(c not in CO for c in co)): raise ValueError(f"cỡ cảnh phải là một trong: {', '.join(CO)}")
        if ben not in (None, 'trai', 'phai'): raise ValueError("ben phải là 'trai' hoặc 'phai'")
        if isinstance(rung, str) and rung not in RUNG: raise ValueError(f"rung phải là một trong: {', '.join(k for k in RUNG if k)}")
        tu = _so(tu, 'tu'); den = None if den is None else _so(den, 'den')
        if den is not None and den <= tu: raise ValueError(f'den ({den:g}) phải lớn hơn tu ({tu:g})')
        if tieu_cu is not None: tieu_cu = min(135., max(14., _so(tieu_cu, 'tieu_cu')))
        if nghieng is not None: nghieng = [max(-20., min(20., _so(x, 'nghieng'))) for x in (nghieng if isinstance(nghieng, (list, tuple)) else (nghieng, nghieng))][:2]
        if s.ben is None: s._ben_chieu = chieu(nv, 0.); s.ben = 'trai' if nv.lan*s._ben_chieu <= 0 else 'phai'      # phía tim đường: thoáng hơn, và cả phim giữ một phía
        b = 1. if (ben or s.ben) == 'trai' else -1.; c = Cu(s, k, nv, tu, den, toi, co, b, min(1.6, max(.2, _so(manh, 'manh'))), tieu_cu, rung if rung is None or isinstance(rung, str) else _so(rung, 'rung'), None if cao is None else _so(cao, 'cao'), None if goc is None else _so(goc, 'goc'), nghieng, _xe, None if giay_phong is None else _so(giay_phong, 'giay_phong'), khop)
        c.ben_tu = ben is None; s._cu_may.append(c); s._cat(c.o, tu)
        if hasattr(s, 'cu'): s.cu.append(dict(o=c.o, tu=tu, den=den, dat=c.dat, nv=nv, truot=False, khung=max(0, round(tu*FPS))))      # để bộ chuyển cảnh hòa được hai cú
        return c

    def rung_may(s, t, manh=1., trong=.6):
        """Máy rung mạnh rồi tắt dần quanh giây t (phanh gấp, suýt đâm, nổ). Tác động lên mọi cú p.quay."""
        s._rung_sk.append((_so(t, 'thời điểm'), min(3., max(0., _so(manh, 'manh'))), max(.1, _so(trong, 'trong'))))

    def _may_xong(s):
        """Giải và ghi khoá cho mọi cú. hoan_tat gọi sau khi diễn xuất đã đặt xong."""
        hien = {}
        for m in bpy.context.scene.timeline_markers:
            if m.camera: hien[m.camera] = m.frame
        for c in s._cu_may:
            if c.o not in hien or hien[c.o] > s.so_khung: continue      # bị cú khác đè lên cùng giây, hoặc nằm ngoài phim
            c.giai(); d = c.o.data
            v = np.abs(vet(s, c.nv)[c.F][2]); w = np.linalg.norm(np.gradient(c.r['C'], axis=0), axis=1)*FPS if len(c.F) > 1 else v
            s._tt_may[c.o.name] = dict(nv=c.nv, theo=bool(np.median(w) > .5*np.median(v)), tieu_cu=float(np.mean(c.r['lens'])), tu=c.F[0]/FPS, den=(c.F[-1]+1)/FPS, cu=True, nhac=.75 if (c.co or (CO_CUOI.get(c.kieu),))[-1] in GAN else .42)
            for f in c.F:
                c.dat(f/FPS); s._khoa(c.o, int(f)); s._ong[c.o.name, int(f)], s._net[c.o.name, int(f)] = float(d.lens), float(d.dof.focus_distance); d.keyframe_insert('lens', frame=int(f)+1); d.dof.keyframe_insert('focus_distance', frame=int(f)+1); d.dof.keyframe_insert('aperture_fstop', frame=int(f)+1)
            c.o['net'] = 1
            for l in c.loi: _bao(l)

    def dao_dien(s, phong_cach=None, tu=0., den=None):
        """App tự dựng chuỗi cú máy theo lời thoại, đổi tốc độ, đổi làn, cảm xúc đã đặt. Gọi sau cùng, khi diễn xuất đã xong.
        phong_cach: 'tu_dong' 'kich_tinh' 'dien_anh' 'hai_nhanh' 'tro_chuyen'; bỏ trống thì theo kiểu người dùng chọn. Trả về các giây cắt máy."""
        if phong_cach is None: chon = getattr(sys.modules.get('phim'), 'KIEU_QUAY', None); phong_cach = chon if isinstance(chon, str) and chon in PHONG_CACH else 'tu_dong'
        if phong_cach not in PHONG_CACH: raise ValueError(f"phong_cach phải là một trong: {', '.join(PHONG_CACH)}")
        if not s.nv: raise ValueError('dao_dien cần ít nhất một nhân vật')
        tu = max(0., _so(tu, 'tu')); den = s.giay if den is None else min(s.giay, _so(den, 'den')); doan, sk = _chia_nhip(s, phong_cach, tu, den); doan = _giu_cua(s, doan, PHONG_CACH[phong_cach][0], tu, den); ra, cu, dem, cuoi_ = [], [], {}, None
        for a, b, loai, nv, xe in doan:
            v = abs(vet(s, nv)[[round((a+b)/2*FPS)]][2][0]); xung = [e for e in sk if a-.1 <= e[0] < b-.25 and e[2] is nv]; nhanh = v > 5
            gan = min((n for n in s.nv if n is not nv), key=lambda n: np.linalg.norm(vet(s, n)[[round(a*FPS)]][0]-vet(s, nv)[[round(a*FPS)]][0]), default=None)
            xa = np.linalg.norm(vet(s, gan)[[round(a*FPS)]][0]-vet(s, nv)[[round(a*FPS)]][0]) if gan else 99.
            ds = _chon(phong_cach, loai, nhanh, xa < 22, b-a, a <= tu+1e-6, b >= den-1e-6, any(e[1] in ('phanh', 'giat') for e in xung), any(e[1] == 'lan' for e in xung))
            truoc = cu[-1] if cu else ('', ''); w = None
            if loai not in ('noi', 'nghe', 'chay'): w, loai = loai, 'lai'; ds = QUAY_LAI.get(w['loai'], QUAY_LAI['quay_dau']); gan = w.get('khac') or gan
            if den-tu >= 9 and b-a >= 1.7 and loai == 'chay' and a > tu and not any(e[1] == 'giat' for e in xung) and not any(_lop(x) == 0 or x[0] in ('bay', 'cau_xuong', 'cau_len', 'tren_cao') for x in cu): ds = [('bay', None), ('cau_len', None), ('tren_cao', None)]+ds      # phim đủ dài phải có một cú thấy rộng nơi chốn
            k, co = min(enumerate(ds), key=lambda x: x[0]*.5+4*(x[1][0] == truoc[0])+1.6*dem.get(x[1][0], 0)+1.5*(_lop(x[1]) == _lop(truoc))+3*(truoc[0] == 'vut_qua' and x[1][0] in ('bam_sau', 'tren_cao')))[1]
            dem[k] = dem.get(k, 0)+1; cu.append((k, co)); can_mat = _lop(cu[-1]) >= 2 and k in ('ngang_mat', 'cam_tay', 'nghieng', 'day_vao', 'gan_xe', 'chong_mat')
            ro = 90 if xe else goc_ro(nv); goc = None if not (can_mat and cuoi_ and cuoi_[0] is nv) else (45. if ro >= 45 else -min(ro, 16.)) if 0 <= cuoi_[1] < 36 else min(12., ro)      # cùng người, cùng cận mặt: đổi góc trên 30 độ, không thì như hình bị giật
            cuoi_ = (nv, goc if goc is not None else min(26., ro)) if can_mat or k == 'zoom_nhanh' else None
            c = s.quay(k, nv, tu=a, toi=gan if k in CAN_HAI else None, co=co, goc=goc, _xe=xe); c.tu_dong = True; ra.append(round(a, 3))
            if w: c.thay, c.va = [(k_, co_) for k_, co_ in ds if k_ != k], w.get('khac')
        for t, loai, n in [*sk, *((w['t'], 'phanh', n) for n in s.nv for w in lai(n) if w['loai'] == 'va' and w.get('chinh'))]:
            if loai == 'phanh' and tu <= t < den and not any(abs(q[0]-t) < .5 for q in s._rung_sk): s.rung_may(t+.25, .55, .5)
        return ra


# ───────────────────────── đạo diễn tự động ─────────────────────────
PHONG_CACH = {   # độ dài một cú: ngắn nhất, vừa, dài nhất
    'tu_dong': (1.3, 2.3, 3.8), 'kich_tinh': (1.0, 1.6, 2.8), 'dien_anh': (2.2, 3.2, 4.6), 'hai_nhanh': (1.0, 1.8, 3.0), 'tro_chuyen': (1.6, 2.8, 4.4)}


def _lop(x): return {'dai_canh': 0, 'toan': 1, 'trung': 2, 'can': 3, 'dac_ta': 3}.get(x[1] or CO_CUOI.get(x[0], 'toan'), -1) if x[0] else -1


def _chia_nhip(p, pc, tu, den):
    """[(từ, đến, 'noi'|'nghe'|'chay', nhân vật, mặt xe?)] phủ kín tu..den, và các sự kiện [(giây, loại, nhân vật)]."""
    ngan, vua, dai = PHONG_CACH[pc]; cua = {}
    for n in p.nv:
        cua[n.mat.name] = n, False
        if n.thu and not n.xe_cam: cua[n.xe.name] = n, True
    noi = sorted((max(tu, l[0]-.25), min(den, l[1]+.2), *cua[o]) for n in p.nv for o, ds in n.loi.items() for l in ds if o in cua and l[0] < den and l[1] > tu)
    sk = []
    for n in p.nv:
        sk += [(a, k, n) for a, k in doi_toc(n)]; m = sorted(dict(n.moc_lan).items()); sk += [(a, 'lan', n) for (a, x), (_, y) in zip(m, m[1:]) if abs(y-x) > 1]
        sk += [(t, 'giat', n) for t in giat_minh(n)]+[(w['t'], 'lan', n) for w in n.viec_hd if w['loai'] in ('nhay', 'truot', 'xoay')]
    sk.sort(key=lambda e: e[0]); uu = sorted(sk, key=lambda e: e[1] != 'giat'); doan = []; x = tu; vong = 0

    def chay(a, b, sau_loi=None):
        """Lấp khoảng không lời: người nghe phản ứng trước, rồi hành động."""
        nonlocal vong
        if sau_loi and len(p.nv) > 1 and b-a >= max(1.1, ngan):
            n = min((q for q in p.nv if q is not sau_loi), key=lambda q: abs(q.s0-sau_loi.s0)); c = b if b-a < ngan+1.2 else a+max(1.1, ngan*.9); doan.append((a, c, 'nghe', n, False)); a = c
        while b-a > 1e-6:
            c = b if b-a < vua*1.5 else a+vua*(1.12 if vong % 2 else .9)
            for t, _, n in uu:      # cắt ngay trước hành động; mặt giật mình quan trọng hơn đổi làn, nhấn ga
                if (ngan if _ != 'giat' else .9) <= t-.12-a <= dai and b-(t-.12) >= min(ngan, 1.2) and t-.12 < c+.6: c = t-.12; break
            ai = next((n for t, _, n in uu if a-.2 <= t < c-.2), p.nv[vong % len(p.nv)]); doan.append((a, c, 'chay', ai, False)); a = c; vong += 1
    truoc = None
    for a, b, n, xe in noi:
        if b <= x+.3: continue
        a = max(a, x)
        if a-x >= ngan: chay(x, a, truoc)
        elif doan and a > x:      # khe quá ngắn: kéo cú trước dài thêm
            q = doan[-1]; doan[-1] = (q[0], a, *q[2:])
        else: a = x
        if doan and doan[-1][2] == 'noi' and doan[-1][3:] == (n, xe) and b-doan[-1][0] <= vua*1.25: doan[-1] = (*doan[-1][:1], b, *doan[-1][2:])
        else:
            k = max(1, math.ceil((b-a)/(dai*.95)-1e-6)); doan += [(a+(b-a)*i/k, a+(b-a)*(i+1)/k, 'noi', n, xe) for i in range(k)]
        x = b; truoc = n
    if den-x >= ngan or not doan: chay(x, den, truoc)
    elif doan: q = doan[-1]; doan[-1] = (q[0], den, *q[2:])
    ra = []
    for d in doan:      # mốc rơi đúng khung hình; cú cụt thì nhập vào cú trước
        d = (round(d[0]*FPS)/FPS, *d[1:])
        if ra and d[1]-d[0] < .7: ra[-1] = (ra[-1][0], d[1], *ra[-1][2:])
        elif d[1]-d[0] > (dai if d[2] == 'noi' else vua*1.35): g = round((d[0]+(d[1]-d[0])*.48)*FPS)/FPS; ra += [(d[0], g, *d[2:]), (g, *d[1:])]
        else: ra.append(d)
    return [(d[0], ra[i+1][0] if i+1 < len(ra) else den, *d[2:]) for i, d in enumerate(ra)], sk


# xe quay đầu, rẽ, văng đuôi, va nhau: cú rộng thấy trọn xe và mặt đường
QUAY_LAI = {'quay_dau': [('cau_xuong', 'toan'), ('bay', 'toan'), ('bam_ngang', 'toan'), ('keo_ra', 'toan')], 're': [('bay', 'toan'), ('cau_xuong', 'toan'), ('keo_ra', 'toan'), ('bam_ngang', 'toan')],
            'drift': [('bam_ngang', 'toan'), ('bay', 'toan'), ('cau_xuong', 'toan')], 'lui': [('bam_ngang', 'toan'), ('keo_ra', 'toan'), ('cau_xuong', 'toan')], 'va': [('hai_nguoi', None), ('cau_xuong', None), ('keo_ra', None)]}


def _giu_cua(p, doan, ngan, tu, den):
    """Mỗi lần xe quay đầu, rẽ, văng đuôi, lùi, va nhau là một cú riêng: cắt ngay trước đó, không cắt giữa chừng."""
    o = []
    for n in p.nv:
        for w in lai(n):
            if w['loai'] not in ('quay_dau', 're', 'drift', 'vong', 'va', 'lui') or w['loai'] == 'va' and not w.get('chinh'): continue
            va = w['loai'] == 'va'; a, b = max(tu, w['t']-(.5 if va else .35)), min(den, max(w['t']+1.1, w['den']+.3))
            if b-a > .6: o.append([a, b, w, n])
    if not o: return doan
    ngan = max(ngan, 1.2)
    o.sort(key=lambda x: x[0]); gop = [o[0]]
    for x in o[1:]:
        if x[0] < gop[-1][1]-.05:      # dính nhau thì một cú lấy trọn; dài quá thì xong việc trước mới cắt sang việc sau
            if x[3] is not gop[-1][3] and x[1]-gop[-1][0] > 4.4 and x[1]-gop[-1][1] > 1.2: gop.append([gop[-1][1], *x[1:]])
            else: gop[-1][1] = max(gop[-1][1], x[1])
        else: gop.append(x)
    ra = []; cat = [d[0] for d in doan]+[den]; f = lambda x: round(x*FPS)/FPS
    for i, (a, b, w, n) in enumerate(gop):
        truoc = ra[-1][1] if ra else tu; sau = gop[i+1][0] if i+1 < len(gop) else den; a, b = f(a), f(b) if b < den else den
        if a-truoc < ngan: a = truoc
        ke = min((c for c in cat if c >= b-1e-6), default=den)
        if min(ke, sau)-b < ngan: b = min(ke, sau)
        for d in doan:      # phần nằm trước khúc cua giữ nguyên như đã chia
            x, y = max(d[0], truoc), min(d[1], a)
            if y-x > 1e-6: ra.append((x, y, *d[2:]))
        ra.append((a, b, w, n, False))
    ra += [(max(d[0], ra[-1][1]), *d[1:]) for d in doan if d[1] > ra[-1][1]+1e-6]; kq = []
    for d in ra:      # mẩu vụn: nhập vào cú bên cạnh
        if kq and d[1]-d[0] < 1.2: kq[-1] = (kq[-1][0], d[1], *kq[-1][2:])
        elif kq and kq[-1][1]-kq[-1][0] < 1.2: kq[-1] = (kq[-1][0], *d[1:])
        else: kq.append(d)
    return kq


def _chon(pc, loai, nhanh, hai, giay, dau, cuoi, giat, lan=False):
    """Các cú hợp với nhịp này, ưu tiên từ trước ra sau."""
    if loai == 'noi':
        ds = [('day_vao', None), ('ngang_mat', 'can'), ('nghieng', 'trung'), ('cam_tay', 'trung'), ('gan_xe', 'trung'), ('keo_ra', None), ('cau_xuong', None)]
        if dau: ds = [('cau_xuong', None), ('day_vao', None)] if giay > 1.4 else [('ngang_mat', 'trung')]
        elif pc == 'dien_anh': ds = [('day_vao', None), ('ngang_mat', 'can'), ('chong_mat', 'can'), ('keo_ra', None), ('ngang_mat', 'trung')]
        elif pc == 'tro_chuyen': ds = [('ngang_mat', 'trung'), ('day_vao', None), ('ngang_mat', 'can'), ('keo_ra', None)]
        if hai and pc == 'tro_chuyen' and not dau: ds.insert(1, ('hai_nguoi', None))
        return ds if not cuoi else [('day_vao', None), ('keo_ra', None), ('ngang_mat', 'trung')]      # cú kết: máy phải có chuyển động khép lại
    hai = hai and giay >= 1.5      # hai người trong một khung cần đủ lâu để đọc cả hai mặt
    if giat and not dau: return [('zoom_nhanh', None), ('ngang_mat', 'can'), ('chong_mat', 'can')]
    if cuoi and loai != 'noi': return [('day_vao', None), ('keo_ra', None), ('cau_len', None)]
    if loai == 'nghe' and nhanh and pc != 'tro_chuyen' and hai: return [('hai_nguoi', None), ('ngang_mat', 'can'), ('bam_ngang', None), ('zoom_nhanh', None), ('sat_banh', None)]
    if loai == 'nghe': return [('ngang_mat', 'can'), ('cam_tay', 'trung'), ('zoom_nhanh', None), ('day_vao', None)]
    if dau: ds = [('bay', None), ('cau_xuong', None)] if giay >= 2 else [('sat_banh', None), ('day_vao', None)] if nhanh else [('day_vao', None)]
    elif not nhanh: ds = [('vong_quanh', None), ('hai_nguoi', None), ('cau_len', None), ('day_vao', None), ('nghieng', 'trung'), ('ngang_mat', 'trung')]
    elif pc == 'dien_anh': ds = [('bam_ngang', None), ('hai_nguoi', None), ('vong_quanh', None), ('bay', None), ('vuot_dau', None), ('tren_cao', None)]
    else: ds = [('sat_banh', None), ('bam_ngang', None), ('hai_nguoi', None), ('ne_xe', None), ('vuot_dau', None), ('bam_sau', None), ('vut_qua', None), ('tren_cao', None), ('cam_tay', 'trung')]
    if lan and not dau: ds = [('hai_nguoi', None), ('vuot_dau', None), ('bam_sau', None)]+[x for x in ds if x[0] not in ('hai_nguoi', 'vuot_dau', 'bam_sau', 'sat_banh')]      # đổi làn: phải thấy vạch đường
    return [x for x in ds if (hai or x[0] != 'hai_nguoi') and (giay >= 1.7 or x[0] not in ('ne_xe', 'vuot_dau', 'vong_quanh'))]
