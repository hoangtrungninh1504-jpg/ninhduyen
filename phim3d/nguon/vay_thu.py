"""Váy của thú đứng hai chân: tám nan quanh hông, nan nào cũng nằm theo đùi nên váy rủ kín, không lật khi ngồi, đá, nhảy, lộn."""
from math import pi
import numpy as np

A = np.array
NAN = [0, 45, 90, 135, 180, -135, -90, -45]      # góc mỗi nan quanh hông, độ: 0 là phía trước, dương là bên trái (+x)


def buoc(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def chuan(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


SO_COT, SO_HANG = 88, 14      # mười một nếp, mỗi nếp tám cột: lưới may sẵn nên mặt váy không bao giờ có lỗ


class Khuon:
    """Khuôn váy may theo thân: tà xoè đều, chỗ bụng, mông, đùi to hơn tà thì vải phủ ra ngoài rồi buông thẳng xuống.
    Khoảng cách tới trục đo theo hypot(x, 1.1y); góc 0 là phía trước."""
    def __init__(s, B, z0, z1, lau):
        """lau: độ cao gấu áo; trên đó váy giấu dưới áo, dưới đó vải cách da chừng hai phân."""
        K = B.kt; bo = K['bo']; F = [B.than_[k] for k in ('than', 'chan')]; n, m, q = SO_COT, 25, np.linspace(.03, .42, 79); s.K, s.z0, s.z1 = K, z0, z1; s.z = np.linspace(z0, z1-.015, m); g = np.arange(n)*2*pi/n
        P = np.stack(np.broadcast_arrays(q*np.sin(g)[:, None, None], -q*np.cos(g)[:, None, None]/1.10, s.z[:, None]), -1).reshape(-1, 3); d = np.minimum(F[0](P), F[1](P)).reshape(n, m, -1); R = np.where((d < 0).any(2), q[len(q)-1-(d < 0)[:, :, ::-1].argmax(2)], 0)+.005
        da = R-.005; kin = buoc(lau-.030, lau+.006, s.z); t = np.clip((z0-s.z)/(z0-z1), 0, 1.1); s.nen = (.150*bo+.004)*(1-t)+.262*(.6+.4*bo)*t+.013; e = np.maximum(da+.026-s.nen, 0)*(s.z < lau); e = np.maximum.accumulate(e+.05*s.z, 1)-.05*s.z
        E = e
        for k in (1, 2, 3, 4, 5): E = np.maximum(E, (np.roll(e, k, 0)+np.roll(e, -k, 0))/2)      # nối các chỗ nhô thành mặt căng, không lõm vào giữa hai đùi
        for _ in range(6): E = (np.roll(E, 1, 0)+2*E+np.roll(E, -1, 0))/4
        for _ in range(2): E[:, 1:-1] = (E[:, :-2]+2*E[:, 1:-1]+E[:, 2:])/4
        E = np.maximum(E, e*.9); s.them = E*(1-kin)+(np.where(da > .04, da-.012, s.nen)-s.nen)*kin      # trên gấu áo: váy nép sát da, nằm gọn dưới áo

    def r(s, g, z):
        """Khoảng cách mặt ngoài của váy tới trục ở góc g, độ cao z, chưa kể nếp gấp."""
        x = np.asarray(g)/(2*pi)*SO_COT; i = np.floor(x).astype(int); t = x-i; y = np.clip((s.z0-z)/(s.z[0]-s.z[-1]), 0, 1)*(len(s.z)-1); j = np.minimum(y.astype(int), len(s.z)-2); u = y-j; E = s.them; a, b = i % SO_COT, (i+1) % SO_COT
        return np.interp(-np.asarray(z), -s.z, s.nen)+(E[a, j]*(1-u)+E[a, j+1]*u)*(1-t)+(E[b, j]*(1-u)+E[b, j+1]*u)*t

    def trong(s, p): return np.hypot(p[:, 0], p[:, 1]*1.10)-s.r(np.arctan2(p[:, 0], -p[:, 1]), p[:, 2])+.013      # âm: nằm dưới váy

    def luoi(s, vien=.022):
        """Mặt váy hai lớp kín: (đỉnh, tam giác, tam giác thuộc viền gấu)."""
        z = np.r_[np.linspace(s.z0, s.z1+vien, SO_HANG-1), s.z1+vien*.45, s.z1]; m, n = len(z), SO_COT; g = np.arange(n)*2*pi/n; P = []
        for lop in (0, 1):
            for j, h in enumerate(z): r = (s.r(g, np.full(n, h))-.013)*(1+.030*np.cos(11*g)*min(1, max(0, (s.z0-h)/(s.z0-s.z1))))+(.013 if not lop else 0)-(.003 if j in (0, m-1) and not lop else 0); P.append(np.stack([r*np.sin(g), -r*np.cos(g)/1.10, np.full(n, h)], 1))
        i = np.arange(n); k = (i+1) % n; T, vm = [], []
        for lop in (0, 1):
            for j in range(m-1):
                a, b, c, d = (lop*m+j)*n+i, (lop*m+j)*n+k, (lop*m+j+1)*n+k, (lop*m+j+1)*n+i; q = np.r_[np.stack([a, d, c], 1), np.stack([a, c, b], 1)]; T.append(q if not lop else q[:, ::-1]); vm.append(np.full(2*n, j >= m-3))
        for j, x in ((0, 0), (m-1, 1)): a, b, c, d = j*n+i, j*n+k, (m+j)*n+k, (m+j)*n+i; q = np.r_[np.stack([a, b, c], 1), np.stack([a, c, d], 1)]; T.append(q if not x else q[:, ::-1]); vm.append(np.full(2*n, bool(x)))
        return np.concatenate(P), np.concatenate(T), np.concatenate(vm)


TEN_DO = dict(ao_thun='áo thun', quan_dui='quần đùi', ao_quan='áo và quần', the_thao='đồ thể thao', yem='quần yếm', ba_ba='áo bà ba', khoac='áo khoác', vay='váy', giap='áo giáp')


def loi_nhac(ten, chon, thay):
    """Câu báo cho người dùng khi món đồ đã chọn không mặc được."""
    return f'{ten} chưa mặc {TEN_DO.get(chon, chon)} được vì vóc dáng này không hợp, '+('app cho mặc quần yếm cùng màu thay váy' if thay == 'yem' else 'app để con này không mặc đồ')+'. Hãy báo lại cho người dùng biết'


def them_khop(B, khuon):
    """Thêm tám khớp nan vào thân; thân to hơn tà thì khớp lùi ra theo để vải không lật vào bụng khi ngồi."""
    for i, a in enumerate(NAN): t = {0: 1., 45: .7}.get(abs(a), 0.); e = float(khuon.r(np.radians(a), B.kt['zh'])-np.interp(-B.kt['zh'], -khuon.z, khuon.nen)); B.noi(f'phu_vay_{i}', 'hong', (B.kt['xh']*np.sign(round(np.sin(np.radians(a)), 3)), -(.06+e)*t, B.kt['zh']+.035*t))      # nan phía trước gập ở mặt trước bụng: ngồi thì vải phủ lên đùi, không chui qua bụng


def chia(K, v):
    """Phần của từng nan (n, 8) cho các đỉnh váy; phần còn lại theo hông."""
    x, y, z = v.T; u = K['zh']-K['zg']; l = buoc(K['zh']+.70*u, K['zh']-.30*u, z+.15*np.clip(y, 0, .2)); g = np.degrees(np.arctan2(x, -y)) % 360/45; i0 = np.floor(g).astype(int) % 8; t = buoc(0, 1, g-np.floor(g))
    return l[:, None]*np.stack([(i0 == i)*(1-t)+((i0+1) % 8 == i)*t for i in range(8)], 1)


def _gap(a, b):
    """Phép xoay đưa a tới b: gập trước sau quanh trục ngang trước rồi mới lệch sang bên, để đùi co sát ngực vẫn không vặn."""
    g = np.arctan2(-b[..., 1], -b[..., 2]+1e-9)-np.arctan2(-a[1], -a[2]); g = g*buoc(.02, .35, np.hypot(b[..., 1], b[..., 2])); O, I = np.zeros(g.shape), np.ones(g.shape)
    M = np.stack([I, O, O, O, np.cos(g), np.sin(g), O, -np.sin(g), np.cos(g)], -1).reshape(g.shape+(3, 3)); c = np.einsum('...ij,j->...i', M, a); v = np.cross(c, b); k = (c*b).sum(-1)[..., None, None]
    X = np.stack([O, -v[..., 2], v[..., 1], v[..., 2], O, -v[..., 0], -v[..., 1], v[..., 0], O], -1).reshape(M.shape); return (np.eye(3)+X+X@X/np.maximum(1+k, .02))@M


def do_sau(khuon, v):
    """Số đo để vải sau tránh gót chân: mặt váy phía sau từ hông xuống gấu, tầm gót và mũi chân tính từ cổ chân. Đều là mét nên phóng theo con vật."""
    K = khuon.K; z = np.linspace(K['zh'], khuon.z1, 8); y = khuon.r(np.full(8, pi), z)/1.10; c = v[(v[:, 2] < K['zc']*.9) & (abs(v[:, 0]) < .3)]
    return {**{f'vay_sau_{i}': float(q) for i, q in enumerate(y)}, 'vay_gau': float(khuon.z1), 'got': float(c[:, 1].max()-.008), 'mui': float(c[:, 1].min()-.008)}


def _nga(h, b): c, s = np.cos(b), np.sin(b); return np.stack([h[..., 0], h[..., 1]*c-h[..., 2]*s, h[..., 1]*s+h[..., 2]*c], -1)      # hất ra sau b radian


def _nhuong(khop, do, G, P, Gc, ben, h, h0, cong=1.):
    """Góc hất ra sau để vải nằm ngoài bắp chân, gót, mũi chân đang co lên sau váy: (T,) radian. cong: mặt váy vòng ra trước chừng nào ở chỗ mép ngoài bàn chân."""
    hong = (A(khop['hang_T'], float)+A(khop['hang_P'], float))/2; co, goi = A(khop['co_chan_'+ben], float), A(khop['goi_'+ben], float); goc = (P['hang_T']+P['hang_P'])/2; day = .15*(hong[2]-goi[2]); zc = co[2]
    Q = [P['co_chan_'+ben]+np.einsum('...ij,j->...i', Gc, A(q)) for q in ((0, do['got'], 0), (0, do['got'], -.5*zc), (0, do['got']*.8, -zc), (0, 0, -zc), (0, do['mui']*.5, -zc), (0, do['mui'], -.9*zc), (0, do['mui'], -.4*zc))]+[P['co_chan_'+ben]*(1-k)+P['goi_'+ben]*k+np.einsum('...ij,j->...i', Gc, A((0, do['got']*.8, 0))) for k in (.25, .5)]
    Q.append(P['goi_'+ben]+np.einsum('...ij,j->...i', G, A((0, 2*day, 0)))); Q = np.einsum('...ji,q...j->q...i', G, np.stack(Q)-goc); ro = np.hypot(Q[..., 1], Q[..., 2]); goc_q = np.arctan2(Q[..., 1]+day, -Q[..., 2])
    z = np.linspace(hong[2], do['vay_gau'], 8)-hong[2]; y = cong*A([do[f'vay_sau_{i}'] for i in range(8)]); rv, gv = np.hypot(y, z), np.arctan2(y, -z); i = np.argsort(rv); dai = rv.max(); tien_ = np.arctan2(-h[..., 1], -h[..., 2]+1e-9)-np.arctan2(-h0[1], -h0[2])
    d = (goc_q-np.interp(ro, rv[i], gv[i])+tien_)*buoc(dai+.7*day, dai-.6*day, ro)*(goc_q > -.2)*(goc_q < 2.6); d = np.minimum(np.clip(d, 0, 1.9).max(0), np.maximum(1.15-gv[-1]+tien_, 0))      # gấu cao nhất là gần ngang hông, không lật ngược lên lưng
    if d.ndim and len(d) > 2: m = np.pad(d, 1, 'edge'); d = np.maximum(d, .25*m[:-2]+.5*d+.25*m[2:])      # vải nhô lên trước khi chân tới rồi rủ xuống, không giật
    return d


def xoay(khop, G, P, do=None, Gc=None):
    """khop: chỗ khớp lúc đứng; G: ma trận xoay hông (T, 3, 3); P: {khớp: (T, 3)} lúc diễn; do: số đo của do_sau, Gc: {bên: ma trận xoay cổ chân}. Trả về {nan: (T, 3, 3)}."""
    d, d0 = {}, {}
    for t in 'TP': d[t] = chuan(np.einsum('...ji,...j->...i', G, P['goi_'+t]-P['hang_'+t])); d0[t] = chuan(A(khop['goi_'+t], float)-A(khop['hang_'+t], float))
    goc = {t: np.arctan2(-d[t][..., 1], -d[t][..., 2]+1e-9) for t in 'TP'}; goc = {t: np.where(g < -2.2, g+2*pi, g) for t, g in goc.items()}; nang = np.minimum(goc['T'], goc['P'])      # góc đùi đưa ra trước
    ngang = np.arccos(np.clip((chuan(d['T']*A((1, 1, .25)))*chuan(d['P']*A((1, 1, .25)))).sum(-1), -1, 1)); chung = (buoc(.35, 1.1, ngang)*buoc(.5, 1.1, nang))[..., None]; hai = (buoc(.6, 1.2, nang)*buoc(2.3, 1.8, nang))[..., None]
    def bot(h, h0, k): o = np.arccos(np.clip((h*h0).sum(-1, keepdims=True), -.999, 1)); q = np.maximum(np.sin(o), 1e-3); return np.where(o < .02, h, chuan(np.sin((1-k)*o)/q*h+np.sin(k*o)/q*h0))      # hạ bớt về phía buông thẳng
    ra, sau = {}, {}
    for i, a in enumerate(NAN):
        if a in (0, 180):      # nan giữa theo chân đưa xa hơn về phía nó; hai đùi dạng ra thì vải chùng xuống giữa hai gối như tấm rèm
            s = 1 if a == 0 else -1; w = 1/(1+np.exp(np.clip(-4.5*s*(goc['T']-goc['P']), -30, 30)))[..., None]; h, h0 = chuan(w*d['T']+(1-w)*d['P']), chuan(d0['T']+d0['P']); h = bot(h, h0, np.maximum(chung*.55, (.42 if a == 0 else .38)*hai))
        else: t = 'T' if a > 0 else 'P'; h, h0 = d[t], d0[t]; h = bot(h, h0, .22*hai) if abs(a) == 135 else h
        if abs(a) >= 135 and do and 'got' in do:      # chân co ra sau: vải sau hất lên theo gót chứ không để bàn chân chọc qua
            lui = np.arctan2(h[..., 1], -h[..., 2]+1e-9)-np.arctan2(h0[1], -h0[2]); h = _nga(h, (np.minimum(.35*lui, .6)-lui)*(lui > 0)*buoc(2.6, 2.2, lui))      # đùi đưa ra sau thì vải chỉ theo một phần, đủ phủ chân chứ không tốc lên
            sau[i] = h, h0, np.maximum.reduce([_nhuong(khop, do, G, P, Gc[t], t, h, h0, 1. if a == 180 else .8) for t in ('TP' if a == 180 else 'T' if a > 0 else 'P')])*(1 if a == 180 else (1-.45*buoc(1.6, 2., goc['T' if a > 0 else 'P']))*buoc(2.9, 2.5, goc['T' if a > 0 else 'P'])*(1-buoc(1.6, 2., goc['T' if a > 0 else 'P'])*buoc(.2, .6, goc['T' if a > 0 else 'P']-goc['P' if a > 0 else 'T'])))      # chạy, một gối co sát ngực: vải bên đó đi theo đùi
            continue
        ra[f'phu_vay_{i}'] = G@_gap(h0, h)
    if sau:      # ba nan sau không chênh nhau quá, kẻo giữa lưng váy vếch thành khe chữ V
        goc_ = {i: np.arctan2(h[..., 1], -h[..., 2]+1e-9)-np.arctan2(h0[1], -h0[2])+b for i, (h, h0, b) in sau.items()}; g_ = NAN.index(180); mep = np.maximum.reduce([goc_[i] for i in sau if i != g_])
        tran = 1.45-.5*buoc(1.6, 2.1, nang)-np.arctan2(do['vay_sau_7'], (khop['hang_T'][2]+khop['hang_P'][2])/2-do['vay_gau'])      # hai nan chéo sau thấp hơn nan giữa, còn che bên đùi; đùi đưa lên bao nhiêu thì vải cạnh nó chỉ tách ra chừng trăm độ
        d2 = {i: b+(np.minimum(0, mep+.30-goc_[i])*buoc(1.6, 1.2, nang) if i == g_ else np.maximum(0, np.minimum(goc_[g_], mep+.30)-.45-goc_[i])*buoc(1.1, .5, goc['T' if NAN[i] > 0 else 'P'])+np.minimum(0, np.minimum(tran, 1.9+.6*buoc(2.05, 2.25, goc['T' if NAN[i] > 0 else 'P'])-goc['T' if NAN[i] > 0 else 'P'])-goc_[i])) for i, (h, h0, b) in sau.items()}
        for i, (h, h0, b) in sau.items(): ra[f'phu_vay_{i}'] = G@_gap(h0, _nga(h, d2[i]))
    return ra
