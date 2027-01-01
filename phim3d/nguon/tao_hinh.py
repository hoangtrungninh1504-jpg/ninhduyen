"""Nặn hình nhân vật có xương: khối thịt tròn trịa (trường khoảng cách), khuôn mặt có miệng thật, mắt mí, răng lưỡi.

Mỗi khối thịt ghi luôn nó thuộc xương nào, nên trọng số da tính thẳng từ khối, khỏi vẽ tay.
    t = Than(X)                                     # X: bộ xương ở dáng dựng hình
    t.thit('dui_T', cap, a, b, .09, .07)            # khối thịt quanh một xương
    t.phan('da', f, hop, buoc, mau, vl)             # dựng một mảng lưới từ trường f
    Mat(t, H, ...)                                  # khuôn mặt
    t.vat(col)                                      # -> vật thể Blender đã gắn xương
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from thu import ell, cap, smin, buoc, luoi, noi, tien, ong, hop, doi
from xuong import *
from xuong import _k
pi = math.pi


def xoay_ve(v, c, R): return (v-A(c))@R          # điểm thế giới -> hệ của khối đặt ở c, xoay R
def hop_tron(p, c, s, r, R=None):
    """Hộp bo góc: s là nửa cạnh (đã tính cả phần bo r)."""
    q = (p-A(c)) if R is None else (p-A(c))@A(R); q = abs(q)-(A(s, float)-r); return np.linalg.norm(np.maximum(q, 0), axis=1)+np.minimum(q.max(1), 0)-r
def tru(p, a, b, r, bo=.01):
    """Trụ bo mép từ a tới b."""
    a, b = A(a, float), A(b, float); d = b-a; l = np.linalg.norm(d); d /= l; q = p-(a+b)/2; y = q@d; x = np.linalg.norm(q-y[:, None]*d, axis=1); w = np.stack([x-r+bo, abs(y)-l/2+bo], 1); return np.linalg.norm(np.maximum(w, 0), axis=1)+np.minimum(w.max(1), 0)-bo
def smax(k, *ds): return -smin(k, *[-d for d in ds])
def mat_phang(p, c, n): return (p-A(c))@chuan(A(n, float))
def nhat(c, k): return tuple(np.clip(A(c)*(1-k)+k, 0, 1))
def dam(c, k): return tuple(A(c)*(1-k))
def mau_hex(h):
    c = A([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return tuple(np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4))


class Than:
    def __init__(s, X, k=.02): s.X, s.k = X, k; s.khoi, s.manh = [], []      # khối thịt [(xương, hàm)], mảng lưới
    def thit(s, xuong, f, *a, **kw): b = s.X.so(xuong); s.khoi.append((b, lambda p: f(p, *a, **kw))); return s.khoi[-1][1]

    def nang(s, V, chi=None):
        """Trọng số da của các điểm V theo khối thịt. chi: chỉ dùng các xương này."""
        X = s.X; bs = sorted({b for b, _ in s.khoi} if chi is None else {X.so(c) for c in chi}); D = np.full((len(V), len(bs)), 9.)
        for b, f in s.khoi:
            if b in bs: j = bs.index(b); D[:, j] = np.minimum(D[:, j], f(V))
        i, w = trong_so(D, s.k); return s.chia_xoan(V, A(bs)[i], w)

    def chia_xoan(s, V, i, w):
        """Phần cẳng tay chia dần sang xương xoắn để cổ tay xoay không bị thắt lại."""
        X = s.X; W = np.zeros((len(V), X.n)); np.add.at(W, (np.arange(len(V))[:, None], i), w)
        for c in X.chi.values():
            if c.xoan is None: continue
            a, b = X.D[c.duoi], X.D[c.ban]; t = buoc(.25, .95, ((V-a)@(b-a))/((b-a)@(b-a))); W[:, c.xoan] += W[:, c.duoi]*t; W[:, c.duoi] *= 1-t
        return s.bon(W)

    @staticmethod
    def bon(W): i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w[w < .015] = 0; return i, w/np.maximum(w.sum(1, keepdims=True), 1e-9)

    def cung(s, V, xuong): i = np.zeros((len(V), 4), int); i[:, 0] = s.X.so(xuong); w = np.zeros((len(V), 4)); w[:, 0] = 1; return i, w

    def phan(s, ten, f, lo, hi, h, mau, vl, muot_=4, xuong=None, chi=None, nhom='than', em_nang=2, long=None, vung=()):
        """Mảng lưới từ trường f. mau: màu hoặc hàm(V). xuong: gắn cứng vào một xương; bỏ trống thì theo khối thịt.
        vung: [(hàm(V), màu)]: chỗ hàm < 0 tô màu đó, mép cắt thẳng vào lưới nên sắc nét."""
        v, t = luoi(f, lo, hi, h, muot_)
        if len(v) == 0: return None
        v, t, mm = cat_vung(v, t, vung) if vung else (v, t, None)
        if callable(long): long = long(v)
        i, w = s.cung(v, xuong) if xuong else s.nang(v, chi)
        if not xuong and em_nang: i, w = s.em_nang(v, t, i, w, em_nang)
        return s.luoi(ten, v, t, mau, vl, i, w, nhom, long=long, mau_mat=mm)

    def em_nang(s, v, t, i, w, lan):
        from scipy import sparse
        n = len(v); e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); G = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); G = G+G.T; G = sparse.diags(1/np.maximum(A(G.sum(1)).ravel(), 1))@G
        W = np.zeros((n, s.X.n)); np.add.at(W, (np.arange(n)[:, None], i), w); c = np.nonzero(W.any(0))[0]; Q = W[:, c]
        for _ in range(lan): Q = .4*Q+.6*(G@Q)
        W[:, c] = Q; return s.bon(W)

    def luoi(s, ten, v, t, mau, vl, i, w, nhom='than', khoa=None, long=None, mau_mat=None):
        v = np.asarray(v, float); m = mau(v) if callable(mau) else np.tile(A(mau, float)[:3], (len(v), 1)); d = dict(ten=ten, v=v, t=t if isinstance(t, list) else np.asarray(t).tolist(), mau=np.c_[m[:, :3], np.ones(len(v))], vl=vl, i=i, w=w, nhom=nhom, khoa=khoa or {}, long=long, mau_mat=mau_mat); s.manh.append(d); return d

    def mon(s, ten, ds, mau, vl, xuong, nhom='than'):
        """Món cứng ghép từ các khối cơ bản của thu.py, gắn vào một xương."""
        v, f, _ = noi(ds); return s.luoi(ten, v, f, mau, vl, *s.cung(v, xuong), nhom)


def cat_vung(v, t, vung):
    """Cắt tam giác theo mép g = 0 của từng vùng. Trả về (đỉnh, tam giác, màu riêng từng mặt; NaN là theo màu đỉnh)."""
    t = np.asarray(t); m = np.full((len(t), 3), np.nan)
    for g, mau in vung:
        q = g(v); h = np.median(np.linalg.norm(v[t[:, 0]]-v[t[:, 1]], axis=1)); gan = np.flatnonzero(abs(q) < .3*h)      # đỉnh sát mép thì kéo hẳn về mép, khỏi sinh tam giác vụn
        if len(gan):
            x = v[gan]; e = .05*h; d = np.stack([(g(x+e*k)-g(x-e*k))/(2*e) for k in np.eye(3)], 1); l = (d*d).sum(1); v = v.copy(); ok = l > .05; v[gan[ok]] -= (d*(q[gan]/np.maximum(l, 1e-6))[:, None])[ok]; q = q.copy(); q[gan] = 0
        q = np.where(abs(q) < 1e-5, -1e-5, q); a = q[t] < 0; k = a.sum(1); cat = (k == 1) | (k == 2)
        if cat.any():
            tc, ac, mc = t[cat], a[cat], m[cat]; le = np.where(k[cat] == 1, ac.argmax(1), (~ac).argmax(1)); h = np.arange(len(tc)); o, p, r = (tc[h, (le+j) % 3] for j in range(3))
            e = np.sort(np.concatenate([np.stack([o, p], 1), np.stack([o, r], 1)]), 1); u, i = np.unique(e, axis=0, return_inverse=True); i = i.ravel(); x = q[u[:, 0]]/(q[u[:, 0]]-q[u[:, 1]]); n = len(v); v = np.concatenate([v, v[u[:, 0]]+(v[u[:, 1]]-v[u[:, 0]])*x[:, None]]); op, or_ = n+i[:len(tc)], n+i[len(tc):]
            t = np.concatenate([t[~cat], np.stack([o, op, or_], 1), np.stack([op, p, r], 1), np.stack([op, r, or_], 1)]); trong = np.concatenate([k[~cat] == 3, ac[h, le], ~ac[h, le], ~ac[h, le]]); m = np.concatenate([m[~cat], mc, mc, mc])
        else: trong = k == 3
        m[trong] = mau
    return v, t, m


# ───────────────────────── khuôn mặt ─────────────────────────
KHOA_MIENG = ('mo', 'cuoi_T', 'cuoi_P', 'buon_T', 'buon_P', 'tron', 'be', 'mim', 'rang', 'phong_ma', 'luoi')


class Mieng:
    """Miệng nặn ở trạng thái hé rồi uốn thành mọi khẩu hình bằng một phép kéo duy nhất cho da, môi, khoang miệng, nên không rách, không lệch.
    H: trường đầu chưa có miệng. z: cao độ miệng, W: nửa bề ngang, co: cỡ chung (bằng nửa bề ngang mặt), r: bề dày môi."""
    def __init__(s, H, z, W, co, r=None, cong=.10, y0=-3., sau=None, cam=None, he=1., duoi=.8, nhech=1.):
        s.H, s.z, s.W, s.co, s.r, s.cong = H, z, W, co, r or .045*co, cong; s.hu, s.hl = .10*co*he, .20*co*he; s.sau = sau or .75*co; s.cam = cam or .62*co; s.duoi = duoi; s.nhech = nhech
        # bề mặt trước của mặt: S(x, z) trên lưới
        gx, gz = np.linspace(-1.25*co, 1.25*co, 81), np.linspace(z-1.3*co, z+1.2*co, 81); s.gx, s.gz = gx, gz; ds = np.linspace(y0, 0, 700); Q = np.stack(np.meshgrid(gx, gz, indexing='ij'), -1).reshape(-1, 2); S = np.full(len(Q), np.nan)
        lo, hi = np.full(len(Q), y0), np.full(len(Q), np.nan)
        for y in np.arange(y0, .35*co+.001, .02*co):      # dò thô rồi chia đôi
            con = np.isnan(hi)
            if not con.any(): break
            q = H(np.c_[Q[con, 0], np.full(con.sum(), y), Q[con, 1]]) < 0; k = np.nonzero(con)[0]; hi[k[q]] = y; lo[k[~q]] = y
        co_ = ~np.isnan(hi); a, b = lo[co_], hi[co_]
        for _ in range(12): m = (a+b)/2; q = H(np.c_[Q[co_, 0], m, Q[co_, 1]]) < 0; b = np.where(q, m, b); a = np.where(q, a, m)
        S[co_] = b; S = S.reshape(81, 81); from scipy.ndimage import distance_transform_edt
        n = np.isnan(S); s.S = S[tuple(distance_transform_edt(n, return_distances=False, return_indices=True))] if n.any() else S
        from scipy.ndimage import gaussian_filter; s.S = gaussian_filter(np.minimum(s.S, np.nanmin(S)+.75*co), 1.6)      # sau mõm bề mặt lùi đột ngột: làm êm để môi không gãy
        s.goc = dict(W=W, zu=s.hu, zl=-s.hl, gT=0., gP=0., lui=0., day=0., tron=0.); s.kin = dict(s.goc, zu=.42*s.r, zl=-.42*s.r)

    def mat(s, x, z):
        i = np.clip((x-s.gx[0])/(s.gx[1]-s.gx[0]), 0, 79.999); j = np.clip((z-s.gz[0])/(s.gz[1]-s.gz[0]), 0, 79.999); a, b = i.astype(int), j.astype(int); u, v = i-a, j-b
        return (s.S[a, b]*(1-u)+s.S[a+1, b]*u)*(1-v)+(s.S[a, b+1]*(1-u)+s.S[a+1, b+1]*u)*v

    def vanh(s, x, q):
        """Mép môi trên, dưới tại x cho một khẩu hình q; ngoài khoé thì hai mép trùng nhau."""
        u = np.clip(abs(x)/q['W'], 0, 1); e = (1-u**2.4)**(.62-.12*q['tron']); g = np.where(x > 0, q['gT'], q['gP']); duong = s.z+s.cong*s.co*np.clip(abs(x)/s.W, 0, 1.6)**2+g*muot(np.clip(abs(x)/q['W'], 0, 1.35))**1.3
        return duong+q['zu']*e, duong+q['zl']*e
    def giua(s, x, q): u, l = s.vanh(x, dict(q, zu=0., zl=0.)); return u

    def keo(s, v, q, p=None):
        """Dời điểm v từ khẩu hình p (mặc định: lúc nặn) sang q."""
        p = p or s.goc; x, y, z = v.T; ax = abs(x); xa = np.maximum(ax-p['W'], 0); fx = muot(1-xa/(.75*s.co)); gan = muot(1-abs(z-s.z)/(1.1*s.co)); x1 = x+np.sign(x)*(np.minimum(ax, p['W'])/p['W'])*(q['W']-p['W'])*fx*gan
        u0, l0 = s.vanh(x, p); u1, l1 = s.vanh(x1, q); du, dl = (u1-u0)*fx, (l1-l0)*fx; g = np.maximum(u0-l0, 1e-6)
        tr, du_ = z >= u0, z <= l0; ft = muot(1-(z-u0)/(.36*s.co)); t = np.maximum(l0-z, 0); ls = (s.giua(x1, q)-s.giua(x, p))*fx      # ls: khoé miệng nhếch lên, trễ xuống; chỉ kéo da sát miệng, không kéo cả hàm
        hm = (q['zl']-p['zl'])*muot(1.12-(ax/(1.02*s.co))**2*.9); k = muot(t/(.30*s.co)); fd = np.where(t < s.cam*.75, 1-.30*muot(t/(s.cam*.75)), .70*muot(1-(t-s.cam*.75)/(s.duoi*s.co)))      # hm: cả hàm dưới hạ xuống như một khối
        z1 = np.where(tr, z+du*ft, np.where(du_, z+ls*muot(1-t/(.30*s.co))+((dl-ls)*(1-k)+hm*k)*fd, z+dl+(du-dl)*(z-l0)/g))
        truoc = muot(1-(y-s.mat(x, z)-.25*s.co)/(.5*s.co)); dy = (s.mat(x1, z1)-s.mat(x, z))*np.maximum(np.minimum(ft*tr+muot(1-t/(.5*s.co))*~tr, fx), 0)*truoc
        r = np.sqrt((x/(1.25*max(q['W'], .3*s.co)))**2+((z-s.z)/(.42*s.co))**2); dy -= q['day']*np.exp(-r**4)*truoc
        ma = np.exp(-(((ax-.72*s.co)/(.26*s.co))**2+((z-s.z-.10*s.co)/(.30*s.co))**2))*truoc; dy -= q['lui']*ma; x1 = x1+np.sign(x)*q['lui']*.6*ma
        z1 = z1+(np.where(x > 0, q['gT'], q['gP']) > 0)*np.maximum(np.where(x > 0, q['gT'], q['gP']), 0)*.45*np.exp(-(((ax-.80*s.co)/(.24*s.co))**2+((z-s.z-.36*s.co)/(.22*s.co))**2))*truoc      # cười thì gò má nhô lên
        return np.stack([x1, y+dy, z1], 1)

    def hinh(s, **k):
        """Khẩu hình đủ từ các mức 0..1."""
        q = dict(s.kin); W, c = s.W, s.co; g = lambda t: k.get(t, 0.)
        q['W'] = W*(1+.24*s.nhech*(g('cuoi_T')+g('cuoi_P'))/2-.52*g('tron')+.20*g('be')-.05*g('mo')); q['gT'] = c*(.20*s.nhech*g('cuoi_T')-.17*g('buon_T')); q['gP'] = c*(.20*s.nhech*g('cuoi_P')-.17*g('buon_P'))
        q['zu'] += c*(.13*g('mo')+.075*g('tron')+.03*g('be')+.085*g('rang')-.6*s.r/c*g('mim')); q['zl'] -= c*(.50*g('mo')+.11*g('tron')+.05*g('be')+.095*g('rang')-.6*s.r/c*g('mim')); q['day'] = c*(.12*g('tron')-.03*g('mim')); q['tron'] = g('tron'); q['lui'] = c*.16*g('phong_ma'); return q

    def khoet(s, p, d):
        """Trường của đầu d sau khi khoét miệng và đắp môi."""
        u, l = s.vanh(p[:, 0], s.goc); m = s.mat(p[:, 0], p[:, 2]); xa = (abs(p[:, 0])-s.W); k = np.maximum(np.maximum(p[:, 2]-u, l-p[:, 2]), xa*.8); lo = np.maximum(k*.8, p[:, 1]-m-s.sau)
        moi = np.sqrt(np.minimum(abs(p[:, 2]-u), abs(p[:, 2]-l))**2*(k < 1)+np.maximum(xa, 0)**2+(p[:, 1]-m-.25*s.r)**2)-s.r*(1-.35*buoc(.55, 1., abs(p[:, 0])/s.W)); moi = np.where(abs(p[:, 0]) < s.W*1.25, moi, 9.)
        return smin(.5*s.r, smax(.6*s.r, d, -lo), moi)

    def trong_mieng(s, v):
        """0..1: phần nằm trong khoang miệng, để tô đỏ sẫm."""
        u, l = s.vanh(v[:, 0], s.goc); return buoc(.25*s.r, 1.1*s.r, v[:, 1]-s.mat(v[:, 0], v[:, 2])-.15*s.r)*(abs(v[:, 0]) < s.W*1.1)*(v[:, 2] < u+1.5*s.r+.1*s.co)*(v[:, 2] > l-1.5*s.r-.12*s.co)*(v[:, 1] < s.mat(v[:, 0], v[:, 2])+s.sau+.1*s.co)
    def la_moi(s, v): u, l = s.vanh(v[:, 0], s.goc); d = np.minimum(abs(v[:, 2]-u), abs(v[:, 2]-l)); return buoc(1.25*s.r, .95*s.r, np.sqrt(d*d+np.maximum(abs(v[:, 0])-s.W, 0)**2))*buoc(1.3*s.r, .8*s.r, abs(v[:, 1]-s.mat(v[:, 0], v[:, 2])))

    def khoa(s, v, chi=KHOA_MIENG):
        """(vị trí lúc ngậm miệng, {tên: độ dời}) cho một mảng lưới."""
        v0 = s.keo(v, s.hinh()); ra = {}
        for t in chi:
            if t == 'luoi': continue
            d = s.keo(v, s.hinh(**{t: 1.}))-v0
            if abs(d).max() > 1e-4: ra[t] = d
        return v0, ra


def mat_cau(t, ten, c, r, iris, huong=0., dong_tu=1., nghieng=.12, mi_mau=(.8, .5, .4), mi_day=1.055, long_mi=None, mi_ho=.62, con_nguoi=.46, trong=.66, vien_mi=None):
    """Một con mắt: nhãn cầu, đốm sáng, hai mí. Xương mat_, mi_tren_, mi_duoi_ đã có trong bộ xương. huong: mắt hơi quay ra ngoài (rad)."""
    X = t.X; c = A(c, float); Z = quanh(LEN, huong); sg = 1 if ten == 'T' else -1
    # vòng nào màu nấy: mép tròng, con ngươi cắt đúng vào lưới nên sắc nét ở mọi cỡ hình
    vong = [(0, 0), (con_nguoi*trong*.5, 0), (con_nguoi*trong, 0), (con_nguoi*trong, 1), (trong*.62, 1), (trong*.86, 1), (trong*.86, 2), (trong, 2), (trong, 3), *[(a, 3) for a in np.linspace(trong+.12, 2.2, 14)]]; n = 40; V, C = [], []; iris = A(iris)
    for a, k in vong:
        g = np.arange(n)*2*pi/n; dt = dong_tu if k == 0 or (k == 1 and a == con_nguoi*trong) else 1.; x, z = np.sin(a)*np.sin(g)/dt, np.sin(a)*np.cos(g); y = -np.sqrt(np.maximum(1-x*x-z*z, 0)) if a < pi/2 else np.full(n, -math.cos(a)); V.append(np.stack([x, y, z], 1)*r)
        s_ = (np.cos(g)*np.sin(a)/math.sin(trong)*.5+.5)[:, None]; C.append({0: np.tile((.008, .007, .010), (n, 1)), 1: iris*(1.25-.85*s_)+(1-s_)**3*.10, 2: np.tile(iris*.16, (n, 1)), 3: np.tile((.90, .89, .87), (n, 1))}[k])
    m = len(vong); V, C = np.concatenate(V), np.concatenate(C); F = [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(m-1) for j in range(n) if abs(vong[i][0]-vong[i+1][0]) > 1e-6]
    F = [f[::-1] for f in F]; V = V@Z.T+c; t.luoi('mat_'+ten, V, F, lambda v: C, 'mat', *t.cung(V, 'mat_'+ten), 'dau')
    for d, k in ((A((-.26, -.86, .38)), .21), (A((.24, -.93, -.22)), .09)):      # đốm sáng cùng phía ở hai mắt
        d = chuan(d); q = khung(d, LEN); g = np.arange(20)*2*pi/20; v = np.concatenate([[d*r*1.012], d*r*1.004+(np.cos(g)[:, None]*q[:, 1]+np.sin(g)[:, None]*q[:, 2])*r*k]); v = v@Z.T+c; f = [(0, i+1, (i+1) % 20+1) for i in range(20)]; t.luoi('dom_'+ten, v, f, (1, 1, 1), 'sang', *t.cung(v, 'mat_'+ten), 'dau')
    # mí: nửa vỏ cầu; dựng ở vị trí mở vừa, xương mi_ quay quanh tâm mắt
    k1, k0 = mi_day*r, 1.012*r; vo = [(k1*math.sin(x), k1*math.cos(x)) for x in np.linspace(0, pi/2, 15)]+[(k1*.999*math.cos(x)+.0*r, -.045*r*math.sin(x)*2) for x in np.linspace(0, pi/2, 3)][1:-1]+[(k0*math.sin(x), k0*math.cos(x)) for x in np.linspace(pi/2, .5, 8)]
    v, f = tien(vo, 44, 'z'); v = A(v); b = v[:, 2] < .10*r
    for tn, la in (('mi_tren_', 1), ('mi_duoi_', -1)):
        w = v*(1, 1, la); q = [list(x) if la > 0 else list(x)[::-1] for x in f]; g = X.goc_mi[tn+ten]; R = Z@quanh(-TRUOC, sg*(-nghieng if la > 0 else nghieng*.4))@quanh(TRAI, g); mau = np.tile(A(mi_mau), (len(w), 1))
        if la > 0 and vien_mi is not None: mau[b & (np.linalg.norm(w, axis=1) < k1*1.0005)] = vien_mi
        w = w@R.T+c; t.luoi(tn+ten, w, q, lambda _, m_=mau: m_, 'da', *t.cung(w, tn+ten), 'dau')
        if la > 0 and long_mi:
            ds = []
            for a in np.linspace(.15, 1.15, long_mi.get('so', 5)):
                a = a*sg; d = A((math.sin(a), -math.cos(a), 0)); p = d*k1*.995; L = r*long_mi.get('dai', .42)*(.75+.35*abs(a)); ds.append(ong([p, p+d*L*.55+A((sg*L*.18, 0, -L*.10)), p+d*L*.8+A((sg*L*.42, 0, L*.28))], np.interp(np.arange(17), [0, 16], [.055*r, .008*r]), 6))
            w, q, _ = noi(ds); w = w@R.T+c; t.luoi('long_mi_'+ten, w, q, long_mi.get('mau', (.02, .015, .015)), 'da', *t.cung(w, tn+ten), 'dau')


def rang_luoi(t, m, H, mau_rang=(.95, .94, .91), rang_cua=0., duoi_=True, sac=False, so=7):
    """Hai hàm răng tròn trịa và cái lưỡi nằm sau môi; hàm dưới đi theo khẩu hình 'mo'."""
    c, W = m.co, m.W*1.12; xs = np.linspace(-W, W, 41); lui = .85*m.r+.05*c; ds = []
    def ham(z0, z1, tren):
        V, F = [], []; n = 10; k = len(xs)
        for x in xs*(1 if tren else .74):
            y = m.mat(A([x]), A([m.z]))[0]+lui*(1 if tren else 1.5)+.16*c*(x/W)**2; b = (z1-z0)*(1-.35*abs(x/W)**3)
            for j in range(n):
                g = 2*pi*j/n; V.append((x, y+.045*c*(1-math.sin(g)), z0+b*(.5+.5*math.copysign(abs(math.cos(g))**.5, math.cos(g)))))
        F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(k-1) for j in range(n)]; F += [list(range(n))[::-1], list(range((k-1)*n, k*n))]; return A(V), F
    v, f = ham(m.z+.012*c, m.z+.22*c, True); khoa = {}; t.luoi('rang_tren', v, f, mau_rang, 'rang', *t.cung(v, 'dau'), 'dau')
    if rang_cua:      # hai răng cửa to (thỏ, sóc)
        y = m.mat(A([0.]), A([m.z]))[0]-.012*c; ds = [hop((sg*.058*c, y, m.z-.5*rang_cua*c+.03*c), (.105*c, .05*c, (rang_cua+.02)*c), .028*c) for sg in (-1, 1)]; v, f, _ = noi(ds); t.luoi('rang_cua', v, f, mau_rang, 'rang', *t.cung(v, 'dau'), 'dau')
    if sac:
        ds = []
        for x in (-.72, .72): x *= m.W; y = m.mat(A([x]), A([m.z]))[0]+lui*.6; g = tien([(.035*c, .06*c), (.034*c, 0), (.02*c, -.06*c), (0, -.11*c)], 10, 'z'); ds.append((g[0]+A((x, y, m.z)), [q[::-1] for q in g[1]]))
        v, f, _ = noi(ds); t.luoi('nanh', v, f, mau_rang, 'rang', *t.cung(v, 'dau'), 'dau')
    def ha(v):      # răng dưới, lưỡi bám theo mép môi dưới ở mọi khẩu hình nên không lòi ra khỏi cằm
        x = np.clip(v[:, 0], -.75*m.W, .75*m.W); g = np.stack([x, m.mat(x, 0*x+m.z)+.3*m.r, m.vanh(x, m.goc)[1]-1e-4], 1); a = m.keo(g, m.hinh()); return {k: (m.keo(g, m.hinh(**{k: 1.}))-a)*(.75, 1, .92) for k in ('mo', 'tron', 'be', 'rang', 'cuoi_T', 'cuoi_P', 'buon_T', 'buon_P')}
    if duoi_: v, f = ham(m.z-.17*c, m.z-.012*c, False); t.luoi('rang_duoi', v, f, mau_rang, 'rang', *t.cung(v, 'dau'), 'dau', ha(v))
    y = m.mat(A([0.]), A([m.z]))[0]; v, f = luoi(lambda p: smin(.05*c, ell(p, (.09*c, y+.56*c, m.z-.11*c), (.17*c, .34*c, .06*c)), ell(p, (-.09*c, y+.56*c, m.z-.11*c), (.17*c, .34*c, .06*c))), (-.4*c, y, m.z-.3*c), (.4*c, y+1.0*c, m.z), .022*c, 3)
    truoc = buoc(y+.75*c, y+.26*c, v[:, 1])[:, None]; k = ha(v); k['mo'] = k['mo']+truoc*A((0, -.06*c, .03*c)); k['luoi'] = truoc*A((0, -.56*c, -.08*c))-truoc**3*A((0, 0, .16*c)); t.luoi('luoi', v, f, (.72, .13, .16), 'luoi', *t.cung(v, 'dau'), 'dau', k)


# ───────────────────────── lên Blender ─────────────────────────
VL = {      # tên: (nhám, kim loại, phủ bóng, phát sáng)
    'da': (.52, 0, 0, 0), 'vai': (.78, 0, 0, 0), 'toc': (.42, 0, .15, 0), 'nhua': (.32, 0, .5, 0), 'kim_loai': (.3, .85, .3, 0), 'son': (.34, .1, .8, 0), 'rang': (.25, 0, .5, 0), 'luoi': (.32, 0, .5, 0), 'mat': (.08, 0, 1, 0), 'sang': (.3, 0, 0, 1.1), 'den': (.3, 0, 0, 2.2), 'cao_su': (.7, 0, 0, 0), 'long': (.7, 0, 0, 0)}


def vat_lieu_nv(k):
    from chung import vat_lieu
    nh, ki, ph, sang = VL[k]; m = vat_lieu('NV_'+k.upper(), (1, 1, 1), nh, ki, sang, (1, 1, 1), 'Mau', phu_bong=ph)
    if sang and not m.get('ntv'):      # phát sáng đúng màu của đỉnh
        n, l = m.node_tree.nodes, m.node_tree.links; l.new(next(x for x in n if x.bl_idname == 'ShaderNodeAttribute').outputs['Color'], n['Principled BSDF'].inputs['Emission Color']); m['ntv'] = 1
    return m


def len_blender(t, ten, col, cha):
    """Tạo xương và lưới trong Blender. Trả về (vật thể xương, [vật thể lưới])."""
    import bpy
    from chung import vat_the, mesh
    X = t.X; d = bpy.data.armatures.new(ten+'_xuong'); ox = vat_the(ten+'_xuong', d, col, cha); vl = bpy.context.view_layer; cu = vl.objects.active; vl.objects.active = ox
    with bpy.context.temp_override(active_object=ox, object=ox): bpy.ops.object.mode_set(mode='EDIT')
    for i in range(X.n):
        b = d.edit_bones.new(X.ten[i]); b.head, b.tail = X.D[i], X.C[i] if np.linalg.norm(X.C[i]-X.D[i]) > 1e-3 else X.D[i]+A((0, 0, .02))
        if X.cha[i] >= 0: b.parent = d.edit_bones[X.cha[i]]
        b.use_deform = True
    with bpy.context.temp_override(active_object=ox, object=ox): bpy.ops.object.mode_set(mode='OBJECT')
    vl.objects.active = cu; ox.hide_render = True; ra = []
    for nhom in dict.fromkeys(m['nhom'] for m in t.manh):
        ds = [m for m in t.manh if m['nhom'] == nhom]; vls = list(dict.fromkeys(m['vl'] for m in ds)); n = 0; F, M = [], []
        for m in ds: F += [[q+n for q in f] for f in m['t']]; M += [vls.index(m['vl'])]*len(m['t']); n += len(m['v'])
        V = np.concatenate([m['v'] for m in ds]); me = mesh(f'{ten}_{nhom}', V, F, [vat_lieu_nv(k) for k in vls], M); mg = np.concatenate([m['mau'][np.concatenate(m['t'])] for m in ds]); a = 0
        for m in ds:      # màu theo góc mặt: mép vùng màu sắc nét mà bề mặt vẫn trơn
            n = sum(map(len, m['t']))
            if m['mau_mat'] is not None: mm = m['mau_mat'].repeat(3, 0); g = ~np.isnan(mm[:, 0]); mg[a:a+n][g, :3] = mm[g]
            a += n
        me.attributes.new('sang_min', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate([np.full(len(m['v']), {'mat': .85, 'sang': 1.}.get(m['vl'], .0) or (.8 if m['ten'][:3] in ('mi_', 'may') else .68 if m['nhom'] != 'dau' or m['ten'] == 'toc' else 0.)) if m['ten'] != 'mat_da' else m['sang_min'] for m in ds]).astype('f')); me.color_attributes.new('Mau', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', mg.astype('f').ravel()); me.edges.foreach_set('use_edge_sharp', np.zeros(len(me.edges), bool)); me.set_sharp_from_angle(angle=math.radians(48)); o = vat_the(f'{ten}_{nhom}', me, col, cha)
        I, W = np.concatenate([m['i'] for m in ds]), np.concatenate([m['w'] for m in ds])
        for b in np.unique(I[W > 0]):
            g = o.vertex_groups.new(name=X.ten[b]); w = np.where(I == b, W, 0).sum(1); 
            for q in np.unique(np.round(w[w > 0], 3)): g.add(np.nonzero(np.round(w, 3) == q)[0].tolist(), float(q), 'REPLACE')
        ten_khoa = [k for k in dict.fromkeys(k for m in ds for k in m['khoa'])]
        if ten_khoa:
            o.shape_key_add(name='Goc'); dem = np.cumsum([0]+[len(m['v']) for m in ds])
            for k in ten_khoa:
                D = V.copy()
                for m, a in zip(ds, dem):
                    if k in m['khoa']: D[a:a+len(m['v'])] += m['khoa'][k]
                q = o.shape_key_add(name=k); q.data.foreach_set('co', D.ravel()); q.slider_min, q.slider_max = -1.5, 1.5; q.value = 0.
        if any(m['long'] is not None for m in ds):
            L = np.concatenate([m['long'][0] if m['long'] else np.zeros(len(m['v'])) for m in ds]); H = np.concatenate([m['long'][1] if m['long'] else np.tile((0, 1., 0), (len(m['v']), 1)) for m in ds]); me.attributes.new('dai_long', 'FLOAT', 'POINT').data.foreach_set('value', L.astype('f')); me.attributes.new('huong_long', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', H.astype('f').ravel())
        md = o.modifiers.new('Xuong', 'ARMATURE'); md.object = ox; md.use_deform_preserve_volume = False; ra.append(o)
    return ox, ra
