"""Bộ xương chung cho mọi nhân vật có tay chân: người, thú hai chân, bốn chân, chim, robot...

Toàn bộ tư thế tính bằng numpy cho cả phim một lượt (T khung), không cần Blender nên kiểm được riêng.
Mét, Z lên, nhân vật quay mặt về -Y, tay TRÁI ở +X (đuôi _T), tay phải ở -X (_P). Gốc ở mặt đất, giữa hai bàn chân.

Mỗi xương i có một phép xoay chung G[i] tính từ dáng dựng hình (lúc dựng thì G = I) và chỗ khớp P[i]:
    điểm da = P[i] + G[i] (điểm lúc dựng - dau[i])
nên động tác không phụ thuộc hướng xương lúc dựng, đưa sang nhân vật nào cũng được.

Các KÊNH tư thế (mỗi kênh là mảng (T, k)); đơn vị đo theo chính nhân vật nên cao thấp gì cũng dùng chung:
  hong   (ngang, truoc, cao)    hông lệch khỏi chỗ đứng thẳng, tính bằng chiều dài chân
  hong_x, lung, dau  (cui, nghieng, xoay)   độ. Cúi ra trước, nghiêng sang trái, xoay sang trái là dương
  vai    (trai, phai)           nhún vai, 0..1
  tay_T, tay_P (ngang, truoc, cao)   cổ tay so với khớp vai, tính bằng chiều dài tay; ngang dương là RA NGOÀI (hai tay như nhau)
  khuyu_T, khuyu_P   độ, dương là khuỷu nhấc lên, bè ra ngoài
  long_T, long_P (ngang, truoc, cao)   hướng lòng bàn tay nhìn về
  gap_T, gap_P (gap, lech)      độ: cổ tay gập về phía lòng, lệch về phía ngón cái
  huong_T, huong_P (ngang, truoc, cao)  hướng các ngón tay chỉ; (0, 0, 0) là nối thẳng theo cẳng tay
  '@tên_xương'  (cúi, nghiêng, xoay)   độ, xoay riêng một xương phụ (cánh, đuôi, vây...)
  ngon_T, ngon_P  (cái, trỏ, giữa, áp út, út, xòe)    0 duỗi, 1 nắm chặt
  chan_T, chan_P (ngang, truoc, cao)   bàn chân lệch khỏi chỗ đứng, tính bằng chiều dài chân; ngang dương là ra ngoài
  ban_T, ban_P   (kieng, xoay)  độ: dương là nhấc gót (đứng trên mũi), âm là nhấc mũi; xoay dương là mũi chân bè ra ngoài
  goi_T, goi_P   độ, gối bè ra ngoài
  dung   0..1                   con bốn chân đứng lên bằng hai chân sau; lúc đó chân trước là tay
  truoc_T, truoc_P, ban_truoc_T, ban_truoc_P    chân trước của con bốn chân khi đứng bốn chân, như chan_*, ban_*
  gian   (cao)                  co giãn hoạt hình: .1 là cao lên một phần mười và thon lại
  bay    (cao)                  cả người rời đất, tính bằng chiều dài chân
  giu_dau 0..1                  đầu giữ thăng bằng mặc thân nghiêng ngả
  duoi, tai, canh  xem CHUỖI
"""
import math
import numpy as np

A = np.array
TRAI, TRUOC, LEN = A((1., 0, 0)), A((0, -1., 0)), A((0, 0, 1.))
BEN = {'T': 1., 'P': -1.}


