"""Dàn thú gốc + gầm xe bánh lớn.
dung_thu(ten, col) -> root của con thú (gắn được lên mọi xe qua điểm GHE)
dung_xe_thu(ten, col) -> root xe quái vật đã có thú ngồi sẵn
Điều khiển bằng custom property trên root, cùng tên với xe_song.py."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chung import *
from skimage.measure import marching_cubes
from scipy import sparse
from math import pi, sin, cos, radians as rad

A = np.array

# ---------- trường khoảng cách (SDF) ----------
def ell(p, c, r, rx=0., rz=0., ry=0.):
    q = p - A(c)
    if rz: q = np.stack([q[:, 0]*cos(rz)+q[:, 1]*sin(rz), -q[:, 0]*sin(rz)+q[:, 1]*cos(rz), q[:, 2]], 1)
    if rx: q = np.stack([q[:, 0], q[:, 1]*cos(rx)+q[:, 2]*sin(rx), -q[:, 1]*sin(rx)+q[:, 2]*cos(rx)], 1)
    if ry: q = np.stack([q[:, 0]*cos(ry)-q[:, 2]*sin(ry), q[:, 1], q[:, 0]*sin(ry)+q[:, 2]*cos(ry)], 1)
    r = A(r, float)
    k0 = np.linalg.norm(q/r, axis=1); k1 = np.linalg.norm(q/r**2, axis=1)
    return k0*(k0-1)/np.maximum(k1, 1e-6)

def cap(p, a, b, ra, rb):
    a, b = A(a, float), A(b, float); d = b-a
    t = np.clip((p-a)@d/(d@d), 0, 1)
    return np.linalg.norm(p-a-t[:, None]*d, axis=1) - (ra+(rb-ra)*t)

def smin(k, *ds):
    r = ds[0]
    for d in ds[1:]:
        h = np.clip(.5+.5*(d-r)/k, 0, 1)
        r = d*(1-h)+r*h-k*h*(1-h)
    return r

def doi(p):   # đối xứng trái phải: làm việc trên x >= 0
    q = p.copy(); q[:, 0] = abs(q[:, 0]); return q

def buoc(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def nhieu(p, s=1., hat=0):
    r = np.random.RandomState(hat); v = np.zeros(len(p))
    for i in range(7):
        d = r.normal(size=3)*s*(1+i*.45)
        v += np.sin(p@d+r.uniform(0, 6.3))/(1+i*.4)
    return v/3.2

def luoi(f, lo, hi, h, lan_muot=4):
    ax = [np.arange(l, u+h, h) for l, u in zip(lo, hi)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    V = np.concatenate([f(c) for c in np.array_split(g, max(1, len(g)//400000))])
    V = V.reshape([len(a) for a in ax])
    v, t, _, _ = marching_cubes(V, 0, gradient_direction='ascent')
    v = v*h+A(lo)
    vol = np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum()
    if vol < 0: t = t[:, ::-1]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    n = len(v)
    W = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); W = W+W.T
    dg = A(W.sum(1)).ravel(); W = sparse.diags(1/np.maximum(dg, 1))@W
    for i in range(lan_muot):
        v = v+.55*(W@v-v); v = v-.57*(W@v-v)
    return v, t

# ---------- khai báo nhân vật ----------
CAM, DEN, KEM = (1., .30, .015), (.022, .015, .02), (1., .84, .58)

def tron_mau(n, c): return np.tile(A(c, float), (n, 1))
def pha(a, b, t): return a*(1-t[:, None])+A(b)*t[:, None]

class Ho:
    ten, cm = 'Hổ Vằn Lửa', 'ho'
    mieng = dict(yt=-1.95, z=2.0, cong=.30, ban_le=-.62, tam=(0, -.9), ho=.05)
    mat = dict(c=(.44, -1.30, 2.66), r=.33, iris=(1., .62, .03), dong_tu=2.6, nghieng=.36)
    long, long_mau = .085, None
    rang = dict(n=17, cao=.13, nanh=.30)
    son, son2, mam = (.03, .028, .03), (.95, .25, .02), (.9, .3, .03)
    mui = ((0, -1.93, 2.40), (.2, .13, .13), (.42, .09, .07))
    def H(s, p0):
        p = doi(p0)
        tai = np.maximum(ell(p, (.72, -.42, 3.22), (.30, .15, .33), ry=.35), -ell(p, (.74, -.58, 3.25), (.19, .14, .22), ry=.35))
        return smin(.10, smin(.22,
            ell(p, (0, -.62, 2.5), (1.0, .95, .84)),
            ell(p, (.27, -1.52, 2.17), (.42, .42, .30)),
            ell(p, (0, -1.38, 1.82), (.50, .46, .26)),
            cap(p, (0, -1.0, 2.75), (0, -1.65, 2.42), .32, .2),
            ell(p, (.82, -.72, 2.12), (.36, .5, .46)),
            ell(p, (0, .75, 2.42), (.84, 1.35, .62)),
            ell(p, (.5, 1.25, 2.3), (.45, .6, .5))),
            cap(p, (.12, -1.54, 2.80), (.66, -1.24, 2.99), .10, .10), tai,
            cap(p, (0, 1.9, 2.5), (.0, 2.5, 3.0), .16, .13), cap(p, (0, 2.5, 3.0), (0, 2.45, 3.55), .13, .12))
    def mau(s, p):
        c = tron_mau(len(p), CAM); q = doi(p); w = nhieu(p, 1.6, 3)
        moc = np.minimum(ell(q, (.3, -1.62, 2.02), (.55, .55, .40)), ell(q, (.9, -.75, 1.9), (.3, .45, .4)))
        c = pha(c, KEM, buoc(.06, -.06, moc+.04*w))
        c = pha(c, KEM, buoc(.05, -.03, np.maximum(ell(q, (.5, -1.3, 2.98), (.3, .3, .13)), 0)))
        # vằn: cung quanh má, trán và lưng
        lung = np.sin(9.2*p[:, 1]+2.2*w+1.6*abs(p[:, 0]))
        ma = np.sin(15*(p[:, 2]-.35*q[:, 0])+2.*w)
        v = np.where(p[:, 1] > -.55, lung-.35-.25*(p[:, 2] < 2.1), np.where(q[:, 0] > .72, ma-.45, -1))
        tran = (p[:, 1] < -.4)*(p[:, 2] > 2.88)*(q[:, 0] < .60)
        v = np.where(tran > 0, np.sin(17*(p[:, 2]+.55*q[:, 0]))-.35-.4*(q[:, 0] > .45), v)
        v = np.where(p[:, 1] > 1.95, np.sin(16*(p[:, 1]+p[:, 2]))-.0, v)
        c = pha(c, DEN, buoc(-.08, .12, v)*(moc > .05))
        tai = ell(q, (.74, -.56, 3.25), (.21, .15, .24), ry=.35)
        c = pha(c, (.55, .28, .2), buoc(.03, -.03, tai))
        return pha(c, DEN, buoc(3.42, 3.50, p[:, 2])*(p[:, 1] > 1.5))
    def dai(s, p): return np.where((p[:, 1] < -1.45) & (p[:, 2] < 2.5), .022, .042)+.05*buoc(.70, 1.0, abs(p[:, 0]))*(p[:, 1] < -.3)*(p[:, 2] < 2.5)

class Soi:
    ten, cm = 'Sói Khói', 'soi'
    mieng = dict(yt=-2.35, z=2.05, cong=.17, ban_le=-.72, tam=(0, -1.0), ho=.05)
    mat = dict(c=(.44, -1.20, 2.74), r=.31, iris=(.35, 1., .55), dong_tu=1., nghieng=.46)
    long = .12
    rang = dict(n=17, cao=.12, nanh=.27)
    son, son2, mam = (.30, .035, .30), (.55, .55, .58), (.45, .9, .35)
    mui = ((0, -2.36, 2.42), (.17, .15, .13), (.02, .02, .022))
    def H(s, p0):
        p = doi(p0)
        tai = np.maximum(cap(p, (.55, -.42, 3.0), (.72, -.30, 3.78), .28, .03), -cap(p, (.56, -.66, 3.08), (.71, -.42, 3.66), .17, .02))
        bom = [cap(p, (.95*sin(a), -.15+.25*i % .3, 2.4+.72*cos(a)), (1.22*sin(a), .55+.1*i, 2.45+.98*cos(a)), .24, .04) for i, a in enumerate((.25, .8, 1.35, 1.9))]
        return smin(.09, smin(.2,
            ell(p, (0, -.55, 2.5), (.92, .9, .80)),
            cap(p, (0, -1.1, 2.33), (0, -2.12, 2.24), .46, .27),
            cap(p, (0, -1.0, 2.0), (0, -1.98, 1.93), .42, .22),
            cap(p, (0, -1.0, 2.8), (0, -1.9, 2.4), .28, .15),
            ell(p, (.75, -.6, 2.15), (.4, .5, .45)),
            ell(p, (0, .75, 2.42), (.78, 1.35, .60))),
            cap(p, (.11, -1.44, 2.84), (.66, -1.12, 3.02), .09, .09), tai, *bom,
            cap(p, (0, 1.8, 2.5), (0, 2.75, 2.95), .2, .30), cap(p, (0, 2.75, 2.95), (0, 3.2, 3.3), .30, .03))
    def mau(s, p):
        q = doi(p); w = nhieu(p, 2.5, 5)
        c = tron_mau(len(p), (.13, .12, .20)); c = pha(c, (.17, .16, .25), buoc(-.2, .7, w))
        sang = np.minimum(ell(q, (0, -1.7, 2.0), (.6, .95, .30)), ell(q, (.85, -.75, 2.0), (.35, .5, .5)))
        c = pha(c, (.78, .76, .72), buoc(.08, -.08, sang+.06*w))
        c = pha(c, (.78, .76, .72), buoc(.04, -.03, ell(q, (.45, -1.2, 3.12), (.26, .3, .10))))
        c = pha(c, (.32, .16, .17), buoc(.03, -.03, cap(q, (.56, -.64, 3.08), (.71, -.40, 3.66), .19, .03)))
        return pha(c, (.8, .78, .74), buoc(2.75, 3.0, p[:, 1]))
    def dai(s, p): return np.where(p[:, 1] < -1.4, .025, .055)+.05*(p[:, 1] > -.4)

class Te:
    ten, cm = 'Tê Đá Tảng', 'te'
    mieng = dict(yt=-2.15, z=1.92, cong=.20, ban_le=-.72, tam=(0, -.95), ho=.055)
    mat = dict(c=(.57, -1.18, 2.72), r=.29, iris=(1., .28, .05), dong_tu=1., nghieng=.42)
    long = 0
    rang = dict(n=9, cao=.17, nanh=.17, vuong=1)
    son, son2, mam = (.95, .62, .03), (.03, .03, .03), (.12, .12, .13)
    mui = None
    def H(s, p0):
        p = doi(p0)
        tai = np.maximum(ell(p, (.80, -.25, 3.28), (.19, .13, .36), ry=.45), -ell(p, (.82, -.38, 3.32), (.11, .11, .25), ry=.45))
        d = smin(.10, smin(.24,
            ell(p, (0, -.5, 2.5), (.98, .95, .82)),
            ell(p, (0, -1.55, 2.15), (.62, .62, .43)),
            ell(p, (0, -1.4, 1.80), (.56, .58, .28)),
            cap(p, (0, -1.0, 2.75), (0, -1.75, 2.48), .34, .24),
            ell(p, (0, .75, 2.45), (1.0, 1.4, .74))),
            cap(p, (.22, -1.45, 2.82), (.90, -1.02, 3.0), .11, .14), tai)
        d = np.maximum(d, -ell(p, (.27, -2.12, 2.24), (.10, .12, .07)))
        # nếp giáp
        for y in (-.02, .75, 1.45): d = np.maximum(d, .035-np.sqrt((p[:, 1]-y-.12*np.sin(2*p[:, 2]))**2+(d+.0)**2))
        return d
    def mau(s, p):
        c = tron_mau(len(p), (.36, .31, .50)); c = pha(c, (.62, .56, .72), buoc(2.05, 1.85, p[:, 2]))
        return pha(c, (.50, .33, .32), buoc(.05, -.02, ell(doi(p), (.82, -.36, 3.32), (.12, .12, .26), ry=.45)))
    def dai(s, p): return np.zeros(len(p))

class Sau:
    ten, cm = 'Sấu Đầm Lầy', 'sau'
    mieng = dict(yt=-2.95, z=2.10, cong=.085, ban_le=-.60, tam=(0, -1.25), ho=.045)
    mat = dict(c=(.42, -1.05, 3.00), r=.28, iris=(1., .85, .05), dong_tu=4.5, nghieng=.30)
    long = 0
    rang = dict(n=27, cao=.10, nanh=.19, ngoai=.03)
    son, son2, mam = (.42, .13, .035), (.12, .11, .10), (.75, .55, .12)
    mui = None
    def H(s, p0):
        p = doi(p0)
        d = smin(.10, smin(.2,
            ell(p, (0, -.45, 2.4), (.95, .95, .62)),
            cap(p, (.14, -1.1, 2.28), (.10, -2.60, 2.24), .46, .28),
            cap(p, (.12, -1.0, 1.96), (.10, -2.55, 1.98), .40, .23),
            ell(p, (.14, -2.62, 2.30), (.27, .27, .20)),
            ell(p, (0, .8, 2.38), (.88, 1.45, .56))),
            ell(p, (.42, -.95, 2.95), (.29, .33, .27)),
            cap(p, (.18, -1.30, 3.05), (.68, -1.0, 3.22), .07, .09),
            cap(p, (0, 1.9, 2.35), (0, 2.9, 2.75), .34, .16), cap(p, (0, 2.9, 2.75), (0, 3.3, 3.25), .16, .04))
        return np.maximum(d, -ell(p, (.13, -2.72, 2.50), (.055, .07, .07)))
    def mau(s, p):
        w = nhieu(p, 2.4, 2); c = tron_mau(len(p), (.11, .47, .05))
        c = pha(c, (.05, .30, .035), buoc(.35, .5, nhieu(p, 3., 9)))
        return pha(c, (.95, .85, .36), buoc(2.08, 1.95, p[:, 2]))
    def dai(s, p): return np.zeros(len(p))

THU = {k.cm: k for k in (Ho, Soi, Te, Sau)}

# ---------- khối cơ bản ----------
def noi(ds):
    """Gộp nhiều (đỉnh, mặt[, chỉ số vật liệu]) thành một."""
    V, F, M, n = [], [], [], 0
    for d in ds:
        v, f = d[0], d[1]; m = d[2] if len(d) > 2 else 0
        V.append(np.asarray(v, float)); F += [[i+n for i in q] for q in f]
        M += list(m) if hasattr(m, '__len__') else [m]*len(f); n += len(v)
    return np.concatenate(V), F, M

def tien(bd, n=64, truc='x', a0=0., a1=2*pi):
    """Khối tròn xoay: bd = [(bán kính, dọc trục)]."""
    kin = abs(a1-a0-2*pi) < 1e-6; k = n if kin else n+1
    an = a0+(a1-a0)*np.arange(k)/n; b = A(bd, float); m = len(b)
    r, t = b[:, 0][None], b[:, 1][None]; ca, sa = np.cos(an)[:, None], np.sin(an)[:, None]
    X = {'x': (t+0*ca, r*ca, r*sa), 'z': (r*ca, r*sa, t+0*ca), 'y': (r*sa, t+0*ca, r*ca)}[truc]
    v = np.stack([np.broadcast_to(q, (k, m)) for q in X], -1).reshape(-1, 3)
    f = [(i*m+j, i*m+j+1, ((i+1) % k)*m+j+1, ((i+1) % k)*m+j) for i in range(n) for j in range(m-1)]
    return v, f

def hop(c, s, vat=.0, xoay=None):
    x, y, z = A(s, float)/2; b = min(vat, x, y, z)
    if b <= 0: b = 1e-4
    v = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                v += [(sx*x, sy*(y-b), sz*(z-b)), (sx*(x-b), sy*y, sz*(z-b)), (sx*(x-b), sy*(y-b), sz*z)]
    v = A(v)
    from scipy.spatial import ConvexHull
    h = ConvexHull(v); f = []
    for t, eq in zip(h.simplices, h.equations):
        a, b_, c_ = v[t]
        f.append(t if np.cross(b_-a, c_-a)@eq[:3] > 0 else t[::-1])
    if xoay is not None: v = v@A(xoay).T
    return v+A(c), [list(q) for q in f]

def ong(diem, r, n=12, kin=False):
    """Ống tròn dọc theo các điểm (đã làm mượt Catmull-Rom)."""
    P = A(diem, float); Q = []
    m = len(P)
    if m > 2:
        for i in range(m-1):
            a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, m-1)]
            for t in np.linspace(0, 1, 8, endpoint=False):
                Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        Q.append(P[-1]); P = A(Q)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); V = []
    R = np.broadcast_to(r, len(P))
    for i in range(len(P)):
        u = u-T[i]*(u@T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u)
        for k in range(n):
            a = 2*pi*k/n; V.append(P[i]+R[i]*(cos(a)*u+sin(a)*w))
    F = [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(len(P)-1) for k in range(n)]
    e = (len(P)-1)*n
    return A(V), F+[list(range(n))[::-1], list(range(e, e+n))]

def lo_xo(c0, c1, R, r, vong):
    c0, c1 = A(c0, float), A(c1, float); d = c1-c0; L = np.linalg.norm(d); d /= L
    u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u)
    t = np.linspace(0, 1, int(vong*7)); a = t*vong*2*pi
    return ong(c0+d*L*t[:, None]+R*(np.cos(a)[:, None]*u+np.sin(a)[:, None]*w), r, 8)

def nhom(ten, ds, vl, col, cha, muot=True, **k):
    v, f, m = noi(ds); d = mesh(ten, v, f, vl, m, muot=muot)
    if muot:
        d.edges.foreach_set('use_edge_sharp', np.zeros(len(d.edges), bool))
        try: d.set_sharp_from_angle(angle=rad(38))
        except Exception: pass
    return vat_the(ten, d, col, cha, **k)

def rong(ten, col, cha=None, **k):
    o = vat_the(ten, None, col, cha, **k); o.empty_display_size = .3; return o

def lai_theo(o, duong_dan, i, bt, root, **bien):
    """Driver đơn giản: bt là biểu thức, bien = tên biến -> property trên root."""
    d = o.driver_add(duong_dan, i).driver if i is not None else o.driver_add(duong_dan).driver
    for k, p in bien.items():
        v = d.variables.new(); v.name = k; v.type = 'SINGLE_PROP'
        v.targets[0].id = root; v.targets[0].data_path = f'["{p}"]'
    d.expression = bt

THUOC_TINH = dict(quang_duong=(0, -1e5, 1e5), lai=(0, -.6, .6), nhun=(0, -.4, .6), nghieng=(0, -.5, .5), chui=(0, -.5, .5),
                  ham=(0, 0, 1), cuoi=(.5, -1, 1), tron=(0, 0, 1), nham_mat=(0, 0, 1), may=(-.6, -1, 1),
                  nhin_x=(0, -1, 1), nhin_z=(0, -1, 1), sang=(.5, 0, 1))
MAT_TT = ('ham', 'cuoi', 'tron', 'nham_mat', 'may', 'nhin_x', 'nhin_z', 'sang')

def them_tt(root, ds):
    for k in ds:
        g, a, b = THUOC_TINH[k]; root[k] = float(g)
        root.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b)

# ---------- vật liệu riêng ----------
def vl_mat(s):
    ten = 'Mat_'+s.cm
    m = bpy.data.materials.new(ten); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); xyz = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], xyz.inputs[0])
    def dai(k):
        c = n.new('ShaderNodeCombineXYZ'); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = k
        a_, b_ = (2, 0) if ngang else (0, 2); l.new(xyz.outputs[a_], q.inputs[0]); l.new(q.outputs[0], c.inputs[a_]); l.new(xyz.outputs[b_], c.inputs[b_])
        v = n.new('ShaderNodeVectorMath'); v.operation = 'LENGTH'; l.new(c.outputs[0], v.inputs[0]); return v.outputs['Value']
    r = s.mat['r']; iris = s.mat['iris']; k_tr, k_ng, ngang = s.mat.get('trong', 1.), s.mat.get('nguoi', 1.), s.mat.get('ngang')      # cỡ tròng, cỡ con ngươi, con ngươi nằm ngang
    def ramp(v, moc):
        mr = n.new('ShaderNodeMath'); mr.operation = 'DIVIDE'; mr.inputs[1].default_value = r; l.new(v, mr.inputs[0])
        cr = n.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
        while len(e) < len(moc): e.new(.5)
        for x, (t, c) in zip(e, moc): x.position = t; x.color = (*c, 1)
        l.new(mr.outputs[0], cr.inputs[0]); return cr.outputs[0]
    toi = tuple(.25*c for c in iris); trang = (.86, .85, .80)
    mau = ramp(dai(1), [(0, iris), (.30*k_tr, iris), (.47*k_tr, toi), (.50*k_tr, (.01, .01, .01)), (.555*k_tr, (.01, .01, .01)), (.58*k_tr, trang)])
    dt = ramp(dai(s.mat['dong_tu']), [(0, (0, 0, 0)), ((.215 if s.mat['dong_tu'] == 1 else .33)*k_ng, (0, 0, 0)), ((.25 if s.mat['dong_tu'] == 1 else .37)*k_ng, (1, 1, 1))])
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    l.new(mau, mx.inputs[6]); l.new(dt, mx.inputs[7]); l.new(mx.outputs[2], b.inputs['Base Color'])
    sang = ramp(dai(1), [(0, (1, 1, 1)), (.36*k_tr, (.8,)*3), (.47*k_tr, (0, 0, 0))])
    m2 = n.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1
    l.new(sang, m2.inputs[6]); l.new(mx.outputs[2], m2.inputs[7]); l.new(m2.outputs[2], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.; b.inputs['Roughness'].default_value = .08; b.inputs['Coat Weight'].default_value = 1
    return m

def vl_da(s):
    """Da mặt: màu theo đỉnh, da trơn thì thêm vảy / nếp nhăn."""
    ten = 'Da_'+s.cm
    m = vat_lieu(ten, nham=.75 if s.long else .5, thuoc_tinh='Mau', go=0 if getattr(s, 'kieu', s.cm) in ('sau',) else .5, ti_le_go=9)
    return m

# ---------- lông ----------
BO_LONG = False      # True: không sinh sợi lông (máy vẽ nhanh tự vẽ từ độ dài và hướng ghi trên da)

def ghi_long(m, v, t, dai, hat=1):
    """Ghi độ dài và hướng chải lông lên từng đỉnh của lưới da, cùng công thức với moc_long."""
    j = t.ravel(); N = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]).repeat(3, 0)
    N = np.stack([np.bincount(j, N[:, i], len(v)) for i in range(3)], 1); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    chai = np.stack([.25*np.sign(v[:, 0])+.5*nhieu(v, 6, hat+4), np.ones(len(v)), -.45+.5*nhieu(v, 6, hat+9)], 1)
    T = chai-N*np.einsum('ij,ij->i', chai, N)[:, None]; T /= np.maximum(np.linalg.norm(T, axis=1), .2)[:, None]
    m.attributes.new('dai_long', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(dai, 'f'))
    m.attributes.new('huong_long', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', T.astype('f').ravel())

def moc_long(ten, v, t, mau, chieu_dai, n, vl, col, cha, hat=1):
    r = np.random.RandomState(hat)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    N = np.cross(b-a, c-a); S = np.linalg.norm(N, axis=1); N /= np.maximum(S, 1e-9)[:, None]
    L = chieu_dai[t].mean(1); w = S*(L > .01)
    i = r.choice(len(t), n, p=w/w.sum()); u = r.rand(n, 2); f = u.sum(1) > 1; u[f] = 1-u[f]
    P = a[i]+u[:, :1]*(b-a)[i]+u[:, 1:]*(c-a)[i]; Nn = N[i]
    K = (mau[t[:, 0]]+mau[t[:, 1]]+mau[t[:, 2]])[i]/3
    L = L[i]*r.uniform(.65, 1.2, n)
    chai = np.stack([.25*np.sign(P[:, 0]), np.ones(n), np.full(n, -.45)], 1)+.14*r.normal(size=(n, 3))
    # búi lông: nghiêng theo nhiễu tần số thấp
    chai[:, 0] += .5*nhieu(P, 6, hat+4); chai[:, 2] += .5*nhieu(P, 6, hat+9)
    T = chai-Nn*np.einsum('ij,ij->i', chai, Nn)[:, None]; T /= np.maximum(np.linalg.norm(T, axis=1), .2)[:, None]
    s = np.linspace(0, 1, 4)[None, :, None]
    X = P[:, None]+L[:, None, None]*(Nn[:, None]*(s*.62-.22*s**2)+T[:, None]*(.25*s+.6*s**2))
    h = bpy.data.hair_curves.new(ten); h.add_curves([4]*n)
    h.position_data.foreach_set('vector', X.astype('f').ravel())
    ra = h.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.tile(A([.0042, .0036, .0025, .0006], 'f'), n))
    cc = h.attributes.new('Mau', 'FLOAT_COLOR', 'CURVE')
    K = np.clip(K[:, :3]*r.uniform(.93, 1.10, (n, 1)), 0, 1); cc.data.foreach_set('color', np.c_[K, np.ones(n)].astype('f').ravel())
    h.materials.append(vl)
    return vat_the(ten, h, col, cha)

# ---------- dựng thú ----------
def dung_thu(ten, col, mat_do=1.):
    """ten: tên trong THU, hoặc một đối tượng cùng giao diện (thú tự tạo, xem tu_tao_nv.py).
    s.kieu: rẽ nhánh theo con nào (mặc định = s.cm); s.xep_rang, s.cat_long, s.them: móc riêng của thú tự tạo."""
    s = THU[ten]() if isinstance(ten, str) else ten; ten = s.cm; kc = getattr(s, 'kieu', ten); m = s.mieng; e = s.mat
    c = bo_suu_tap('THU_'+ten, col); T = lambda x: f'{ten}_{x}'
    root = rong(T('THU'), c); root['ten_nhan_vat'] = s.ten; them_tt(root, MAT_TT)
    than = rong(T('dau'), c, root)
    mz = lambda p: m['z']+m['cong']*np.clip(p[:, 1]-m['yt'], 0, 3)**1.6
    tam_mat = A(e['c'])
    def H(p):
        d = s.H(p); return np.maximum(d, e['r']*1.10-np.linalg.norm(doi(p)-tam_mat, axis=1))
    bl = m['ban_le']; ho = m['ho']; W = m.get('rong')      # rong: nửa bề ngang miệng của thú tự tạo; thú có sẵn thì miệng cắt suốt chiều ngang
    def trong_x(p, z, ho_=0.): return -9. if W is None else (np.sqrt((p[:, 0]/W)**2+(np.minimum(z, 0)/.75)**2+1e-9)-1)*W+ho_
    def tren(p):
        h = s.H(p); z = p[:, 2]-mz(p); y = p[:, 1]
        cat = np.maximum(np.maximum(z-ho*buoc(bl, bl-.35, y), y-bl), trong_x(p, z))                    # phần dưới môi trên
        hoc = np.maximum(np.maximum.reduce([h+.13, abs(z)-.26, y-bl-.25]), trong_x(p, z, .05))             # khoang miệng
        return np.maximum(H(p), -np.minimum(cat, hoc))
    def duoi(p):
        h = s.H(p); z = p[:, 2]-mz(p); y = p[:, 1]
        hoc = np.maximum(np.maximum.reduce([h+.13, -(z+.24), y-bl+.12]), trong_x(p, z, .10))
        return np.maximum(np.maximum.reduce([h, z+ho*buoc(bl, bl-.35, y), y-bl+.02, -hoc]), trong_x(p, z, .012))
    def to(v):
        k = s.mau(v); h = s.H(v); z = abs(v[:, 2]-mz(v))
        trong = buoc(-.05, -.085, h)*(v[:, 1] < bl+.35)*(z < .5)
        k = pha(k, (.16, .018, .025), trong)
        # viền môi
        k = pha(k, (.05, .02, .02), buoc(.045, .015, abs(z-ho))*(v[:, 1] < bl-.05)*(1-trong)*.85*(1 if W is None else buoc(W+.04, W-.02, abs(v[:, 0]))))
        hm = np.linalg.norm(doi(v)-tam_mat, axis=1)
        k = pha(k, (.02, .015, .015), buoc(e['r']*1.22, e['r']*1.12, hm))
        return np.c_[k, np.ones(len(v))]
    B = lambda f, lo, hi: luoi(f, lo, hi, .032)
    v1, t1 = B(tren, *getattr(s, 'hop', ((-1.75, -3.15, 1.3), (1.75, 3.5, 4.0))))
    v2, t2 = B(duoi, (-1.4, -3.15, 1.3), (1.4, bl+.1, 3.3))
    da = vl_da(s)
    dau = vat_the(T('mat'), mesh(T('mat'), v1, t1, [da], mau=to(v1)), c, than)
    # khớp hàm
    kh = A((0, bl-.05, float(mz(A([[0, bl, 0.]]))[0])-.1)); ham = rong(T('ham'), c, than, vi_tri=kh)
    lai_theo(ham, 'rotation_euler', 0, f"a*{m.get('goc', .5)}", root, a='ham')
    hd = vat_the(T('ham_duoi'), mesh(T('ham_duoi'), v2, t2, [da], mau=to(v2)), c, ham, vi_tri=-kh)
    # biểu cảm: cười kéo khoé miệng, tròn miệng chụm lại
    for o in (dau, hd):
        vv = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', vv); vv = vv.reshape(-1, 3); bieu_cam(o, vv, s, mz, root)
    # răng
    R = s.rang; ngoai = R.get('ngoai', 0)
    ng = vat_lieu('Nga', (.90, .84, .68), .28, phu_bong=.4, lem=.18, ti_le_go=14); luoi_ = vat_lieu('Luoi', (.62, .10, .12), .32, go=.4, ti_le_go=30, phu_bong=.5)
    tam = A(m['tam']); rt, rd = [], []
    def vien(a, dz, ra=0.):
        k = np.linspace(.05, 2.6, 500); P = np.stack([tam[0]+k*sin(a), tam[1]-k*cos(a), 0*k], 1); P[:, 2] = mz(P)+dz
        h = s.H(P); j = np.where(h < -.075+ngoai+ra)[0]
        return P[j[-1]] if len(j) else None
    lim = pi/2+math.atan2(m['tam'][1]*-1+bl-.24, .85)   # răng chạy tới sát khoé miệng, chia đều theo chiều dài viền
    aa = np.linspace(-lim, lim, 500); aa = A([x for x in aa if vien(x, 0) is not None]); PP = A([vien(x, 0) for x in aa]).reshape(-1, 3)
    dd = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PP, axis=0), axis=1))]
    rieng = hasattr(s, 'xep_rang'); an = [] if rieng else np.interp(np.linspace(0, dd[-1], R['n']*2+1), dd, aa)
    P_ = [vien(x, 0) for x in an]
    rong_r = 0 if rieng else np.median(np.linalg.norm(np.diff(A(P_), axis=0), axis=1))
    for i, (a, p) in enumerate(zip(an, P_)):
        len_ = i % 2 == 0; h = R['cao']
        so = abs(i-R['n'])
        nanh = so in ((3, 4) if kc in ('ho', 'soi') else (2, 7, 8, 13) if kc == 'sau' else ())
        if nanh: h = R['nanh']
        if nanh and len_: p = vien(a, 0, .085)
        elif nanh: h = R["cao"]*1.25
        h *= .78+.22*cos(a) if kc != 'sau' else (.85+.12*(i % 3))
        g = tien_rang(h+.10, rong_r*(1.12 if R.get('vuong') else .98)*(1.12 if nanh else 1), R.get('vuong'))
        vv = g[0]; vv = vv@A([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])
        if len_: vv = vv*(1, 1, -1); rt.append((vv+p+A((0, 0, ho+.10)), [q[::-1] for q in g[1]]))
        else: rd.append((vv+p-A((0, 0, ho+.10)), g[1]))
    if rieng: rt, rd = s.xep_rang(vien, aa, dd)
    for o in [nhom(T(t_), q_, [ng], c, ch, vi_tri=vt) for t_, q_, ch, vt in (('rang_tren', rt, than, (0, 0, 0)), ('rang_duoi', rd, ham, -kh)) if q_]:
        vv = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', vv); bieu_cam(o, vv.reshape(-1, 3), s, mz, root)
    y0, y1 = m['yt']+min(.42, .55*(bl-m['yt'])), bl-.1; z0 = m['z']-.13
    L = ong([(0, y1, float(mz(A([[0, y1, 0.]]))[0])-.2), (0, (y0+y1)/2, z0+m['cong']*.35), (0, y0, z0)], np.interp(np.arange(17), [0, 11, 16], [.15, .15, .05]), 16)
    vat_the(T('luoi'), mesh(T('luoi'), (L[0]-A((0, 0, L[0][:, 2].mean())))*(1.6*m.get('luoi', 1.), 1, .55)+A((0, 0, L[0][:, 2].mean()-.03)), L[1], [luoi_]), c, ham, vi_tri=-kh)
    # mắt + mí
    vm = vl_mat(s); r = e['r']; bien = m
    n_ = vm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    d = n_.driver_add('default_value').driver; q = d.variables.new(); q.name = 'a'; q.targets[0].id = root; q.targets[0].data_path = '["sang"]'; d.expression = 'a*3'
    cau = [(r*sin(x), -r*cos(x)) for x in np.linspace(0, pi, 33)]
    cg = tien(cau, 64, 'y')
    k_mi = r*1.055
    mi = tien([(k_mi*sin(x), k_mi*cos(x)) for x in np.linspace(0, pi/2, 17)]+[(r*1.005*sin(x), r*1.005*cos(x)) for x in np.linspace(pi/2, .2, 12)], 48, 'z')
    mc = s.mau(A([[e['c'][0], e['c'][1]-.1, e['c'][2]+r+.10]]))[0]; vmi = vat_lieu('Mi_'+ten, tuple(getattr(s, 'mau_mi', None) or (np.clip(mc, 0, 1) if kc != 'ho' else CAM)), .6, go=.3, ti_le_go=20)
    for sg, tn in ((-1, 'P'), (1, 'T')):
        o = rong(T('hoc_mat_'+tn), c, than, vi_tri=(sg*e['c'][0], e['c'][1], e['c'][2]), xoay=(0, 0, sg*.16))
        nc = vat_the(T('mat_'+tn), mesh(T('mat_'+tn), *cg, [vm]), c, o)
        lai_theo(nc, 'rotation_euler', 2, f'{-sg*.16}+a*0.45', root, a='nhin_x'); lai_theo(nc, 'rotation_euler', 0, '-a*0.35', root, a='nhin_z')
        g = rong(T('goc_mi_'+tn), c, o); lai_theo(g, 'rotation_euler', 1, f'{-sg*e["nghieng"]*1.0}+a*{sg*.5}', root, a='may') if 'mo' not in e else lai_theo(g, 'rotation_euler', 1, f'({-sg*e["nghieng"]}+a*{sg*.5})*(1-b)', root, a='may', b='nham_mat')      # nhắm mắt thì hai mí khít nhau
        lm = vat_the(T('mi_tren_'+tn), mesh(T('mi_tren_'+tn), *mi, [vmi]), c, g); lai_theo(lm, 'rotation_euler', 0, '-0.52-b*0.26+a*(0.87+b*0.26)' if 'mo' not in e else f'{-e["mo"]:.3f}-b*0.26+a*({e["mo"]+.35:.3f}+b*0.26)', root, a='nham_mat', b='may')
        ld = vat_the(T('mi_duoi_'+tn), lm.data, c, o); ld.scale = (.995, .995, -.995); lai_theo(ld, 'rotation_euler', 0, '0.72-a*0.37', root, a='nham_mat')
    if s.mui:
        q, rr, cl = s.mui
        f = lambda p: smin(.05, ell(doi(p), (0, q[1], q[2]), rr), ell(doi(p), (rr[0]*.6, q[1]+.03, q[2]-.02), A(rr)*.7))
        g = lambda p: np.maximum(f(p), -ell(doi(p), (rr[0]*.5, q[1]-rr[1]*.85, q[2]-.03), (.045, .07, .035)))
        vv, tt = luoi(g, A(q)-.4, A(q)+.4, .014, 2); vat_the(T('mui'), mesh(T('mui'), vv, tt, [vat_lieu('Mui_'+ten, cl, .22, phu_bong=.8, go=.25, ti_le_go=60)]), c, than)
    if kc == 'te':
        sn = vat_lieu('Sung', (.30, .22, .15), .35, lem=.45, go=.5, ti_le_go=5, phu_bong=.3); vg = vat_lieu('VongVang', (.95, .58, .12), .22, 1., lem=.3)
        ds = [ong([(0, -1.85, 2.40), (0, -2.16, 2.78), (0, -2.22, 3.18), (0, -2.10, 3.62)], np.interp(np.arange(25), [0, 3, 24], [.27, .24, .008]), 24),
              ong([(0, -1.42, 2.80), (0, -1.55, 3.02), (0, -1.55, 3.30)], np.interp(np.arange(17), [0, 16], [.17, .008]), 20)]
        nhom(T('sung'), ds, [sn], c, than)
        nhom(T('vong_sung'), [ong([(0, -2.02, 2.60), (0, -2.09, 2.68)], .245, 24), ong([(0, -2.10, 2.72), (0, -2.14, 2.78)], .228, 24)], [vg], c, than)
        dt = [tien([(0, .05), (.03, .045), (.05, .02), (.055, -.02)], 14, 'z')]
        ds = []
        for y in (-.15, .6, 1.3):
            for a in np.linspace(-1.1, 1.1, 9): ds.append((y, a))
        gan_len(T('dinh_tan'), ds, dt[0], s, vat_lieu('ThepSang', (.62, .62, .65), .28, 1., lem=.3), c, than)
    if kc == 'sau':
        gai = vat_lieu('Gai', (.05, .11, .035), .45, go=.4, ti_le_go=12); ds = []
        for x in (-.36, 0, .36):
            for y in np.arange(-.35, 2.95 if x == 0 else 2.0, .30):
                P = np.stack([np.full(300, x), np.full(300, y+.12*(x != 0)), np.linspace(4, 1.8, 300)], 1); j = np.where(s.H(P) < 0)[0]
                if len(j):
                    k = 1.15 if x == 0 else .8; g = hinh_non(.13*k, .30*k); vv = g[0]*(.55, 1.25, 1); vv[:, 1] += .5*np.clip(vv[:, 2], 0, 1)
                    ds.append((vv+P[j[0]]-A((0, 0, .05)), g[1]))
        nhom(T('gai'), ds, [gai], c, than)
    # lông
    if s.long:
        vl = vat_lieu('Long_'+ten, nham=.55, thuoc_tinh='Mau')
        b = vl.node_tree.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .25
        for tn, v, t, cha, vt, n in (('long_dau', v1, t1, than, (0, 0, 0), 150000), ('long_ham', v2, t2, ham, -kh, 22000)):
            k = to(v); dl = s.dai(v)
            dl = np.where(s.H(v) < -.05, 0, dl)*buoc(.0, .03, abs(abs(v[:, 2]-mz(v))-ho)+.6*(v[:, 1] > bl)+(0 if W is None else .6*(abs(v[:, 0]) > W+.02)))
            hm = np.linalg.norm(doi(v)-tam_mat, axis=1); dl = np.where(hm < e['r']*1.16, 0, dl*(.45+.55*buoc(e['r']*1.16, e['r']*1.5, hm)))
            if s.mui: dl = np.where(ell(v, s.mui[0], A(s.mui[1])*1.35) < 0, 0, dl)
            if hasattr(s, 'cat_long'): dl = dl*s.cat_long(v)
            ghi_long((dau if tn == 'long_dau' else hd).data, v, t, dl)
            if not BO_LONG: o = moc_long(T(tn), v, t, k, dl, int(n*mat_do), vl, c, cha); o.location = vt
    # ria
    if kc == 'ho':
        ds = []; rr = np.random.RandomState(1)
        for sg in (-1, 1):
            for i in range(5):
                a = A((sg*.52, -1.68+.04*i, 2.26-.055*i)); b = a+A((sg*(.55+.1*rr.rand()), .12, .16-.09*i)); ds.append(ong([a, (a+b)/2+A((0, -.03, .05)), b], np.interp(np.arange(17), [0, 16], [.009, .002]), 6))
        nhom(T('ria'), ds, [vat_lieu('Ria', (.9, .88, .82), .4)], c, than)
    if hasattr(s, 'them'): s.them(c, root, than, ham, kh, mz)
    return root

def bieu_cam(o, v, s, mz, root):
    """Shape key 'cuoi' và 'tron': cùng một phép biến dạng cho da, răng nên không lệch nhau."""
    m = s.mieng; o.shape_key_add(name='Goc'); y = v[:, 1]; z = v[:, 2]-mz(v)
    g = np.exp(-(z/.32)**2)*(y < m['ban_le']+.25)
    ben = buoc(.15, .62, abs(v[:, 0]))*buoc(m['ban_le']+.25, m['ban_le']-.25, y)
    cu = v.copy(); cu[:, 2] += g*(.13*ben-.02); cu[:, 0] += np.sign(v[:, 0])*g*ben*.06
    tr = v.copy(); tr[:, 0] *= 1-.26*g*buoc(m['ban_le']+.2, m['ban_le']-.5, y); tr[:, 1] -= .10*g*buoc(m['ban_le']+.2, m['yt'], y)
    for t, d in (('cuoi', cu), ('tron', tr)):
        k = o.shape_key_add(name=t); k.data.foreach_set('co', d.ravel()); k.slider_min = -1
        w = k.driver_add('value').driver; q = w.variables.new(); q.name = 'a'; q.targets[0].id = root; q.targets[0].data_path = f'["{t}"]'; w.expression = 'a*1.0'

def tien_rang(h, w, vuong=None):
    if vuong: return hop((0, 0, h/2), (w, w*.6, h), w*.22)
    bd = [(w*.42, 0), (w*.5, h*.25), (w*.42, h*.5), (w*.25, h*.78), (w*.09, h*.96), (0, h)]
    v, f = tien(bd, 14, 'z'); return v*(1, .7, 1), f

def hinh_non(r, h): return tien([(r, 0), (r*.62, h*.35), (r*.25, h*.8), (0, h)], 10, 'z')

def gan_len(ten, ds, g, s, vl, c, cha):
    out = []
    for y, a in ds:
        k = np.linspace(2, .2, 600); P = np.stack([k*sin(a), 0*k+y, 2.4+k*cos(a)], 1); j = np.where(s.H(P) < 0)[0]
        if not len(j): continue
        d = A((sin(a), 0, cos(a))); R = np.stack([(cos(a), 0, -sin(a)), (0, 1, 0), d], 1); out.append((g[0]@R.T+P[j[0]], g[1]))
    nhom(ten, out, [vl], c, cha)

# ---------- gầm xe bánh lớn ----------
RB, VET, TRUC = .86, 1.30, 1.42   # bán kính bánh, nửa vệt bánh, nửa cơ sở

def lop_xe(R=RB, W=.74, rm=.47, gai=22):
    w = W/2
    lop = tien([(rm, -w*.80), (rm+.05, -w*.93), (R*.80, -w), (R*.93, -w*.93), (R*.965, -w*.75), (R*.97, 0), (R*.965, w*.75), (R*.93, w*.93), (R*.80, w), (rm+.05, w*.93), (rm, w*.80)], 72)
    ds = [(*lop, 0)]
    for i in range(gai):
        for sg in (-1, 1):
            a = 2*pi*(i+.5*(sg > 0))/gai; Rx = A([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])
            Rz = A([[cos(.42*sg), -sin(.42*sg), 0], [sin(.42*sg), cos(.42*sg), 0], [0, 0, 1]])
            g = hop((0, 0, 0), (w*.92, .115, .085), .022, Rz); ds.append(((g[0]+A((sg*w*.46, 0, R*.975)))@Rx.T, g[1], 0))
            g = hop((sg*w*.95, 0, R*.875), (.07, .10, .17), .02); ds.append((g[0]@Rx.T, g[1], 0))
    ds.append((*tien([(rm+.035, w*.90), (rm+.04, w*.97), (rm-.01, w*.99), (rm-.03, w*.86), (rm-.05, w*.35), (rm-.12, w*.22), (.17, w*.40), (.17, w*.72), (.13, w*.80), (0, w*.80)], 64), 1))
    ds.append((*tien([(rm+.02, -w*.9), (rm-.03, -w*.86), (rm-.05, w*.35)], 48), 1))
    for i in range(8):
        a = 2*pi*i/8; Rx = A([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])
        g = hop((w*.50, 0, .29), (.10, .11, .26), .025); ds.append((g[0]@Rx.T, g[1], 1))
        g = tien([(.026, w*.72), (.026, w*.86), (.018, w*.89), (0, w*.89)], 6); ds.append((g[0]@Rx.T*1+A((0, .105*cos(a), .105*sin(a))), g[1], 2))
    for i in range(24):
        a = 2*pi*i/24; g = tien([(.013, w*.95), (.013, w*1.02), (0, w*1.02)], 6); ds.append((g[0]+A((0, (rm+.0)*cos(a), (rm+.0)*sin(a))), g[1], 2))
    return ds

def hai_mau(s, b):
    k = buoc(-.05, .05, b)[:, None]; return np.c_[A([s.son])*(1-k)+A([s.son2])*k, np.ones(len(b))]

def dung_gam(s, col):
    t = s.cm; kx = getattr(s, 'kieu_xe', t); T = lambda x: f'{t}_{x}'; c = bo_suu_tap('XE_'+t, col)
    root = rong(T('XE'), c); root.empty_display_size = 1.5; them_tt(root, THUOC_TINH)
    than = rong(T('than'), c, root)
    lai_theo(than, 'location', 2, 'a*1.0', root, a='nhun'); lai_theo(than, 'rotation_euler', 1, 'a*1.0', root, a='nghieng'); lai_theo(than, 'rotation_euler', 0, 'a*1.0', root, a='chui')
    cs = vat_lieu('CaoSu', (.022, .021, .021), .82, lem=.4, go=.35, ti_le_go=11); mam = vat_lieu('Mam_'+t, s.mam, .3, .55, lem=.4, phu_bong=.6)
    thep = vat_lieu('ThepSang', (.62, .62, .65), .28, 1., lem=.3); toi = vat_lieu('ThepToi', (.085, .085, .095), .45, .85, lem=.5, go=.2)
    son = vat_lieu('Son_'+t, s.son, .32, .1, lem=.3, phu_bong=.9, ti_le_go=5); s2 = vat_lieu('Son2_'+t, s.son2, .32, .1, lem=.25, phu_bong=.9, ti_le_go=5)
    soc = vat_lieu('Soc', nham=.32, kim_loai=.1, lem=.25, phu_bong=.9, ti_le_go=5, thuoc_tinh='Mau')
    v, f, mi = noi(lop_xe()); lop = mesh(T('banh'), v, f, [cs, mam, thep], mi); lop.set_sharp_from_angle(angle=rad(35))
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        n = ('tP', 'tT', 'sP', 'sT')[i]
        tr = rong(T('truc_'+n), c, root, vi_tri=(x*VET, y*TRUC, RB))
        if y < 0: lai_theo(tr, 'rotation_euler', 2, 'a*1.0', root, a='lai')
        q = rong(T('quay_'+n), c, tr); lai_theo(q, 'rotation_euler', 0, f'a/{RB}', root, a='quang_duong')
        vat_the(T('banh_'+n), lop, c, q, xoay=(0, 0, 0 if x > 0 else pi))
        # chắn bùn ôm bánh, sọc riêng từng nhân vật; đi theo thân
        n1 = 180; bd = [(RB*1.17-.07, -.46), (RB*1.17-.02, -.475), (RB*1.17+.02, -.43), (RB*1.17+.05, -.30), (RB*1.17+.06, 0), (RB*1.17+.05, .30), (RB*1.17+.02, .43), (RB*1.17-.02, .475), (RB*1.17-.07, .46), (RB*1.17-.03, .42), (RB*1.17+.01, 0), (RB*1.17-.03, -.42), (RB*1.17-.07, -.46)]
        bd = A(bd); ds_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(bd, axis=0), axis=1))]; u_ = np.interp(np.linspace(0, ds_[-1], 130), ds_, range(len(bd))); bd = np.stack([np.interp(u_, range(len(bd)), bd[:, q_]) for q_ in (0, 1)], 1)
        vv, ff = tien(bd, n1, a0=.12, a1=pi-.05)
        k_ = np.repeat(np.arange(n1+1), len(bd)); w = np.tile(bd[:, 1], n1+1)/.45; g_ = k_/n1*pi*2
        b = {'ho': .62*(-w*x*.75+.45)-abs(np.sin(g_*2.6+.5*w*x+.25*np.sin(5*w))), 'soi': (.42-abs(w))*3, 'te': np.sin(g_*4+w*2.2), 'sau': (abs(w)-.72)*3}[kx]
        vat_the(T('chan_bun_'+n), mesh(T('chan_bun_'+n), vv, ff, [soc], mau=hai_mau(s, b)), c, than, vi_tri=(x*VET, y*TRUC, RB+.10))
        if kx == 'sau':
            nhom(T('gai_cb_'+n), [((g := hinh_non(.055, .16))[0]@A([[1, 0, 0], [0, cos(b), -sin(b)], [0, sin(b), cos(b)]]).T+A((0, -(RB*1.23)*sin(b), RB*1.23*cos(b))), g[1]) for b in np.linspace(-1.2, 1.2, 7)], [thep], c, than, vi_tri=(x*VET, y*TRUC, RB+.10))
    # khung + treo
    L = []
    for x in (-1, 1):
        L += [ong([(x*.42, -1.95, 1.02), (x*.50, -1.2, 1.12), (x*.50, 1.2, 1.12), (x*.42, 1.95, 1.05)], .075),
              ong([(x*.46, -1.55, 1.5), (x*.62, -.9, 1.62), (x*.62, .9, 1.65), (x*.5, 1.95, 1.7)], .055)]
        for y in (-1.55, -.6, .3, 1.1, 1.85): L.append(ong([(x*.48, y, 1.1), (x*.56, y+.1, 1.62)], .04))
        L += [ong([(x*.48, -.5, 1.12), (x*.60, .25, 1.63)], .032), ong([(x*.60, .3, 1.63), (x*.48, 1.1, 1.12)], .032)]
        for y in (-TRUC, TRUC):
            L += [ong([(x*.42, y-.32, 1.0), (x*1.0, y, .80)], .042), ong([(x*.42, y+.32, 1.0), (x*1.0, y, .80)], .042), ong([(x*.45, y-.25, 1.3), (x*1.0, y, 1.0)], .035), ong([(x*.45, y+.25, 1.3), (x*1.0, y, 1.0)], .035)]
            for zz in (1.72,): L.append(ong([(x*.55, y, zz), (x*1.0, y, RB*2.24)], .04))
    for y in (-1.9, -.6, .4, 1.2, 1.95): L.append(ong([(-.48, y, 1.08), (.48, y, 1.08)], .05))
    nhom(T('khung'), L, [toi], c, than)
    ds = []; dx = []
    for x in (-1, 1):
        for y in (-TRUC, TRUC):
            a, b = (x*.88, y-.17*np.sign(y), .92), (x*.60, y-.17*np.sign(y), 1.66); ds.append((*lo_xo(a, b, .115, .025, 7), 0)); dx.append((*ong([a, b], .045), 0))
            dx.append((*ong([A(a)+(A(b)-A(a))*.45, b], .068), 0))
    nhom(T('lo_xo'), ds, [vat_lieu('LoXo_'+t, s.mam if kx != 'te' else s.son, .3, .4, phu_bong=.6)], c, than); nhom(T('giam_xoc'), dx, [thep], c, than)
    nhom(T('cau_xe'), [ong([(-VET+.1, y, RB), (VET-.1, y, RB)], .085) for y in (-TRUC, TRUC)]+[(*[q for q in ((lambda g: (g[0]*(1, 1, 1)+A((0, y, RB)), g[1]))(tien([(0, -.24), (.14, -.2), (.23, 0), (.14, .2), (0, .24)], 24)))],) for y in (-TRUC, TRUC)], [toi], c, root)
    # động cơ: khối máy + cổ xả
    D = [(*hop((0, .3, 1.35), (.72, 1.3, .48), .06), 0)]
    for x in (-1, 1):
        D.append((*hop((x*.42, .3, 1.52), (.26, 1.2, .20), .05, None), 1))
        for i in range(4): D.append((*ong([(x*.50, -.1+i*.27, 1.45), (x*.78, -.05+i*.27, 1.38), (x*.80, .25+i*.2, 1.2), (x*.78, 1.25, 1.18)], .05), 2))
    nhom(T('dong_co'), D, [toi, son, thep], c, than)
    # phần đầu và ống xả khác nhau cho từng con
    F, G = [], []
    if kx in ('ho', 'soi'):
        k = 1 if kx == 'ho' else .9
        F += [ong([(-.72, -2.05, 1.18), (-.60, -2.32, 1.30), (0, -2.40, 1.32), (.60, -2.32, 1.30), (.72, -2.05, 1.18)], .06), ong([(-.72, -2.05, 1.05), (-.62, -2.30, .86), (0, -2.38, .82), (.62, -2.30, .86), (.72, -2.05, 1.05)], .06)]
        F += [ong([(x, -2.37+.1*abs(x), .84), (x, -2.39+.1*abs(x), 1.30)], .032) for x in np.linspace(-.5, .5, 7)]
        F += [ong([(x*.45, -1.8, 1.05), (x*.55, -2.25, 1.08)], .05) for x in (-1, 1)]
    if kx == 'ho':
        for x in (-.45, -.15, .15, .45): G.append((*ong([(x, -2.35, .84), (x, -2.62, .74), (x, -2.70, .52), (x, -2.52, .34)], np.interp(np.arange(25), [0, 8, 24], [.06, .075, .004]), 12), 0))
    if kx == 'soi':
        G.append((*hop((0, -2.36, 1.50), (1.20, .12, .19), .04), 1))
        for x in np.linspace(-.45, .45, 4): G.append((*tuple((lambda g: (g[0]+A((x, -2.42, 1.50)), g[1]))(tien([(0, -.05), (.05, -.045), (.075, -.02), (.08, .03)], 20, 'y'))), 2))
    if kx == 'te':
        n = 90; W_ = np.linspace(-1.02, 1.02, n); Z = np.linspace(.42, 1.34, 45)
        V_ = A([(x, -2.45-.16*((z-.88)/.46)**2+.16*x*x, z) for x in W_ for z in Z]); V2 = V_+A((0, .06, 0)); m_ = len(V_); q = 45
        fa = [(i*q+j, (i+1)*q+j, (i+1)*q+j+1, i*q+j+1) for i in range(n-1) for j in range(q-1)]; fb = [[k+m_ for k in f_[::-1]] for f_ in fa]
        vien = [i*q for i in range(n)]+[(n-1)*q+j for j in range(1, q)]+[i*q+q-1 for i in range(n-2, -1, -1)]+[j for j in range(q-2, 0, -1)]
        fc = [(b, a, a+m_, b+m_) for a, b in zip(vien, vien[1:]+vien[:1])]
        vat_the(T('luoi_ui'), mesh(T('luoi_ui'), np.r_[V_, V2], fa+fb+fc, [soc], mau=hai_mau(s, np.sin((np.r_[V_, V2][:, 0]*sin(.9)+np.r_[V_, V2][:, 2]*cos(.9))*13))), c, than)
        G.append((*hop((0, -2.58, .42), (2.1, .09, .12), .02), 0))
        for x in np.linspace(-.9, .9, 7): G.append((*hop((x, -2.66, .36), (.13, .22, .09), .03), 0))
        F += [ong([(x*.45, -1.8, z), (x*.6, -2.38, z+.0)], .055) for x in (-1, 1) for z in (.75, 1.1)]
    if kx == 'sau':
        G.append((*ong([(-.52, -2.32, 1.0), (.52, -2.32, 1.0)], .15), 2)); G.append((*lo_xo((-.44, -2.32, 1.0), (.44, -2.32, 1.0), .165, .024, 17), 0))
        for x in (-.55, .55): G.append((*tien([(0, x-.05), (.26, x-.05), (.27, x), (.26, x+.05), (0, x+.05)], 28), 1)); G[-1] = (G[-1][0]+A((0, -2.32, 1.0)), *G[-1][1:])
        G.append((*ong([(0, -2.48, .98), (0, -2.62, .82), (.0, -2.62, .62)], .022), 0)); G.append((*ong([(0, -2.62, .64), (.10, -2.66, .50), (0, -2.68, .38), (-.11, -2.66, .46), (-.10, -2.65, .54)], np.interp(np.arange(33), [0, 32], [.045, .02])), 0))
        F += [ong([(x*.45, -1.8, 1.05), (x*.62, -2.32, 1.0)], .06) for x in (-1, 1)]; F += [ong([(-.75, -2.05, 1.25), (-.62, -2.30, 1.36), (.62, -2.30, 1.36), (.75, -2.05, 1.25)], .05)]
    if F: nhom(T('can_truoc'), F, [thep], c, than)
    if G: nhom(T('do_dau'), G, [thep, son, vat_lieu('Den_'+t, (1, .95, .8), .2, phat_sang=4, mau_sang=(1, .85, .55)) if kx == 'soi' else toi, s2], c, than)
    X = []
    for x in (-1, 1):
        if kx == 'ho':
            for i in range(3): X.append(ong([(x*.75, 1.1, 1.25), (x*1.0, 1.35+.2*i, 1.5), (x*(1.02+.02*i), 1.5+.26*i, 2.2), (x*(1.08+.04*i), 1.65+.28*i, 2.85+.16*i)], np.interp(np.arange(25), [0, 22, 24], [.07, .07, .092])))
        elif kx == 'te': X.append(ong([(x*.75, 1.1, 1.25), (x*1.12, .15, 1.6), (x*1.16, .1, 2.4), (x*1.16, .1, 3.45)], np.interp(np.arange(25), [0, 9, 10, 20, 21, 24], [.09, .09, .15, .15, .10, .12]), 16))
        elif kx == 'soi':
            for i in range(2): X.append(ong([(x*.75, 1.1, 1.2), (x*.62, 1.9, 1.35+.2*i), (x*.62, 2.55, 1.45+.22*i)], np.interp(np.arange(17), [0, 14, 16], [.08, .08, .115])))
        else: X.append(ong([(x*.75, 1.1, 1.2), (x*.95, 1.75, 1.7), (x*.95, 2.0, 2.4), (x*1.02, 2.25, 2.9)], np.interp(np.arange(25), [0, 24], [.09, .13]), 16))
    o = nhom(T('ong_xa'), X, [vat_lieu('OngXa', (.55, .42, .30), .3, 1., lem=.55, ti_le_go=3)], c, than)
    ghe = rong(t+'_GHE', c, than, vi_tri=(0, 0, 1.84)); ghe['co'] = 1.16
    return root, ghe

def gan_ngoi(thu, xe_root, ghe):
    """Cho thú ngồi lên xe: điều khiển mặt của thú vẫn nằm trên root của thú."""
    thu.parent = ghe; k = ghe.get('co', 1.); thu.scale = (k,)*3
    thu.location = (0, 0, -1.78*k)   # đáy con thú ở z = 1.78
    for o in xe_root.children_recursive:
        if 'an_khi_cho' in o: o.hide_render = o.hide_viewport = True      # mũ, hành lý trên nóc xe tự tạo nhường chỗ cho thú

def dung_xe_thu(ten, col, mat_do=1.):
    root, ghe = dung_gam(THU[ten](), col); thu = dung_thu(ten, col, mat_do); gan_ngoi(thu, root, ghe)
    return root, thu

def phong_chup():
    s = bpy.context.scene; c = bo_suu_tap('PHONG')
    vat_the('san', mesh('san', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], [vat_lieu('San', (.45, .62, .30), .7, go=.1)]), c)
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.52, .66, .85, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
    mat_troi(48, 38, 3.4, goc_mem=1.5, col=c)

if __name__ == '__main__':
    ten, ra = sys.argv[1:3]; goc = sys.argv[3] if len(sys.argv) > 3 else '34'
    canh_moi(); phong_chup(); root, thu = dung_xe_thu(ten, bo_suu_tap('NV'), .6)
    for a in sys.argv[4:]:
        k, v = a.split('='); (thu if k in MAT_TT else root)[k] = float(v)
    vt = {'34': (4.6, -8.2, 2.5), 'truoc': (0, -10, 2.2), 'ben': (10, -.3, 2.2), 'can': (2.4, -5.2, 2.9)}[goc]
    may_quay(vt, (0, -.3 if goc != 'can' else -1, 1.85 if goc != 'can' else 2.4), 38 if goc != 'can' else 42)
    bpy.context.scene.render.threads_mode = 'FIXED'; bpy.context.scene.render.threads = 2
    render(ra, 800, 500, 16)
