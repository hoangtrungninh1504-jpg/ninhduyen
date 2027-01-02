"""Nhân vật từ tệp 3D của người dùng: giữ đúng hình, đúng màu trong tệp, gắn bộ xương chuẩn để đi, diễn như nhân vật của app.

    python nv_tep.py soi <luoi.npz> <thư mục ra> [xoay] ['<json tep>']   -> soi_truoc|trai|sau|tren.png có kẻ ô toạ độ; có tep thì vẽ thêm xương đang đặt

ct['tep'] = {luoi: mã lưới trong tu_tao/_luoi, xoay: độ quanh trục đứng để mặt nhìn về y âm, xuong: {...}, mieng: {z, rong} hoặc thiếu}
Toạ độ theo chiều cao (chân z = 0, đỉnh z = 1), x dương là bên trái nhân vật. xuong: hong, nguc, co, dau: [y, z]; vai, khuyu, co_tay, ngon_tay, hang, goi, co_chan, mui_chan: [x, y, z] bên trái (con bốn chân: bốn điểm đầu là chân trước); duoi: 4 điểm [y, z]."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from math import radians as rad, cos, sin
A = np.array
NG = os.path.dirname(os.path.abspath(__file__))

def duong(ma):
    if not (isinstance(ma, str) and len(ma) == 24 and all(c in '0123456789abcdef' for c in ma)): raise ValueError('mã lưới không hợp lệ')
    f = os.path.join(os.environ.get('NTV_TU_TAO') or os.path.join(os.path.dirname(NG), 'tu_tao'), '_luoi', ma+'.npz')
    if not os.path.exists(f): raise ValueError('không còn tệp 3D của nhân vật này, hãy thêm lại tệp')
    return f

def doc(tep, xoay=0.):
    """(V chuẩn hoá theo chiều cao, T, màu tuyến tính theo góc (m, 3, 3), chất liệu từng mặt, bảng chất liệu)."""
    import do_vat
    L = do_vat.doc_luoi(tep); V, C = do_vat.ap_chinh(L, {}); g = rad(float(xoay)); V = V@A([[cos(g), sin(g), 0], [-sin(g), cos(g), 0], [0, 0, 1]]); lo, hi = V.min(0), V.max(0); V = V-A([(lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2]]); return V/max(hi[2]-lo[2], 1e-6), L['T'], C, L['M'], L['vl']

# ───────── ảnh soi có kẻ ô ─────────
HUONG = {'truoc': (0, 2, 1, 1), 'trai': (1, 2, 0, -1), 'sau': (0, 2, 1, -1), 'tren': (0, 1, 2, -1)}      # (trục ngang, trục dọc, trục sâu, dấu: điểm sâu*dấu nhỏ hơn thì gần người nhìn)
def soi(V, T, C, ra, xuong=None, co=900):
    from PIL import Image, ImageDraw
    rs = np.random.RandomState(1); P = V[T]; n = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); S = np.linalg.norm(n, axis=1); n = n/np.maximum(S, 1e-12)[:, None]; i = rs.choice(len(T), 1500000, p=S/S.sum()); u = rs.rand(len(i), 2); u = np.where(u.sum(1, keepdims=True) > 1, 1-u, u); w = np.c_[1-u.sum(1), u]
    Q = (P[i]*w[..., None]).sum(1); M = (C[i]*w[..., None]).sum(1); M = np.where(M < .0031308, M*12.92, 1.055*np.maximum(M, 0)**(1/2.4)-.055); sg = .62+.38*np.abs(n[i]@A((.35, -.6, .72))); M = np.clip(M*sg[:, None], 0, 1)*255
    R = max(1.06, np.abs(V[:, :2]).max()*2+.06); k = co/R
    for ten, (a, b, s, d) in HUONG.items():
        nguoc = ten in ('sau',); gx = lambda x: ((-x if nguoc else x)+R/2)*k; day = R/2 if b != 2 else (1-R)/2+R; gz = lambda z: ((day-z) if b == 2 else (z+R/2))*k
        H = np.full((co, co, 3), 236, 'u1'); o = np.argsort(-Q[:, s]*d); x, y = gx(Q[o, a]).astype(int), gz(Q[o, b]).astype(int); ok = (x >= 0) & (x < co-1) & (y >= 0) & (y < co-1)
        for dx in (0, 1): H[y[ok], x[ok]+dx] = M[o][ok]
        im = Image.fromarray(H); ve = ImageDraw.Draw(im, 'RGBA'); ten_a, ten_b = 'xyz'[a], 'xyz'[b]
        for v in np.arange(-1.5, 1.55, .1):
            v = round(float(v), 1); dam = 150 if abs(v*2-round(v*2)) < 1e-6 else 62
            if 0 <= gx(v) < co: ve.line([(gx(v), 0), (gx(v), co)], (20, 60, 160, dam)); ve.text((gx(v)+2, 2), f'{ten_a}={v:g}', (10, 30, 120, 255))
            if 0 <= gz(v) < co: ve.line([(0, gz(v)), (co, gz(v))], (20, 60, 160, dam)); ve.text((2, gz(v)+1), f'{ten_b}={v:g}', (10, 30, 120, 255))
        if xuong:
            K, cha = xuong
            for j, p in K.items():
                c = (gx(p[a]), gz(p[b])); q = K.get(cha.get(j))
                if q is not None: ve.line([c, (gx(q[a]), gz(q[b]))], (255, 0, 60, 230), 4)
                ve.ellipse([c[0]-5, c[1]-5, c[0]+5, c[1]+5], (255, 220, 0, 255), (120, 0, 0, 255))
        im.save(os.path.join(ra, f'soi_{ten}.png'))

CHA = {'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co', **{f'{a}_{t}': (f'{b}_{t}' if b not in ('nguc', 'hong') else b) for t in 'TP' for a, b in (('vai', 'nguc'), ('khuyu', 'vai'), ('co_tay', 'khuyu'), ('ban_tay', 'co_tay'), ('hang', 'hong'), ('goi', 'hang'), ('co_chan', 'goi'), ('mui_chan', 'co_chan'))}, 'duoi_1': 'hong', 'duoi_2': 'duoi_1', 'duoi_3': 'duoi_2'}

def dat_khop(tep, bon):
    """Khớp từ công thức, thiếu chỗ nào thì ước theo dáng chung. Trả (khớp, điểm cuối bàn tay trái, điểm chót đuôi)."""
    from nan_mau import day, bang_
    x = bang_(tep.get('xuong')); g2 = lambda k, md: (lambda q: A((0, q[0], q[1])))(day(x.get(k), md)); g3 = lambda k, md: (lambda q: A((max(abs(q[0]), .004), q[1], q[2])))(day(x.get(k), md))
    if bon: K = dict(hong=g2('hong', (.25, .5)), nguc=g2('nguc', (-.2, .5)), co=g2('co', (-.32, .6)), dau=g2('dau', (-.42, .75))); c = [('vai', (.1, -.25, .45)), ('khuyu', (.1, -.22, .28)), ('co_tay', (.1, -.25, .12)), ('ngon_tay', (.1, -.28, .03)), ('hang', (.1, .28, .45)), ('goi', (.1, .22, .28)), ('co_chan', (.1, .3, .12)), ('mui_chan', (.1, .27, .03))]
    else: K = dict(hong=g2('hong', (0, .48)), nguc=g2('nguc', (0, .66)), co=g2('co', (0, .78)), dau=g2('dau', (0, .83))); c = [('vai', (.14, 0, .74)), ('khuyu', (.28, 0, .74)), ('co_tay', (.42, 0, .74)), ('ngon_tay', (.5, 0, .74)), ('hang', (.07, 0, .46)), ('goi', (.07, -.01, .25)), ('co_chan', (.07, .01, .05)), ('mui_chan', (.08, -.08, .02))]
    K['lung'] = K['hong']*.5+K['nguc']*.5; N = {k: g3(k, md) for k, md in c}; cuoi = N.pop('ngon_tay'); N['ban_tay'] = cuoi if bon else N['co_tay']*.62+cuoi*.38
    for k, p in N.items(): K[k+'_T'] = p; K[k+'_P'] = p*(-1, 1, 1)
    d = x.get('duoi'); chot = None
    if isinstance(d, (list, tuple)) and len(d) == 4:
        P = [(lambda q: A((0, q[0], q[1])))(day(q, (.3, .4))) for q in d]; chot = P[3]
        for i in range(3): K[f'duoi_{i+1}'] = P[i]
    return K, cuoi, chot

def lam(B, ct, g):
    """Như nan_mau.lam, da lấy từ tệp."""
    import may_moc as M_
    from nan_mau import so, bang_
    from con_vat import nhiet
    from thu import cap
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    tep = bang_(ct.get('tep')); bon = g['dang'] == 'bon_chan'; V, T, C, MT, vl = doc(duong(tep.get('luoi')), so(tep.get('xoay'), 0, -360, 360)); K, cuoi, chot = dat_khop(tep, bon); B.H0 = 1.
    # xương để chia da
    sg = lambda p, s: A(p)*(s, 1, 1); X = [('hong', K['hong'], K['lung'], .07), ('lung', K['lung'], K['nguc'], .08), ('nguc', K['nguc'], K['co'], .08), ('co', K['co'], K['dau'], .03)]; dinh = V[:, 2].max()
    dd = A((0, K['dau'][1], dinh-.04)) if not bon else A((0, V[:, 1].min()+.05, K['dau'][2])); X.append(('dau', K['dau'], dd, .09))
    for t, s in (('T', 1), ('P', -1)):
        ds = [('vai', 'khuyu', .03), ('khuyu', 'co_tay', .025), ('co_tay', 'ban_tay', .025), ('hang', 'goi', .04), ('goi', 'co_chan', .03), ('co_chan', 'mui_chan', .025)]
        X += [(f'{a}_{t}', K[f'{a}_{t}'], K[f'{b}_{t}'], r) for a, b, r in ds]; X.append((f'ban_tay_{t}', K[f'ban_tay_{t}'], sg(cuoi, s) if not bon else K[f'ban_tay_{t}']+A((0, -.03, 0)), .025)); m = K[f'mui_chan_{t}']; X.append((f'mui_chan_{t}', m, m+(m-K[f'co_chan_{t}'])*(.6, .6, 0), .02))
    if chot is not None: X += [(f'duoi_{i}', K[f'duoi_{i}'], K[f'duoi_{i+1}'] if i < 3 else chot, .03) for i in (1, 2, 3)]
    xa = np.stack([cap(V, a, b, 0, 0) if np.linalg.norm(b-a) > 1e-5 else np.linalg.norm(V-a, axis=1) for _, a, b, _ in X], 1); cach = xa-A([r for *_, r in X]); ben = A([1 if n.endswith('_T') else -1 if n.endswith('_P') else 0 for n, *_ in X]); cach = cach+.6*np.maximum(-V[:, :1]*ben, 0)*(ben != 0)
    w = nhiet(V, T, None, (cach, np.maximum(xa, .01))); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); _, mi = connected_components(csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),)*2), False)
    for m in range(mi.max()+1) if mi.max() < 4000 else ():      # mảnh rời nhỏ (mắt, cúc, răng) đi liền một khối, không bị kéo méo
        j = np.flatnonzero(mi == m)
        if len(j) and np.ptp(V[j], 0).max() < .16: w[j] = w[j].mean(0)
    ten = [n for n, *_ in X]
    if not bon:      # tay đang buông xéo: đưa về dáng chữ T mà động tác của app tính từ đó
        V0, V = V, np.zeros_like(V); R_ = {}
        def quay(d, s):
            d = d/max(np.linalg.norm(d), 1e-9); k = A((s, 0., 0.)); v = np.cross(d, k); c = float(d@k); S = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+S+S@S/max(1+c, 1e-6)
        for t, s in (('T', 1), ('P', -1)):
            v_, k_, c_ = (K[f'{a}_{t}'].copy() for a in ('vai', 'khuyu', 'co_tay')); b_ = K[f'ban_tay_{t}'].copy(); R1, R2 = quay(k_-v_, s), quay(c_-k_, s); k2 = v_+R1@(k_-v_); c2 = k2+R2@(c_-k_); R_[f'vai_{t}'] = R1, v_-R1@v_
            for a in ('khuyu', 'co_tay', 'ban_tay'): R_[f'{a}_{t}'] = R2, k2-R2@k_
            K[f'khuyu_{t}'], K[f'co_tay_{t}'], K[f'ban_tay_{t}'] = k2, c2, k2+R2@(b_-k_)
        for i, n in enumerate(ten): R, d = R_.get(n, (np.eye(3), np.zeros(3))); V += w[:, i:i+1]*(V0@R.T+d)
    for k, p in K.items(): B.khop[k] = tuple(float(q) for q in p)
    B.loai_than = 'bon_chan' if bon else 'hai_chan'; B.k = g['cao']; W = {}
    for i, n in enumerate(ten): W[n] = W.get(n, 0)+w[:, i]
    F = T.tolist(); sang = vl[MT][:, 2] > .2; nh = vl[MT]; B.tay = None; B.cot = M_.chuoi(['hong', 'lung', 'nguc', 'co', 'dau'], [K['lung'], K['nguc'], K['co'], K['dau']], [(0, 0, 1)]*4 if not bon else [(0, -1, 0)]*4, [.05]*4)
    for i, chon in enumerate((~sang, sang)):
        if not chon.any(): continue
        nham, kim = float(np.average(nh[chon, 0])), float(np.average(nh[chon, 1])); u, t2 = np.unique(T[chon], return_inverse=True); m = M_.vat_lieu(f'MMTep_{ct["ma"]}_{i}', nham=max(.2, nham), kim_loai=1. if kim >= .3 else kim, phat_sang=.8 if i else 0., thuoc_tinh='Mau', phu_bong=.4 if nham <= .5 and kim < .3 else 0.)
        B.luoi_mem((V[u], t2.reshape(-1, 3).tolist()), m, {n: q[u] for n, q in W.items()}, np.c_[C[chon].reshape(-1, 3), np.ones(chon.sum()*3)], None, False)
    B.than.append((V, F)); m = bang_(tep.get('mieng'))
    if not m: return M_.Mat(B, None, None)
    z = so(m.get('z'), .85, .05, 1.1); r = so(m.get('rong'), .05, .01, .25); be = M_.BeMat(B.bvh(), 0, z, max(.12, r*2.2), -1, 64); M = M_.Mat(B, B.goc, be); M.root['may'], M.root['cuoi'] = 0., .2; M.mieng(z, r, moi=(.35, .06, .07), rang='tren', noi_=.004); return M


if __name__ == '__main__':
    for o in (sys.stdout, sys.stderr): o.reconfigure(encoding='utf-8', errors='replace')
    if len(sys.argv) < 4 or sys.argv[1] != 'soi': sys.exit(2)
    V, T, C, _, _ = doc(sys.argv[2], float(sys.argv[4]) if len(sys.argv) > 4 else 0.); x = None
    if len(sys.argv) > 5: t = json.loads(sys.argv[5]); K, c, chot = dat_khop(t, t.get('dang') == 'bon_chan'); K['_tay'] = c; x = K, {**CHA, '_tay': 'ban_tay_T'}
    soi(V, T, C, sys.argv[3], x)