# ───────────────────────── phép xoay, làm cho cả dãy khung một lượt ─────────────────────────
def chuan(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def nhan(M, v): return np.einsum('...ij,...j->...i', M, v)
def T_(M): return np.swapaxes(M, -1, -2)
def muot(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)


def quanh(truc, goc):
    """Xoay góc (rad) quanh trục đơn vị. truc (..., 3), goc (...)."""
    truc, goc = np.broadcast_arrays(np.asarray(truc, float), np.asarray(goc, float)[..., None]); g = goc[..., 0]
    x, y, z = truc[..., 0], truc[..., 1], truc[..., 2]; c, s = np.cos(g), np.sin(g); k = 1-c
    return np.stack([c+x*x*k, x*y*k-z*s, x*z*k+y*s, y*x*k+z*s, c+y*y*k, y*z*k-x*s, z*x*k-y*s, z*y*k+x*s, c+z*z*k], -1).reshape(*g.shape, 3, 3)


def cnx(a):
    """(cúi, nghiêng, xoay) độ -> ma trận: xoay ngoài cùng, cúi trong cùng."""
    a = np.radians(np.asarray(a, float)); return quanh(LEN, a[..., 2]) @ quanh(-TRUOC, a[..., 1]) @ quanh(TRAI, a[..., 0])


def quat(M):
    """Ma trận -> bốn số (w, x, y, z), dấu liền mạch theo khung."""
    M = np.asarray(M, float); m = M.reshape(-1, 3, 3); d = np.einsum('nii->n', m); q = np.empty((len(m), 4))
    c = np.stack([d, m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]], 1).argmax(1)
    for k in range(4):
        i = c == k
        if not i.any(): continue
        n = m[i]
        if k == 0: q[i] = np.stack([1+d[i], n[:, 2, 1]-n[:, 1, 2], n[:, 0, 2]-n[:, 2, 0], n[:, 1, 0]-n[:, 0, 1]], 1)
        else:
            a = k-1; b, e = (a+1) % 3, (a+2) % 3; r = np.empty((len(n), 4)); r[:, 0] = n[:, e, b]-n[:, b, e]; r[:, 1+a] = 1+n[:, a, a]-n[:, b, b]-n[:, e, e]; r[:, 1+b] = n[:, b, a]+n[:, a, b]; r[:, 1+e] = n[:, e, a]+n[:, a, e]; q[i] = r
    q = chuan(q).reshape(*M.shape[:-2], 4)
    if q.ndim >= 2 and len(q) > 1:
        dau = np.where((q[1:]*q[:-1]).sum(-1) < 0, -1., 1.); q[1:] *= np.cumprod(dau, axis=0)[..., None]
    return q


def tu_quat(q):
    w, x, y, z = np.moveaxis(chuan(q), -1, 0)
    return np.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x), 2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], -1).reshape(*q.shape[:-1], 3, 3)


def tron_xoay(a, b, k):
    """Đi k phần (0..1) từ phép xoay a tới b, đường ngắn nhất."""
    p, q = quat(a), quat(b); d = (p*q).sum(-1, keepdims=True); q = np.where(d < 0, -q, q); d = np.clip(abs(d), 0, 1); k = np.asarray(k, float); k = k[..., None] if k.ndim == p.ndim-1 else k
    g = np.arccos(d); s = np.sin(g); it = s < 1e-4; s = np.where(it, 1, s)
    return tu_quat(np.where(it, p*(1-k)+q*k, (np.sin((1-k)*g)*p+np.sin(k*g)*q)/s))


def khung(doc, ngang):
    """Hệ trục có cột 0 theo doc, cột 1 gần ngang nhất."""
    a = chuan(doc); b = chuan(ngang-a*(a*ngang).sum(-1, keepdims=True)); return np.stack([a, b, np.cross(a, b)], -1)


def huong_toi(a, b):
    """Phép xoay ngắn nhất đưa hướng a về hướng b."""
    a, b = np.broadcast_arrays(chuan(np.asarray(a, float)), chuan(np.asarray(b, float))); t = np.cross(a, b); s = np.linalg.norm(t, axis=-1); c = (a*b).sum(-1)
    phu = np.cross(a, np.where(abs(a[..., :1]) < .8, TRAI, LEN)); t = np.where(s[..., None] < 1e-7, chuan(phu), t/np.maximum(s, 1e-9)[..., None]); return quanh(t, np.arctan2(s, c))


# ───────────────────────── bộ xương ─────────────────────────
class Chi:
    """Một tay hoặc chân: đoạn trên, đoạn dưới, bàn. be: hướng khớp giữa gập ra lúc dựng (gối ra trước, khuỷu ra sau)."""
    def __init__(s, ten, loai, ben, goc, tren, duoi, ban, xoan=None, vai=None, mui=None, be=None, got=None, ngon_chan=None):
        s.ten, s.loai, s.ben, s.goc, s.tren, s.duoi, s.ban, s.xoan, s.vai, s.mui = ten, loai, ben, goc, tren, duoi, ban, xoan, vai, mui
        s.be = chuan(A(be if be is not None else (TRUOC if loai == 'chan' else -TRUOC), float)); s.got, s.ngon_chan = got, ngon_chan; s.ngon = []


