"""Xem nhanh dáng của tuong_tac.py và cam_xuc_than.py bằng máy vẽ nhanh, không cần bpy: thân thử là các khối, mỗi ô một thời điểm.
    python xem_dang.py <ảnh ra.png> <tên tương tác> <thân, thân> [góc nhìn độ] [số ô] [từ] [đến]"""
import json, os, struct, subprocess, sys, tempfile
import numpy as np
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(APP), 'nguon'))
import tuong_tac as T

THAN = dict(lon=dict(cao=1.75, dau=.17), be=dict(cao=1., dau=.3, chan=.36, tay=.33), tron=dict(cao=1.3, dau=.36, chan=.27, tay=.3, vai=.17), khung=dict(cao=2.6, dau=.15, vai=.19, tay=.45))
BUNG = dict(cao=1.35, dau=.3, chan=.25, tay=.3, vai=.13)      # thú, đồ vật bụng rất to, tay ngắn: chỉ dùng cho bài kiểm hai người
def than(ten): c = BUNG if ten == 'bung' else THAN[ten]; return T.Than(T.khop_mau(**c), ten=ten, cao=c['cao'], rong=1.75 if ten == 'bung' else 1.)
MAU = [((.12, .42, .85), (.95, .62, .42), (.10, .16, .35)), ((.95, .42, .10), (.85, .5, .32), (.32, .12, .08))]
DO = {'coc': (.9, .15, .2), 'qua': (.9, .15, .4), 'cua': (.45, .25, .12), 'ban': (.5, .32, .16), 'vo_lang': (.05, .05, .06), 'yen': (.42, .24, .1), 'tay_lai': (.05, .05, .06), 'tuong': (.75, .68, .55), 'ghe': (.2, .5, .35), 'xe_day': (.75, .6, .1)}
NB, NG = 7, 12
_u = np.linspace(-np.pi/2, np.pi/2, NB*2); _g = np.arange(NG)*2*np.pi/NG
CAU = np.array([[np.cos(a)*np.cos(g), np.cos(a)*np.sin(g), np.sin(a)] for a in _u for g in _g])
MAT = np.array([[i*NG+j, i*NG+(j+1) % NG, (i+1)*NG+(j+1) % NG, i*NG+j, (i+1)*NG+(j+1) % NG, (i+1)*NG+j] for i in range(NB*2-1) for j in range(NG)]).reshape(-1, 3)


class Luoi:
    def __init__(s): s.P, s.N, s.C, s.F, s.n = [], [], [], [], 0
    def them(s, p, n, c, f): s.P.append(p); s.N.append(n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)); s.C.append(np.tile([*c, 1.], (len(p), 1))); s.F.append(f+s.n); s.n += len(p)
    def nang(s, p, R, a, b, ra, rb, c):
        """Khối quét từ a tới b, bán kính ba trục."""
        a, b = np.asarray(a, float), np.asarray(b, float); ra, rb = np.broadcast_to(ra, 3), np.broadcast_to(rb, 3); d = b-a; F = T.khung(d, np.array([0, .3, 1.])) if np.linalg.norm(d) > 1e-6 else np.eye(3); D = CAU @ np.stack([F[:, 1], F[:, 2], F[:, 0]])
        tr = np.arange(len(D)) >= len(D)//2; r = np.where(tr[:, None], rb, ra); s.them((np.where(tr[:, None], b, a)+D*r) @ R.T+p, (D/r) @ R.T, c, MAT)
    def hop(s, p, R, tam, nua, c):
        for i in range(3):
            for g in (-1, 1):
                n = np.zeros(3); n[i] = g; u = np.zeros(3); u[(i+1) % 3] = 1; v = np.cross(n, u); q = np.array([n+x*u+y*v for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])*nua+tam; s.them(q @ R.T+p, np.tile(R @ n, (4, 1)), c, np.array([[0, 1, 2], [0, 2, 3]]))
    def tru(s, p, R, tam, r, h, c):
        g = np.arange(20)*2*np.pi/20; v = np.stack([np.cos(g), np.sin(g), 0*g], 1)
        q = np.concatenate([v*r, v*r+[0, 0, h]])+tam; s.them(q @ R.T+p, np.concatenate([v, v]) @ R.T, c, np.array([t for j in range(20) for t in ((j, (j+1) % 20, 20+(j+1) % 20), (j, 20+(j+1) % 20, 20+j))]))
        for z, k in ((0, -1), (h, 1)): q = np.concatenate([[[0, 0, z]], v*r+[0, 0, z]])+tam; s.them(q @ R.T+p, np.tile(R @ np.array([0, 0, k]), (21, 1)), c, np.array([(0, 1+j, 1+(j+1) % 20) for j in range(20)]))


