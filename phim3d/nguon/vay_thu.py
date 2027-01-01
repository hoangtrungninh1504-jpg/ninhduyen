"""Váy của thú đứng hai chân: tám nan quanh hông, nan nào cũng nằm theo đùi nên váy rủ kín, không lật khi ngồi, đá, nhảy, lộn."""
from math import pi
import numpy as np

A = np.array
NAN = [0, 45, 90, 135, 180, -135, -90, -45]      # góc mỗi nan quanh hông, độ: 0 là phía trước, dương là bên trái (+x)


def buoc(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def chuan(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def them_khop(B):
    """Thêm tám khớp nan vào thân."""
    for i, a in enumerate(NAN): t = {0: 1., 45: .7}.get(abs(a), 0.); B.noi(f'phu_vay_{i}', 'hong', (B.kt['xh']*np.sign(round(np.sin(np.radians(a)), 3)), -.085*t, B.kt['zh']+.035*t))      # nan phía trước gập ở mặt trước bụng: ngồi thì vải phủ lên đùi, không chui qua bụng


def chia(K, v):
    """Phần của từng nan (n, 8) cho các đỉnh váy; phần còn lại theo hông."""
    x, y, z = v.T; u = K['zh']-K['zg']; l = buoc(K['zh']+.70*u, K['zh']-.30*u, z+.15*np.clip(y, 0, .2)); g = np.degrees(np.arctan2(x, -y)) % 360/45; i0 = np.floor(g).astype(int) % 8; t = buoc(0, 1, g-np.floor(g))
    return l[:, None]*np.stack([(i0 == i)*(1-t)+((i0+1) % 8 == i)*t for i in range(8)], 1)


def _gap(a, b):
    """Phép xoay đưa a tới b: gập trước sau quanh trục ngang trước rồi mới lệch sang bên, để đùi co sát ngực vẫn không vặn."""
    g = np.arctan2(-b[..., 1], -b[..., 2]+1e-9)-np.arctan2(-a[1], -a[2]); g = g*buoc(.02, .35, np.hypot(b[..., 1], b[..., 2])); O, I = np.zeros(g.shape), np.ones(g.shape)
    M = np.stack([I, O, O, O, np.cos(g), np.sin(g), O, -np.sin(g), np.cos(g)], -1).reshape(g.shape+(3, 3)); c = np.einsum('...ij,j->...i', M, a); v = np.cross(c, b); k = (c*b).sum(-1)[..., None, None]
    X = np.stack([O, -v[..., 2], v[..., 1], v[..., 2], O, -v[..., 0], -v[..., 1], v[..., 0], O], -1).reshape(M.shape); return (np.eye(3)+X+X@X/np.maximum(1+k, .02))@M


def xoay(khop, G, P):
    """khop: chỗ khớp lúc đứng; G: ma trận xoay hông (T, 3, 3); P: {khớp: (T, 3)} lúc diễn. Trả về {nan: (T, 3, 3)}."""
    d, d0 = {}, {}
    for t in 'TP': d[t] = chuan(np.einsum('...ji,...j->...i', G, P['goi_'+t]-P['hang_'+t])); d0[t] = chuan(A(khop['goi_'+t], float)-A(khop['hang_'+t], float))
    goc = {t: np.arctan2(-d[t][..., 1], -d[t][..., 2]+1e-9) for t in 'TP'}; goc = {t: np.where(g < -2.2, g+2*pi, g) for t, g in goc.items()}; nang = np.minimum(goc['T'], goc['P'])      # góc đùi đưa ra trước
    ngang = np.arccos(np.clip((chuan(d['T']*A((1, 1, .25)))*chuan(d['P']*A((1, 1, .25)))).sum(-1), -1, 1)); chung = (buoc(.35, 1.1, ngang)*buoc(.5, 1.1, nang))[..., None]; hai = (buoc(.6, 1.2, nang)*buoc(2.3, 1.8, nang))[..., None]
    def bot(h, h0, k): o = np.arccos(np.clip((h*h0).sum(-1, keepdims=True), -.999, 1)); q = np.maximum(np.sin(o), 1e-3); return np.where(o < .02, h, chuan(np.sin((1-k)*o)/q*h+np.sin(k*o)/q*h0))      # hạ bớt về phía buông thẳng
    ra = {}
    for i, a in enumerate(NAN):
        if a in (0, 180):      # nan giữa theo chân đưa xa hơn về phía nó; hai đùi dạng ra thì vải chùng xuống giữa hai gối như tấm rèm
            s = 1 if a == 0 else -1; w = 1/(1+np.exp(np.clip(-4.5*s*(goc['T']-goc['P']), -30, 30)))[..., None]; h, h0 = chuan(w*d['T']+(1-w)*d['P']), chuan(d0['T']+d0['P']); h = bot(h, h0, np.maximum(chung*.55, (.42 if a == 0 else .38)*hai))
        else: t = 'T' if a > 0 else 'P'; h, h0 = d[t], d0[t]; h = bot(h, h0, .22*hai) if abs(a) == 135 else h
        ra[f'phu_vay_{i}'] = G@_gap(h0, h)
    return ra