class Xuong:
    def __init__(s):
        s.ten, s.cha, s.dau, s.cuoi, s.r = [], [], [], [], []      # r: bán kính phần thịt quanh xương, để tính va chạm
        s.chi, s.chuoi, s.moc = {}, {}, {}; s.kieu = 'hai_chan'; s.vai_tro = {}      # vai_tro: hong, lung [..], nguc, co [..], dau

    def them(s, ten, cha, dau, cuoi, r=.05):
        s.ten.append(ten); s.cha.append(-1 if cha is None else s.so(cha)); s.dau.append(A(dau, float)); s.cuoi.append(A(cuoi, float)); s.r.append(r); return len(s.ten)-1

    def so(s, ten): return ten if isinstance(ten, (int, np.integer)) else s.ten.index(ten)

    def xong(s):
        s.D, s.C = A(s.dau), A(s.cuoi); s.n = len(s.ten); s.r = A(s.r, float)
        for c in s.chi.values():
            a, b, e = s.D[c.tren], s.D[c.duoi], s.D[c.ban]; c.d1, c.d2 = np.linalg.norm(b-a), np.linalg.norm(e-b); c.dai = c.d1+c.d2
            c.F1, c.F2 = khung(b-a, c.be), khung(e-b, c.be)
            c.ban_dai = np.linalg.norm(s.C[c.ban]-e)
        ch = [c for c in s.chi.values() if c.loai == 'chan' and c.goc == s.vai_tro['hong']] or [c for c in s.chi.values() if c.loai == 'chan']; s.L = ch[0].dai if ch else .5
        s.hong0 = s.D[s.vai_tro['hong']].copy(); return s

    def moc_diem(s, ten):
        """Mốc trên người (má, hông, đầu gối...): (xương, chỗ lúc dựng, hướng ra ngoài da)."""
        return s.moc[ten]


class Dang:
    """Kết quả: G (T, n, 3, 3), P (T, n, 3) trong hệ của nhân vật (chưa kể chỗ đứng và hướng quay)."""
    def __init__(s, X, T): s.X = X; s.T = T; s.G = np.broadcast_to(np.eye(3), (T, X.n, 3, 3)).copy(); s.P = np.broadcast_to(X.D, (T, X.n, 3)).copy(); s.loi = {}; s.do_gian = np.zeros(T)
    def dat(s, i, G):
        """Đặt phép xoay xương i, chỗ khớp theo xương cha."""
        c = s.X.cha[i]; s.G[:, i] = G
        if c >= 0: s.P[:, i] = s.P[:, c]+nhan(s.G[:, c], s.X.D[i]-s.X.D[c])
    def diem(s, i, p): return s.P[:, i]+nhan(s.G[:, i], A(p, float)-s.X.D[i])
    def duoi(s, i): return s.diem(i, s.X.C[i])
    def ma_tran(s):
        """Ma trận da (T, n, 3, 4): điểm lúc dựng -> điểm lúc này."""
        M = np.empty((s.T, s.X.n, 3, 4)); M[..., :3] = s.G; M[..., 3] = s.P-nhan(s.G, s.X.D[None]); return M


MAC_DINH = {      # đứng yên, tay buông
    'hong': (0, 0, 0), 'hong_x': (0, 0, 0), 'lung': (0, 0, 0), 'dau': (0, 0, 0), 'vai': (0, 0), 'dung': (0,), 'gian': (0,), 'bay': (0,), 'giu_dau': (.55,),
    'tay_T': (.16, .06, -.96), 'khuyu_T': (0,), 'long_T': (-1, .15, 0), 'gap_T': (0, 0), 'huong_T': (0, 0, 0), 'ngon_T': (.25, .22, .28, .34, .4, .1),
    'chan_T': (0, 0, 0), 'ban_T': (0, 0), 'goi_T': (0,), 'truoc_T': (0, 0, 0), 'ban_truoc_T': (0, 0),
    'duoi': (0, 0), 'tai': (0, 0), 'canh_T': (0, 0)}