def ve_mat(L, th, p, R, nut):
    """Mặt thử: mắt, mày, miệng theo các nút."""
    v = lambda k, m=0.: float(nut.get(k, m)); c, r = th.dau_c, th.dau_r; w = r[0]
    def dat(x, z, day=0.): y = -np.sqrt(max(.02, 1-(x/r[0])**2-(z/r[2])**2))*r[1]; return c+np.array([x, y-day, z])
    nham = v('nham_mat')
    for g in (1, -1):
        m = dat(g*.36*w, .12*r[2]); L.nang(p, R, m, m, np.array([.2, .09, .27*(1-.9*nham)])*w, np.array([.2, .09, .27*(1-.9*nham)])*w, (.95, .95, .95))
        if nham < .75: n = m+np.array([v('nhin_x')*.08*w, -.075*w, v('nhin_z')*.1*w]); L.nang(p, R, n, n, np.array([.1, .04, .13*(1-.8*nham)])*w, np.array([.1, .04, .13*(1-.8*nham)])*w, (.02, .02, .03))
        may, bu = v('may'), v('buon'); z = .5+.12*max(may, 0)+.04*may; t = -.13*min(may, 0)*-1; a, b = dat(g*.16*w, (z+(.13*min(may, 0))+.13*bu)*r[2], .05*w), dat(g*.55*w, (z-.09*bu-.02)*r[2], .03*w); L.nang(p, R, a, b, .045*w, .035*w, (.08, .05, .04))
    cuoi, ham, tron = v('cuoi'), v('ham'), v('tron'); rong = .38*w*(1+.25*max(cuoi, 0))*(1-.6*tron); D = []
    for i in range(9): u = i/4-1; x = u*rong; D.append((x, (-.42+.16*cuoi*(u*u-.4))*r[2]))
    if ham+tron*.6 > .08: m = dat(0, (-.42-.07*cuoi)*r[2]); q = np.array([rong*.75, .05*w, (.06+.3*ham+.1*tron)*w]); L.nang(p, R, m, m, q, q, (.35, .03, .04))
    else:
        for a, b in zip(D, D[1:]): L.nang(p, R, dat(*a, .01*w), dat(*b, .01*w), .032*w, .032*w, (.3, .05, .05))


def ve_nguoi(L, th, the, dang, mau, nut=None, doi=np.zeros(3)):
    ao, da, quan = mau
    for k, a, b, ra, rb in th.khoi: p, R = the[k]; q = k[:-2]; c = da if k in ('dau', 'co') or q in ('khuyu', 'co_tay') else quan if q in ('hang', 'goi') or k == 'hong' else (.08, .07, .08) if q == 'co_chan' else ao; L.nang(p+doi, R, a, b, ra, rb, c)
    for b in T.BEN:
        for n in ('cai', 'tro', 'giua', 'ut'):
            i, j = f'ngon_{n}_{b}_1', f'ngon_{n}_{b}_2'
            if j in the: r = th.day_ban*.62; u = th.P[j]-th.P[i]; L.nang(the[i][0]+doi, the[i][1], np.zeros(3), u, r, r, da); L.nang(the[j][0]+doi, the[j][1], np.zeros(3), u*.8, r, r*.85, da)
    p, R = the['dau']; ve_mat(L, th, p+doi, R, nut or {}); m = th.dau_c+np.array([0, .12*th.dau_r[1], .3*th.dau_r[2]]); L.nang(p+doi, R, m, m, th.dau_r*.96, th.dau_r*.96, (.06, .04, .03))