MAC_DINH.update({k[:-1]+'P': v for k, v in list(MAC_DINH.items()) if k.endswith('_T')})
KENH = {k: len(v) for k, v in MAC_DINH.items()}
BAN_TAY = {      # hình bàn tay: (cái, trỏ, giữa, áp út, út, xòe)
    'tha': (.25, .22, .28, .34, .4, .1), 'xoe': (-.1, -.05, -.05, -.05, -.05, 1.), 'khep': (.1, 0, 0, 0, 0, -.25), 'nam': (.8, 1, 1, 1, 1, 0), 'chi': (.7, 0, 1, 1, 1, 0), 'like': (-.35, 1, 1, 1, 1, 0),
    'hai': (.8, 0, 0, 1, 1, .8), 'ok': (.55, .62, .1, .05, 0, .6), 'cam': (.45, .55, .55, .55, .55, .1), 'vuot': (.35, .45, .45, .45, .45, .7), 'rock': (.7, 0, 1, 1, 0, .3), 'goi': (-.3, 1, 1, 1, 0, .4)}


def _k(K, ten, T):
    v = K.get(ten); v = A(MAC_DINH[ten], float) if v is None else np.asarray(v, float); return np.broadcast_to(v, (T, KENH[ten]))


def giai(X, K, T, dich=None, chan_dat=None):
    """Kênh -> dáng. dich: {ten chi: (đích cổ tay (T,3) trong hệ nhân vật, độ mạnh (T,), hướng ngón (T,3) hoặc None)}.
    chan_dat: {ten chi: (T,3) chỗ bàn chân trên đất trong hệ nhân vật, (T,) hướng mũi chân rad, (T,) chạm đất 0..1} thay cho chan_*."""
    R = Dang(X, T); k = lambda t: _k(K, t, T); v = X.vai_tro; L = X.L; bon = X.kieu == 'bon_chan'; dung = np.clip(k('dung')[:, 0], 0, 1)
    dich, chan_dat = dich or {}, chan_dat or {}; bay = k('bay')[:, 0]*L

    # 1. bàn chân trước, vì hông phải tựa theo chân
    ban = {}
    for c in X.chi.values():
        if c.loai == 'chan': ban[c.ten] = _ban_chan(X, c, k, T, chan_dat.get(c.ten), bay)
    h = k('hong'); hp = X.hong0+np.stack([h[:, 0], -h[:, 1], h[:, 2]], 1)*L; hp[:, 2] += bay
    Gh = cnx(k('hong_x'))
    if bon:      # chống hai chân sau rồi ngẩng thân lên: hông lùi về trên bàn chân sau
        g = muot(dung); Gh = Gh @ quanh(TRAI, -math.radians(78)*g); sau = np.mean([X.C[c.ban] for c in X.chi.values() if c.loai == 'chan' and c.goc == v['hong']], 0); hp[:, 1] += g*(sau[1]-X.hong0[1]+.10*L); hp[:, 2] += g*.06*L
    hp = _ha_hong(X, hp, Gh, ban, dung if bon else None, R); i = v['hong']; R.G[:, i] = Gh; R.P[:, i] = hp

    # 2. cột sống, ngực, cổ, đầu
    lung = k('lung'); ds = [*v['lung'], v['nguc']]
    for j in ds: R.dat(j, R.G[:, X.cha[j]] @ cnx(lung/len(ds)))
    Gn = R.G[:, v['nguc']]; giu = k('giu_dau')[:, 0]; can = np.broadcast_to(np.eye(3), (T, 3, 3)); giu = np.maximum(giu, .97*muot(dung)) if bon else giu
    Gd = tron_xoay(Gn, can, giu) @ cnx(k('dau')); co = v['co']
    for j, q in enumerate(co): R.dat(q, tron_xoay(R.G[:, X.cha[q]], Gd, (j+1.)/(len(co)+1-j)))
    R.dat(v['dau'], Gd)

    # 3. tay, và chân trước của con bốn chân
    for c in X.chi.values():
        if c.loai == 'tay' or c.goc != v['hong']: _tay(X, R, c, k, T, dich.get(c.ten), ban.get(c.ten), dung if bon else None, K)
    # 4. chân
    for c in X.chi.values():
        if c.loai == 'chan' and c.goc == v['hong']: _chan(X, R, c, k, ban[c.ten])
    # 5. phần còn lại đi theo xương cha
    da = {v['hong'], *ds, *co, v['dau'], *(q for c in X.chi.values() for q in (c.vai, c.tren, c.duoi, c.xoan, c.ban, c.mui, *sum(c.ngon, [])) if q is not None)}
    for j in range(X.n):
        if j not in da: q = K.get('@'+X.ten[j]); R.dat(j, R.G[:, X.cha[j]] if q is None else R.G[:, X.cha[j]] @ cnx(np.broadcast_to(q, (T, 3))))
    R.dung = dung; R.ban = ban; R.do_gian = k('gian')[:, 0]; return R


def _ban_chan(X, c, k, T, dat, bay):
    """Chỗ cổ chân và phép xoay bàn chân. Nhấc gót thì tựa mũi, nhấc mũi thì tựa gót nên bàn chân không trượt, không chìm."""
    sau = c.goc == X.vai_tro['hong']; t = c.ten[-1]; o, b = k(('chan_' if sau else 'truoc_')+t), k(('ban_' if sau else 'ban_truoc_')+t); D0 = X.D[c.ban]; san = A((D0[0], D0[1], 0.))
    if dat is not None: P, h, cham = dat; P = np.asarray(P, float).copy()
    else: P = san+np.stack([c.ben*o[:, 0], -o[:, 1], o[:, 2]], 1)*X.L; P[:, 2] = P[:, 2]+bay; h = np.zeros(T); cham = np.clip(1-P[:, 2]/(.05*X.L), 0, 1)
    h = h+c.ben*np.radians(b[:, 1]); g = np.radians(b[:, 0]); mui, got = A(c.mui_diem)-san, A(c.got_diem)-san
    tua = np.where(g[:, None] > 0, mui, got); Z = quanh(LEN, h); G = Z @ quanh(TRAI, g); co_chan = P+nhan(Z, tua+nhan(quanh(TRAI, g), D0-san-tua))
    return dict(P=P, co=co_chan, G=G, G0=Z, g=g, cham=cham, h=h)


def _ha_hong(X, hp, Gh, ban, dung, R):
    """Hông cao quá tầm chân thì tự hạ xuống, êm theo thời gian, để bàn chân đang chạm đất không bị nhấc hụt."""
    ha = np.zeros(len(hp)); xuong = X.vai_tro['hong']
    for c in X.chi.values():
        if c.loai != 'chan' or c.goc != xuong: continue
        q = hp+nhan(Gh, X.D[c.tren]-X.hong0); d = q-ban[c.ten]['co']; m = .985*c.dai; n = (d[:, :2]**2).sum(1); cao = np.sqrt(np.maximum(m*m-n, (.25*m)**2)); ha = np.maximum(ha, np.maximum(d[:, 2]-cao, 0)*np.clip(ban[c.ten]['cham']*1.5, 0, 1))
    R.loi['ha_hong'] = ha.copy()
    if ha.max() > 1e-5: ha = np.maximum(ha, em_tran(ha, 3)); hp = hp.copy(); hp[:, 2] -= ha
    return hp


def em(x, k):
    """Làm êm theo thời gian, cửa sổ 2k+1 khung."""
    if k < 1 or len(x) < 2: return np.asarray(x, float)
    w = np.hanning(2*k+3)[1:-1]; w /= w.sum(); x = np.asarray(x, float); p = np.concatenate([np.repeat(x[:1], k, 0), x, np.repeat(x[-1:], k, 0)]); return np.apply_along_axis(lambda a: np.convolve(a, w, 'valid'), 0, p)
def em_tran(x, k):
    """Đường êm luôn nằm trên x."""
    p = np.pad(x, k, 'edge'); return em(np.lib.stride_tricks.sliding_window_view(p, 2*k+1).max(1), k)


def hai_doan(a, c, d1, d2, be, gon=.995):
    """Khớp giữa của hai đoạn d1, d2 nối a tới c, gập về phía be. Đích quá xa thì với hết tầm; trả về (khớp giữa, đầu cuối, phần hụt)."""
    v = c-a; d = np.linalg.norm(v, axis=-1); u = v/np.maximum(d, 1e-9)[..., None]; m = np.clip(d, abs(d1-d2)*1.02+1e-4, (d1+d2)*gon); x = (d1*d1-d2*d2+m*m)/(2*m); y = np.sqrt(np.maximum(d1*d1-x*x, 0))
    b = chuan(be-u*(be*u).sum(-1, keepdims=True)); return a+u*x[..., None]+b*y[..., None], a+u*m[..., None], d-m, b