def noi_suy(ds, t): a = np.array(ds, float); return float(np.interp(t, a[:, 0], a[:, 1]))


def ve_kich(L, k, t, doi):
    st = k.tinh(t)
    for i, th in enumerate(k.nv): ve_nguoi(L, th, st['the'][i], st['dang'][i], MAU[i], {n: noi_suy(v, t) for n, v in k.nut[i].items()}, doi)
    for ten, v in k.vat.items():
        p, R = k._vat(ten, st); c = DO.get(ten, (.5, .5, .5))
        for q in v['hinh']:
            if ten == 'tuong': q = ('hop', q[1], (q[2][0]*.7, q[2][1], q[2][2]))
            if q[0] == 'hop': L.hop(p+doi, R, q[1], q[2], c)
            elif q[0] == 'tru': L.tru(p+doi, R, q[1], q[2], q[3], c)
            elif q[0] == 'nang': L.nang(p+doi, R, q[1], q[2], q[3], q[3], c)
            else:
                g = np.linspace(0, 2*np.pi, 25); X = np.stack([np.cos(g), np.sin(g), 0*g], 1)*q[1]
                for a, b in zip(X, X[1:]): L.nang(p+doi, R, a, b, q[2], q[2], c)
                L.nang(p+doi, R, X[0], X[12], q[2]*.7, q[2]*.7, c)


def ve_luoi(L, ra, huong, tam, rong, cao, px=1600):
    """Vẽ một ảnh: máy nhìn từ hướng huong (đơn vị, từ tâm tới máy)."""
    P, N, C, F = np.concatenate(L.P), np.concatenate(L.N), np.concatenate(L.C), np.concatenate(L.F); B = bytearray()
    def ghi(a, k='<f4'): o = len(B); B.extend(np.asarray(a).astype(k).tobytes()); return o
    fov = np.radians(12); xa = cao/2/np.tan(fov/2); h = T.don(huong); X = T.don(np.cross([0, 0, 1], h)); R = np.stack([X, np.cross(h, X), h], 1); q = T.quat(R); H = int(px*cao/rong)//2*2
    J = dict(phien_ban=1, fps=24, khung=1, rong=px, cao=H, may=dict(vi_tri=ghi(tam+h*xa), quat=ghi([q[1], q[2], q[3], q[0]]), fov_doc=ghi([fov]), net=ghi([0]), mo=ghi([0]), cat=[0]), mat_troi=dict(huong=list(map(float, T.don(h+.5*X+[0, 0, .9]))), mau=[1, .95, .86], manh=3.2),
             troi=dict(dinh=[.75, .82, .9], chan=[.75, .82, .9], manh=1, moc=[[-1, [.8, .85, .9]], [1, [.8, .85, .9]]], nen=dict(mau=[.9, .95, 1], manh=.55)), vat_lieu=[dict(ten='v', mau=[1, 1, 1], nham=.6, kim_loai=0, phat_sang=0, phu_bong=0, dung_mau_dinh=True, anh=None, loai='thuong', tham_so={})],
             luoi=[dict(ten='x', dinh=dict(pos=ghi(P), nor=ghi(N), mau=ghi(C), uv=None, n=len(P)), chi_so=dict(off=ghi(F.ravel(), '<u4'), n=F.size), nhom=[dict(bat_dau=0, so=F.size, vat_lieu=0)], bien_dang=[], tam=[0, 0, 0], ban_kinh=100)], vat=[dict(luoi=0, ma_tran=ghi(np.eye(4).ravel()), so=1)], dong=[], long=[], den=[])
    with tempfile.TemporaryDirectory() as d:
        json.dump(J, open(os.path.join(d, 'canh.json'), 'w')); open(os.path.join(d, 'canh.bin'), 'wb').write(B)
        ma = f"import{{veNhanh}} from {json.dumps(os.path.join(APP, 've_nhanh.mjs'))}; await veNhanh({{thuMucCanh:{json.dumps(d)},tepRa:{json.dumps(os.path.abspath(ra))},rong:{px},cao:{H},tong:1,anhTai:0}});"
        r = subprocess.run(['node', '--input-type=module', '-e', ma], capture_output=True, text=True, env={**os.environ, 'NTV_TRINH_DUYET': os.environ.get('NTV_TRINH_DUYET', '/opt/pw-browsers/chromium')})
        if r.returncode: raise RuntimeError(r.stderr[-1500:])