def _tay(X, R, c, k, T, dich, ban, dung, K):
    t = c.ten[-1]; nguc = R.G[:, c.goc]; o = k('tay_'+t); khuyu, long_, gap = k('khuyu_'+t)[:, 0], k('long_'+t), k('gap_'+t)
    N = nguc @ X.he_nguc[None]                    # cột: trái, trước, lên của lồng ngực (con bốn chân thì "lên" là về phía đầu)
    w = np.stack([c.ben*o[:, 0], o[:, 1], o[:, 2]], 1); cao = o[:, 2]/np.maximum(np.linalg.norm(o, axis=1), 1e-6)
    if c.vai is not None:      # giơ tay cao thì xương vai nhấc theo, vai mới không gãy; đưa tay ra trước thì vai rướn theo
        nhun = k('vai')[:, 0 if t == 'T' else 1]; g = 30*nhun+22*muot((cao+.15)/1.1)*(1 if dung is None else dung); r = 14*muot(o[:, 1])*(1-abs(cao)*.5)*(1 if dung is None else dung)
        R.dat(c.vai, R.G[:, X.cha[c.vai]] @ quanh(X.he_nguc[:, 1], c.ben*np.radians(g)) @ quanh(X.he_nguc[:, 2], -c.ben*np.radians(r)))
    R.dat(c.tren, R.G[:, X.cha[c.tren]]); a = R.P[:, c.tren]; dai = c.dai
    # khuỷu: mặc định hơi ra sau, ra ngoài, xuống dưới; xoay quanh trục vai tới cổ tay theo kênh khuyu
    C = a+nhan(N, w)*dai*.995; ngon_h = None
    if dich is not None: p, m, ngon_h, *_ = dich; m = np.asarray(m, float)[:, None]; C = C*(1-m)+p*m
    be = nhan(N, np.broadcast_to(A((c.ben*.42, -.62, -.62)), (T, 3))); u = chuan(C-a); be = be-u*(be*u).sum(1, keepdims=True); be = nhan(quanh(u, -c.ben*np.radians(khuyu)), chuan(be))
    if ban is not None:      # chân trước: 0 = đứng trên bốn chân, 1 = làm tay
        q = 1-muot(dung); C2 = ban['co']; be2 = nhan(ban['G0'], np.broadcast_to(c.be, (T, 3))); C = C*(1-q[:, None])+C2*q[:, None]; be = chuan(be*(1-q[:, None])+be2*q[:, None])
    B, C, hut, be = hai_doan(a, C, c.d1, c.d2, be); R.loi['hut_'+c.ten] = hut
    ban_le = np.cross(C-a, be); G1 = khung(B-a, np.cross(ban_le, B-a)) @ c.F1.T; G2 = khung(C-B, np.cross(ban_le, C-B)) @ c.F2.T;      # tính theo trục bản lề nên tay, chân gập sát cũng không lật
    R.G[:, c.tren] = G1; R.dat(c.duoi, G2); R.P[:, c.duoi] = B
    # bàn tay: ngón nối theo cẳng tay (hoặc hướng cho sẵn), lòng quay theo long_, xoắn chia dần lên cẳng tay
    d = chuan(C-B); hg = k('huong_'+t); l = np.linalg.norm(hg, axis=1, keepdims=True); d = chuan(d*(1-np.clip(l, 0, 1))+nhan(N, hg*(c.ben, 1, 1))) if l.max() > 1e-3 else d; d = chuan(d if ngon_h is None else d*(1-.85*m)+ngon_h*.85*m); n = nhan(N, np.stack([c.ben*long_[:, 0], long_[:, 1], long_[:, 2]], 1)); g = np.radians(gap)
    n = n-d*(n*d).sum(1, keepdims=True); l = np.linalg.norm(n, axis=1, keepdims=True); phu = nhan(G2, np.broadcast_to(X.long0[t], (T, 3))); phu = phu-d*(phu*d).sum(1, keepdims=True); tin = muot(l/.35); n = chuan(chuan(phu)*(1-tin)+n/np.maximum(l, 1e-6)*tin)
    Fb = khung(d, n); F0 = khung(X.C[c.ban]-X.D[c.ban], X.long0[t]); Gb = Fb @ quanh(A((0, 0, 1.)), g[:, 0]) @ quanh(A((0, 1., 0)), c.ben*g[:, 1]) @ F0.T
    if ban is not None: Gb = tron_xoay(Gb, ban['G'], q)
    if c.xoan is not None: R.dat(c.xoan, _xoan(G2, Gb, C-B, .6)); R.dat(c.ban, Gb); R.P[:, c.ban] = C
    elif ban is None: G2 = _xoan(G2, Gb, C-B, .45); R.dat(c.duoi, G2); R.P[:, c.duoi] = B; R.dat(c.ban, Gb); R.P[:, c.ban] = C      # không có xương xoắn riêng: cẳng tay xoay theo một nửa, cổ tay khỏi thắt
    else: R.dat(c.ban, Gb); R.P[:, c.ban] = C
    if c.mui is not None: R.dat(c.mui, Gb if ban is None else tron_xoay(Gb, ban['G0'], q*(ban['g'] > 0)))
    _ngon(X, R, c, k('ngon_'+t), Gb, K, T)


def _xoan(G, Gb, truc, phan):
    """Phần xoắn quanh trục xương của bàn tay so với cẳng tay, lấy phan của nó."""
    d = chuan(truc); r = Gb @ T_(G); q = quat(r); g = 2*np.arctan2((q[..., 1:]*d).sum(-1), q[..., 0]); g = (g+math.pi) % (2*math.pi)-math.pi; return quanh(d, np.clip(g, -2.6, 2.6)*phan) @ G


def ngon_rieng(X, c, cuon):
    """Góc riêng từng đốt ngón (so với đốt trước) theo kênh cuộn, xoè: [[đốt gốc, đốt ngọn], ...] như c.ngon."""
    ra = []
    for j, ds in enumerate(c.ngon):      # [xương gốc, xương ngọn], ngón đầu tiên là ngón cái
        i = min(4, c.so_ngon[j]); cu = np.clip(cuon[:, i], -.5, 1.15)
        if not ds: ra.append([]); continue
        n = X.long0[c.ten[-1]]; truc = chuan(np.cross(X.C[ds[0]]-X.D[ds[0]], n)); xoe = cuon[:, 5]*c.lech_ngon[j]
        ra.append([quanh(truc, cu*1.25*(.62 if i == 0 else 1.)) if m else quanh(n, xoe) @ quanh(truc, cu*1.35*(.62 if i == 0 else 1.)) for m in range(len(ds))])
    return ra


def _ngon(X, R, c, cuon, Gb, K, T):
    for ds, L0 in zip(c.ngon, ngon_rieng(X, c, cuon)):
        Gp = Gb
        for b, l0 in zip(ds, L0):
            q = K.get('@'+X.ten[b]); Gp = Gp @ l0 if q is None else Gp @ l0 @ cnx(np.broadcast_to(q, (T, 3))); R.dat(b, Gp)


def huong_goi(mui, G, be, u):
    """Gối chĩa về đâu khi chưa xoay thêm: theo mũi bàn chân và hông. Chân duỗi song song với hướng đó (nằm ngửa, đá thẳng chân) thì theo mặt trước, rồi phía trên của hông, nên gối không lật."""
    vg = lambda q: q-u*(q*u).sum(-1, keepdims=True); truoc = nhan(G, np.broadcast_to(be, mui.shape)); a = vg(chuan(mui*.55+chuan(truoc*A((1, 1, .3)))*.45)); w = 1-muot(np.linalg.norm(a, axis=-1, keepdims=True)/.55)
    return chuan(a+vg(truoc+.35*nhan(G, np.broadcast_to(LEN, mui.shape)))*w)


def _chan(X, R, c, k, b):
    R.dat(c.tren, R.G[:, X.cha[c.tren]]); a = R.P[:, c.tren]; goi = np.radians(k('goi_'+c.ten[-1])[:, 0]); hg = R.G[:, X.vai_tro['hong']]; u = chuan(b['co']-a)
    be = huong_goi(nhan(b['G0'], np.broadcast_to(c.be, (R.T, 3))), hg, c.be, u); be = nhan(quanh(-u, c.ben*goi), be)
    B, C, hut, be = hai_doan(a, b['co'], c.d1, c.d2, be); R.loi['hut_'+c.ten] = hut
    ban_le = np.cross(C-a, be); R.G[:, c.tren] = khung(B-a, np.cross(ban_le, B-a)) @ c.F1.T; R.dat(c.duoi, khung(C-B, np.cross(ban_le, C-B)) @ c.F2.T); R.P[:, c.duoi] = B; R.dat(c.ban, b['G']); R.P[:, c.ban] = C
    if c.mui is not None: R.dat(c.mui, tron_xoay(b['G'], b['G0'], (b['g'] > 0)*1.))      # nhấc gót thì ngón chân vẫn áp đất