def dai_kich(ra, ds, goc=60, px=1800, cot=8):
    """ds: [(kich, [giờ,...])]; mỗi thời điểm một ô, tối đa cot ô một hàng."""
    L = Luoi(); g = np.radians(goc); h = np.array([np.sin(g), -np.cos(g), .22]); X = T.don(np.cross([0, 0, 1], h)); hang = []
    for k, gio in ds:
        for i in range(0, len(gio), cot): hang.append((k, gio[i:i+cot]))
    z = 0.; Wm = 0
    for k, gio in hang:
        cao = max(t.cao for t in k.nv)*1.0; rong = 0
        for t in gio:
            for th, (st) in zip(k.nv, k.tinh(t)['the']):
                x, y, _ = k.cho_tai(0, t); rong = max(rong, max(abs((p-[x, y, 0]) @ X) for p, _ in st.values()))
        b = 2*rong+.12*cao; Wm = max(Wm, b*len(gio)); z -= cao*1.22
        for j, t in enumerate(gio): x, y, _ = k.cho_tai(0, t); x0 = np.array([x, y, 0]); ve_kich(L, k, t, X*b*(j-(len(gio)-1)/2)+[0, 0, z]-(x0 if k.lap else x0*0))
        L.hop(np.array([0, 0, z-.012*cao]), np.stack([X, np.cross([0, 0, 1], X), [0, 0, 1]], 1), [0, 0, 0], np.array([b*len(gio)/2, .5*cao, .01*cao]), (.55, .62, .5))
    ve_luoi(L, ra, h, np.array([0, 0, z/2]), Wm*1.02, (-z+.25)*1.03, px)



def dai_cam(ra, o, goc=25, px=1800, cot=8, san=True):
    """o: [(than, động tác từng khung, số khung)]: mỗi mục một ô. Động tác có đường đi thì mỗi ô vẫn đứng giữa ô."""
    import cam_xuc_than as C
    L = Luoi(); g = np.radians(goc); h = np.array([np.sin(g), -np.cos(g), .16]); X = T.don(np.cross([0, 0, 1], h)); cao = max(q[0].cao for q in o); b = .92*cao; z = 0.
    for i in range(0, len(o), cot):
        z -= 1.3*cao; ds = o[i:i+cot]
        for j, (th, d, k) in enumerate(ds): the, dang = C.tu_the(th, d, k); t = d['moc'][k][0]; ve_nguoi(L, th, the, dang, MAU[0], {n: noi_suy(v, t) for n, v in d['nut'].items()}, X*b*(j-(cot-1)/2)+[0, 0, z])
        if san: L.hop(np.array([0, 0, z-.012*cao]), np.stack([X, np.cross([0, 0, 1], X), [0, 0, 1]], 1), [0, 0, 0], np.array([b*cot/2, .45*cao, .01*cao]), (.55, .62, .5))
    ve_luoi(L, ra, h, np.array([0, 0, z/2]), b*cot*1.03, (-z+.3*cao)*1.02, px)


if __name__ == '__main__':
    a = sys.argv; A = [than(x) for x in a[3].split(',')]; k = T.tao(a[2], *A); goc = float(a[4]) if len(a) > 4 else 60; n = int(a[5]) if len(a) > 5 else 16; t0 = float(a[6]) if len(a) > 6 else 0; t1 = float(a[7]) if len(a) > 7 else k.dai
    dai_kich(a[1], [(k, list(np.linspace(t0, t1, n)))], goc); print(k.kiem())