# ───────────────────────── đuôi, tai, tóc: lắc theo quán tính ─────────────────────────
def lo_xo_chuoi(X, R, ten, goc, huong, fps=24., cung=70., can=9., nang=0., dung=None, lech=None):
    """Chuỗi xương mềm kéo theo sau. goc, huong: chỗ và hướng quay thật của nhân vật ngoài đời để cảm được gió, đà.
    dung (T, m, 3, 3): dáng riêng của từng khúc (vẫy, cong) trước khi thêm quán tính.
    lech: góc lệch lớn nhất (radian) so với dáng nghỉ; vòi voi lộn nhào không văng xuyên qua mặt."""
    ds = X.chuoi[ten]; Z = quanh(LEN, huong); cha = X.cha[ds[0]]; n = len(ds); h = 1/fps/4
    Gc = Z @ R.G[:, cha]; g0 = goc+nhan(Z, R.diem(cha, X.D[ds[0]])); do = A([X.C[i]-X.D[i] for i in ds]); dai = np.linalg.norm(do, axis=1); goc_, van = None, np.zeros((n, 3)); ra = np.empty((R.T, n, 3))
    for t in range(R.T):
        muon = []; G = Gc[t]
        for j in range(n): G = G @ (dung[t, j] if dung is not None else np.eye(3)); muon.append(G @ do[j]/dai[j])
        muon = A(muon)
        if goc_ is None: q = g0[t]+np.cumsum(muon*dai[:, None], 0); goc_ = q; truoc = g0[t]
        for b in range(4):
            g = truoc+(g0[t]-truoc)*(b+1)/4; p = g; moi = []
            for j in range(n):
                dich = p+muon[j]*dai[j]; f = (dich-goc_[j])*cung-van[j]*can+A((0, 0, -nang)); vv = van[j]+f*h; q = goc_[j]+vv*h; d = chuan(q-p); ham = 1.
                if lech is not None and (c := float(d @ muon[j])) < math.cos(lech): v_ = d-c*muon[j]; d = muon[j]*math.cos(lech)+v_/max(float(np.linalg.norm(v_)), 1e-6)*math.sin(lech); ham = .2
                q = p+d*dai[j]; van[j] = (q-goc_[j])/h*ham; moi.append(q); p = q
            goc_ = A(moi)
        truoc = g0[t]; p = g0[t]
        for j in range(n): ra[t, j] = goc_[j]-p; p = goc_[j]
    Zi = T_(Z); G = R.G[:, cha]
    for j, i in enumerate(ds):
        d = nhan(Zi, chuan(ra[:, j])); goc_g = G @ dung[:, j] if dung is not None else G; Gj = huong_toi(nhan(goc_g, np.broadcast_to(do[j]/dai[j], (R.T, 3))), d) @ goc_g; R.dat(i, Gj); G = Gj


# ───────────────────────── trọng số da ─────────────────────────
def trong_so(kc, k, giu=4):
    """kc (V, B): khoảng cách từ đỉnh tới phần thịt của từng xương -> (chỉ số (V,4), trọng số (V,4))."""
    w = np.exp(-(kc-kc.min(1, keepdims=True))/k); i = np.argsort(-w, 1)[:, :giu]; w = np.take_along_axis(w, i, 1); w[w < .02] = 0
    if i.shape[1] < giu: i = np.pad(i, ((0, 0), (0, giu-i.shape[1]))); w = np.pad(w, ((0, 0), (0, giu-w.shape[1])))
    return i, w/w.sum(1, keepdims=True)


def bien_da(V, i, w, M):
    """Da theo xương, giống hệt phép tính của Blender và của ve.js. V (n,3), M (B,3,4) -> (n,3)."""
    m = (M[i]*w[..., None, None]).sum(1); return np.einsum('nij,nj->ni', m[:, :, :3], V)+m[:, :, 3]
