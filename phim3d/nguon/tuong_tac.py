"""Tương tác: tay chân chạm đúng chỗ bằng đích IK, một hoặc hai nhân vật cao thấp khác nhau. Chỉ cần numpy.

    A = Than(ket_qua_dung_A); B = Than(ket_qua_dung_B)      # hoặc Than(khop, cha, da)
    k = bat_tay(A, B)                      # các hàm khác: xem bảng TUONG_TAC cuối tệp
    k.dich                                 # đích theo giờ
    d = k.nuong()                          # [động tác theo hợp đồng DOT_2.md, mỗi nhân vật một cái, đã giải IK từng khung]
    k.kiem()                               # {'dat': True, 'cham': .., 'xuyen': .., 'loi': [..]}

QUY ƯỚC
  Góc (x, y, z) là độ, xoay quanh trục cha, thứ tự như Euler 'XYZ' của Blender: R = Rz·Ry·Rx. Nội suy giữa hai mốc phải đổi sang
  quaternion rồi slerp: tay buông xuôi có y gần 90 độ, nội suy thẳng ba số thì tay quay lung tung.
  Bề dài chân (đơn vị dời hông) là háng tới gối cộng gối tới cổ chân, như xuong.py và dong_tac.py.
  Giờ tính bằng NHỊP; giây = nhịp·60/bpm. bpm mặc định 60 nên nhịp chính là giây.
  Chỗ đứng (x, y, hướng độ): hướng 0 nhìn về -Y, cùng cách với phim.py.
  CHỖ (vị trí theo giờ): dict(theo=None | ('nv', i, khớp) | ('vat', tên) | ('cho', i) chỗ đứng của nhân vật i, p=(x, y, z), xoay=(x, y, z) hoặc ma trận 3x3); p, xoay tính trong trục của thứ đi theo.
  ĐÍCH (dang=True: chỉ giữ dáng tay, không phải chạm; đích sau đè đích trước): dict(nv, khop='co_tay_P', bam=điểm bám trong trục khớp đó, dich=CHỖ hoặc [(nhịp, CHỖ), ...], tu, nam, tha, den, khuyu=hướng khuỷu trong trục ngực, lui=lùi ra lúc chưa nắm, vong=(ra ngoài, trước, lên) độ cong đường tay đi theo bề dài tay)
      tu: bắt đầu đưa tay; nam: chạm; tha: bắt đầu buông; den: tay về dáng thường. Từ nam tới tha điểm bám trùng khít đích.
  Vật của tương tác nằm trong k.vat: {tên: dict(loai, kich thước, duong=[(nhịp, CHỖ)])}; k.vat_tai(tên, nhịp) cho (vị trí, ma trận xoay).
"""
import math, weakref
import numpy as np

A_ = lambda *x: np.array(x, float)
O3, I3 = np.zeros(3), np.eye(3)
BEN = ('T', 'P')


# ───────────────────────── toán xoay ─────────────────────────
def quay(x=0., y=0., z=0.):
    """Euler XYZ (độ) -> ma trận."""
    a, b, c = (math.radians(v) for v in (x, y, z)); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cb*cc, sa*sb*cc-ca*sc, ca*sb*cc+sa*sc], [cb*sc, sa*sb*sc+ca*cc, ca*sb*sc-sa*cc], [-sb, sa*cb, ca*cb]])


def goc_euler(R, gan=None):
    """Ma trận -> Euler XYZ (độ). gan: ba góc của khung trước, để số chạy liền không nhảy 360 độ."""
    sb = -R[2, 0]; b = math.asin(max(-1., min(1., sb)))
    if abs(sb) > .99999:
        c = math.radians(gan[2]) if gan is not None else 0.; a = math.atan2(R[0, 1], R[1, 1]); a = (a if sb > 0 else -a)+(c if sb > 0 else -c)
        if sb < 0: a = math.atan2(-R[0, 1], R[1, 1])-c
    else: a, c = math.atan2(R[2, 1], R[2, 2]), math.atan2(R[1, 0], R[0, 0])
    v = np.degrees([a, b, c])
    if gan is None: return v
    g = np.asarray(gan, float); ung = []
    for w in (v, A_(v[0]+180, 180-v[1], v[2]+180)): ung.append(w+360*np.round((g-w)/360))
    return min(ung, key=lambda w: np.abs(w-g).sum())


def quat(R):
    t = np.trace(R)
    if t > 0: s = math.sqrt(t+1)*2; q = A_(s/4, (R[2, 1]-R[1, 2])/s, (R[0, 2]-R[2, 0])/s, (R[1, 0]-R[0, 1])/s)
    else:
        i = int(np.argmax(np.diag(R))); j, k = (i+1) % 3, (i+2) % 3; s = math.sqrt(max(1e-12, 1+R[i, i]-R[j, j]-R[k, k]))*2; q = np.zeros(4)
        q[0] = (R[k, j]-R[j, k])/s; q[1+i] = s/4; q[1+j] = (R[j, i]+R[i, j])/s; q[1+k] = (R[k, i]+R[i, k])/s
    return q/np.linalg.norm(q)


def ma_tran(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


def slerp(Ra, Rb, k):
    if k <= 0: return Ra
    if k >= 1: return Rb
    a, b = quat(Ra), quat(Rb); c = float(a @ b)
    if c < 0: b, c = -b, -c
    if c > .9995: q = a+(b-a)*k
    else: o = math.acos(c); q = (math.sin((1-k)*o)*a+math.sin(k*o)*b)/math.sin(o)
    return ma_tran(q/np.linalg.norm(q))


def phan_goc(R, k):
    """Lấy k phần của phép xoay R (k có thể lớn hơn 1)."""
    q = quat(R); q = -q if q[0] < 0 else q; g = math.acos(min(1., q[0])); s = math.sin(g)
    if s < 1e-6: return I3
    return ma_tran(np.r_[math.cos(g*k), q[1:]/s*math.sin(g*k)])


def cheo(a, b): a0, a1, a2 = a; b0, b1, b2 = b; return np.array([a1*b2-a2*b1, a2*b0-a0*b2, a0*b1-a1*b0])      # nhanh hơn np.cross nhiều lần với một cặp vectơ


def don(v, thay=(0., 0., 1.)):
    v = np.asarray(v, float); n = math.sqrt(v @ v); return v/n if n > 1e-9 else A_(*thay)


def muot(k): k = min(1., max(0., k)); return k*k*k*(k*(6*k-15)+10)      # êm cả vận tốc lẫn gia tốc ở hai đầu
def khung(u, v):
    """Ma trận có cột 1 theo u, cột 2 theo phần của v vuông góc với u."""
    u = don(u); v = v-(v @ u)*u; v = don(v) if np.linalg.norm(v) > 1e-6 else don(cheo(u, A_(0, 0, 1) if abs(u[2]) < .9 else A_(1, 0, 0))); return np.stack([u, v, cheo(u, v)], 1)


# ───────────────────────── thân: số đo, khối va chạm, tư thế ─────────────────────────
CHA = {'lung': 'hong', 'nguc': 'lung', 'co': 'nguc', 'dau': 'co'}
for _b in BEN:
    CHA.update({f'vai_{_b}': 'nguc', f'khuyu_{_b}': f'vai_{_b}', f'co_tay_{_b}': f'khuyu_{_b}', f'ban_tay_{_b}': f'co_tay_{_b}', f'hang_{_b}': 'hong',
                f'goi_{_b}': f'hang_{_b}', f'co_chan_{_b}': f'goi_{_b}', f'mui_chan_{_b}': f'co_chan_{_b}'})
    for _n in ('cai', 'tro', 'giua', 'ut'): CHA[f'ngon_{_n}_{_b}_1'] = f'ban_tay_{_b}'; CHA[f'ngon_{_n}_{_b}_2'] = f'ngon_{_n}_{_b}_1'
CAN = ['hong', 'lung', 'nguc', 'co', 'dau']+[f'{k}_{b}' for b in BEN for k in ('vai', 'khuyu', 'co_tay', 'hang', 'goi', 'co_chan')]
THAN_MINH = ('hong', 'lung', 'nguc', 'co', 'dau')
BUONG = {'vai_T': (0, 77, -3), 'vai_P': (0, -77, 3), 'khuyu_T': (0, 0, -14), 'khuyu_P': (0, 0, 14)}      # tay buông xuôi


def _dinh_da(da):
    """[(lưới bpy, {khớp: trọng số})] hoặc [(mảng Nx3, {...})] -> điểm, tên khớp nặng nhất."""
    P, K = [], []
    for luoi, tr in da or ():
        if isinstance(luoi, np.ndarray): p = luoi
        else:
            if hasattr(luoi, 'matrix_world') and not hasattr(getattr(luoi, 'data', None), 'vertices'): continue      # vật rỗng, chữ
            m = getattr(luoi, 'data', None); mt = np.array(luoi.matrix_world) if m is not None and hasattr(luoi, 'matrix_world') else np.eye(4); m = m or luoi
            p = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', p); p = p.reshape(-1, 3) @ mt[:3, :3].T+mt[:3, 3]
        if isinstance(tr, str): ten = [tr]; W = np.ones((1, len(p)))
        else: ten = list(tr); W = np.array([np.asarray(tr[k], float) for k in ten])
        P.append(p); K.append(np.array(ten, dtype=object)[W.argmax(0)])
    return (np.concatenate(P), np.concatenate(K)) if P else (np.zeros((0, 3)), np.zeros(0, object))


def _la_mu(m): return str(getattr(m, 'name', '')).split('.')[0].endswith('_mu')


_TRAN = weakref.WeakKeyDictionary()      # để ngoài Than: kho nhớ kết quả băm mọi trường của Than, mà phần này suy ra được từ các trường kia


class Than:
    """Số đo của một nhân vật. Nhận kết quả của dung() hoặc riêng khop, cha, da. diem: chỗ biết chắc trên mặt da, vd {'mieng': (x, y, z)}."""
    tran = property(lambda s: _TRAN.get(s))      # chính người này lúc bỏ mũ; không đội mũ thì None
    def __init__(s, khop, cha=None, da=None, ten='', diem=None, rong=1., cao=None):
        cung = None; goc = (khop, cha, da, ten, diem, rong)
        if 'khop' in khop: d = khop; khop, cha, da, cung, cao, diem = d['khop'], d.get('cha'), d.get('da'), d.get('cung'), cao or d.get('cao'), {**(d.get('diem') or {}), **(diem or {})}
        s.ten = ten; s.P = {k: np.array(v, float) for k, v in khop.items()}; thieu = [k for k in CAN if k not in s.P]
        if thieu: raise ValueError(f"nhân vật {ten or 'này'} thiếu khớp {', '.join(thieu)} nên chưa làm được tương tác bằng tay chân")
        s.co_ngon = 'ngon_giua_T_1' in s.P
        for b in BEN:
            g = -1 if b == 'P' else 1; tay = s.P[f'co_tay_{b}']; dai = np.linalg.norm(tay-s.P[f'khuyu_{b}'])
            s.P.setdefault(f'ban_tay_{b}', tay+don(tay-s.P[f'khuyu_{b}'])*dai*.35); c = s.P[f'co_chan_{b}']; s.P.setdefault(f'mui_chan_{b}', A_(c[0], c[1]-abs(c[2])*1.6-.02, c[2]*.3))
        s.cha = {**{k: v for k, v in CHA.items() if k in s.P and v in s.P}, **{k: v for k, v in (cha or {}).items() if k in s.P and v in s.P and k not in CHA}}
        s.thu_tu = ['hong']; con = {}
        for k, c in s.cha.items(): con.setdefault(c, []).append(k)
        for k in s.thu_tu: s.thu_tu += con.get(k, [])
        s.lech = {k: s.P[k]-s.P[s.cha[k]] for k in s.thu_tu[1:]}; s.con = con
        L = lambda a, b: float(np.linalg.norm(s.P[a]-s.P[b])); s.tay = {b: (L(f'vai_{b}', f'khuyu_{b}'), L(f'khuyu_{b}', f'co_tay_{b}')) for b in BEN}
        s.chan = {b: (L(f'hang_{b}', f'goi_{b}'), L(f'goi_{b}', f'co_chan_{b}')) for b in BEN}; s.dai_tay = sum(s.tay['P']); s.dai_chan = float(sum(s.chan['P'])); s.bon_chan = s.P['co_tay_P'][2] < .45*s.P['vai_P'][2]      # chân trước chống đất
        s.mu, _ = _dinh_da([(m, k) for m, k in (cung or ()) if k == 'dau' and _la_mu(m)]); cung = [(m, k) for m, k in (cung or ()) if not _la_mu(m)]      # mũ đo riêng: cộng vào đầu thì đầu thành quả bóng to mà vành mũ vẫn lọt ra ngoài
        V, K = _dinh_da(da); co_da = set(K.tolist()); V2, K2 = _dinh_da([(m, k) for m, k in (cung or ()) if k == 'dau' or k not in co_da])      # đồ đang cầm, trang sức không tính vào cỡ tay chân
        if len(V2): V, K = np.concatenate([V, V2]), np.concatenate([K, K2])
        s.san = 0.; s.cao = float(cao) if cao else float(V[:, 2].max()) if len(V) else float(s.P['dau'][2]+max(.16*s.P['dau'][2], 1.1*(s.P['dau'][2]-s.P['nguc'][2])*.6)); s.do_that = bool(len(V))
        s._khoi(V, K, rong); s._tay_(); s._diem(diem or {}); s._buong()
        if len(s.mu): k_ = goc[0]; _TRAN[s] = Than({**k_, 'cung': cung} if 'khop' in k_ else k_, *goc[1:], cao=s.cao)

    # khối: (khớp, a, b, bán kính 3 trục ở a, ở b); toạ độ trong trục khớp (tư thế gốc)
    def _khoi(s, V, K, rong):
        P, H = s.P, s.cao; s.khoi = []; vr = abs(P['vai_T'][0]-P['vai_P'][0])/2; hr = max(abs(P['hang_T'][0]-P['hang_P'][0])/2, vr*.35)
        def do(k, truc=None, a=None, b=None, md=None):
            q = V[K == k] if len(V) else V
            if len(q) < 12: return md
            if truc is None: return q
            t = np.clip(((q-a) @ (b-a))/max((b-a) @ (b-a), 1e-9), 0, 1); d = np.linalg.norm(q-a-t[:, None]*(b-a), axis=1)
            g = (t > .15) & (t < .85); return float(np.percentile(d[g] if g.sum() > 8 else d, 75))
        def them(k, a, b, ra, rb=None): ra = np.broadcast_to(np.asarray(ra, float), 3); s.khoi.append((k, a-P[k], b-P[k], ra.copy(), ra.copy() if rb is None else np.broadcast_to(np.asarray(rb, float), 3).copy()))
        tren = {'hong': P['lung'], 'lung': P['nguc'], 'nguc': P['co']}
        for k, rx, ry in (('hong', hr*1.35, vr*.62), ('lung', vr*.78, vr*.58), ('nguc', vr*.98, vr*.66)):
            q = do(k); a, b = P[k].copy(), tren[k].copy()
            if q is not None:
                q = q[np.abs(q[:, 0]) < vr*1.6] if k == 'nguc' and (np.abs(q[:, 0]) < vr*1.6).sum() > 12 else q
                x0, y0, z0 = np.percentile(q, 3, 0); x1, y1, z1 = np.percentile(q, 97, 0); rx, ry = (x1-x0)/2, (y1-y0)/2; c = A_((x0+x1)/2, (y0+y1)/2, 0); a = A_(c[0], c[1], z0); b = A_(c[0], c[1], z1)
            else: rx *= rong; ry *= rong; a[2] -= .25*(b-a)[2]*(k == 'hong')
            rz = min(rx, ry, max(.02*H, (b[2]-a[2])*.5))*.8; a[2] += rz; b[2] = max(a[2], b[2]-rz*(k != 'lung')); them(k, a, b, (rx, ry, rz))
        q = do('hong'); s.mong = np.zeros((0, 3)) if q is None else q[np.argsort(-q[:, 1])[:12]]-P['hong']      # chỗ nhô ra sau nhất của mông, kể cả váy: khối bầu dục nhỏ hơn mặt thật
        rc = do('co', 1, P['co'], P['dau'], vr*.3); them('co', P['co'], P['dau'], min(rc, vr*.6))
        q = do('dau')
        if q is not None: lo, hi = np.percentile(q, 1.5, 0), np.percentile(q, 98.5, 0); c, r = (lo+hi)/2, (hi-lo)/2
        else: z = (P['dau'][2]*.98+H)/2; r = A_(.82, .86, 1.)*(H-z); c = A_(P['dau'][0], P['dau'][1]-.06*r[1], z)
        s.dau_c, s.dau_r = c-P['dau'], r; them('dau', c, c, r); q = do('dau')
        s.gay = np.zeros((0, 3)) if q is None else (lambda q: np.stack([q[(q @ v).argmax()] for a_ in np.linspace(0, math.pi, 13) for z_ in (-.5, 0, .5) for v in [A_(math.cos(a_), math.sin(a_), z_)]]))(q-P['dau'])      # các điểm nhô xa nhất phía sau đầu: búi tóc, tóc dày
        if len(s.mu):      # mũ: mỗi lát một đĩa dẹt, vành rộng chóp nhọn đều theo đúng dáng
            z0, z1 = s.mu[:, 2].min(), s.mu[:, 2].max(); m = np.linspace(z0, z1, 6)
            for a_, b_ in zip(m, m[1:]):
                q = s.mu[(s.mu[:, 2] >= a_-.002*H) & (s.mu[:, 2] <= b_+.002*H)]
                if len(q) > 6: lo, hi = q.min(0), q.max(0); rz = max((b_-a_)*.6, .006*H); them('dau', (lo+hi)/2*A_(1, 1, 0)+A_(0, 0, (a_+b_)/2), (lo+hi)/2*A_(1, 1, 0)+A_(0, 0, (a_+b_)/2), A_(max(hi[0]-lo[0], .01*H)/2, max(hi[1]-lo[1], .01*H)/2, rz))
        for b in BEN:
            U, F, W, M = (P[f'{k}_{b}'] for k in ('vai', 'khuyu', 'co_tay', 'ban_tay')); l1, l2 = s.tay[b]; f0 = don(W-F); T = P.get(f'ngon_giua_{b}_1', M+f0*.12*l2); D = P.get(f'ngon_giua_{b}_2', T+f0*.18*l2)
            r1, r2 = do(f'vai_{b}', 1, U, F, l1*.18*rong), do(f'khuyu_{b}', 1, F, W, l2*.155*rong)
            q = np.concatenate([x for x in (do(f'co_tay_{b}'), do(f'ban_tay_{b}')) if x is not None] or [np.zeros((0, 3))])
            if len(q): rong_t, day = (np.percentile(q[:, 1], 95)-np.percentile(q[:, 1], 5))/2, (np.percentile(q[:, 2], 95)-np.percentile(q[:, 2], 5))/2
            else: rong_t, day = max(l2*.18, r2*1.15), max(l2*.085, r2*.62)
            them(f'vai_{b}', U, F, r1, (r1+r2)/2); them(f'khuyu_{b}', F, W, (r1+r2)/2, r2*.8); s_ = np.linalg.norm(T-W)
            them(f'co_tay_{b}', W+f0*day*.6, T-f0*day*.6, (min(day, rong_t), rong_t, day)); setattr(s, f'_ban_{b}', (rong_t, day, s_)); s._dn = float(np.linalg.norm(D-T)*2.05)
            g1 = do(f'hang_{b}', 1, P[f'hang_{b}'], P[f'goi_{b}'], s.chan[b][0]*.2*rong); g2 = do(f'goi_{b}', 1, P[f'goi_{b}'], P[f'co_chan_{b}'], s.chan[b][1]*.16*rong)
            them(f'hang_{b}', P[f'hang_{b}'], P[f'goi_{b}'], g1, (g1+g2)/2); them(f'goi_{b}', P[f'goi_{b}'], P[f'co_chan_{b}'], (g1+g2)/2, g2*.85)
            q = do(f'co_chan_{b}'); m = do(f'mui_chan_{b}'); C, N = P[f'co_chan_{b}'], P[f'mui_chan_{b}']
            if q is not None and m is not None: q = np.concatenate([q, m])
            if q is not None: lo, hi = np.percentile(q, 2, 0), np.percentile(q, 98, 0); rf = A_((hi[0]-lo[0])/2, (hi[0]-lo[0])/2, max((hi[2]-lo[2])/2, .01)); rf[2] = min(rf[2], max(C[2], .02)*.75); x = (lo[0]+hi[0])/2; a_, b_ = A_(x, hi[1]-rf[1], rf[2]), A_(x, lo[1]+rf[1], rf[2])
            else: h = max(C[2], .02)*.55; rf = A_(max(g2*.95, h), h, h); a_, b_ = A_(C[0], C[1]+h*.7, h), A_(N[0], N[1]-h*.6, h)
            them(f'co_chan_{b}', a_, b_, rf)
        s.theo_khop = {}
        for i, q in enumerate(s.khoi): s.theo_khop.setdefault(q[0], []).append(i)
        s._bao_()

    def _bao_(s):
        s._mau_day = [_mau_khoi(q) for q in s.khoi]; s._mau_thua = [_mau_khoi(q, 4, 5) for q in s.khoi]; s._mau = s._mau_day
        if len(s.mu):      # mũ: lấy đúng điểm mép vành thật, không lấy điểm của đĩa gần đúng
            W = s.mu-s.P['dau']
            for i in s.theo_khop['dau'][1:]:
                _, c, _, r, _ = s.khoi[i]; q = W[np.abs(W[:, 2]-c[2]) <= r[2]+1e-6]; a = np.arctan2(q[:, 1]-c[1], q[:, 0]-c[0]); d = np.hypot(q[:, 0]-c[0], q[:, 1]-c[1])
                for ten, n in (('_mau_day', 32), ('_mau_thua', 24)):
                    o = ((a+math.pi)/(2*math.pi)*n).astype(int) % n; getattr(s, ten)[i] = np.stack([q[j][d[j].argmax()] for j in (np.flatnonzero(o == u) for u in range(n)) if len(j)])
        s._cau = [((q[1]+q[2])/2, float(np.linalg.norm(q[2]-q[1])/2+max(q[3].max(), q[4].max())*1.001+1e-6)) for q in s.khoi]      # cầu bao, để bỏ qua nhanh cặp khối ở xa nhau

    def _tay_(s):
        """Trục bàn tay ở tư thế gốc: f hướng ngón, n hướng lòng bàn tay (xuống), và các điểm bám."""
        s.f0, s.n0, s.bam = {}, {}, {}
        for b in BEN:
            W = s.P[f'co_tay_{b}']; rong, day, dai = getattr(s, f'_ban_{b}'); f = don(s.P.get(f'ngon_giua_{b}_1', s.P[f'ban_tay_{b}'])-W); n = A_(0, 0, -1); n = don(n-(n @ f)*f); s.f0[b], s.n0[b] = f, n
            kt = next(q for q in s.khoi if q[0] == f'co_tay_{b}'); d = kt[3][2]
            s.bam.update({f'long_{b}': f*dai*.66+n*d, f'mu_{b}': f*dai*.6-n*d, f'nam_{b}': f*(dai+s._dn*.12)+n*d*.2, f'ngon_{b}': f*(dai+s._dn*.62)+n*d*.45})
        s.dai_ban = getattr(s, '_ban_P')[2]; s.day_ban = getattr(s, '_ban_P')[1]; s.rong_ban = getattr(s, '_ban_P')[0]

    def _diem(s, them):
        """Các chỗ trên mặt da theo trục khớp: {tên: (khớp, vị trí, pháp tuyến ra ngoài)}."""
        s.cho = {}; c, r = s.dau_c, s.dau_r
        def d(ten, khop, tu, huong): p, n = s.ra_mat(khop, tu, don(A_(*huong))); s.cho[ten] = (khop, p, n)
        d('mieng', 'dau', c, (0, -1, -.42)); d('cam', 'dau', c, (0, -.62, -1)); d('tran', 'dau', c, (0, -1, .62)); d('dinh_dau', 'dau', c, (0, 0, 1)); d('gay', 'dau', c, (0, 1, -.35))
        for b, g in (('T', 1), ('P', -1)):
            d(f'mat_{b}', 'dau', c, (g*.42, -1, .12)); d(f'ma_{b}', 'dau', c, (g*.75, -1, -.38)); d(f'tai_{b}', 'dau', c, (g, 0, 0)); d(f'gay_{b}', 'dau', c, (g*.6, 1, .1)); d(f'thai_duong_{b}', 'dau', c, (g*.8, -.75, .42))
            for ten, k, h in ((f'hong_{b}', 'hong', (g, -.25, 0)), (f'eo_{b}', 'lung', (g, 0, 0)), (f'suon_{b}', 'nguc', (g, -.4, 0))): d(ten, k, s._tam(k), h)
        for ten, k, h in (('bung', 'lung', (0, -1, 0)), ('nguc', 'nguc', (0, -1, 0)), ('lung', 'lung', (0, 1, 0)), ('lung_tren', 'nguc', (0, 1, 0))): d(ten, k, s._tam(k), h)
        for ten, p in them.items():
            if ten in s.cho: k = s.cho[ten][0]; s.cho[ten] = (k, np.array(p, float)-s.P[k], s.cho[ten][2])

    def _buong(s):
        """Dáng tay buông riêng của người này: bụng to, vai hẹp thì tay dang ra vừa đủ để không lún vào thân."""
        s.buong = dict(BUONG)
        if s.bon_chan: s.buong = {k: (0, 0, 0) for k in BUONG}; return
        for b, g in (('T', 1), ('P', -1)):
            for y in range(77, 5, -4):
                d = {f'vai_{b}': quay(0, g*y, -g*3), f'khuyu_{b}': quay(0, 0, -g*14)}; the = s.the(d, s.P['hong'], I3)
                if max(do_sau(s, the, D, ('hong', 'lung', 'nguc', 'dau')) for k, D in mat_ngoai(s, the, [k for k in s.theo_khop if k not in (f'khuyu_{b}', f'co_tay_{b}')])) < .001*s.cao: break
            s.buong[f'vai_{b}'] = (0, g*(y-(3 if y < 77 else 0)), -g*3)

    def day_ra(s, the, dang, ben, k=1., nhe=False):
        """Cẳng, bàn tay đang lún vào thân mình thì xoay cả cánh tay ở khớp vai ra ngoài vừa đủ. k 0..1: phần được phép sửa. nhe: chỉ dạt nhẹ, lún quá sâu thì thôi, để khung này sang khung kia luôn liền."""
        v = f'vai_{ben}'; bo = [q for q in s.theo_khop if q not in (f'khuyu_{ben}', f'co_tay_{ben}')]
        for _ in range(3):
            D = np.concatenate([q for _, q in mat_ngoai(s, the, bo)]); tot = None; c = D.mean(0); x = D-c; r = math.sqrt(float((x*x).sum(1).max()))
            for q, (o, ro) in zip(s.khoi, s._cau):
                if q[0] in ('hong', 'lung', 'nguc', 'dau'):
                    p, R = the[q[0]]; x, y, z = (c-p-R @ o).tolist()
                    if x*x+y*y+z*z >= (r+ro)**2: continue      # xa hẳn, không lún
                    x = sdf_khoi(q, (D-p) @ R); j = int(x.argmin())
                    if tot is None or x[j] < tot[0]: tot = (float(x[j]), j, q, p, R)
            if tot is None: return
            sau = -tot[0]-.004*s.cao
            if sau <= 0: return
            P = D[tot[1]]; q, p, R = tot[2:]; e = s.cao*1e-3; g = don(R @ A_(*[sdf_khoi(q, ((P-p) @ R+e*np.eye(3)[i])[None])[0]-sdf_khoi(q, ((P-p) @ R-e*np.eye(3)[i])[None])[0] for i in range(3)])); o, Rv = the[v]; t = P-o; tr = cheo(t, g); n = np.linalg.norm(tr)
            if n < .15*np.linalg.norm(t): return
            a = (min(.12, sau/np.linalg.norm(t)*max(0., 1-sau/(.07*s.cao))) if nhe else .5); a = min(a, sau*np.linalg.norm(t)/n/max(np.linalg.norm(t), 1e-6)*k*1.1); Q = ma_tran(np.r_[math.cos(a/2), tr/n*math.sin(a/2)]); dang[v] = the[s.cha[v]][1].T @ Q @ Rv; s.cap_nhat(the, dang, v)

    def _tam(s, k): q = s.khoi[s.theo_khop[k][0]]; return (q[1]+q[2])/2

    def ra_mat(s, khop, tu, huong):
        """Từ điểm tu (trong trục khớp) đi theo huong tới mặt khối của khớp: (điểm, pháp tuyến)."""
        lo, hi = 0., s.cao; ds = [(s.P[khop]-s.P[k], s.khoi[s.theo_khop[k][0]]) for k in (THAN_MINH[:3] if khop in THAN_MINH[:3] else (khop,))]      # ba khối thân tính chung, tay không lún vào khối bên cạnh
        kc = lambda p: min(sdf_khoi(q, (p+o)[None])[0] for o, q in ds); f = lambda t: kc(tu+huong*t)
        for _ in range(40): m = (lo+hi)/2; lo, hi = (m, hi) if f(m) < 0 else (lo, m)
        p = tu+huong*hi; e = s.cao*1e-4; n = don([kc(p+e*np.eye(3)[i])-kc(p-e*np.eye(3)[i]) for i in range(3)]); return p, n

    def the(s, dang, goc_p, goc_R):
        """Tư thế: dang {khớp: ma trận trong trục cha}; goc_p, goc_R: khớp hông trong không gian. -> {khớp: (điểm, ma trận)}."""
        ra = {'hong': (np.asarray(goc_p, float), goc_R)}
        for k in s.thu_tu[1:]:
            p, R = ra[s.cha[k]]; ra[k] = (p+R @ s.lech[k], R @ dang[k] if k in dang else R)
        return ra

    def cap_nhat(s, the, dang, tu):
        """Tính lại nhánh từ khớp tu trở ra."""
        ds = [tu]
        for k in ds:
            p, R = the[s.cha[k]]; the[k] = (p+R @ s.lech[k], R @ dang[k] if k in dang else R); ds += s.con.get(k, [])

    # IK hai xương
    def ik(s, the, dang, chi, ben, W, Rw, cuc, xoan=.5):
        """Đưa cổ tay (chi='tay') hoặc cổ chân tới W, bàn theo ma trận Rw. cuc: hướng khuỷu/gối trong không gian. Trả về ({khớp: ma trận}, phần với quá)."""
        a, b, c = [f'{k}_{ben}' for k in (('vai', 'khuyu', 'co_tay') if chi == 'tay' else ('hang', 'goi', 'co_chan'))]; l1, l2 = (s.tay if chi == 'tay' else s.chan)[ben]
        S = the[a][0]; Rc = the[s.cha[a]][1]; v = W-S; d = np.linalg.norm(v); h = don(v, (0, 0, -1)); qua = max(0., d-(l1+l2)*.9985); d_ = min(max(d, abs(l1-l2)*1.02+.09*(l1+l2)), (l1+l2)*.9985)
        x = (l1*l1-l2*l2+d_*d_)/(2*d_); y = math.sqrt(max(0., l1*l1-x*x)); p = cuc-(cuc @ h)*h; p = don(p) if np.linalg.norm(p) > 1e-4 else khung(h, A_(.3, .7, -.6))[:, 1]
        E = S+h*x+p*y; Wt = S+h*d_; u, l = don(E-S), don(Wt-E); gap0 = A_(0, -1, 0) if chi == 'tay' else A_(0, 1, 0)      # phía khớp gập được ở tư thế gốc
        u0, l0 = don(s.lech[b]), don(s.lech[c]); Fu, Fu0 = khung(u, -p), khung(u0, gap0); Ru = Fu @ Fu0.T
        n, n0 = Fu[:, 2], Fu0[:, 2]; Rl = np.stack([l, cheo(n, l), n], 1) @ np.stack([l0, cheo(n0, l0), n0], 1).T
        if Rw is not None and xoan:      # một phần xoay của bàn chuyển lên cẳng, cho cổ tay khỏi vặn
            q = quat(Rl.T @ Rw); g = 2*math.atan2(float(q[1:] @ l0), q[0]); g = (g+math.pi) % (2*math.pi)-math.pi; g *= xoan*min(1., 2.9/max(abs(g), 1e-6)) if abs(g) > 2.9 else xoan
            Rl = Rl @ ma_tran(np.r_[math.cos(g/2), l0*math.sin(g/2)])
        return {a: Rc.T @ Ru, b: Ru.T @ Rl, c: I3 if Rw is None else Rl.T @ Rw}, qua

    def xoay_tay(s, ben, f, n):
        """Ma trận bàn tay để ngón chỉ theo f, lòng bàn tay hướng về n."""
        f, n = np.asarray(f, float), np.asarray(n, float); return khung(n, f) @ khung(s.n0[ben], s.f0[ben]).T

    def ngon(s, ben, nam=0., ban_kinh=None, xoe=0.):
        """Góc các ngón: nam 0 duỗi .. 1 nắm đấm; ban_kinh: nắm quanh vật tròn cỡ đó (mét)."""
        if ban_kinh is not None: nam = min(1., max(.12, math.degrees(s._dn/max(ban_kinh+s.day_ban*.4, 1e-3))/175))
        g = 1 if ben == 'T' else -1; ra = {}
        for i, k in enumerate(('tro', 'giua', 'ut')): ra[f'ngon_{k}_{ben}_1'] = (0, g*(82*nam+4), -g*(i-1)*-(6*(1-nam)+16*xoe)); ra[f'ngon_{k}_{ben}_2'] = (0, g*(96*nam+6), 0)
        ra[f'ngon_cai_{ben}_1'] = (0, g*(38*nam), g*(26*nam-14*xoe)); ra[f'ngon_cai_{ben}_2'] = (0, g*8*nam, g*44*nam); return ra


def _mau_khoi(q, nt=5, ng=10):
    """Điểm rải trên mặt khối."""
    _, a, b, ra, rb = q; ra_ = []
    for t in (np.linspace(0, 1, nt) if np.linalg.norm(b-a) > 1e-6 else (0.,)):
        c, r = a+(b-a)*t, ra+(rb-ra)*t; k = np.arange(ng*6); z = 1-2*(k+.5)/len(k); g = k*2.399963; w = np.sqrt(1-z*z); ra_.append(c+np.stack([w*np.cos(g), w*np.sin(g), z], 1)*r)
    p = np.concatenate(ra_); return p[sdf_khoi(q, p) > -min(ra)*.12]


def sdf_khoi(q, p):
    """Khoảng cách có dấu (gần đúng) từ các điểm p tới một khối."""
    _, a, b, ra, rb = q; d = b-a; t = np.clip((p-a) @ d/max(d @ d, 1e-12), 0, 1)[:, None]; r = ra+(rb-ra)*t; v = p-a-t*d
    k0 = np.sqrt(((v/r)**2).sum(1)); k1 = np.sqrt(((v/r**2)**2).sum(1)); return np.where(k0 < 1e-6, -r.min(1), k0*(k0-1)/np.maximum(k1, 1e-9))


def mat_ngoai(than, the, bo=()):
    """Điểm mặt ngoài trong không gian theo khối: [(khớp, Nx3)]."""
    return [(q[0], m @ the[q[0]][1].T+the[q[0]][0]) for q, m in zip(than.khoi, than._mau) if q[0] not in bo]


def do_sau(than, the, diem, khop=None, cau=None):
    """Độ lún sâu nhất của các điểm vào thân (mét, 0 là không lún)."""
    s = 0.
    for q, (c, r) in zip(than.khoi, than._cau):
        if khop is None or q[0] in khop:
            p, R = the[q[0]]
            if cau is not None: v = p+R @ c-cau[0]; m = r+cau[1]
            if cau is not None and v @ v > m*m: continue
            s = max(s, -float(sdf_khoi(q, (diem-p) @ R).min()))
    return s


# ───────────────────────── kịch bản một tương tác ─────────────────────────
def cho(p=(0, 0, 0), xoay=(0, 0, 0), theo=None): return dict(theo=theo, p=tuple(float(v) for v in p), xoay=xoay)
def _R(x): return x if isinstance(x, np.ndarray) else quay(*x)


class Kich:
    def __init__(s, ten, than, dai, bpm=60., lap=False):
        s.ten, s.nv, s.dai, s.bpm, s.lap = ten, list(than), float(dai), float(bpm), lap; n = len(s.nv)
        s.cho = [[(0., 0., 0., 0.)] for _ in range(n)]      # (nhịp, x, y, hướng)
        s.moc = [[] for _ in range(n)]; s.theo_hong = [None]*n; s.dich, s.vat, s.nhin, s.nut = [], {}, [], [{} for _ in range(n)]
        s.buoc = [{b: [] for b in BEN} for _ in range(n)]; s.chan_dat = [True]*n; s.ban_dau = [None]*n; s.tay_nam = [{b: [(0., .18)] for b in BEN} for _ in range(n)]; s.tho = [.25]*n; s.co = [{b: [(0., 0.)] for b in BEN} for _ in range(n)]; s.rong_chan = [1.]*n; s.goi_mo = [0.]*n
        s.bo_qua = set(); s.nam_nhau = {}; s.mem = .015; s.muc_giat = .06; s.mem_luot = None; s.ghi_chu = {}; s._nho, s._cu = {}, {}

    # đặt
    def dung(s, i, x, y, huong=0., t=0.):
        s.cho[i] = sorted([c for c in s.cho[i] if c[0] != t]+[(float(t), float(x), float(y), float(huong))]); s._nho.clear()

    def dang(s, i, t, khop=None, hong=(0, 0, 0)): s.moc[i].append((float(t), dict(khop or {}), tuple(float(v) for v in hong))); s.moc[i].sort(key=lambda m: m[0]); s._nho.clear()

    def tay(s, i, ben, dich, tu, nam, tha, den, bam='long', khuyu=None, lui=None, nam_tay=None, ban_kinh=None, chi='tay', dang=False, co=.85, vong=(.06, .12, 0)):
        """Thêm một đích. bam: 'long' lòng bàn tay, 'nam' mặt nắm đấm, 'ngon' đầu ngón, 'mu' mu bàn tay, hoặc toạ độ trong trục cổ tay."""
        th = s.nv[i]; k = f"{'co_tay' if chi == 'tay' else 'co_chan'}_{ben}"
        b = th.bam[f'{bam}_{ben}'] if isinstance(bam, str) and chi == 'tay' else (-th.P[k]*A_(0, 0, 1) if isinstance(bam, str) else np.asarray(bam, float))
        d = dict(nv=i, khop=k, bam=tuple(float(v) for v in b), ten_bam=bam if isinstance(bam, str) else 'diem', dich=dich, tu=float(tu), nam=float(nam), tha=float(tha), den=float(den), khuyu=khuyu, lui=lui, vong=tuple(vong), **({'dang': True} if dang else {}))
        if chi == 'tay': s._cu[id(d)] = (i, ben, list(s.co[i][ben]), list(s.tay_nam[i][ben]))
        s.dich.append(d); s._nho.clear()
        if chi == 'tay' and co and not (s.lap and nam <= 0):      # co: gập sẵn khuỷu lúc đưa ra và thu về, tay đi vòng trên chứ không quét ngang
            m = s.co[i][ben]; m += [(float(tu), 0.), (tu+.42*(nam-tu), co), (float(nam), co), (float(tha), co), (den-.55*(den-tha), co), (float(den), 0.)]; m.sort(key=lambda q: q[0])
        if chi == 'tay' and (nam_tay is not None or ban_kinh is not None):
            c = nam_tay if ban_kinh is None else min(1., max(.12, math.degrees(th._dn/max(ban_kinh+th.day_ban*.4, 1e-3))/175)); m = s.tay_nam[i][ben]; mo = min(c*.35, .15)
            for q in ((tu, m[-1][1]), (max(tu, nam-.18*(nam-tu)), mo), (nam, c), (tha, c), (min(den, tha+.35*(den-tha)), mo), (den, .18)):
                if s.lap and q[0] in (tu, den) and nam <= 0: continue
                m.append((float(q[0]), q[1]))
            if s.lap and nam <= 0: s.tay_nam[i][ben] = [(0., c)]
            m = s.tay_nam[i][ben]; m.sort(key=lambda q: q[0])
        return d

    def bo(s, d):
        """Gỡ đích vừa thêm (lúc thử chỗ đặt tay), trả lại cả đường gập tay và nắm tay."""
        i, b, s.co[d['nv']][d['khop'][-1]], s.tay_nam[d['nv']][d['khop'][-1]] = s._cu.pop(id(d)); s.dich = [q for q in s.dich if q is not d]; s._nho.clear(); return d

    # đọc theo giờ
    @staticmethod
    def _doan(ds, t, tg=lambda q: q[0]):
        if t <= tg(ds[0]): return ds[0], ds[0], 0.
        for a, b in zip(ds, ds[1:]):
            if t < tg(b): return a, b, muot((t-tg(a))/max(tg(b)-tg(a), 1e-9))
        return ds[-1], ds[-1], 0.

    def cho_tai(s, i, t):
        ds = s.cho[i]
        if t <= ds[0][0]: return ds[0][1:]
        for a, b in zip(ds, ds[1:]):
            if t < b[0]: k = (t-a[0])/(b[0]-a[0]); return tuple(p+(q-p)*k for p, q in zip(a[1:], b[1:]))
        return ds[-1][1:]

    def _dich_cho(s, c, st):
        if c['theo'] is None: p, R = O3, I3
        elif c['theo'][0] == 'cho': x, y, h = s.cho_tai(c['theo'][1], st['t']); p, R = A_(x, y, 0), quay(0, 0, h)
        elif c['theo'][0] == 'nv': p, R = st['the'][c['theo'][1]][c['theo'][2]]
        else: p, R = s._vat(c['theo'][1], st)
        return p+R @ np.asarray(c['p'], float), R @ _R(c['xoay'])

    def _duong(s, ds, t, st):
        if isinstance(ds, dict): return s._dich_cho(ds, st)
        a, b, k = s._doan(ds, t); pa, Ra = s._dich_cho(a[1], st)
        if a is b or k == 0: return pa, Ra
        pb, Rb = s._dich_cho(b[1], st); return pa+(pb-pa)*k, slerp(Ra, Rb, k)

    def _vat(s, ten, st):
        if ten not in st['vat']: st['vat'][ten] = s._duong(s.vat[ten]['duong'], st['t'], st)
        return st['vat'][ten]

    def vat_tai(s, ten, t): st = s.tinh(t); return s._vat(ten, st)

    def _chan(s, i, ben, t):
        """Bàn chân theo các bước: (x, y, hướng, z, độ nhấc 0..1, đang bay)."""
        x, y, h = s.cho_tai(i, 0.); th = s.nv[i]; n = th.P[f'co_chan_{ben}']; v = s.ban_dau[i][ben] if s.ban_dau[i] else None
        if v is None: g = quay(0, 0, h) @ A_(n[0]*s.rong_chan[i], n[1], 0); v = (x+g[0], y+g[1], h)
        v = (*v, 0.) if len(v) < 4 else v
        for a, b, *toi in s.buoc[i][ben]:
            toi = (*toi[:3], toi[4] if len(toi) > 4 else 0., toi[3] if len(toi) > 3 else 1.)
            if t < a: break
            if t < b: k = (t-a)/(b-a); m = muot(k); return (*(p+(q-p)*m for p, q in zip(v, toi[:4])), math.sin(math.pi*k)*toi[4], k)
            v = tuple(toi[:4])
        return (*v, 0., None)

    def di_bo(s, i, tu, den, nhip=.5, ben='T', nhac=1.):
        """Tự đặt bước chân theo đường đi trong s.cho: cứ nhip nhịp một bước, bước cuối khép chân."""
        th = s.nv[i]; n = max(1, round((den-tu)/nhip)); nhip = (den-tu)/n
        for j in range(n):
            a, b = tu+j*nhip, tu+(j+1)*nhip; x, y, h = s.cho_tai(i, min(den, b+nhip*.5)); g = quay(0, 0, h) @ (th.P[f'co_chan_{ben}']*A_(.8*s.rong_chan[i], 1, 0)); s.buoc[i][ben].append((a+nhip*.04, b, x+g[0], y+g[1], h, nhac)); ben = 'P' if ben == 'T' else 'T'
        x, y, h = s.cho_tai(i, den); g = quay(0, 0, h) @ (th.P[f'co_chan_{ben}']*A_(.8*s.rong_chan[i], 1, 0)); s.buoc[i][ben].append((den+.02, den+nhip*.8, x+g[0], y+g[1], h, nhac*.5)); s._nho.clear()

    def di_deu(s, i, nhip=1., ben='T', nhac=1.):
        """Bước đều lặp được: s.cho phải có mốc trước 0 và sau dai. dai chia cho nhip phải chẵn."""
        th = s.nv[i]; n = round(s.dai/nhip); s.ban_dau[i] = {}
        for j in range(-3, n+3):
            b = ben if j % 2 == 0 else ('P' if ben == 'T' else 'T'); x, y, h = s.cho_tai(i, (j+1.5)*nhip); g = quay(0, 0, h) @ (th.P[f'co_chan_{b}']*A_(.75*s.rong_chan[i], 1, 0)); v = (x+g[0], y+g[1], h)
            if j < -1: s.ban_dau[i].setdefault(b, v)
            else: s.buoc[i][b].append(((j+.04)*nhip, (j+1)*nhip, *v, nhac))
        s._nho.clear()

    def _goc(s, i, t, st):
        """Dáng gốc của nhân vật i lúc t, chưa có đích tay chân."""
        th = s.nv[i]; x, y, h = s.cho_tai(i, t); Rz = quay(0, 0, h); dang, hong = {}, O3
        if s.moc[i]:
            a, b, k = s._doan(s.moc[i], t); hong = A_(*a[2])*(1-k)+A_(*b[2])*k
            for kh in {*a[1], *b[1]}: m = th.buong.get(kh, (0, 0, 0)); dang[kh] = slerp(quay(*a[1].get(kh, m)), quay(*b[1].get(kh, m)), k)
        for b, g in (('T', 1), ('P', -1)):
            a_, b_, k = s._doan(s.co[i][b], t); c = a_[1]+(b_[1]-a_[1])*k
            if f'vai_{b}' not in dang: dang[f'vai_{b}'] = slerp(quay(*th.buong[f'vai_{b}']), quay(0, min(70, abs(th.buong[f'vai_{b}'][1]))*g, g*24), c)
            if f'khuyu_{b}' not in dang: dang[f'khuyu_{b}'] = quay(0, 0, -g*(14+100*c))
            a_, b_, k = s._doan(s.tay_nam[i][b], t); nam = a_[1]+(b_[1]-a_[1])*k
            for kh, v in th.ngon(b, nam).items():
                if kh in th.cha: dang.setdefault(kh, quay(*v))
        w = 2*math.pi*(t*60/s.bpm*s.tho[i] if not s.lap else round(max(1, s.dai*60/s.bpm*s.tho[i]))*t/s.dai)+i*1.3; tho = math.sin(w)      # hơi thở nhẹ để không bao giờ đứng hình
        for kh, g in (('nguc', -1.1), ('lung', .5), ('dau', .5)): dang[kh] = dang.get(kh, I3) @ quay(g*tho, 0, 0)
        Rh = Rz @ dang.pop('hong', I3); p = A_(x, y, 0)+Rz @ (th.P['hong']+hong*th.dai_chan)
        if s.theo_hong[i] is not None: p, Rh = s._duong(s.theo_hong[i], t, st)
        chan = {}
        if s.chan_dat[i]:
            for b in BEN:
                fx, fy, fh, fz, nh, k = s._chan(i, b, t); lat = 0. if k is None else (26*math.sin(math.pi*min(1, k*1.6))**2*(k < .62)-14*math.sin(math.pi*max(0, k-.45)/.55)*(k > .45))
                C = th.P[f'co_chan_{b}']; Rf = quay(0, 0, fh) @ quay(lat, 0, 0); P = A_(fx, fy, C[2]+fz+nh*.11*th.dai_chan)
                if k is not None: P[2] += max(0., fz-float((th._mau[th.theo_khop[f'co_chan_{b}'][0]] @ Rf[2]).min())-P[2])      # mũi chân chúc xuống thì nhấc cả bàn lên
                chan[b] = (P, Rf)
            for _ in range(2):       # chân không tới đất thì hạ hông, êm
                ha = 0.
                for b in BEN:
                    H = p+Rh @ (th.P[f'hang_{b}']-th.P['hong']); L = sum(th.chan[b])*.992; v = chan[b][0]-H; ngang = v[0]**2+v[1]**2; m = -v[2]-math.sqrt(max(0., L*L-ngang)); e = .012*L; ha = max(ha, (m+math.sqrt(m*m+e*e))/2)
                p = p-A_(0, 0, ha)
        st['chan'].append(chan); st['dang'].append(dang); st['the'].append(th.the(dang, p, Rh))

    def tinh(s, t):
        """Lời giải ở nhịp t: {'the': [{khớp: (điểm, ma trận)}], 'dang': [{khớp: ma trận trong trục cha}], 'vat', 'qua': [...]}."""
        t = float(t); q = s._nho.get(t)
        if q: return q
        st = dict(t=t, the=[], dang=[], vat={}, chan=[], qua=[], w=[]); thu = sorted(range(len(s.nv)), key=lambda i: s.theo_hong[i] is not None)
        assert thu == list(range(len(s.nv)))
        for i in thu: s._goc(i, t, st)
        for n in s.nhin: s._nhin(n, t, st)
        for i, th in enumerate(s.nv):
            for b, (P, R) in st['chan'][i].items():
                H = st['the'][i]['hong'][1]; d, qua = th.ik(st['the'][i], st['dang'][i], 'chan', b, P, R, R @ A_((.12+s.goi_mo[i])*(1 if b == 'T' else -1), -1, .1)+H @ A_(0, -.6, 0), 0.); st['dang'][i].update(d); th.cap_nhat(st['the'][i], st['dang'][i], f'hang_{b}')
        for j, d in enumerate(s.dich): s._giai(j, d, t, st)
        for i, th in enumerate(s.nv):       # tay không bận chạm gì mà quệt thân mình thì dạt ra
            for b in BEN: m = max((s._sat_cham(d, t) for d in s.dich if d['nv'] == i and d['khop'] == f'co_tay_{b}' and not d.get('dang')), default=0.); m < 1 and th.day_ra(st['the'][i], st['dang'][i], b, 1-m, True)
        for v in s.vat: s._vat(v, st)
        if len(s._nho) > 900: s._nho.clear()
        s._nho[t] = st; return st

    def _nhin(s, n, t, st):
        i, tu, den, dich, muc = n; k = min(muot((t-tu)/.5), muot((den-t)/.5)) if not (s.lap and tu <= 0 and den >= s.dai) else 1.
        if k <= 0: return
        th, T = s.nv[i], st['the'][i]
        if isinstance(dich, int): q, R = st['the'][dich]['dau']; P = q+R @ s.nv[dich].dau_c
        else: P = s._duong(dich, t, st)[0]
        Rn = T['nguc'][1]; v = Rn.T @ (P-(T['dau'][0]+T['dau'][1] @ th.dau_c)); ng = math.degrees(math.atan2(v[0], -v[1])); do = math.degrees(math.atan2(v[2], math.hypot(v[0], v[1])))
        if v[1] > 0: ng *= max(0., 1-(abs(ng)-90)/60)       # ở sau lưng thì thôi, không ngoái gãy cổ
        ng, do = max(-62, min(62, ng))*muc*k, max(-38, min(38, do))*muc*k; dg = st['dang'][i]
        for kh, p in (('co', .4), ('dau', .6)): dg[kh] = quay(0, 0, ng*p) @ quay(-do*p, 0, 0) @ slerp(dg.get(kh, I3), I3, k*.6)
        th.cap_nhat(T, dg, 'co')

    @staticmethod
    def _sat_cham(d, t):
        """1 khi đang chạm, giảm êm về 0 khi còn xa lúc chạm: tay chưa chạm thì được phép dạt ra tránh thân mình."""
        a, b = .35*(d['nam']-d['tu']), .35*(d['den']-d['tha']); return muot(1-(d['nam']-t)/a if a > 0 else 1.) if t < d['nam'] else 1. if t <= d['tha'] else muot(1-(t-d['tha'])/b if b > 0 else 1.)

    def muc_dich(s, d, t):
        """Độ bám 0..1 của một đích lúc t."""
        v = d.get('vao', d['nam']-(.3*(d['nam']-d['tu']) if d['lui'] is not None else 0))       # vao: từ lúc này đi đúng đường đích dù chưa chạm
        if t <= v: return muot((t-d['tu'])/max(v-d['tu'], 1e-6)) if v > d['tu'] else 1.
        ra = d['tha']+(.3*(d['den']-d['tha']) if d['lui'] is not None else 0); return 1. if t <= ra else muot((d['den']-t)/max(d['den']-ra, 1e-6))

    def _giai(s, j, d, t, st):
        w = s.muc_dich(d, t) if d['tu'] <= t <= d['den'] else 0.; st['w'].append(w); st['qua'].append(0.)
        if w <= 0: return
        i = d['nv']; th, T, dg = s.nv[i], st['the'][i], st['dang'][i]; tay = d['khop'].startswith('co_tay'); ben = d['khop'][-1]; P, R = s._duong(d['dich'], t, st)
        if d['lui'] is not None and not d['nam'] <= t <= d['tha']:       # khúc sát chỗ chạm: tay đi thẳng vào, thẳng ra theo lui
            a, b = d['tu']+.45*(d['nam']-d['tu']), d['tha']+.6*(d['den']-d['tha']); P = P+R @ A_(*d['lui'])*(1-muot((t-a)/max(d['nam']-a, 1e-6)) if t < d['nam'] else muot((t-d['tha'])/max(b-d['tha'], 1e-6)))
        W = P-R @ A_(*d['bam']); g = 1 if ben == 'T' else -1; Rn = T['nguc' if tay else 'hong'][1]; c = d['khuyu']
        if c is None: c = (g*.45, .45, -1) if tay else (g*.15, -1, .2)
        cuc, k_ = Rn @ A_(*c), 1.
        if w < 1:       # đưa vào, thu về: bàn tay đi một đường cong êm từ chỗ đang có tới đích, không trộn góc khớp (trộn góc hay lật tay)
            S_, E_, W_ = (T[f'{q}_{ben}'][0] for q in (('vai', 'khuyu', 'co_tay') if tay else ('hang', 'goi', 'co_chan'))); L = sum((th.tay if tay else th.chan)[ben]); v0 = don(W_-S_); e0 = (E_-S_)-((E_-S_) @ v0)*v0; n0 = np.linalg.norm(e0); m0 = muot(n0/(.04*L)); cuc = (e0/max(n0, 1e-9)*m0+Rn @ A_(g*.4, .8, -.4)*(1-m0) if tay else e0/max(n0, 1e-9)*m0+cuc*(1-m0))*(1-w)+don(cuc)*w
            W = W_+(W-W_)*w+(Rn @ A_(g*d['vong'][0], -d['vong'][1], d['vong'][2])*4*w*(1-w)*L if tay else 0); R = slerp(T[d['khop']][1], R, w); k_ = muot(w*5)
        moi, qua = th.ik(T, dg, 'tay' if tay else 'chan', ben, W, R, cuc); st['qua'][-1] = qua
        for k, v in moi.items(): dg[k] = slerp(dg.get(k, I3), v, k_)
        if tay and (d.get('dang') or not d['nam'] <= t <= d['tha']):       # lúc chưa chạm thì cổ tay không gập quá 80 độ
            g_ = s.gap_co_tay(st, i, ben)
            if g_ > 70: dg[d['khop']] = slerp(I3, dg[d['khop']], (70+20*(1-math.exp(-(g_-70)/20)))/g_)
        th.cap_nhat(T, dg, f"{'vai' if tay else 'hang'}_{ben}")

    # tính sẵn
    def diem_bam(s, d, t): p, R = s.tinh(t)['the'][d['nv']][d['khop']]; return p+R @ A_(*d['bam'])

    def dich_tai(s, d, t): return s._duong(d['dich'], t, s.tinh(t))

    def gap_co_tay(s, st, i, ben): f = s.nv[i].f0[ben]; return math.degrees(math.acos(max(-1., min(1., float((st['dang'][i].get(f'co_tay_{ben}', I3) @ f) @ f)))))

    def chon_khuyu(s, goc=(0, -25, 25, -50, 50, 75, 105), buoc=7):
        """Mỗi đích tay thử vài hướng khuỷu, giữ hướng ít lún vào thân và vào người kia nhất."""
        for d in [d for d in s.dich if d['khop'].startswith('co_tay') and d['khuyu'] is None]:
            g = 1 if d['khop'][-1] == 'T' else -1; gio = np.linspace(max(0, d['nam']-.25*(d['nam']-d['tu'])), min(s.dai, d['tha']), buoc); tot = None
            for a in goc:
                a_ = math.radians(a); d['khuyu'] = (g*(.45*math.cos(a_)+math.sin(a_)), .45, -math.cos(a_)+.45*math.sin(a_)); s._nho.clear()
                x = max(sum(v for v in s.xuyen_tai(t, chi_tay=(d['nv'], d['khop'][-1])).values()) for t in gio)+abs(a)*2e-5*s.nv[d['nv']].cao+max(0, max(s.gap_co_tay(s.tinh(t), d['nv'], d['khop'][-1]) for t in gio)-68)*8e-4*s.nv[d['nv']].cao
                if tot is None or x < tot[0]: tot = (x, d['khuyu'])
                if x < 1e-3*s.nv[d['nv']].cao: break
            d['khuyu'] = tuple(round(float(v), 4) for v in tot[1]); s._nho.clear()

    # kiểm
    def xuyen_tai(s, t, chi_tay=None):
        """Độ lún (mét) lúc t: {(nv, khớp, 'nguoi j' | 'than' | tên vật | 'dat'): mét}. chi_tay=(nv, bên): chỉ xét tay đó, cho nhanh."""
        st = s.tinh(t); ra = {}; mn, mc = [], []
        bo = None if chi_tay is None else tuple(f'{q}_{chi_tay[1]}' for q in ('vai', 'khuyu', 'co_tay'))
        for i, th in enumerate(s.nv): mn.append([] if chi_tay and i != chi_tay[0] else mat_ngoai(th, st['the'][i], () if bo is None else [q[0] for q in th.khoi if q[0] not in bo])); mc.append([(st['the'][i][q[0]][0]+st['the'][i][q[0]][1] @ c, r) for q, (c, r) in zip(th.khoi, th._cau) if bo is None or q[0] in bo])
        for i, th in enumerate(s.nv):
            for (k, D), (c_, r_) in zip(mn[i], mc[i]):
                la_tay = k[:-2] in ('vai', 'khuyu', 'co_tay')
                if chi_tay and not (i == chi_tay[0] and la_tay and k[-1] == chi_tay[1]): continue
                def ghi(ten, v):
                    if v > 0 and (i, k, ten) not in s.bo_qua and (i, k[:-2] if k[-2:] in ('_T', '_P') else k, ten) not in s.bo_qua: ra[i, k, ten] = max(v, ra.get((i, k, ten), 0))
                if k[:-2] in ('khuyu', 'co_tay'): ghi('than', do_sau(th, st['the'][i], D, ('hong', 'lung', 'nguc', 'dau'), (c_, r_)))
                for j, o in enumerate(s.nv):
                    if j == i: continue
                    b2 = s.nam_nhau.get((i, k[-1])) if k[:-2] in ('co_tay', 'khuyu') else None; ghi(f'nguoi {j}', do_sau(o, st['the'][j], D, None if b2 is None else [q for q in o.theo_khop if q != f'co_tay_{b2}'], (c_, r_)))
                    if b2: ghi(f'nguoi {j}', do_sau(o, st['the'][j], D, (f'co_tay_{b2}',), (c_, r_))-.75*max(th.rong_ban, o.rong_ban))      # hai bàn tay nắm, áp nhau thì được lồng vào nhau
                for ten, v in s.vat.items():
                    if v.get('chan', True): p, R = st['vat'][ten]; ghi(ten, -float(sdf_vat(v, (D-p) @ R).min()))
                if k.startswith('co_chan') and s.chan_dat[i]: ghi('dat', -float(D[:, 2].min())-.004*th.cao)
        return ra

    def kiem(s, fps=12, cho_phep=None):
        """Kiểm cả tương tác. Lệch chạm cho phép 0,4% bề cao, lún cho phép k.mem lần bề cao người thấp: 1,5% là thường, 3% khi hai thân ép sát nhau (ôm, khoác vai, cõng); cho_phep (mét) đổi mức lún.
        k.mem_luot (chỉ cái ôm): hai cánh tay quệt nhau thoáng qua lúc khép vào, buông ra được lún tới 5,5%, ghi riêng ở 'luot'."""
        N = max(2, round(s.dai*60/s.bpm*fps)); gio = {min(s.dai, j*s.dai/N) for j in range(N+1)}
        for d in s.dich: gio |= {min(s.dai, max(0., d[k])) for k in ('nam', 'tha')}
        nho = min(t.cao for t in s.nv); luot = 0.; giu_ = (max([d['nam'] for d in s.dich], default=0), min([d['tha'] for d in s.dich], default=s.dai)); lech, sau, truot, gap = 0., {}, 0., 0.; loi = []; chan_cu = {}
        for t in sorted(gio):
            st = s.tinh(t)
            for d in s.dich:
                if d['nam'] <= t <= d['tha'] and not d.get('dang'):
                    e = float(np.linalg.norm(s.diem_bam(d, t)-s._duong(d['dich'], t, st)[0]))
                    if e > lech: lech = e; te = (t, d)
            for k, v in s.xuyen_tai(t).items():
                if s.mem_luot and not giu_[0] <= t <= giu_[1] and v < s.mem_luot*nho: luot = max(luot, v); continue      # tay quệt nhau thoáng qua lúc khép vào, buông ra
                if v > sau.get(k, (0, 0))[0]: sau[k] = (v, t)
            for i, th in enumerate(s.nv):
                for b, (P, _) in st['chan'][i].items():
                    if any(d['nv'] == i and d['khop'] == f'co_chan_{b}' and s.muc_dich(d, t) > 0 and d['tu'] <= t <= d['den'] for d in s.dich): continue
                    truot = max(truot, float(np.linalg.norm(st['the'][i][f'co_chan_{b}'][0]-P)))
                for b in BEN:
                    gap = max(gap, s.gap_co_tay(st, i, b))
        muc = cho_phep if cho_phep is not None else s.mem*nho; lun = max((v for v, _ in sau.values()), default=0.)
        if lech > .004*nho: loi.append(f"nhân vật {te[1]['nv']} {te[1]['khop']} hụt đích {lech*100:.1f} cm ở nhịp {te[0]:.2f}")
        for (i, k, ten), (v, t) in sorted(sau.items(), key=lambda q: -q[1][0])[:6]:
            if v > muc: loi.append(f'nhân vật {i} {k} lún vào {ten} {v*100:.1f} cm ở nhịp {t:.2f}')
        if truot > .012*nho: loi.append(f'chân lệch chỗ đặt {truot*100:.1f} cm')
        if gap > 95: loi.append(f'cổ tay gập {gap:.0f} độ')
        return dict(ten=s.ten, luot=round(luot, 4), dat=not loi, cham=round(lech, 5), lun=round(lun, 4), chan=round(truot, 5), co_tay=round(gap, 1), loi=loi)

    def giat(s, fps=24):
        """Cổ tay đổi vận tốc đột ngột nhất giữa hai khung, theo bề cao: êm là dưới .06, ôm dưới .08, đấm đập dưới .09."""
        N = max(3, round(s.dai*60/s.bpm*fps)); S_ = [s.tinh(j*s.dai/N)['the'] for j in range(N+1)]; return max(float(np.linalg.norm(np.diff([q[i][f'co_tay_{b}'][0] for q in S_], 2, axis=0), axis=1).max())/th.cao for i, th in enumerate(s.nv) for b in BEN)

    # xuất
    def nuong(s, fps=24):
        """Giải hết từng khung thành động tác theo hợp đồng: máy ghép chỉ việc phát, không cần giải IK. Thêm 'cho': đường đi (nhịp, x, y, hướng)."""
        N = max(1, round(s.dai*60/s.bpm*fps)); ra = []
        T = [j*s.dai/N for j in range(N+1)]; S_ = [s.tinh(t) for t in T]
        for i, th in enumerate(s.nv):
            moc, truoc = [], {}
            for t, st in zip(T, S_):
                x, y, h = s.cho_tai(i, t); Rz = quay(0, 0, h); p, R = st['the'][i]['hong']; g = {}
                for k, M in [('hong', Rz.T @ R), *st['dang'][i].items()]:
                    if k in th.P: e = goc_euler(M, truoc.get(k)); truoc[k] = e; g[k] = tuple(round(float(v), 3) for v in e)
                moc.append((round(t, 5), g, tuple(round(float(v), 5) for v in (Rz.T @ (p-A_(x, y, 0))-th.P['hong'])/th.dai_chan)))
            cham = []
            for b in BEN:
                if not s.chan_dat[i] or any(d['nv'] == i and d['khop'] == f'co_chan_{b}' for d in s.dich): continue
                a = 0.
                for q in s.buoc[i][b]:
                    if q[0] > a: cham.append((f'co_chan_{b}', round(a, 4), round(min(q[0], s.dai), 4)))
                    a = q[1]
                if a < s.dai: cham.append((f'co_chan_{b}', round(a, 4), s.dai))
            cham += [(d['khop'], max(0., d['nam']), min(s.dai, d['tha'])) for d in s.dich if d['nv'] == i and not d.get('dang')]
            ra.append(dict(ten=s.ten, bpm=s.bpm, lap=s.lap, dai=s.dai, moc=moc, cham=cham, nut={k: list(v) for k, v in s.nut[i].items()}, cho=[(round(t, 5), *(round(float(v), 5) for v in s.cho_tai(i, t))) for t in T]))
        return ra

    def nuong_xuong(s, fps=24):
        """Như nuong() nhưng là mảng: mỗi nhân vật {khớp: (chỗ khớp (N, 3), phép xoay (N, 3, 3))} trong hệ của nhân vật (đã bỏ chỗ đứng và hướng), xoay tính từ tư thế gốc."""
        N = max(1, round(s.dai*60/s.bpm*fps)); ra = [{q: ([], []) for q in th.thu_tu} for th in s.nv]
        for j in range(N+1):
            t = j*s.dai/N; st = s.tinh(t)
            for i in range(len(s.nv)):
                x, y, h = s.cho_tai(i, t); Z = quay(0, 0, h).T
                for q, (p, R) in st['the'][i].items(): ra[i][q][0].append(Z @ (p-A_(x, y, 0))); ra[i][q][1].append(Z @ R)
        return [{q: (np.array(a), np.array(b)) for q, (a, b) in v.items()} for v in ra]

    def nuong_vat(s, fps=24):
        """{tên vật: [(nhịp, (x, y, z), (w, x, y, z))]} từng khung."""
        N = max(1, round(s.dai*60/s.bpm*fps)); ra = {k: [] for k in s.vat}
        for j in range(N+1):
            t = j*s.dai/N; st = s.tinh(t)
            for k, (p, R) in st['vat'].items(): ra[k].append((round(t, 5), tuple(round(float(v), 5) for v in p), tuple(round(float(v), 6) for v in quat(R))))
        return ra

    def lich(s):
        """Danh sách đích dạng dữ liệu thuần (ghi JSON được)."""
        def c(d): return dict(theo=list(d['theo']) if d['theo'] else None, p=[round(float(v), 5) for v in d['p']], xoay=[round(float(v), 3) for v in goc_euler(_R(d['xoay']))])
        return [{**{k: v for k, v in d.items() if k not in ('dich',)}, 'dich': c(d['dich']) if isinstance(d['dich'], dict) else [[float(t), c(q)] for t, q in d['dich']]} for d in s.dich]


def sdf_vat(v, p):
    """Khoảng cách tới vật: 'hop' hộp nửa cạnh kich quanh tam; 'tru' trụ đứng bán kính r cao h, gốc ở đáy; 'vong' vành tròn; 'nang' con nhộng a-b."""
    ra = []
    for q in v['hinh']:
        k = q[0]
        if k == 'hop': d = np.abs(p-A_(*q[1]))-A_(*q[2]); ra.append(np.linalg.norm(np.maximum(d, 0), axis=1)+np.minimum(d.max(1), 0))
        elif k == 'tru': d = np.stack([np.hypot(p[:, 0]-q[1][0], p[:, 1]-q[1][1])-q[2], np.abs(p[:, 2]-q[1][2]-q[3]/2)-q[3]/2], 1); ra.append(np.linalg.norm(np.maximum(d, 0), axis=1)+np.minimum(d.max(1), 0))
        elif k == 'vong': ra.append(np.hypot(np.hypot(p[:, 0], p[:, 1])-q[1], p[:, 2])-q[2])
        elif k == 'nang': a, b = A_(*q[1]), A_(*q[2]); d = b-a; t = np.clip((p-a) @ d/max(d @ d, 1e-12), 0, 1)[:, None]; ra.append(np.linalg.norm(p-a-t*d, axis=1)-q[3])
    return np.min(ra, 0)


# ───────────────────────── tự tính chỗ đứng và dáng với ─────────────────────────
def tay_day(th): return th.dai_tay+th.dai_ban*.66
def cao_vai(th): return float(th.P['vai_P'][2])
def nua_vai(th): return abs(float(th.P['vai_T'][0]-th.P['vai_P'][0]))/2
def day_hong(th): q = th.khoi[th.theo_khop['hong'][0]]; return float(q[3][2]-q[1][2])      # từ khớp hông xuống mặt ngồi
def bung_truoc(th): return max(float(q[3][1]-min(q[1][1], q[2][1])) for q in th.khoi if q[0] in ('hong', 'lung', 'nguc'))
def lung_sau(th): return max(float(q[3][1]+max(q[1][1], q[2][1])) for q in th.khoi if q[0] in ('hong', 'lung', 'nguc'))


def tay_ngan(th): return tay_day(th) < 1.6*(nua_vai(th)+bung_truoc(th))      # thân tròn, tay ngắn: không vòng tay được, phải với thẳng ra trước


def dang_nghieng(gap=0., ngoi=0., xoan=0., nghieng=0.):
    """Dáng thân: gap gập trước (độ), ngoi nhún (phần bề dài chân), xoan xoay ngực, nghieng sang bên. -> (khớp, hông)."""
    return ({'hong': (gap*.34, nghieng*.3, xoan*.25), 'lung': (gap*.33, nghieng*.35, xoan*.35), 'nguc': (gap*.33, nghieng*.35, xoan*.4), 'co': (-gap*.3, -nghieng*.4, -xoan*.5), 'dau': (-gap*.35, -nghieng*.4, -xoan*.5)},
            (0, .34*math.sin(math.radians(gap)), -ngoi))



def vua_tam(k, d, giu=(0, 0, 0), muc=.06):
    """Đích một tay (chân) ngoài tầm thì dời đích về phía vai (hông) vừa đủ. giu: hướng không được dời (vd pháp tuyến bức tường)."""
    if isinstance(d['dich'], dict): d['dich'] = [(d['nam'], d['dich'])]
    j = next(i for i, q in enumerate(k.dich) if q is d); th = k.nv[d['nv']]; goc = f"{'vai' if 'tay' in d['khop'] else 'hang'}_{d['khop'][-1]}"; gio = np.linspace(max(0, d['nam']), min(k.dai, d['tha']), 9); giu = A_(*giu)
    for _ in range(10):
        q, t = max((k.tinh(t)['qua'][j], t) for t in gio)
        if q < 1e-5: break
        st = k.tinh(t); v = don(st['the'][d['nv']][goc][0]-k._duong(d['dich'], t, st)[0]); v = v-(v @ giu)*giu; v = v/max(np.linalg.norm(v)**2, .05)*(q*1.1+1e-4)
        for i, (t_, c) in enumerate(d['dich']): R = I3 if c['theo'] is None else k._dich_cho({**c, 'p': (0, 0, 0), 'xoay': I3}, st)[1]; d['dich'][i] = (t_, {**c, 'p': tuple(A_(*c['p'])+R.T @ v)})
        k._nho.clear()


def keo_vat(k, ten, d):
    """Vật cầm tay đưa quá tầm (đầu to, tay ngắn, miệng xa) thì đường đi của vật dừng lại trong tầm tay. Trả về khoảng còn thiếu (mét)."""
    j = next(i for i, q in enumerate(k.dich) if q is d); ds = k.vat[ten]['duong']; thieu = 0.; vai = f"vai_{d['khop'][-1]}"
    for _ in range(12):
        lon = 0.
        for t in sorted({t for t, _ in ds if d['nam'] <= t <= d['tha']} | set(np.linspace(d['nam'], min(k.dai, d['tha']), 25))):
            q = k.tinh(t)['qua'][j]
            if q < 1e-5: continue
            lon = max(lon, q); st = k.tinh(t); W = k._vat(ten, st)[0]; v = don(st['the'][d['nv']][vai][0]-W)*(q*1.1+1e-4)
            for i, (t_, c) in enumerate(ds):
                if abs(t_-t) < .3 or i+1 < len(ds) and t_ <= t <= ds[i+1][0] or i and ds[i-1][0] <= t <= t_: R = I3 if c['theo'] is None else k._dich_cho({**c, 'p': (0, 0, 0), 'xoay': I3}, st)[1]; ds[i] = (t_, {**c, 'p': tuple(A_(*c['p'])+R.T @ v)})
            k._nho.clear(); thieu += q; break
        if not lon: break
    return thieu


def xich_lai(k, xa=.12):
    """Hai người đứng xa quá tầm tay thì bước lại gần, tới khi chạm được hoặc bụng, mặt sắp chạm nhau."""
    for _ in range(8):
        dong = False
        for i in (0, 1):
            q = max((k.tinh(t)['qua'][j] for j, d in enumerate(k.dich) if d['nv'] == i and not d.get('dang') for t in (d['nam'], (d['nam']+d['tha'])/2, d['tha'])), default=0.)
            if q > 1e-5: g = 1 if i == 0 else -1; k.cho[i] = [(t, x, y-g*(q*1.4+1e-3) if g*y > bung_truoc(k.nv[i])+xa*k.nv[i].dai_tay else y, h) for t, x, y, h in k.cho[i]]; dong = True; k._nho.clear()
        if not dong: break


class _tho_:
    """Lúc dò chỗ đặt tay thì dùng điểm mặt thưa cho nhanh; kiểm cuối vẫn dùng điểm dày."""
    def __init__(s, *nv): s.nv = nv
    def __enter__(s):
        for t in s.nv: t._mau = t._mau_thua
    def __exit__(s, *_):
        for t in s.nv: t._mau = t._mau_day


def chot_cham(k):
    """Chỗ nào thử hết cách vẫn hụt thì chỉ coi là dáng, không khai là chạm; ghi vào k.ghi_chu['khong_cham']."""
    for j, d in enumerate(k.dich):
        if d.get('dang'): continue
        q = max(k.tinh(t)['qua'][j] for t in np.linspace(max(0, d['nam']), min(k.dai, d['tha']), 9))
        if q > .0035*min(t.cao for t in k.nv): d['dang'] = True; k.ghi_chu.setdefault('khong_cham', []).append((d['nv'], d['khop'], round(float(q), 3)))
    k._nho.clear(); return k


def voi(th, cho_dung, dich, gap0=0., thoai=(.36, .86)):
    """Tìm dáng ít cúi, ít nhún nhất để các bàn tay tới được đích. dich: [(bên, điểm trong không gian)]. -> (giá, khớp, hông)."""
    x, y, h = cho_dung; Rz = quay(0, 0, h); tot = None; mot = len(dich) == 1; L = th.dai_tay; g = 1 if dich[0][0] == 'P' else -1
    for xoan in ((0, 9*g, 18*g, 30*g) if mot else (0,)):
        for gap in (gap0-8, gap0, gap0+8, gap0+16, gap0+25, gap0+35, gap0+46, gap0+58):
            for ngoi in (0, .06, .13, .21, .3, .4, .5):
                kh, ho = dang_nghieng(gap, ngoi, xoan); T = th.the({k: quay(*v) for k, v in kh.items() if k != 'hong'}, A_(x, y, 0)+Rz @ (th.P['hong']+A_(*ho)*th.dai_chan), Rz @ quay(*kh['hong']))
                gia = (abs(gap-gap0)/40)**2+(ngoi*2.2)**2+(xoan/60)**2
                for b, P in dich:
                    d = (np.linalg.norm(P-T[f'vai_{b}'][0])-th.dai_ban*.5)/L; gia += 90*max(0, d-thoai[1])**2+14*max(0, thoai[0]-d)**2+(400*(d-.95)+4 if d > .95 else 0)
                if tot is None or gia < tot[0]: tot = (gia, kh, ho)
    return tot


def cao_chung(A, B, da, db, bA, bB, x=0., muon=-.42, hai=False):
    """Độ cao điểm chạm chung hợp cả hai người. da, db: hai người đứng cách điểm chạm bao xa. -> (z, dáng A, dáng B)."""
    tot = None; za, zb = (cao_vai(t)+muon*t.dai_tay for t in (A, B))
    for z in np.linspace(min(za, zb), max(za, zb), 9):
        a = voi(A, (0, da, 0), [(c, A_(-g*x, 0, z)) for c, g in ((bA, 1), ('T' if bA == 'P' else 'P', -1))][:2 if hai else 1]); b = voi(B, (0, -db, 180), [(c, A_(-g*x, 0, z)) for c, g in ((bB, 1), ('T' if bB == 'P' else 'P', -1))][:2 if hai else 1]); g = a[0]+b[0]+.3*((z-za)/A.dai_tay)**2+.3*((z-zb)/B.dai_tay)**2
        if tot is None or g < tot[0]: tot = (g, z, a, b)
    return tot[1:]


def sat(k, t, dat, xa=None, khe=0., lan=12, khop=('hong', 'lung', 'nguc', 'co', 'dau', 'hang_T', 'hang_P', 'goi_T', 'goi_P', 'co_chan_T', 'co_chan_P')):
    """Hai người đứng sát nhau nhất mà thân không lún: dat(d) đặt khoảng cách. -> d."""
    lo, hi = 0., xa or 1.2*max(n.cao for n in k.nv); muc = .003*min(n.cao for n in k.nv)
    def cham(d):
        dat(d); k._nho.clear()
        return any(do_sau(k.nv[1-i], k.tinh(u)['the'][1-i], D, khop) > muc for u in np.atleast_1d(t) for i in (0, 1) for kh, D in mat_ngoai(k.nv[i], k.tinh(u)['the'][i]) if kh in khop)
    for _ in range(lan): m = (lo+hi)/2; lo, hi = (m, hi) if cham(m) else (lo, m)
    dat(hi+khe); k._nho.clear(); return hi+khe


def cham_da(k, i, ben, j, khop, diem, phap, f, t):
    """CHỖ trên da nhân vật j để lòng bàn tay của i áp vào, ngón chỉ theo f (không gian) lúc t."""
    p, R = k.tinh(t)['the'][j][khop]; n = -(R @ phap); f = A_(*f); f = f-(f @ n)*n; return cho(diem, R.T @ k.nv[i].xoay_tay(ben, don(f, R @ A_(0, 0, 1)), n), ('nv', j, khop))


def om_quanh(k, i, ben, j, t, noi, goc, phia, gio, gk=None, **ts):
    """Vòng tay i quanh thân j. noi: [(khớp, lệch cao -1..1)] theo thứ tự ưa; goc: các góc quanh thân tính từ trước mặt j; phia: 1 bên trái j, -1 bên phải.
    Chọn chỗ với tới được, ít lún nhất, vòng sâu nhất. gio: (tu, nam, tha, den)."""
    th, o = k.nv[i], k.nv[j]; gk = gk or (0, -25, 25, -50, 50, 75, 105); T_ = k.tinh(t)['the']; ung = []
    for u, (khop, dz) in enumerate(noi):
        q = o.khoi[o.theo_khop[khop][0]]; c = o._tam(khop)+A_(0, 0, dz*((q[2]-q[1])[2]/2+q[3][2]*.5)); pj, Rj = T_[j][khop]
        for ph in goc:
            a = math.radians(ph); p, n = o.ra_mat(khop, c, A_(phia*math.sin(a), -math.cos(a), 0)); toi = pj+Rj @ p-T_[i][f'vai_{ben}'][0]; xa = np.linalg.norm(toi); g0 = u*.12+abs(ph-max(goc))/300+max(0, xa-th.dai_tay-th.dai_ban*.1)*30/th.cao
            ung += [(g0+w, khop, p, n, f) for f, w in ((Rj @ A_(phia*math.cos(a), math.sin(a), .25), 0), (toi, .08))]       # ngón vòng theo thân, hoặc xuôi theo cánh tay
    def thu(v, goc_k):
        g0, khop, p, n, f = v; D = cham_da(k, i, ben, j, khop, p, n, f, t); d = k.tay(i, ben, D, *gio, **ts); k.chon_khuyu(goc_k, 1); st = k.tinh(t); x = k.xuyen_tai(t, (i, ben))
        gia = g0+st['qua'][len(k.dich)-1]*200/th.cao+sum(max(0, y-.008*th.cao) for y in x.values())*45/th.cao+max(0, k.gap_co_tay(st, i, ben)-72)/30; k.bo(d); k._nho.clear(); return gia, D, d['khuyu']
    ung.sort(key=lambda v: v[0]); so = []
    for m, v in enumerate(ung):       # lượt đầu thử nhanh một hướng khuỷu, lượt sau thử kỹ bốn chỗ khá nhất
        if len(so) > 5 and v[0] > sorted(x[0] for x in so)[3]: break
        so.append((thu(v, gk[:1])[0], m))
    tot = min((thu(ung[m], gk) for _, m in sorted(so)[:4]), key=lambda x: x[0])
    k.tay(i, ben, tot[1], *gio, khuyu=tot[2], **ts); return tot[0]


def huong_ngon(P, vai, n, len_=.35):
    """Ngón chỉ xuôi theo cánh tay, hơi ngửa lên, trong mặt phẳng lòng bàn tay n."""
    f = don(A_(*P)-A_(*vai))+A_(0, 0, len_); return f-(f @ n)*n


def long_ban(P, vai, truoc):
    """Lòng bàn tay hướng về phía truoc, ngả theo cánh tay một phần cho cổ tay đỡ gập."""
    return don(A_(*truoc)+.7*don(A_(*P)-A_(*vai)))


def vai_o(th, v, cho_dung, ben):
    x, y, h = cho_dung; return th.the({q: quay(*w) for q, w in v[1].items() if q != 'hong'}, A_(x, y, 0)+quay(0, 0, h) @ (th.P['hong']+A_(*v[2])*th.dai_chan), quay(0, 0, h) @ quay(*v[1]['hong']))[f'vai_{ben}'][0]


def chon_cho(k, i, ben, j, t, ung, gio, **ts):
    """Áp lòng bàn tay của i lên một chỗ trên người j, chọn trong ung = [(khớp, điểm trong khối, hướng ra, hướng ngón trong trục khớp hoặc None là xuôi theo cánh tay, phạt)] chỗ với tới và ít lún nhất."""
    th, o = k.nv[i], k.nv[j]; tot = None
    for khop, tu, h, f, phat in ung:
        p, m = o.ra_mat(khop, tu, don(A_(*h))); T_ = k.tinh(t)['the'][j][khop]; D = cham_da(k, i, ben, j, khop, p, m, T_[1] @ A_(*f) if f else T_[0]+T_[1] @ p-k.tinh(t)['the'][i][f'vai_{ben}'][0], t); d = k.tay(i, ben, D, *gio); k.chon_khuyu(buoc=2); st = k.tinh(t); v = k.xuyen_tai(t, (i, ben))
        gia = st['qua'][len(k.dich)-1]*200/th.cao+sum(max(0, x-.008*th.cao) for x in v.values())*45/th.cao+phat+max(0, k.gap_co_tay(st, i, ben)-72)/30; k.bo(d); k._nho.clear()
        if tot is None or gia < tot[0]: tot = (gia, D, d['khuyu'])
    k.tay(i, ben, tot[1], *gio, khuyu=tot[2], **ts); return tot[0]


KHUYU_THU = ((.45, .45, -1), (.9, .3, -.6), (1.2, .1, -.1), (1.2, .1, .5), (.5, -.3, -1), (1.1, -.4, -.2))


def cho_truoc(A, B, V, z, dmin=0., bat_buoc=True):
    """Hai người đối mặt, mỗi tay gặp tay kia ở trước mặt: tìm chỗ gặp mà cẳng tay không quệt bụng, ngực mình (thân tròn thì tay phải dạt ra ngoài).
    V: dáng thân (khớp, hông) mỗi người; dmin: khoảng cách gần nhất giữa hai người; bat_buoc: không với tới nhau thì báo lỗi. -> (x ngang, da, db, z, khuỷu A, khuỷu B, giá)."""
    def do(th, v, o, x, z):
        """Các chỗ y thử được: [(y, giá, khuỷu)]."""
        dg0 = {q: quay(*w) for q, w in v[0].items() if q != 'hong'}; the0 = th.the(dg0, th.P['hong']+A_(*v[1])*th.dai_chan, quay(*v[0]['hong'])); S = the0['vai_T'][0]; ra = []; Rn = the0['nguc'][1]; bo = [q for q in th.theo_khop if q not in ('khuyu_T', 'co_tay_T')]; ds = [i for i, q in enumerate(th.khoi) if q[0] in ('khuyu_T', 'co_tay_T')]
        for y in (.95, .87, .78, .68, .56, .44):
            P = A_(x, S[1]-y*tay_day(th), z); xa = np.linalg.norm(P-S)
            if xa > .97*tay_day(th): continue
            n_ = long_ban(P, S, (0, -1, 0)); R = th.xoay_tay('T', huong_ngon(P, S, n_, .5), n_); tot = None
            for m, kh in enumerate(KHUYU_THU):
                dg, T = dict(dg0), dict(the0); moi, qua = th.ik(T, dg, 'tay', 'T', P-R @ th.bam['long_T'], R, Rn @ A_(*kh)); dg.update(moi); th.cap_nhat(T, dg, 'vai_T')
                lun = sum(max(0, do_sau(th, T, D, ('hong', 'lung', 'nguc', 'dau'), (T[th.khoi[i][0]][0]+T[th.khoi[i][0]][1] @ th._cau[i][0], th._cau[i][1]))-.004*th.cao) for i, (_, D) in zip(ds, mat_ngoai(th, T, bo)))
                f = dg['co_tay_T'] @ th.f0['T']; gap = math.degrees(math.acos(max(-1, min(1, float(f @ th.f0['T']))))); c = (qua*200+lun*60)/th.cao+max(0, gap-70)/10+m*.01+abs(y-.75)*.3+max(0, bung_truoc(th)+.95*o.dai_ban+P[1])*16/th.cao      # chừa chỗ cho bàn tay người kia trước bụng mình
                if tot is None or c < tot[0]: tot = (c, kh)
            ra.append((-P[1], *tot))
        return ra
    tot = None; L = min(A.dai_tay, B.dai_tay); nho = (nua_vai(A)+nua_vai(B))/2
    for dz in (0, .16, -.16, .32, -.32):
        for x in np.linspace(.7*nho, nho+.75*L, 7):
            a, b = (do(t, v, o, x, z+dz*L) for t, v, o in ((A, V[0], B), (B, V[1], A)))
            for ya, ca, ka in a:
                for yb, cb, kb in b:
                    c = ca+cb+max(0, dmin-ya-yb)*25/min(A.cao, B.cao)+abs(dz)*.4+(x-.7*nho)/L*.15
                    if tot is None or c < tot[0]: tot = (c, float(x), float(ya), float(yb), z+dz*L, ka, kb)
    if tot is None or bat_buoc and tot[2]+tot[3] < dmin*.9: raise ValueError('hai nhân vật này chênh nhau quá nhiều hoặc tay quá ngắn nên tay không chạm được nhau, hãy đổi một người')
    return (*tot[1:], tot[0])


def _ne_dau(A, B, V, goc):
    """Mõm dài, đầu to thì mỗi người ngoảnh sang trái mình một chút cho hai mặt né nhau."""
    if A.dau_r[1]+B.dau_r[1] < 1.15*(bung_truoc(A)+bung_truoc(B)): return V
    return [({**v[0], 'co': tuple(A_(*v[0]['co'])+A_(-4, 0, goc*.35)), 'dau': tuple(A_(*v[0]['dau'])+A_(-3, 0, goc*.65))}, v[1]) for v in V]


def sat_dang(A, B, V):
    """Khoảng cách gần nhất khi hai người đứng dáng V đối mặt nhau."""
    k = _doi_mat('', A, B, 1, 1, 1.)      # đầu còn quay nhìn nhau, nghiêng qua lại nên thử cả hai phía
    for i in (0, 1):
        for t, z in ((0, -16), (.5, 0), (1, 16)): k.dang(i, t, {**V[i][0], 'dau': tuple(A_(*V[i][0].get('dau', (0, 0, 0)))+A_(3, z*.3, z))}, V[i][1])
    def dat(d): k.dung(0, 0, d/2, 0); k.dung(1, 0, -d/2, 180)
    return sat(k, (0, .5, 1), dat)


def _dung_im(k, i, t0, t1): k.dang(i, t0); k.dang(i, t1)
def _giu(k, i, v, *gio):
    for t in gio: k.dang(i, t, v[1], v[2])
def _nhin_nhau(k, muc=.8): k.nhin += [(0, 0, k.dai, 1, muc), (1, 0, k.dai, 0, muc)]
def _vui(k, *ds, muc=1.):
    for i in ds: k.nut[i].update(cuoi=[(0, .35), (min(.6, k.dai*.2), muc), (k.dai, .6)], may=[(0, 0), (.6, .3), (k.dai, .1)])


# ───────────────────────── một mình với đồ vật ─────────────────────────
def _coc(th, r=None, cao=None):
    r = r or min(th.dai_ban*.42, th.rong_ban*1.1); h = cao or max(r*2.3, th.rong_ban*2.1); return dict(loai='coc', r=r, cao=h, hinh=[('tru', (0, 0, 0), r, h)])


def cam(A, ban=None, vat=None, nhip=4.):
    """Cầm một vật trên bàn đưa lên trước ngực. ban: độ cao mặt bàn; vat: (bán kính, cao)."""
    k = Kich('cầm', [A], nhip); L = tay_day(A); v = _coc(A, *(vat or ())); r, h = v['r'], v['cao']; z = ban if ban is not None else A.P['hong'][2]*.98
    x, y = -nua_vai(A)*.75, -max(bung_truoc(A)+r*2.5, .62*L); t1, t2 = nhip*.33, nhip*.6; e = 0.
    k.vat['coc'] = {**v, 'chan': False}; k.vat['ban'] = dict(loai='ban', cao=z, duong=cho((0, y, 0)), hinh=[('hop', (0, -L*.22, z-.02*A.cao), (L*.75, L*.19, .02*A.cao))])
    R0 = A.xoay_tay('P', (.35, -1, .05), (1, .35, 0)); tay = cho(A_(*(R0 @ A.n0['P']))*-r+A_(0, 0, h*.55), R0, ('vat', 'coc')); dat = cho((x, y, z)); nang = cho((x*.55, -max(.5*L, bung_truoc(A)+r*1.6), cao_vai(A)-.32*L))
    k.vat['coc']['duong'] = [(0, dat), (t1+.12, dat), (t2+.2, nang), (nhip, nang)]
    v0 = voi(A, (0, 0, 0), [('P', A_(x, y, z+h/2))]); v1 = voi(A, (0, 0, 0), [('P', A_(*nang['p']))]); k.dang(0, 0); _giu(k, 0, v0, t1, t1+.12); _giu(k, 0, v1, t2+.2, nhip)
    k.tay(0, 'P', tay, .15, t1, nhip, nhip+1, ban_kinh=r, lui=(0, 0, r*1.2), vong=(.1, -.04, .2)); k.nhin.append((0, 0, nhip+1, ('vat_', 'coc'), .8)); k.nhin[-1] = (0, 0, nhip+1, cho((0, 0, h/2), theo=('vat', 'coc')), .8); k.chon_khuyu(); keo_vat(k, 'coc', k.dich[0]); return k


def uong(A, ban=None, vat=None, nhip=6.):
    """Cầm cốc trên bàn, đưa lên miệng uống, đặt xuống."""
    k = cam(A, ban, vat, nhip); k.ten = 'uống'; c = k.vat['coc']; r, h = c['r'], c['cao']; dat = c['duong'][0][1]; t = [nhip*u for u in (.2, .23, .4, .48, .65, .73, .85)]; k.moc[0] = []; k.dich = []; k.tay_nam[0]['P'] = [(0., .18)]; k.co[0]['P'] = [(0., 0.)]; k.nhin = []
    kh, m, n = A.cho['mieng']; doc = lambda goc: cho(m+n*r*.06-quay(-goc, 0, 0) @ A_(0, r, h), quay(-goc, 0, 0), ('nv', 0, kh)); gan = cho(m+A_(0, -r*2.6, -h*1.25), theo=('nv', 0, kh))
    c['duong'] = [(0, dat), (t[1], dat), (t[2]-.25, gan), (t[2], doc(12)), (t[3], doc(38)), (t[4], doc(46)), (t[5], gan), (t[6]-.02, dat), (nhip, dat)]
    x, y, z = dat['p']; v0 = voi(A, (0, 0, 0), [('P', A_(x, y, z+h/2))]); k.dang(0, 0); _giu(k, 0, v0, t[0], t[1]); k.dang(0, t[2], {'dau': (0, 0, 0)}); k.dang(0, t[3], {'dau': (-14, 0, 0), 'co': (-5, 0, 0), 'nguc': (-3, 0, 0)}); k.dang(0, t[4], {'dau': (-24, 0, 0), 'co': (-9, 0, 0), 'nguc': (-5, 0, 0)}); k.dang(0, t[5]); _giu(k, 0, v0, t[6], t[6]+.05); k.dang(0, nhip)
    R0 = A.xoay_tay('P', (.75, -.8, .1), (.8, .75, 0)); k.tay(0, 'P', cho(A_(*(R0 @ A.n0['P']))*-r+A_(0, 0, h*.45), R0, ('vat', 'coc')), .1, t[0], t[6]+.02, nhip, ban_kinh=r, lui=(0, 0, r*1.2), vong=(.1, -.04, .2))
    k.nut[0] = dict(tron=[(t[2]-.3, 0), (t[2], .7), (t[4], .7), (t[5], 0)], nham_mat=[(t[2], 0), (t[3], .5), (t[4], .55), (t[5], 0)], cuoi=[(t[4], 0), (t[5]+.3, .8), (nhip, .7)]); k.nhin = [(0, 0, t[2]-.1, cho((0, 0, h/2), theo=('vat', 'coc')), .7)]; k.chon_khuyu(); m = keo_vat(k, 'coc', k.dich[0]); m > .01*A.cao and k.ghi_chu.update(cach_mieng=round(m, 3)); return k


def go_cua(A, cach=None, lan=3, nhip=4.):
    """Gõ cửa lan cái bằng mặt nắm đấm. cach: chân cách cửa bao xa."""
    return _thu_khe((A,), lambda e: _go_cua(A, cach, lan, nhip, e), (0, .06, .12, .18))


def _go_cua(A, cach, lan, nhip, xa):
    k = Kich('gõ cửa', [A], nhip); L = tay_day(A); d = cach or max(.72*L, bung_truoc(A)+.35*L, A.dau_r[1]+.02*A.cao)+xa*A.cao; z = cao_vai(A)+.02*L; x = -nua_vai(A)*.55; k.vat['cua'] = dict(loai='cua', duong=cho((0, -d, 0)), hinh=[('hop', (0, -.03*A.cao, A.cao*.62), (A.cao*.27, .03*A.cao, A.cao*.62))])
    v = voi(A, (0, 0, 0), [('P', A_(x, -d, z))]); k.dang(0, 0); _giu(k, 0, v, .9, 1.+lan*.42); k.dang(0, nhip-.3); R = A.xoay_tay('P', (0, -1, .12), (.75, 0, -.66)); D = lambda e, w=0.: (cho((x, -d+e, z+w), R))
    ds = [(.55, D(.16*L, .02*L)), (1., D(0))]
    for i in range(lan): t = 1.+i*.42; ds += [(t+.05, D(0))]+([(t+.24, D(.11*L, .015*L)), (t+.42, D(0))] if i < lan-1 else [])
    end = ds[-1][0]; k.tay(0, 'P', ds, .15, 1., end, min(nhip, end+.9), bam='nam', nam_tay=1., lui=tuple(R.T @ A_(0, .1*L, 0))); k.nhin = [(0, 0, nhip, cho((0, -d, cao_vai(A)*1.05)), .5)]; k.chon_khuyu(); k.ghi_chu['tieng'] = [('go_cua', 1.+i*.42) for i in range(lan)]; return k


def _ghe(A, cao=None, sau=None):
    h = cao or A.P['goi_P'][2]*.98; d = sau or A.chan['P'][0]*.95; w = nua_vai(A)*1.0; e = .025*A.cao; return h, d, [('hop', (0, d/2, h-e), (w, d/2, e)), ('hop', (0, d+e, h+cao_vai(A)*.22), (w, e, cao_vai(A)*.22))]


def ngoi_ghe(A, ghe=None, nhip=6., dung_day=True): return _thu_khe((A,), lambda e: _ngoi_ghe(A, ghe, nhip, dung_day, e), (0, 5, 10, 16))


def _ngoi_ghe(A, ghe, nhip, dung_day, cui):
    """Ngồi xuống ghế phía sau, tay đặt lên đùi, rồi đứng lên. ghe: (cao mặt ghế, sâu)."""
    k = Kich('ngồi ghế', [A], nhip); h, d, hinh = _ghe(A, *(ghe or ())); lui = lung_sau(A)*.35+.05*A.dai_chan; k.vat['ghe'] = dict(loai='ghe', cao=h, sau=d, duong=cho((0, lui, 0)), hinh=hinh)
    zh = (h+day_hong(A)-A.P['hong'][2])/A.dai_chan; yh = (lui+min(.62*d, d-1.12*lung_sau(A)-.015*A.cao))/A.dai_chan; t1, t2 = nhip*.12, nhip*.36; t3, t4 = (nhip*.66, nhip*.9) if dung_day else (nhip, nhip+1)
    ngoi = ({'hong': (4, 0, 0), 'lung': (3+cui, 0, 0), 'nguc': (2+cui, 0, 0), 'dau': (-cui, 0, 0)}, (0, yh, zh)); cui, gh = dang_nghieng(46); xuong = lambda u: (gh[0], yh*u, zh*u)
    k.dang(0, 0); k.dang(0, t1, *dang_nghieng(16, .06)); k.dang(0, (t1+t2)/2, cui, xuong(.5)); k.dang(0, t2, dang_nghieng(22)[0], (0, yh, zh)); k.dang(0, t2+.4, *ngoi); k.dang(0, min(t3, nhip), *ngoi)
    if dung_day: k.dang(0, t3+.45, dang_nghieng(42)[0], (0, yh*.97, zh)); k.dang(0, (t3+.45+t4)/2, cui, xuong(.48)); k.dang(0, t4, *dang_nghieng(4)); k.dang(0, nhip)
    if h > A.P['goi_P'][2]*1.12:       # ghế cao quá: chân buông, không chạm đất
        treo = h-A.P['goi_P'][2]*1.02
        for b in BEN: x, y = A.P[f'co_chan_{b}'][:2]; k.buoc[0][b] += [(t1, t2, x, y, 0, .3, treo)]+([(t3+.3, t4, x, y, 0, .3, 0.)] if dung_day else [])
    for b, g in (('T', 1), ('P', -1)):
        chon_cho(k, 0, b, 0, t2+.7, [(f'hang_{b}', A.lech[f'goi_{b}']*u, (g*m, -1, 0), None, q*.05) for q, (u, m) in enumerate(((.72, 0), (.88, 0), (.98, .1), (.9, .5), (.6, .4), (.95, 1.3), (.7, 1.6)))]+[(f'goi_{b}', O3, (g*.1, -1, .5), (-g*.3, 0, -1), .2), (f'goi_{b}', O3, (g*.8, -.8, .3), (-g*.3, 0, -1), .25)], (t1, t2+.7, t3 if dung_day else nhip, t3+1), nam_tay=.25, co=.3)
    k.bo_qua |= {(0, 'hang', 'ghe'), (0, 'hong', 'ghe')}; k.chon_khuyu(); return k


def _lui_vat(k, ten):
    """Vô lăng, tay lái xa quá thì đưa lại gần người."""
    for _ in range(12):
        q, t, j = max((k.tinh(t)['qua'][j], t, j) for t in np.linspace(0, k.dai, 17) for j, d in enumerate(k.dich) if 'tay' in d['khop'])
        if q < 1e-5: break
        st = k.tinh(t); v = don(st['the'][0][f"vai_{k.dich[j]['khop'][-1]}"][0]-k._vat(ten, st)[0])*(q*1.15+1e-4); D = k.vat[ten]['duong']; f = lambda c: {**c, 'p': tuple(A_(*c['p'])+v)}; k.vat[ten]['duong'] = f(D) if isinstance(D, dict) else [(u, f(c)) for u, c in D]; k._nho.clear()


def lai_xe(A, vo_lang=None, ghe=None, nhip=8., bpm=60.):
    """Ngồi lái, hai tay ôm vành lái đánh trái phải, lặp được. vo_lang: (tâm x, y, z, bán kính, độ ngả); ghe: (z mặt ghế, tựa y) so với sàn xe dưới chân."""
    return _thu_khe((A,), lambda e: _lai_xe(A, vo_lang, ghe, nhip, bpm, e), (0, .05, .1))


def _lai_xe(A, vo_lang, ghe, nhip, bpm, xa):
    k = Kich('lái xe', [A], nhip, bpm, True); L = tay_day(A); zg = ghe[0] if ghe else A.dai_chan*.42; zh = zg+day_hong(A); vai = zh+cao_vai(A)-A.P['hong'][2]
    x, y, z, r, nga = vo_lang or (0, -max(.66*L, bung_truoc(A)+.2*L), vai-.4*L, max(nua_vai(A)*.95, A.rong_ban*2.2), 28); y -= xa*A.cao*(vo_lang is None); tr = A.rong_ban*.3; R0 = quay(-(90-nga), 0, 0); G = lambda a: cho((x, y, z), R0 @ quay(0, 0, a))
    k.vat['vo_lang'] = dict(loai='vo_lang', r=r, r_vanh=tr, chan=False, duong=[(nhip*u, G(a)) for u, a in ((0, 0), (.14, 26), (.3, 22), (.5, 0), (.64, -26), (.8, -22), (1, 0))], hinh=[('vong', r, tr)])
    k.vat['ghe'] = dict(loai='ghe_xe', cao=zg, duong=cho((0, -.35*A.chan['P'][0], 0)), hinh=[('hop', (0, .5*A.dai_chan, zg-.03*A.cao), (nua_vai(A)*1.2, .5*A.dai_chan, .03*A.cao))]); ho = (0, .0, (zh-A.P['hong'][2])/A.dai_chan)
    zc = A.P['co_chan_P'][2]; hz = zh+A.P['hang_P'][2]-A.P['hong'][2]-zc; ra = math.sqrt(max((sum(A.chan['P'])*.86)**2-hz*hz, .01)); k.ban_dau[0] = {b: (A.P[f'co_chan_{b}'][0]*1.15, -ra, 0.) for b in BEN}
    for u, n in ((0, 0), (.14, 5), (.3, 4), (.5, 0), (.64, -5), (.8, -4), (1, 0)): k.dang(0, nhip*u, {'hong': (-6, 0, 0), 'lung': (3, n*.5, 0), 'nguc': (5, n*.5, 0), 'dau': (0, -n*.6, n*2.2)}, ho)
    for b, g in (('T', 1), ('P', -1)):
        a = math.radians(22); d = A_(g*math.cos(a), math.sin(a), 0); ph = .72*d+.69*A_(0, 0, 1); f = .69*d-.72*A_(0, 0, 1); k.tay(0, b, cho(d*r+ph*tr, A.xoay_tay(b, f, -ph), ('vat', 'vo_lang')), 0, 0, nhip, nhip, ban_kinh=tr)
    k.bo_qua |= {(0, 'hang', 'ghe'), (0, 'hong', 'ghe')}; _vui(k, 0, muc=.7); k.nut[0]['nhin_x'] = [(0, 0), (nhip*.14, .4), (nhip*.3, .3), (nhip*.5, 0), (nhip*.64, -.4), (nhip*.8, -.3), (nhip, 0)]; k.chon_khuyu(); _lui_vat(k, 'vo_lang'); return k


def cuoi(A, lung_cao=None, rong=None, nhip=4., bpm=100., nhun=.07):
    """Cưỡi thú hay xe máy: ngồi trên lưng tròn, chân hai bên, tay nắm cương hoặc tay lái, nhún theo nhịp, lặp được. rong: bán kính lưng vật cưỡi."""
    k = Kich('cưỡi', [A], nhip, bpm, True); L = tay_day(A); hr = abs(A.P['hang_P'][0]); r = rong or max(hr*1.5, A.dai_chan*.2); top = lung_cao or A.dai_chan*1.2; n = nhun*A.dai_chan; m = []
    for i in range(int(nhip)*2+1): m.append((i/2, cho((0, 0, top-r+(n if i % 2 else 0)), (4 if i % 2 else -3, 0, 0))))
    yt = -max(.6*L, bung_truoc(A)+.14*L); zt = r+day_hong(A)+cao_vai(A)-A.P['hong'][2]-.52*L; rb = A.rong_ban*.3; w = max(nua_vai(A)*.8, A.rong_ban*2)
    k.vat['yen'] = dict(loai='lung_thu', r=r, duong=m, hinh=[('nang', (0, -.45*L, 0), (0, .5*L, 0), r)]); k.vat['tay_lai'] = dict(loai='tay_lai', r=rb, chan=False, duong=cho((0, yt, zt), theo=('vat', 'yen')), hinh=[('nang', (-w*1.4, 0, 0), (w*1.4, 0, 0), rb)])
    k.chan_dat[0] = False; k.theo_hong[0] = [(t/2, cho((0, 0, r+day_hong(A)*(.97 if t % 2 else 1.)+(0 if t % 2 else .15*n)), (6 if t % 2 else 1, 0, 0), ('vat', 'yen'))) for t in range(int(nhip)*2+1)]
    for t in range(int(nhip)*2+1): k.dang(0, t/2, {'lung': (4 if t % 2 else -1, 0, 0), 'nguc': (4 if t % 2 else 0, 0, 0), 'dau': (-7 if t % 2 else 2, 0, 0)})
    for b, g in (('T', 1), ('P', -1)):
        R = A.xoay_tay(b, (0, -1, -.1), (0, -.1, -1)); k.tay(0, b, cho((g*w, 0, rb), R, ('vat', 'tay_lai')), 0, 0, nhip, nhip, ban_kinh=rb)
        s1, q = sum(A.chan[b]), A.khoi[A.theo_khop[f'goi_{b}'][0]]; xc = r+q[3][0]*1.15+.02*A.cao; k.tay(0, b, cho((g*xc, -.12*s1, r-.0*s1-math.sqrt(max((.8*s1)**2-(xc-hr)**2, .01)))), 0, 0, nhip, nhip, chi='chan', bam=(0, 0, 0), khuyu=(g*.8, -1, .1)); k.dich[-1]['dich'] = {**k.dich[-1]['dich'], 'theo': ('vat', 'yen'), 'p': (g*xc, -.1*s1, -math.sqrt(max((.8*s1)**2-(xc-hr)**2, .01))+r*.6), 'xoay': (0, 0, g*8)}
    k.bo_qua |= {(0, 'hong', 'yen'), (0, 'hang', 'yen')}; _vui(k, 0); k.chon_khuyu(); _lui_vat(k, 'tay_lai')
    for d in k.dich:
        if 'chan' in d['khop']: vua_tam(k, d)
    return k


def dua(A, nhip=6.):
    """Dựa lưng vào tường phía sau, một chân chống tường, hai tay chống hông, thở ra rồi nhìn quanh."""
    k = Kich('dựa tường', [A], nhip); k.mem = .02; ds = .2*A.dai_chan; H = A.cao; t1 = nhip*.28; toc = .03*H if 'phu_toc_1' in A.P else 0.      # tóc dài thả sau lưng cần một khe để nằm
    def sau(kh):
        """Chỗ nhô ra sau nhất của từng phần thân."""
        k.moc[0] = []; k.dang(0, 0, kh, (0, .1, -.035)); k._nho.clear(); r = {}
        for kk, P in mat_ngoai(A, k.tinh(0)['the'][0]): r[kk] = max(r.get(kk, -9), float(P[:, 1].max()))
        p_, R_ = k.tinh(0)['the'][0]['dau']; q_, Q_ = k.tinh(0)['the'][0]['hong']; return max(r['hong'], float((q_+A.mong @ Q_.T)[:, 1].max()) if len(A.mong) and not A.bon_chan and getattr(A, 'dai_chan', 0) > .35*A.cao else -9), max(r['lung'], r['nguc']), max(r['dau'], float((p_+A.gay @ R_.T)[:, 1].max()) if len(A.gay) else -9)
    tot = None
    for g1 in range(-16, 21, 2):       # hông và lưng cùng chạm tường: dò độ ngả của hông, độ cong của lưng
        for g2 in (-8, -4, 0, 4, 8):
            kh = {'hong': (g1, 0, 0), 'lung': (g2*.5, 0, 0), 'nguc': (g2*.5, 0, 0), 'co': (-(g1+g2)*.4, 0, 0), 'dau': (-(g1+g2)*.5, 0, 0)}; yh, yl, _ = sau(kh); gia = abs(yh-yl-toc)/H+.0012*abs(g2)+.0006*abs(g1)
            if tot is None or gia < tot[0]: tot = (gia, kh, max(yh, yl+toc))
    _, kh, yt = tot
    dang = lambda c_, x: {**kh, 'co': (kh['co'][0]+c_, 0, x*.3), 'dau': (kh['dau'][0]-c_*.35, 0, x*.7)}
    for c_ in range(0, 65, 4):       # đầu to, tóc búi: cúi cổ ra trước cho đầu không lún vào tường, kể cả lúc ngoái nhìn hai bên
        if max(sau(dang(c_, x))[2] for x in (0, 38, -38))+toc*.5 <= yt-.024*H: break
    yt += ds; dy = ds/A.dai_chan; ho = (0, .1+dy, -.035); k.moc[0] = []; k.dang(0, 0); k.dang(0, t1*.5, *dang_nghieng(6, .03))
    for t, x, n in ((t1, 0, 0), (nhip*.42, 0, 0), (nhip*.52, 38, 2), (nhip*.64, 38, 2), (nhip*.76, -38, -2), (nhip, -38, -2)): k.dang(0, t, {**dang(c_, x), 'nguc': (kh['nguc'][0], 0, n)}, ho)
    k._nho.clear()
    k.vat['tuong'] = dict(loai='tuong', duong=cho((0, yt, 0)), hinh=[('hop', (0, .05*H, H*.75), (H*.9, .05*H, H*.75))]); z = max(A.P['hong'][2]*.93-.03*A.dai_chan, cao_vai(A)-.03*A.dai_chan-.84*tay_day(A))
    c = A.P['co_chan_P']; q = A.khoi[A.theo_khop['co_chan_P'][0]]; got = float(q[1][1]+q[3][1]); R = quay(78, 0, 0); zc = A.P['goi_P'][2]*.6; day = A_(0, (q[1][1]+q[2][1])/2, -c[2]); hp = k.tinh(nhip)['the'][0]['hang_P'][0]
    while np.linalg.norm(A_(c[0], yt, zc)-R @ day-hp) > .96*sum(A.chan['P']) and zc < hp[2]: zc += .02*A.cao
    g_ = .5*A.dai_chan; k.tay(0, 'P', [(t1*.85, cho((c[0], yt-g_*1.25, zc*.75), quay(20, 0, 0))), (t1+.15, cho((c[0], yt-g_*.8, zc), quay(50, 0, 0))), (t1+.7, cho((c[0], yt, zc), R))], t1*.5, t1+.7, nhip, nhip+1, chi='chan', bam=day, khuyu=(-.1, -1, .15)); k.dich[-1]['vao'] = t1*.85
    for b, g in (('T', 1), ('P', -1)):      # hai tay chống hông: chỗ nào trên hông, eo vừa tầm thì đặt
        chon_cho(k, 0, b, 0, nhip*.5, [(q, A._tam(q), (g*h[0], *h[1:]), (-g*f[0], *f[1:]), w) for w, q, h, f in ((0, 'hong', (1, .1, .5), (.25, -1, -.45)), (.02, 'lung', (1, .1, -.2), (.25, -1, -.45)), (.04, 'hong', (1, -.2, .5), (.35, -1, -.2)), (.05, 'lung', (1, -.3, 0), (.5, -1, -.2)), (.08, 'hong', (1, -.1, 0), (.1, -.5, -1)))]+[(f'hang_{b}', A._tam(f'hang_{b}')*u, (g, h, 0), (0, -.25, -1), w) for w, u, h in ((.12, .5, -.1), (.14, .8, -.3), (.16, 1.1, -.6))], (.3, t1+.1, nhip, nhip+1), nam_tay=.3)
    k.nut[0] = dict(nham_mat=[(0, 0), (t1, .35), (nhip, .15)], cuoi=[(0, .1), (t1, .6), (nhip, .6)]); k.chon_khuyu(); [vua_tam(k, d, (0, 1, 0)) for d in k.dich]; return k


def day_xe(A, tay_cam=None, nhip=8., bpm=100., sai=.55):
    """Đẩy xe đi đều, lặp được. tay_cam: (cao thanh đẩy, cách thân)."""
    k = Kich('đẩy xe', [A], nhip, bpm, True); L = tay_day(A); z, d = tay_cam or (cao_vai(A)-.5*L, max(.66*L, bung_truoc(A)+.3*L)); v = sai*A.dai_chan; rb = A.rong_ban*.3; w = nua_vai(A)*.95; k.cho[0] = [(-4, 0, 4*v, 0), (nhip+4, 0, -(nhip+4)*v, 0)]; k.di_deu(0)
    g = voi(A, (0, 0, 0), [(b, A_(s_*w, -d, z)) for b, s_ in (('T', 1), ('P', -1))], gap0=14); dai_xe = A.dai_chan*1.1
    for i in range(int(nhip)*2+1): c = .02*(i % 2); s_ = (1 if (i//2) % 2 == 0 else -1)*(i % 2); kh = {**g[1]}; kh['hong'] = tuple(A_(*kh['hong'])+A_(0, 2.5*s_, 5*s_)); kh['nguc'] = tuple(A_(*kh['nguc'])+A_(0, -2*s_, -5*s_)); k.dang(0, i/2, kh, tuple(A_(*g[2])+A_(0, 0, c-.03)))
    k.vat['xe_day'] = dict(loai='xe_day', tay_cam=(z, d), duong=cho((0, -d, 0), theo=('cho', 0)), hinh=[('nang', (-w*1.3, 0, z), (w*1.3, 0, z), rb), ('hop', (0, -dai_xe*.5-.16*L, z*.62), (w*1.25, dai_xe*.42, z*.26))])
    for b, s_ in (('T', 1), ('P', -1)): n = A_(0, -.72, -.69); k.tay(0, b, cho(A_(s_*w, 0, z)-n*rb, A.xoay_tay(b, (0, -.69, .72), n), ('vat', 'xe_day')), 0, 0, nhip, nhip, ban_kinh=rb)
    k.bo_qua |= {(0, 'co_tay', 'xe_day')}; k.chon_khuyu(); _lui_vat(k, 'xe_day'); return k


# ───────────────────────── hai nhân vật ─────────────────────────
def _xa(t, muc, them):
    """Đứng cách điểm chạm bao xa: vừa tay, không chạm bụng, đầu to tay ngắn thì lùi ra cho hai mặt khỏi sát nhau."""
    L = tay_day(t); return max(muc*L, bung_truoc(t)+them*L, min(.86*L, 1.75*t.dau_r[1]))


def _doi_mat(ten, A, B, da, db, nhip, bpm=60., lap=False):
    k = Kich(ten, [A, B], nhip, bpm, lap); k.dung(0, 0, da, 0); k.dung(1, 0, -db, 180); return k


def bat_tay(A, B, lac=3, nhip=4.):
    da, db = _xa(A, .64, .3), _xa(B, .64, .3); k = _doi_mat('bắt tay', A, B, da, db, nhip); z, a, b = cao_chung(A, B, da, db, 'P', 'P'); e = .035*min(A.cao, B.cao); t1, t2 = 1., 1.+lac*.42+.3
    P = [(0, (0, 0, z)), (t1+.1, (0, 0, z))]+[(t1+.1+(i+.5)*.21, (0, 0, z+(-e if i % 2 == 0 else e*.7))) for i in range(lac*2-1)]+[(t2, (0, 0, z)), (nhip, (0, 0, z))]
    for i, (th, v, g) in enumerate(((A, a, 1), (B, b, -1))):
        k.dang(i, .08*i); _giu(k, i, v, t1, t2); k.dang(i, nhip-.4); R = th.xoay_tay('P', (0, -g, .12), (g, 0, 0)); k.tay(i, 'P', [(t, cho(p, R)) for t, p in P], .15+.08*i, t1, t2, nhip-.5, nam_tay=.5, lui=(-.0*g, g*.06*th.dai_tay, 0))
    _nhin_nhau(k); _vui(k, 0, 1); k.chon_khuyu(); xich_lai(k); return k


def dap_tay(A, B, nhip=3.6):
    return _thu_khe((A, B), lambda e: _dap_tay(A, B, nhip, e), (0, .05, .1))


def _dap_tay(A, B, nhip, xa):
    da, db = _xa(A, .6, .28)+xa*A.cao, _xa(B, .6, .28)+xa*B.cao; k = _doi_mat('đập tay', A, B, da, db, nhip); k.muc_giat = .09; z, a, b = cao_chung(A, B, da, db, 'P', 'P', muon=.45); t1 = 1.45; t2 = t1+.16; SA, SB = vai_o(A, a, (0, da, 0), 'P'), vai_o(B, b, (0, -db, 180), 'P'); N = SA-SB; N[0] = 0; N[2] *= .55; N = don(N)
    for i, (th, v, g) in enumerate(((A, a, 1), (B, b, -1))):
        lay = {**v[1], 'nguc': tuple(A_(*v[1]['nguc'])+A_(-6, 0, -16)), 'vai_P': (0, 42, 4), 'khuyu_P': (0, 58, 10)}; lay = {q: w for q, w in lay.items() if g*N[2] > -.25 or q[-2:] != '_P'}; k.dang(i, 0); k.dang(i, .3, *dang_nghieng(5, .05)); k.dang(i, .95, lay, v[2]); _giu(k, i, v, t1, t2); k.dang(i, t2+.35, *dang_nghieng(-3)); k.dang(i, nhip); R = th.xoay_tay('P', huong_ngon((0, 0, z), (SA, SB)[i], N, .5), -g*N)
        k.tay(i, 'P', cho((0, 0, z), R), .7, t1, t2, nhip-.7, nam_tay=.03, vong=(.25, .12, 0), lui=tuple(R.T @ (g*min(.42*th.dai_tay, max(.1*th.dai_tay, (da, db)[i]-bung_truoc(th)-.3*th.dai_tay))*N)))
    _nhin_nhau(k); _vui(k, 0, 1); k.nut[0]['ham'] = k.nut[1]['ham'] = [(t1-.3, 0), (t1, .5), (t1+.6, .1), (nhip, 0)]; k.chon_khuyu(); xich_lai(k); k.ghi_chu['tieng'] = [('vo_tay', t1)]; return k


def om(A, B, nhip=6.4):
    gon = ((0, .15, .5, True), (.03, .15, .5, True), (0, .15, .5, 'nam'), (.02, .15, .5, 'ho')); vong = ((0, .25, .24), (0, .5, .24), (7, .4, .3))
    if len(A.mu) or len(B.mu): vong = tuple((*v, False, b) for b, v in ((.35, vong[0]), (.62, vong[0]), (.62, vong[1]), (0., vong[0]), (.35, vong[2]), (.62, vong[2]), (.85, vong[1]), (0., vong[2])))      # đội mũ: ưu tiên hai đầu lệch hẳn sang hai bên, không với tới thì mới đứng thẳng nhau
    return _thu_khe((A, B), lambda e: _om(A, B, nhip, *e), (*vong, *gon) if min(tay_day(t)/(nua_vai(t)+bung_truoc(t)) for t in (A, B)) > 1.1 else gon, False, _vong_lung if len(A.mu) or len(B.mu) else None)       # luôn thử ôm vòng tay trước, không được mới đổi kiểu


def _om(A, B, nhip, cui, tre, dai, gon=False, ben=0.):
    """Ôm: người cao cúi, nhún xuống cho vừa; đầu nghiêng về hai phía; tay người cao vòng trên, tay người thấp vòng dưới."""
    k = _doi_mat('ôm', A, B, .5, .5, nhip); c, n = (0, 1) if cao_vai(A) >= cao_vai(B) else (1, 0); C, N = k.nv[c], k.nv[n]; k.mem, k.mem_luot, k.muc_giat = .03, .055, .08; lech = cao_vai(C)-cao_vai(N); u_ = nhip/6.4; t1, t2, t3 = 1.8*u_, 4.2*u_, 6.2*u_
    nam, ho = gon == 'nam', gon == 'ho'; khe, cui = (cui*N.cao, 0) if gon else (0., cui); cheo = not gon and lech < .12*C.cao      # gần bằng nhau: mỗi người tay phải vòng trên, tay trái luồn dưới
    than_c = cao_vai(C)-C.P['hong'][2]; ngoi = min(.6, max(0, .62*(lech-.04*C.cao)/C.dai_chan)); gap = min(40, 6+math.degrees(math.asin(min(.9, max(0, lech-ngoi*C.dai_chan)*.6/than_c))))+cui; x = .3*max(C.dau_r[0], N.dau_r[0]); dui = C.khoi[C.theo_khop['hang_P'][0]][3][0]
    if ngoi > .08: k.rong_chan[c] = max(1., (nua_vai(N)*1.05+dui*1.6+x/2)/abs(C.P['co_chan_P'][0])); k.goi_mo[c] = ngoi*3.2       # người cao xuống tấn, hai gối mở cho người thấp đứng lọt giữa
    vc = dang_nghieng(gap, ngoi, nghieng=-4); vn = dang_nghieng(5+cui*.6, 0., nghieng=-4); vc[0]['dau'] = (6, -9, 24); vn[0]['dau'] = (-4 if lech > .1*N.cao else 4, -9, 24); h_ = (0, 180)
    if C.dau_r[1]+N.dau_r[1] > 1.15*(bung_truoc(C)+bung_truoc(N)):       # đầu to chạm nhau trước cả ngực: ngửa cổ ra sau cho thân tới gần
        for v in (vc, vn): v[0]['co'] = (-14, -4, 6); v[0]['dau'] = (-10, -12, 26)
        x = .5*min(C.dau_r[0], N.dau_r[0])+.1*max(C.dau_r[0], N.dau_r[0])
    if gon:       # ôm gọn: đứng thẳng đối mặt, tay người cao đặt từ trên lên vai, bắp tay, tay người thấp đặt hai bên bụng; tay luôn ở khoảng giữa hai người
        x = 0. if nam else .5*min(C.dau_r[0], N.dau_r[0]); ngoi = min(.3, max(0, .4*(lech-.1*C.cao)/C.dai_chan)); vc, vn = dang_nghieng(min(20, 6+45*max(0, lech-ngoi*C.dai_chan)/C.cao), ngoi), dang_nghieng(3); vc[0]['co'] = vn[0]['co'] = (-12, -5, 8); vc[0]['dau'], vn[0]['dau'] = (-4, -10, 26), (-8, -10, 26)
        if nam: vc[0].update(co=(-4, 0, 0), dau=(2, -5, 0)); vn[0].update(co=(-6, 0, 0), dau=(-4, -5, 0))
        k.rong_chan[c], k.goi_mo[c] = 1.+ngoi, ngoi*2
    mom = max(0., min(1., (max((t.dau_r[1]-t.dau_c[1])/max(t.dau_r[1]+t.dau_c[1], 1e-3) for t in (C, N))-1.3)/.4))       # mõm dài: mỗi người ngoảnh hẳn sang trái mình, đầu lệch hai bên, mõm gác qua vai chứ không chọc vào nhau
    if mom:
        for v in (vc, vn): v[0]['co'] = tuple(A_(*v[0]['co'])+A_(0, 0, (20 if nam else 12)*mom)); v[0]['dau'] = tuple(A_(*v[0]['dau'])+A_(0, 0, (42 if nam else 24)*mom))
        x = x if nam else x+.35*min(C.dau_r[0], N.dau_r[0])*mom
    def dat(d): k.cho = [[(0, g*x/2, g*d/2, h_[i])] for i, g in ((0, 1), (1, -1))]
    mo = lambda i: {q: w for b, g in (('T', 1), ('P', -1)) for q, w in ((f'vai_{b}', (0, g*((-14 if b == 'P' else 52) if cheo else -14 if i == c else 50-62*min(1, lech/(.3*C.cao))), -g*30)), (f'khuyu_{b}', (0, 0, -g*30)))}
    def do_xa(khop=None):
        k.moc = [[], []]
        for i, v in ((c, vc), (n, vn)): _giu(k, i, (0, *v), 0, t1, t2)
        return sat(k, t1, dat, xa=.6*C.cao, lan=7, khop=khop) if khop else sat(k, (0, t1, t2), dat, khe=khe)
    if len(C.mu) or len(N.mu):       # đội mũ: ngửa, nghiêng đầu, lệch người sang bên tới khi vành mũ không cấn mà vẫn đứng sát được
        goc_, x0, tot, nv_ = (vc[0]['dau'], vn[0]['dau']), x, None, k.nv; k.nv = [t.tran or t for t in nv_]; d0 = do_xa(); k.nv = nv_      # d0: không mũ thì đứng cách bao xa; gần hơn nữa là ép tay vào người
        ung = [(.10*abs(x0*m-x0)+.0006*C.cao*(abs(p)+abs(r_)+abs(kia)+.5*abs(ngoanh))+.35*max(0, ben*((C.tran or C).dau_r[0]+(N.tran or N).dau_r[0])-x0*m), x0*m, p, r_, kia, ngoanh) for m in ((1., 1.5, 2.2) if not ben else (2., 3., 4.)) for p, r_, kia, ngoanh in ((0, 0, 0, 0), (-16, 0, 0, 0), (-30, 0, 0, 0), (-10, 14, 0, 0), (-12, 26, 0, 0), (18, 6, 0, 0), (0, -24, 0, 0), (-40, 0, 0, 0), (-30, 0, -16, 0), (-12, 20, -16, 0), (-6, 6, 0, 24), (4, 10, 0, 40))]      # kia: người không mũ ngẩng lên; ngoanh: quay mặt qua vai, mũ lưỡi trai cần thế này
        for phat, x, p, r_, kia, ngoanh in sorted(ung, key=lambda u: u[0]):       # thế ít gượng nhất trước; giá không bao giờ dưới d0+phat nên hết cửa thắng thì thôi
            if tot is not None and d0+phat >= tot[0]: break
            for v, g_, th in zip((vc, vn), goc_, (C, N)): v[0]['dau'] = (g_[0]+p, g_[1]-r_, g_[2]+ngoanh) if len(th.mu) else (g_[0]+kia, *g_[1:])
            gia = max(do_xa(('hong', 'lung', 'nguc', 'co', 'dau')), d0)+phat
            if tot is None or gia < tot[0]: tot = (gia, x, vc[0]['dau'], vn[0]['dau'])
        _, x, vc[0]['dau'], vn[0]['dau'] = tot
    d = do_xa()
    if len(C.mu) or len(N.mu): d = max(d+.002*N.cao, d0); dat(d); k._nho.clear()
    if nam:
        VV = [None, None]; VV[c], VV[n] = vc, vn; q = cho_truoc(A, B, VV, min(max(min(cao_vai(A), cao_vai(B)), max(cao_vai(t)-.6*t.dai_tay for t in (A, B))), max(cao_vai(A), cao_vai(B)))-.25*min(A.dai_tay, B.dai_tay), d); X_, da_, db_, z_, ka, kb, gia_ = q
        if da_+db_ > d: d = da_+db_
        y_ = d/2-da_      # chỗ hai bàn tay gặp nhau, tính từ giữa hai người
    if gon:       # tay nào không có chỗ đặt thì dang rộng như chực ôm
        for v in (vc, vn): v[0].update({q: w for b, g in (('T', 1), ('P', -1)) for q, w in ((f'vai_{b}', (0, g*18, -g*14)), (f'khuyu_{b}', (0, 0, -g*30)))})
    for i, v, g in ((c, vc, 1 if c == 0 else -1), (n, vn, 1 if n == 0 else -1)):
        k.moc[i] = []; k.dang(i, 0); k.dang(i, t1*.42, {**dang_nghieng(3)[0], **mo(i), **({'co': v[0]['co'], 'dau': v[0]['dau']} if mom else {})}, tuple(A_(*v[1])*.3)); _giu(k, i, (0, *v), t1, t2); k.dang(i, (t1+t2)/2, {**v[0], 'lung': tuple(A_(*v[0]['lung'])+A_(0, .8, 0))}, v[1]); k.dang(i, t2+1.04*u_, {**dang_nghieng(3)[0], **mo(i), **({'co': v[0]['co'], 'dau': v[0]['dau']} if mom else {})}, tuple(A_(*v[1])*.4)); k.dang(i, nhip-.05)
        xa = d/2+.2*k.nv[i].dai_chan+.9*dai*N.dai_tay+.45*mom*max(C.dau_r[1]-C.dau_c[1], N.dau_r[1]-N.dau_c[1]); k.cho[i] = [(q, g*x/2, g*u, h_[i]) for q, u in ((0, xa), (t1*.8, d/2), (t2+.56*u_, d/2), (t2+1.9*u_, xa))]; k.di_bo(i, 0., t1*.8, t1*.4); k.di_bo(i, t2+.56*u_, t2+1.7*u_, .57*u_)
    gio = (t1*.3, t1+.2, t2, t3); th = [('nguc', .3), ('nguc', -.3), ('co', 0), ('lung', .3)]; tp = [('nguc', -.5), ('lung', .4), ('lung', -.3), ('hong', .6)]
    if cheo: ch = {'P': [('nguc', .35), ('nguc', 0), ('co', 0)], 'T': [('lung', .2), ('lung', -.3), ('nguc', -.5), ('hong', .6)]}
    for i, o, noi in ((c, n, th), (n, c, tp)) if not gon else ():
        for b, g in (('P', 1), ('T', -1)):
            gia = om_quanh(k, i, b, o, t1+.35, ch[b] if cheo else noi if b == 'P' else noi[1:]+noi[:1], (168, 150, 132, 112, 92, 70, 48, 28, 12), g, (gio[0]+tre*u_, gio[1]+.6*tre*u_, t2-.6*tre*u_, t2+(1.46-tre)*u_) if i == c else (gio[0], gio[1], t2, t2+1.46*u_), nam_tay=.08, co=0, gk=((40, 60, 20, 0) if b == 'P' else (0, -25, 15)) if cheo else None)
            if gia > 1:       # tay ngắn không vòng tới: đặt tay lên vai, bắp tay người kia
                d = k.bo(k.dich[-1]); x_ = f"vai_{'T' if b == 'P' else 'P'}"; O = k.nv[o]; chon_cho(k, i, b, o, t1+.35, [(x_, O.lech[x_.replace('vai', 'khuyu')]*q, h, None, w) for w, q, h in ((0, .15, (g*.8, -.3, 1)), (.05, .4, (g*.4, -1, .6)), (.1, .6, (0, -1, .2)), (.15, .15, (0, -1, .5)))], (d['tu'], d['nam'], d['tha'], d['den']), nam_tay=.1, co=0)
    if nam:
        for i, th_, g, kh in ((0, A, 1, ka), (1, B, -1, kb)):
            for b, h in (('T', 1), ('P', -1)):
                P_ = A_(h*g*X_, y_, z_); S_ = vai_o(th_, (0, *VV[i]), (0, g*d/2, 180*i), b); m_ = long_ban(P_, S_, (0, -g, 0)); k.tay(i, b, cho(P_, th_.xoay_tay(b, huong_ngon(P_, S_, m_, .5), m_)), t1*.45, t1+.25, t2, t2+1.3*u_, nam_tay=.35, co=0, khuyu=(h*kh[0], kh[1], kh[2]), vong=(.22, .05, 0))
        k.nam_nhau = {(i, b): 'P' if b == 'T' else 'T' for i in (0, 1) for b in BEN}; k.ghi_chu['thay'] = 'tay không vòng tới nhau nên nắm hai tay, đứng kề bụng'
    elif gon:
        for i, o in ((c, n), (n, c)) if not ho else ():       # ho: chênh nhau quá, chỉ đứng sát và dang tay
            for b, g in (('P', 1), ('T', -1)):
                O = k.nv[o]; b2 = 'T' if b == 'P' else 'P'; bt = f'vai_{b2}'; L_ = O.lech[f'khuyu_{b2}']; ng, lu, ho_ = (O._tam(q) for q in ('nguc', 'lung', 'hong'))
                tren = [(bt, L_*u, h, None, w) for w, u, h in ((0, .12, (g*.35, -.5, 1)), (.03, .3, (g*.3, -.6, 1)), (.05, .1, (g*.2, -1, .6)), (.08, .5, (0, -.7, .8)))]+[('nguc', ng, h, None, .1+w) for w, h in ((0, (g*.9, -1, .5)), (.05, (g*.6, -1, .3)), (.12, (g*.5, -1, 0)))]
                duoi = [(q, t_, h, None, w) for w, q, t_, h in ((0, 'lung', lu, (g, -.5, 0)), (.03, 'lung', lu, (g, -.9, 0)), (.05, 'nguc', ng, (g, -.9, -.5)), (.07, 'hong', ho_, (g, -.7, .3)), (.1, 'lung', lu, (g*.6, -1, 0)), (.14, 'nguc', ng, (g*.6, -1, -.2)), (.2, 'hong', ho_, (g*.5, -1, .2)))]
                gia = chon_cho(k, i, b, o, t1+.35, tren if i == c else duoi, (t1*.45, t1+.25, t2, t2+1.3*u_), nam_tay=.1, co=0, vong=(.22, .05, .05 if i == c else -.03))
                if gia > .9: k.bo(k.dich[-1])       # tay này không có chỗ đẹp: để dang ra, chỉ ôm bằng tay kia
        if len({d['nv'] for d in k.dich}) < 2: k.ghi_chu['khong_cham'] = [(i, 'hai tay', 0.) for i in (0, 1) if i not in {d['nv'] for d in k.dich}]
    for d in k.dich: d['lui'] = tuple((-_R(d['dich']['xoay']) @ k.nv[d['nv']].n0[d['khop'][-1]])*(.1 if gon else .22)*k.nv[d['nv']].dai_tay @ _R(d['dich']['xoay']))
    k._nho.clear(); _vui(k, 0, 1); 
    for i in (0, 1): k.nut[i]['nham_mat'] = [(0, 0), (t1, .85), (t2, .85), (t3, 0)]
    return k


def _vong_lung(k):
    """Phạt cái ôm mà không bàn tay nào vòng ra được sau lưng người kia (0 là đạt)."""
    h = k.tinh(k.dai*.45)['the']; goc = 0.
    for i in (0, 1):
        for b in BEN: q = (h[i][f'co_tay_{b}'][0]+h[i][f'co_tay_{b}'][1] @ k.nv[i].bam[f'long_{b}']-h[1-i]['nguc'][0]) @ h[1-i]['nguc'][1]; goc = max(goc, math.degrees(math.atan2(abs(q[0]), -q[1])))
    return max(0., 115-goc)*.0006


def _thu_khe(nv, ham, cac_khe, bat_buoc=True, phat=None):
    """Dựng với vài khoảng hở, lấy bản đầu tiên đạt, không có thì bản lún ít nhất."""
    tot = loi = None
    for e in cac_khe:
        if phat and tot and tot[2] and e[3]: break      # đã có cái ôm đạt, chỉ tay chưa vòng hẳn: khỏi thử các kiểu ôm gọn
        try:
            with _tho_(*nv): k = chot_cham(ham(e))
        except ValueError as x: loi = x; continue
        k._nho.clear(); q = k.kiem(); g = q['cham']*4+q['lun']+max(0, q['co_tay']-92)*.01+.03*len(k.ghi_chu.get('khong_cham', ()))+.06*(not q['dat'])
        if q['dat']: j = k.giat()/k.muc_giat; g += max(0, j-1)*.1; q['dat'] = j < 1
        xau = phat(k) if phat else 0.; g += xau
        if tot is None or g < tot[0]: tot = (g, k, q['dat'])
        if q['dat'] and not k.ghi_chu.get('khong_cham') and not xau: break
    if tot is None or bat_buoc and loi and not tot[2]: raise loi      # đã rõ là hai người này không với tới nhau
    return tot[1]


def khoac_vai(A, B, nhip=8., bpm=90.): return _thu_khe((A, B), lambda e: _khoac_vai(A, B, nhip, bpm, abs(e)*min(A.cao, B.cao), e < 0), (.01, .03, .055, .085, -.03) if tay_ngan(A) or tay_ngan(B) else (0, .015, .03, .045, -.02))


def _khoac_vai(A, B, nhip, bpm, khe, buong=False):
    """Đứng cạnh nhau: người cao khoác vai người thấp, người thấp vòng tay sau lưng người cao, đung đưa, lặp được."""
    k = Kich('khoác vai', [A, B], nhip, bpm, True); c, n = (0, 1) if cao_vai(A) >= cao_vai(B) else (1, 0); C, N = k.nv[c], k.nv[n]; k.mem = .03; gc = 1 if c == 0 else -1; bc, bn = ('P', 'T') if c == 0 else ('T', 'P'); lech = cao_vai(C)-cao_vai(N)
    ngoi = min(.3, max(0, .35*(lech-.25*C.dai_tay)/C.dai_chan)); ng = 5+min(14, 30*max(0, lech)/C.cao)
    def dat(d): k.cho[0] = [(0, d/2, 0, 0)]; k.cho[1] = [(0, -d/2, 0, 0)]
    def dang(i, t, s_): g = 1 if i == 0 else -1; m = ng if i == c else 4; kh, ho = dang_nghieng(0, ngoi if i == c else 0, nghieng=-g*m*.55+3*s_); kh['dau'] = (0, -g*7+3*s_, g*8); k.dang(i, t, kh, (ho[0]+.02*s_, ho[1], ho[2]-.012*abs(s_)))
    for j in range(int(nhip)+1):
        for i in (0, 1): dang(i, j, (0, 1, 0, -1)[j % 4])
    k.nhin = [(0, 0, nhip, 1, .3), (1, 0, nhip, 0, .3)]; sat(k, (0, 1, 3), dat, khe=khe+.012*min(A.cao, B.cao), **({'khop': tuple(A.theo_khop)} if buong else {})); gio = (0, 0, nhip, nhip); far, gan = f'vai_{bc}', f'vai_{bn}'
    gt = chon_cho(k, c, bc, n, 0, [(far, N.lech[f'khuyu_{bc}']*u, (-gc*.55, -.2, 1), (-gc*.7, -.5, -.6), .05*q) for q, u in enumerate((.15, .3, 0.))]+[('nguc', N._tam('nguc'), (-gc*.9, .5, .9), (-gc, .1, -.2), .15), ('nguc', N._tam('nguc'), (-gc*.4, .9, .8), (-gc, .1, -.2), .3), ('nguc', N._tam('nguc'), (0, 1, .4), (-gc, 0, -.3), .4), ('nguc', N._tam('nguc'), (gc*.6, .8, .4), (-gc, .4, -.4), .5), (gan, O3, (gc*.3, .1, 1), (-gc*.4, -.6, -.4), .6)]+[(gan, N.lech[f'khuyu_{bn}']*u, h, None, .5+u) for u in (.15, .4) for h in ((gc*.2, .6, 1), (gc*.5, .9, .3))]+[('lung', N._tam('lung'), (gc*x_, 1, .2), None, .75) for x_ in (0, .5, 1)], gio, nam_tay=.2)
    if gt > 1.3: k.bo(k.dich[-1])       # không có chỗ đặt đẹp: tay buông, đứng sát bên nhau
    co_tren = gt <= 1.3
    g_ = om_quanh(k, n, bn, c, 0, [('lung', .3), ('nguc', -.6), ('hong', .5), ('lung', -.4)], (178, 165, 150, 135, 118, 100, 80), -gc, gio, nam_tay=.1)
    if g_ > .8:
        cu = k.bo(k.dich[-1]); hb = f'hang_{bc}'; g2 = chon_cho(k, n, bn, c, 0, [(hb, C.lech[f'goi_{bc}']*u, (-gc*.7, h, 0), (gc*.3, 0, 1), i*.05) for i, (u, h) in enumerate(((.1, .8), (.3, .8), (.5, .6), (.3, -.5), (.6, -.6), (.8, 0)))]+[(f'goi_{bc}', C.lech[f'co_chan_{bc}']*.15, (-gc, .3, 0), (gc*.2, 0, 1), .4)], gio, nam_tay=.15)      # quá thấp: ôm chân
        if g2 > g_: k.dich[-1] = cu
        if min(g_, g2) > 1: k.dich = [d for d in k.dich if d['nv'] != n]; k.tay_nam[n][bn] = [(0., .18)]      # chỉ một người khoác, người kia buông tay
    if buong: k.dich = []; k.tay_nam = [{b: [(0., .18)] for b in BEN} for _ in range(2)]
    if not k.dich: k.ghi_chu['thay'] = 'không có chỗ khoác vai đẹp nên đứng sát cạnh nhau, đung đưa'; k.ghi_chu['khong_cham'] = [(c, f'co_tay_{bc}', 0.)]
    k.bo_qua |= {(i, 'vai', f'nguoi {1-i}') for i in (0, 1)}; _vui(k, 0, 1); return k


def dat_tay(A, B, nhip=8., bpm=105., sai=.5):
    """Dắt tay nhau đi đều, lặp được: tay vung nhẹ theo bước, người thấp với lên, người cao hạ tay xuống."""
    return _thu_khe((A, B), lambda e: _dat_tay(A, B, nhip, bpm, sai, e), (0, .06, .12))


def _dat_tay(A, B, nhip, bpm, sai, xa):
    k = Kich('dắt tay', [A, B], nhip, bpm, True); v = sai*min(A.dai_chan, B.dai_chan); z = max(cao_vai(t)-.93*tay_day(t) for t in (A, B))+.02*min(A.cao, B.cao)
    ra = [max(.25*t.dai_tay, math.sqrt(max(0, (.74*tay_day(t))**2-(cao_vai(t)-z)**2))) for t in (A, B)]; w = max(nua_vai(A)+nua_vai(B)+sum(ra), 1.04*(A.dau_r[0]+B.dau_r[0]))+xa*min(A.cao, B.cao)
    k.cho = [[(-4, w/2, 4*v, 0), (nhip+4, w/2, -(nhip+4)*v, 0)], [(-4, -w/2, 4*v, 0), (nhip+4, -w/2, -(nhip+4)*v, 0)]]; k.di_deu(0); k.di_deu(1)
    a_, b_ = w/2-nua_vai(A), -w/2+nua_vai(B); x = a_-(a_-b_)*ra[0]/sum(ra); e = .16*min(A.dai_tay, B.dai_tay)
    ta, tb = (voi(t, (g*w/2, 0, 0), [(b, A_(x, 0, z))], thoai=(.3, .95)) for t, g, b in ((A, 1, 'P'), (B, -1, 'T')))
    for j in range(int(nhip)*2+1):
        s_ = (1 if (j//2) % 2 == 0 else -1)*(j % 2); c = .02*(j % 2)
        for i, g in ((0, ta), (1, tb)): b = 'T' if i == 0 else 'P'; q = 1 if i == 0 else -1; kh = {**g[1]}; kh['hong'] = tuple(A_(*kh['hong'])+A_(0, 2.5*s_, 6*s_)); kh['nguc'] = tuple(A_(*kh['nguc'])+A_(0, -2*s_, -8*s_)); kh[f'vai_{b}'] = (0, k.nv[i].buong[f'vai_{b}'][1], -q*6+(-26*s_*q if i == 0 else 26*s_*q)); kh[f'khuyu_{b}'] = (0, 0, -q*20); k.dang(i, j/2, kh, tuple(A_(*g[2])+A_(0, 0, c-.02)))
    P = lambda s_: (x, -e*s_-.02, z+abs(s_)*e*.18); ds = [(j, P((1, -1)[j % 2])) for j in range(-1, int(nhip)+2)]
    for i, th, b, n in ((0, A, 'P', 1), (1, B, 'T', -1)): R = lambda p, th=th, b=b, n=n, i=i: th.xoay_tay(b, don(A_(*p)-A_((w/2-nua_vai(A)) if i == 0 else (-w/2+nua_vai(B)), 0, cao_vai(th)+(ta if i == 0 else tb)[2][2]*th.dai_chan)), (0, n, 0)); k.tay(i, b, [(t, cho(p, R(p), ('cho', 0))) for t, p in ds], 0, 0, nhip, nhip, nam_tay=.5, bam=tuple(th.f0[b]*th.dai_ban*.98+th.n0[b]*th.day_ban))
    for d in k.dich: d['dich'] = [(t, {**c, 'p': (c['p'][0]-w/2, c['p'][1], c['p'][2])}) for t, c in d['dich']]
    k.nhin = [(0, nhip*.2, nhip*.5, 1, .6), (1, nhip*.3, nhip*.7, 0, .6)]; _vui(k, 0, 1); k.chon_khuyu(); return k


def cong(A, B, nhip=8., bpm=95., sai=.42):
    if B.cao > 1.25*A.cao or nua_vai(B) > 1.45*nua_vai(A): raise ValueError('người được cõng to quá so với người cõng, hãy đổi vai cho nhau')
    return _thu_khe((A, B), lambda e: _cong(A, B, nhip, bpm, sai, e*min(A.cao, B.cao)), (0, .02, .04, .08))


def _cong(A, B, nhip, bpm, sai, khe):
    """A cõng B đi đều, lặp được: B ôm qua vai A, A đỡ dưới đùi B."""
    k = Kich('cõng', [A, B], nhip, bpm, True); k.mem = .03; nang = min(1.4, B.cao/A.cao); v = sai*A.dai_chan; gap = 24+8*nang; k.cho = [[(-4, 0, 4*v, 0), (nhip+4, 0, -(nhip+4)*v, 0)]]*2; k.di_deu(0); k.chan_dat[1] = False; kh, ho = dang_nghieng(gap, .1); kh['dau'] = (-gap*.2, 0, 0)
    for j in range(int(nhip)*2+1): s_ = (1 if (j//2) % 2 == 0 else -1)*(j % 2); q = {**kh, 'hong': tuple(A_(*kh['hong'])+A_(0, 3*s_, 4*s_))}; k.dang(0, j/2, q, (ho[0], ho[1], ho[2]+.022*(j % 2)))
    r = A.khoi[A.theo_khop['lung'][0]][3][0]; mo = min(72, 16+math.degrees(math.asin(min(.75, max(0, r+.35*r-abs(B.P['hang_P'][0]))/B.chan['P'][0])))); dd = lambda t, n: k.dang(1, t, {**{f'hang_{b}': (-78+n, 0, g*mo) for b, g in (('T', 1), ('P', -1))}, **{f'goi_{b}': (72+n*2, 0, 0) for b in BEN}, 'lung': (6, 0, 0), 'nguc': (8, 0, 0), 'co': (-16, 0, 0), 'dau': (-16+n, 0, 14)})
    for j in range(int(nhip)*2+1): dd(j/2, 2.5*(j % 2))
    z = cao_vai(A)+.02*A.cao-A.P['nguc'][2]-(cao_vai(B)-B.P['hong'][2]); z -= .45*max(0, (cao_vai(A)-A.P['hong'][2])-(cao_vai(B)-B.P['hong'][2])); z = max(z, -(A.P['nguc'][2]-A.P['hong'][2])-.05*A.cao)
    def dat(d): k.theo_hong[1] = cho((0, d, z), (-6, 0, 0), ('nv', 0, 'nguc'))
    sat(k, (0, .5, 1.5), dat, khe=khe, khop=('hong', 'lung', 'nguc', 'co', 'dau', 'goi_T', 'goi_P')); gio = (0, 0, nhip, nhip)
    for b, g in (('T', 1), ('P', -1)):
        chon_cho(k, 0, b, 1, 0, [(f'hang_{b}', B.lech[f'goi_{b}']*u, (g*n, 1, 0), (-g*.6, 0, .4), q*.06) for q, (u, n) in enumerate(((.62, .35), (.45, .4), (.75, .5), (.3, .6), (.15, .8), (.5, 1.2), (.05, .3)))]+[(f'goi_{b}', B.lech[f'co_chan_{b}']*u, (g*n, y, 0), None, .2+u*.2) for u in (.15, .5, .8) for n, y in ((1, .1), (.4, -1))]+[('hong', B._tam('hong'), (g*.6, .9, -.8), (-g*.6, 0, .4), .5)], gio, nam_tay=.35)
        chon_cho(k, 1, b, 0, 0, [('nguc', A._tam('nguc'), (g*x, -1, z), (-g*.8, 0, -.6), q*.05) for q, (x, z) in enumerate(((.42, .1), (.6, .4), (.8, .7)))]+[(f'vai_{b}', A.lech[f'khuyu_{b}']*u, (0, -.3, 1), (0, -1, -.2), .3+u) for u in (.1, .35)]+[('nguc', A._tam('nguc'), (g*.7, .5, 1), (0, -1, .2), .5), (f'vai_{b}', A.lech[f'khuyu_{b}']*.1, (0, 1, .5), (0, -.3, 1), .7), ('nguc', A._tam('nguc'), (g*.6, 1, .2), (0, 0, 1), .9)], gio, nam_tay=.15)
    if A.dai_ban > .5*B.chan['P'][0]: k.bo_qua |= {(1, 'goi', 'nguoi 0')}       # bàn tay người cõng to gần bằng cả đùi người được cõng
    k.bo_qua |= {(1, 'hang', 'nguoi 0'), (0, 'vai', 'nguoi 1'), (1, 'vai', 'nguoi 0')}; k.chon_khuyu(); _vui(k, 1); k.nut[0]['cuoi'] = [(0, .5)]; return k


def dau_vo(A, B, bpm=120.):
    """Đấu võ vui: đấm chậm vào lòng bàn tay nhau, một người vung tay một người hụp, rồi cụng tay cười. Không ai bị đánh trúng."""
    return _thu_khe((A, B), lambda e: _dau_vo(A, B, bpm, *e), ((0, True), (.03, True), (.06, True), (.1, True)) if tay_ngan(A) or tay_ngan(B) else ((0, False), (.04, False), (0, True), (.05, True), (.08, False)))


def _dau_vo(A, B, bpm, xa, gon=False):
    nhip = 16.; La, Lb = tay_day(A), tay_day(B); le = min(1., abs(cao_vai(A)-cao_vai(B))/min(La, Lb)); da, db = _xa(A, .7*(1-.3*le), .35)+xa*A.cao, _xa(B, .7*(1-.3*le), .35)+xa*B.cao; x = .5*min(nua_vai(A), nua_vai(B))
    hd = 0.
    if gon:       # thân tròn, tay ngắn: tay gặp nhau ở chỗ không quệt bụng
        lc = cao_vai(A)-cao_vai(B); V = [dang_nghieng(6+30*max(0, q)/t.cao, min(.25, .4*max(0, q-.1*t.cao)/t.dai_chan)) for q, t in ((lc, A), (-lc, B))]; V = _ne_dau(A, B, V, 30); dm = sat_dang(A, B, V)*1.04+xa*(A.cao+B.cao); x, da, db, z, ka, kb, _ = cho_truoc(A, B, V, min(max(cao_vai(t)-.3*t.dai_tay for t in (A, B)), min(cao_vai(t)+.4*t.dai_tay for t in (A, B))), dm, False); hd = max(0, dm-da-db); da, db = da+hd/2, db+hd/2; va, vb = (0, *V[0]), (0, *V[1])
    k = _doi_mat('đấu võ vui', A, B, da, db, nhip, bpm)
    if not gon: z, va, vb = cao_chung(A, B, da, db, 'P', 'T', x=x, muon=-.12, hai=True)
    V = (va, vb); T = (A, B); kv = lambda i, b: None if not gon else ((1 if b == 'T' else -1)*(ka, kb)[i][0], *(ka, kb)[i][1:])
    k.mem, k.muc_giat = .025, .09
    if gon: k.nam_nhau = {(i, b): 'P' if b == 'T' else 'T' for i in (0, 1) for b in BEN}
    for i in (0, 1):
        _, kh, ho = V[i]; ho = (ho[0], ho[1], ho[2]-.06); k.dang(i, 0)
        for j in range(2, 13): s_ = 1 if j % 2 else -1; k.dang(i, j-.5 if i else j-.4, {**kh, 'nguc': tuple(A_(*kh['nguc'])+A_(0, 0, (2.5 if gon else 7)*s_))}, (.02*s_, ho[1], ho[2]-.025*(j % 2)))
        k.dang(i, 13.2, V[i][1], V[i][2]); k.dang(i, 14.2, V[i][1], V[i][2]); k.dang(i, nhip)
        for b, g in (('T', 1), ('P', -1)):      # thủ: hai nắm tay trước ngực
            th = T[i]; k.tay(i, b, cho(th.P['nguc']*0+A_(g*(x*1.06 if gon else nua_vai(th)*.55), -(da, db)[i]*.6 if gon else -bung_truoc(th)-.3*tay_day(th), (z-V[i][2][2]*th.dai_chan if gon else cao_vai(th))-th.P['nguc'][2]-.06*th.dai_tay+(.05 if b == 'T' else 0)*th.dai_tay), th.xoay_tay(b, (-g*.1, -.85, .4) if gon else (-g*.3, -.55, .8), (-g, -.1, -.1)), ('nv', i, 'nguc')), 0, 1.4, 13.5 if gon else 12.4, 15.7 if gon else 13.2 if b == 'P' else 14, bam=(0, 0, 0), nam_tay=.95, dang=True, khuyu=kv(i, b))
    def dam(t, i, ben, manh=1.):
        j = 1-i; g = 1 if i == 0 else -1; bj = 'T' if ben == 'P' else 'P'; X = (-x if ben == 'P' else x)*g; P = (X, g*(-.04 if manh else 0)*T[i].dai_tay, z); th, o = T[i], T[j]; het = t+.22; Si, Sj = vai_o(th, V[i], (0, (da, -db)[i], 180*i), ben), vai_o(o, V[j], (0, (da, -db)[j], 180*j), bj)
        f = don(don(A_(*P)-Si)*(1.1 if gon else .6)+A_(0, -g*(.2 if gon else .6), 0)); Ri = th.xoay_tay(ben, f, A_(0, 0, -1)-(A_(0, 0, -1) @ f)*f); nj = don(A_(0, g, .5*(Si-Sj)[2]/max(.1, abs((Si-Sj)[1])))); nj = long_ban(P, Sj, (0, g, 0)) if gon else nj; Rj = o.xoay_tay(bj, huong_ngon(P, Sj, nj, .6), nj)
        Q_ = A_(0, g*hd/2, 0)      # không với tới nhau thì mỗi người chỉ đấm, đỡ trong tầm tay mình
        k.tay(i, ben, [(t, cho(A_(*P)+Q_, Ri)), (t+.1, cho(A_(P[0], P[1]-g*.06*th.dai_tay, z)+Q_, Ri))], t-.55, t, het, het+.5, bam='nam', nam_tay=1., lui=(0, 0, 0), vong=(0, 0, 0), khuyu=kv(i, ben))
        k.tay(j, bj, [(t, cho(A_(*P)-Q_, Rj)), (t+.1, cho(A_(P[0], P[1]-g*.06*th.dai_tay, z)-Q_, Rj))], t-.8, t-.05, het, het+.6, nam_tay=.06, vong=(0, 0, 0), khuyu=kv(j, bj)); k.dich[-1]['nam'] = t-.05
    dam(2, 0, 'P'); dam(3, 0, 'T'); dam(4.5, 1, 'P'); dam(5.5, 1, 'T'); dam(7, 0, 'P'); dam(7.9, 1, 'P')
    _nhin_nhau(k, .15 if gon else .8)
    # vung tay ngang, người kia hụp
    c, n = (0, 1) if cao_vai(A) >= cao_vai(B) else (1, 0); th, hup = T[c], T[n]; Lc = tay_day(th); g = 1 if c == 0 else -1; R = lambda f, m: th.xoay_tay('P', f, m); zq = cao_vai(th)+V[c][2][2]*th.dai_chan+.12*Lc
    for ngoi in np.arange(.1, .62, .05):
        kh, ho = dang_nghieng(3 if gon else 18+ngoi*50, ngoi); ho = (0, ho[1]+(.12 if gon else 0), ho[2]); dinh = hup.P['hong'][2]+float(max((D[:, 2].max() for _, D in mat_ngoai(hup, hup.the({q: quay(*w) for q, w in kh.items() if q != 'hong'}, A_(*ho)*hup.dai_chan, quay(*kh['hong']))))))
        if dinh < zq-.09*th.cao: break
    zv = max(zq, dinh+.08*th.cao); vs = vai_o(th, V[c], (0, 0, 0), 'P'); tam = math.sqrt(max(.01, (.93*th.dai_tay)**2-(zv-vs[2])**2)) if zv-vs[2] < .9*th.dai_tay else 0.
    def D(a): a = math.radians(a); u = A_(-math.cos(a), -math.sin(a), 0); return cho((vs[0]+u[0]*tam, vs[1]+u[1]*tam, zv), R(u, (math.sin(a), -math.cos(a), 0)), ('cho', c))      # quét cung tròn quanh vai, tay duỗi, từ bên hông ra trước
    if tam: k.tay(c, 'P', [(9.5, D(55)), (10.45, D(88))], 8.7, 9.5, 10.5, 11.6, bam=(0, 0, 0), nam_tay=.1, dang=True, co=0, khuyu=(-1, .3, .3))
    if tam and gon:
        d = k.dich[-1]
        if max((v for t in (9.5, 9.7, 10., 10.3, 10.5, 10.8) for (_, _, q), v in k.xuyen_tai(t, (c, 'P')).items() if q == 'than'), default=0) > .012*th.cao: k.bo(d)      # thân tròn quá, vung ngang là quệt mình: chỉ dọa, không vung
    k.moc[n] = [m for m in k.moc[n] if not 8.45 < m[0] < 12.2]; k.dang(n, 9.6, kh, ho); k.dang(n, 11.1, kh, ho); k.dang(n, 12.2, V[n][1], V[n][2])
    for i, th, g in ((0, A, 1), (1, B, -1)):
        if gon and hd > .02*min(A.cao, B.cao): continue
        if gon:       # cụng cả hai tay, mỗi tay thẳng trước vai mình
            for b, h in (('T', 1), ('P', -1)): k.tay(i, b, cho((h*g*x, g*hd/2, z), th.xoay_tay(b, (0, -g, 0), (-h*g*.5, 0, -.85))), 12.4, 13.4, 13.9, 15.8, bam='nam', nam_tay=1., lui=(0, g*.12*th.dai_tay, 0), vong=(.15, .05, 0), khuyu=kv(i, b))
            continue
        k.tay(i, 'P', cho((0, 0, z), th.xoay_tay('P', (0, -g, 0), (g*.5, 0, -.85))), 12.4, 13.4, 13.9, 15.8, bam='nam', nam_tay=1., lui=(0, g*.12*th.dai_tay, 0))
    for i in (0, 1): k.nut[i] = dict(may=[(0, 0), (1.5, -.5), (11, -.4), (12, .3), (nhip, .3)], cuoi=[(0, .3), (2, .5), (11, .6), (12, 1), (nhip, .9)], ham=[(12, 0), (12.6, .5), (13.4, .2), (nhip, .1)])
    if hd > .02*min(A.cao, B.cao):
        for d in k.dich: d['dang'] = True
        k.ghi_chu['thay'] = 'hai người không với tới nhau nên đấm gió, không chạm tay'
    k.chon_khuyu(); xich_lai(k, .32); return k


def khieu_vu(A, B, nhip=12., bpm=96., vong=360.):
    xa = abs(cao_vai(A)-cao_vai(B)) >= .2*max(A.cao, B.cao)       # chênh nhau nhiều hoặc tay ngắn: nắm cả hai tay, đứng rộng ra
    return _thu_khe((A, B), lambda e: _khieu_vu(A, B, nhip, bpm, vong, *e), ((True, 0), (True, 1)) if xa or tay_ngan(A) or tay_ngan(B) else ((False, .04), (False, .07), (False, .1), (True, 0), (True, 1)))


def _khieu_vu(A, B, nhip, bpm, vong, mo, khe=.04):
    """Khiêu vũ đôi nhịp ba: tay ngoài nắm nhau, tay kia trên lưng và trên vai, vừa bước vừa xoay một vòng, lặp được."""
    k = _doi_mat('khiêu vũ', A, B, .5, .5, nhip, bpm, True); k.mem = .025; nho = min(A.cao, B.cao); lech = cao_vai(A)-cao_vai(B); V = []
    for i, (th, s_) in enumerate(((A, 1), (B, -1))): e = max(0, s_*lech); V.append(dang_nghieng(min(22, 2+40*max(0, e-.12*th.cao)/th.cao), min(.28, .45*max(0, e-.1*th.cao)/th.dai_chan)))
    for j in range(int(nhip)+1):
        for i in (0, 1): kh, ho = V[i]; u = (-.035, .012, .02)[j % 3]; s_ = (0, 1, -1)[j % 3]*(1 if i == 0 else -1); q = {**kh, 'nguc': tuple(A_(*kh['nguc'])+A_(0, 2*s_, 0)), 'dau': tuple(A_(*kh['dau'])+A_(0, 4*s_, 14 if i else 14))}; k.dang(i, j, q, (ho[0]+.012*s_, ho[1], ho[2]+u-.02))
    def dat(d, quayv=False):
        for i, g in ((0, 1), (1, -1)):
            ds = [(j/4, vong*(j/4)/nhip) for j in range(-12, int(nhip)*4+13)] if quayv else [(0, 0)]; k.cho[i] = [(t, *(quay(0, 0, a) @ A_(0, g*d/2, 0))[:2], a+(180 if i else 0)) for t, a in ds]
    if mo:
        La, Lb = tay_day(A), tay_day(B); le = min(1., abs(lech)/min(La, Lb)); da, db = max(.66*La*(1-.25*le), bung_truoc(A)+.35*La), max(.66*Lb*(1-.25*le), bung_truoc(B)+.35*Lb); x = .75*min(nua_vai(A), nua_vai(B))+.1*nho; gd = khe > .2
        if gd:       # thân tròn, tay ngắn: tìm chỗ nắm tay không quệt bụng, đứng rộng vừa đủ
            V = [dang_nghieng(max(0, 4 if i else 4)) if abs(lech) < .15*nho else (v[0], v[1]) for i, v in enumerate(V)]; V = _ne_dau(A, B, V, 44); dm = sat_dang(A, B, V)*1.05+.01*nho+.05*(A.dai_chan+B.dai_chan)/2; x, da, db, z, ka, kb, _ = cho_truoc(A, B, V, min(max(cao_vai(t)-.5*t.dai_tay for t in (A, B)), min(cao_vai(t)+.3*t.dai_tay for t in (A, B))), dm, False)
            ho = max(0., dm-da-db); k.ghi_chu.update({'thay': 'hai người không với tới nhau nên đưa tay về phía nhau mà nhảy'} if ho > .02*nho else {}); hd = ho if ho > .02*nho else 0.; ho = 0. if hd else ho; da, db = da+ho/2, db+ho/2
        else: z, a, b = cao_chung(A, B, da, db, 'P', 'T', x=x, muon=-.4, hai=True); V = [a[1:], b[1:]]
        if not gd: hd = 0.
        d = da+db
        for i in (0, 1): k.moc[i] = [(t, {**{q: tuple(A_(*V[i][0][q])+A_(0, (0, 2.5, -2.5)[j % 3]*(1-2*i), 0)) for q in V[i][0]}}, tuple(A_(*V[i][1])+A_(0, 0, (-.035, .012, .02)[j % 3]-.02))) for j, (t, _, _) in enumerate(k.moc[i])]
        for i, th, g in ((0, A, 1), (1, B, -1)):
            for ben in BEN: X = (1 if ben == 'T' else -1)*g*x; S_ = vai_o(th, (0, *V[i]), (0, (da, -db)[i], 180*i), ben); m = long_ban((X, 0, z), S_, (0, -g, 0)) if gd else A_(0, -g, 0); k.tay(i, ben, cho((X, -da-hd/2+g*hd/2, z), th.xoay_tay(ben, huong_ngon((X, 0, z), S_, m, .5), m), ('cho', 0)), 0, 0, nhip, nhip, nam_tay=.4 if not hd else .1, dang=hd > 0, khuyu=None if not gd else ((1 if ben == 'T' else -1)*(ka, kb)[i][0], *(ka, kb)[i][1:]))
        def di():
            for i, r_, a0 in ((0, da+hd/2, 0), (1, -db-hd/2, 180)): k.cho[i] = [(j/4, *(quay(0, 0, vong*(j/4)/nhip) @ A_(0, r_, 0))[:2], vong*(j/4)/nhip+a0) for j in range(-12, int(nhip)*4+13)]
        k.nam_nhau = {(i, b): 'P' if b == 'T' else 'T' for i in (0, 1) for b in BEN}; di(); k.chon_khuyu()
        for _ in range(4 if gd else 0):      # còn hụt thì xích lại vừa đủ
            q = max(k.tinh(t)['qua'][j] for t in range(int(nhip)) for j in range(len(k.dich)))
            if q < 1e-5 or hd: break
            if da+db-1.4*q < dm*.985:       # lại gần nữa thì đụng đầu, đụng bụng: chỉ đưa tay về phía nhau
                for d in k.dich: d['dang'] = True
                k.ghi_chu['thay'] = 'hai người không với tới nhau nên đưa tay về phía nhau mà nhảy'; break
            da, db = da-.7*q, db-.7*q; [d['dich'].update(p=(d['dich']['p'][0], -da, d['dich']['p'][2])) for d in k.dich]; di(); k._nho.clear()
        k.di_deu(0, 1., 'T', .55); k.di_deu(1, 1., 'P', .55); _nhin_nhau(k, .5 if not gd else .15); _vui(k, 0, 1, muc=.8); return k
    d = sat(k, (0, 1, 2), dat, khe=khe*nho); gio = (0, 0, nhip, nhip); st = k.tinh(0); sa, sb = st['the'][0]['vai_T'][0], st['the'][1]['vai_P'][0]; ro = min(A.dai_tay, B.dai_tay); X = max(sa[0], sb[0])+.52*ro; z = (sa[2]+sb[2])/2-.05*ro; dz = .75*ro; z = min(max(z, max(sa[2]-.8*A.dai_tay, sb[2]-.8*B.dai_tay)), min(sa[2]+.5*A.dai_tay, sb[2]+.5*B.dai_tay))
    for i, th, b, g in ((0, A, 'T', 1), (1, B, 'P', -1)): k.tay(i, b, cho((X, -d/2, z), th.xoay_tay(b, (.45, 0, .9), (0, -g, 0)), ('cho', 0)), *gio, nam_tay=.35)
    om_quanh(k, 0, 'P', 1, 0, [('nguc', -.1), ('nguc', .4), ('lung', .3)], (158, 140, 122, 105, 88), 1, gio, nam_tay=.06)
    tot = None
    for u, (khop, tu, h) in enumerate((('vai_P', A.lech['khuyu_P']*.12, (-.35, -.55, 1)), ('vai_P', A.lech['khuyu_P']*.45, (0, -.8, .6)), ('nguc', A._tam('nguc'), (-.7, -1, .2)), ('lung', A._tam('lung'), (-1, -.6, 0)))):
        p, m = A.ra_mat(khop, tu, don(A_(*h))); D = cham_da(k, 1, 'T', 0, khop, p, m, (-.2, 1, .3), 0); q = k.tay(1, 'T', D, *gio); k.chon_khuyu(buoc=1); g = k.tinh(0)['qua'][len(k.dich)-1]*60/B.cao+sum(max(0, x-.008*B.cao) for x in k.xuyen_tai(0, (1, 'T')).values())*45/B.cao+u*.08; k.bo(q); k._nho.clear()
        if tot is None or g < tot[0]: tot = (g, D, q['khuyu'])
    k.tay(1, 'T', tot[1], *gio, khuyu=tot[2], nam_tay=.12); k.chon_khuyu(); dat(d, True); k.di_deu(0, 1., 'T', .55); k.di_deu(1, 1., 'P', .55); k.bo_qua |= {(i, 'vai', f'nguoi {1-i}') for i in (0, 1)}
    _nhin_nhau(k, .5); _vui(k, 0, 1, muc=.8); return k


def dua_nhan(A, B, vat=None, nhip=5.):
    """A đưa, B nhận bằng tay phải. vat: (bán kính, cao); vật cao vừa hai bàn tay để tay này nắm dưới, tay kia nắm trên."""
    return _thu_khe((A, B), lambda e: _dua_nhan(A, B, vat, nhip, e), (0, .05, .1))


def _dua_nhan(A, B, vat, nhip, xa):
    La, Lb = tay_day(A), tay_day(B); da, db = _xa(A, .68, .34)+xa*A.cao, _xa(B, .68, .34)+xa*B.cao; k = _doi_mat('đưa nhận', A, B, da, db, nhip); r = (vat or (min(A.dai_ban, B.dai_ban)*.38,))[0]; h = vat[1] if vat else (A.rong_ban+B.rong_ban)*2.3
    z, a, b = cao_chung(A, B, da, db, 'P', 'P', muon=-.35); t1, t2 = nhip*.36, nhip*.5; g0 = (-.35*nua_vai(A), da-max(.45*La, bung_truoc(A)+2*r), cao_vai(A)-.5*La-h/2); g1 = (.35*nua_vai(B), -db+max(.45*Lb, bung_truoc(B)+2*r), cao_vai(B)-.45*Lb-h/2); giua = cho((0, 0, z-h/2))
    k.vat['qua'] = dict(loai='qua', r=r, cao=h, chan=False, duong=[(0, cho(g0)), (.4, cho(g0)), (t1, giua), (t2, giua), (nhip*.75, cho(g1)), (nhip, cho(g1))], hinh=[('tru', (0, 0, 0), r, h)])
    va, vb = voi(A, (0, da, 0), [('P', A_(*g0))]), voi(B, (0, -db, 180), [('P', A_(*g1))]); _giu(k, 0, va, 0, .4); _giu(k, 0, a, t1, t2); k.dang(0, nhip*.8); k.dang(1, .3); _giu(k, 1, b, t1, t2); _giu(k, 1, vb, nhip*.75, nhip)
    Ra, Rb = A.xoay_tay('P', (.25, -1, 0), (1, .25, 0)), B.xoay_tay('P', (-.25, 1, 0), (-1, -.25, 0)); k.tay(0, 'P', cho(-r*(Ra @ A.n0['P'])+A_(0, 0, h*.25), Ra, ('vat', 'qua')), 0, 0, t2-.05, nhip*.8, ban_kinh=r, vong=(.05, -.15, -.05)); k.tay(1, 'P', cho(-r*(Rb @ B.n0['P'])+A_(0, 0, h*.76), Rb, ('vat', 'qua')), .4, t1+.12, nhip, nhip+1, ban_kinh=r, lui=(0, -.1*Lb, 0))
    k.nhin = [(0, 0, nhip, 1, .7), (1, 0, nhip*.3, 0, .7), (1, nhip*.3, nhip+1, cho((0, 0, h/2), theo=('vat', 'qua')), .6)]; _vui(k, 0, 1); k.chon_khuyu(); xich_lai(k); keo_vat(k, 'qua', k.dich[0]); keo_vat(k, 'qua', k.dich[1]); return k


TUONG_TAC = {   # khoá: (tên hiện ra, số nhân vật, hàm)
    'cam': ('Cầm đồ', 1, cam), 'uong': ('Uống nước', 1, uong), 'go_cua': ('Gõ cửa', 1, go_cua), 'ngoi_ghe': ('Ngồi ghế', 1, ngoi_ghe), 'lai_xe': ('Lái xe', 1, lai_xe),
    'cuoi': ('Cưỡi', 1, cuoi), 'dua': ('Dựa tường', 1, dua), 'day_xe': ('Đẩy xe', 1, day_xe), 'dua_nhan': ('Đưa và nhận', 2, dua_nhan), 'bat_tay': ('Bắt tay', 2, bat_tay), 'dap_tay': ('Đập tay', 2, dap_tay),
    'om': ('Ôm', 2, om), 'khoac_vai': ('Khoác vai', 2, khoac_vai), 'dat_tay': ('Dắt tay', 2, dat_tay), 'cong': ('Cõng', 2, cong), 'dau_vo': ('Đấu võ vui', 2, dau_vo), 'khieu_vu': ('Khiêu vũ', 2, khieu_vu)}


def tao(ten, *than, **ts):
    if ten not in TUONG_TAC: raise ValueError(f"không có tương tác '{ten}', chọn một trong: {', '.join(TUONG_TAC)}")
    n = TUONG_TAC[ten][1]
    if len(than) != n: raise ValueError(f"tương tác '{ten}' cần {n} nhân vật, đang có {len(than)}")
    if any(t.bon_chan for t in than): raise ValueError('con vật đứng bốn chân chưa làm được tương tác bằng tay, hãy chọn thân đứng hai chân')
    if ten not in ('om', 'dua'): than = [t.tran or t for t in than]      # chỉ cái ôm, dựa tường mới tránh vành mũ; cõng, khoác vai mà né mũ thì hai người đứng xa nhau, tay với hụt
    return chot_cham(TUONG_TAC[ten][2](*than, **ts))


MAU_VAT = {'coc': (.82, .10, .12), 'qua': (.86, .16, .34), 'cua': (.36, .18, .08), 'ban': (.42, .24, .11), 'vo_lang': (.03, .03, .035), 'ghe': (.10, .34, .26), 'yen': (.32, .16, .07), 'tay_lai': (.03, .03, .035), 'tuong': (.72, .62, .46), 'xe_day': (.80, .48, .05)}


def dung_vat(k, cot, bo=(), mau=None, dat=True, fps=24, khung_dau=1):
    """Dựng lưới bpy cho mọi vật của tương tác, đúng cỡ và gốc toạ độ mà bàn tay nhắm tới. -> {tên: vật bpy}.
    bo: tên vật không dựng (cảnh đã có ghế, tường riêng). mau: {tên: (r, g, b) tuyến tính}. dat=True: đặt luôn mốc chuyển động từng khung (hệ của tương tác, chưa kể chỗ đặt cả cặp trong cảnh:
    muốn dời cả cảnh thì gắn các vật vào một vật rỗng rồi dời vật rỗng đó)."""
    from chung import mesh, vat_lieu, vat_the
    ra = {}; mau = {**MAU_VAT, **(mau or {})}; duong = k.nuong_vat(fps) if dat else {}
    for ten, v in k.vat.items():
        if ten in bo: continue
        V, F, M = [], [], []; n = 0; kim = 1
        def them(p, f, vl=0):
            nonlocal n
            V.append(np.asarray(p, float)); F.extend([tuple(int(i)+n for i in q) for q in f]); M.extend([vl]*len(f)); n += len(p)
        def hop(c, h, vl=0, vat=.12):
            """Hộp vát cạnh cho đỡ sắc."""
            h = np.asarray(h, float); b = min(h)*vat*2; P = []; q = []
            for i in range(3):
                for g in (-1, 1):
                    u, w = (i+1) % 3, (i+2) % 3; d = len(P)
                    for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1)): x = np.zeros(3); x[i] = g*h[i]; x[u] = a*(h[u]-b); x[w] = e*(h[w]-b); P.append(x+c)
                    q.append((d, d+1, d+2, d+3) if g > 0 else (d+3, d+2, d+1, d))
            P = np.array(P); G = {tuple(np.sign(np.round(x-c, 9))) : [] for x in P}
            for j, x in enumerate(P): G[tuple(np.sign(np.round(x-c, 9)))].append(j)
            huong = lambda f: f if np.dot(cheo(P[f[1]]-P[f[0]], P[f[2]]-P[f[0]]), P[list(f)].mean(0)-c) > 0 else f[::-1]
            goc = list(G.items()); q += [huong(tuple(j)) for _, j in goc]
            for x, (sa, ja) in enumerate(goc):
                for sb, jb in goc[x+1:]:
                    kh = [i for i in range(3) if sa[i] != sb[i]]
                    if len(kh) == 1: t = kh[0]; ia, ib = [j for j in ja if j//8 != t], [j for j in jb if j//8 != t]; ib = sorted(ib, key=lambda j: j//8); ia = sorted(ia, key=lambda j: j//8); q.append(huong((ia[0], ia[1], ib[1], ib[0])))
            them(P, q, vl)
        def ong(P, r, vl=0, kin=False, m=12):
            """Ống quét qua các điểm P."""
            P = np.asarray(P, float); N = len(P); R = np.broadcast_to(r, N); t = np.roll(P, -1, 0)-np.roll(P, 1, 0) if kin else np.gradient(P, axis=0); g = np.arange(m)*2*math.pi/m; q = []; u = None
            for i in range(N): Fr = khung(t[i], u if u is not None else A_(0, 0, 1) if abs(don(t[i])[2]) < .9 else A_(1, 0, 0)); u = Fr[:, 1]; q.append(P[i]+R[i]*(np.cos(g)[:, None]*Fr[:, 1]+np.sin(g)[:, None]*Fr[:, 2]))
            f = [(i*m+j, i*m+(j+1) % m, ((i+1) % N)*m+(j+1) % m, ((i+1) % N)*m+j) for i in range(N if kin else N-1) for j in range(m)]
            them(np.concatenate(q), f+([] if kin else [tuple(range(m))[::-1], tuple(range((N-1)*m, N*m))]), vl)
        def nang(a, b, r, vl=0, m=20): a, b = A_(*a), A_(*b); d = don(b-a); g = np.linspace(0, math.pi/2, 7); ong([a-d*r*math.cos(x) for x in g]+[b+d*r*math.sin(x) for x in g], [max(r*math.sin(x), r*.02) for x in g]+[max(r*math.cos(x), r*.02) for x in g], vl, m=m)
        H = max(t.cao for t in k.nv); q = v['hinh'][0]
        if ten in ('coc', 'qua'):
            r, h = v['r'], v['cao']; e = r*.10
            if ten == 'coc': z = [(0, 0), (.92*r, 0), (r, .06*h), (r, h-e*.4), (r-e*.4, h), (r-e, h-e*.4), (r-e, .1*h), (0, .1*h)]
            else: z = [(0, 0), (.94*r, 0), (r, .03*h), (r, .97*h), (.94*r, h), (0, h)]
            m = 28; P = np.array([(x*math.cos(a), x*math.sin(a), y) for x, y in ((max(x, 1e-5), y) for x, y in z) for a in np.arange(m)*2*math.pi/m]); them(P, [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(len(z)-1) for j in range(m)])
            a = np.arange(33)[:-1]*2*math.pi/32
            for y in ((.5,) if ten == 'qua' else (.3, .7)): ong(np.stack([np.cos(a)*r*1.0, np.sin(a)*r*1.0, 0*a+y*h], 1), r*.035, 1, True, 8)
        elif ten == 'vo_lang':
            r, t = v['r'], v['r_vanh']; a = np.arange(48)*2*math.pi/48; ong(np.stack([np.cos(a)*r, np.sin(a)*r, 0*a], 1), t, 0, True, 14); nang((0, 0, -t*.6), (0, 0, t*.3), r*.2, 1)
            for g in (12, 168, 270): x = math.radians(g); ong([(math.cos(x)*r*u, math.sin(x)*r*u, -t*.6*(1-u)) for u in np.linspace(.1, .98, 6)], t*.55, 1)
        else:
            for q in v['hinh']:
                if q[0] == 'hop' and not (ten == 'xe_day'): hop(A_(*q[1]), q[2])
                elif q[0] == 'nang': nang(q[1], q[2], q[3], 1 if ten == 'xe_day' else 0)
            c, h = (A_(*q[1]), A_(*q[2])) if v['hinh'][0][0] == 'hop' else (O3, O3); q0 = v['hinh'][0]; e = .013*H
            if ten == 'ban' or v['loai'] == 'ghe':
                c, h = A_(*q0[1]), A_(*q0[2]); day = c[2]-h[2]
                for x in (-1, 1):
                    for y in (-1, 1): ong([(c[0]+x*(h[0]-1.8*e), c[1]+y*(h[1]-1.8*e), z) for z in (0, day*.5, day+h[2]*.5)], (e*.7, e*.85, e), 1)
            if v['loai'] == 'ghe':
                b = A_(*v['hinh'][1][1]); hb = A_(*v['hinh'][1][2]); chan_ = c[2]
                for x in (-1, 1): ong([(x*(hb[0]-1.8*e), b[1], z) for z in (chan_, b[2])], e, 1)
            if ten == 'cua':
                c, h = A_(*q0[1]), A_(*q0[2]); w = .035*H
                for x in (-1, 1): hop(A_(x*(h[0]+w/2+.002*H), c[1], c[2]+w/2), (w/2, h[1]*1.5, h[2]+w/2), 1)
                hop(A_(0, c[1], c[2]+h[2]+w/2+.002*H), (h[0]+w, h[1]*1.5, w/2), 1); nang((h[0]*.78, c[1]+h[1], c[2]*.86), (h[0]*.78, c[1]+h[1]+.018*H, c[2]*.86), .016*H, 1)
                for z in (.52, 1.45): hop(A_(-h[0]*.0, c[1]+h[1]*.72, c[2]*z), (h[0]*.62, h[1]*.36, h[2]*.30), 0)
            if ten == 'xe_day':
                q0 = v['hinh'][1]; c, h = A_(*q0[1]), A_(*q0[2]); tz = v['tay_cam'][0]; hop(c, h, 0, .06); r = max(.02*H, (c[2]-h[2])*.5); w = abs(v['hinh'][0][1][0])
                for x in (-1, 1): ong([(x*w*.9, 0, tz), (x*w*.9, c[1]+h[1], c[2]+h[2]*.7)], .012*H, 1)
                for x in (-1, 1):
                    for y in (-.62, .62):
                        ong([(c[0]+x*h[0]*.86+u*.016*H, c[1]+y*h[1], r) for u in (-1, 1)], r, 1, m=20); ong([(c[0]+x*h[0]*.86, c[1]+y*h[1], z) for z in (r, c[2]-h[2]*.9)], .01*H, 1)
        c = tuple(mau.get(ten, (.5, .5, .5))); c2 = {'coc': (.95, .93, .88), 'qua': (.95, .78, .16), 'cua': (.80, .72, .58)}.get(ten, (.16, .16, .18) if ten in ('vo_lang', 'xe_day', 'tay_lai') else tuple(x*.62 for x in c))
        vl = [vat_lieu(f"TT_{ten}_{i}_{'_'.join(f'{x:.2f}' for x in m)}", m, .55, .6 if i and ten in ('vo_lang', 'xe_day') else 0.) for i, m in enumerate((c, c2))]
        o = vat_the(f'TT_{ten}', mesh(f'TT_{ten}', np.concatenate(V), F, vl, M, muot=ten in ('coc', 'vo_lang', 'yen', 'tay_lai')), cot); o.rotation_mode = 'QUATERNION'; ra[ten] = o
        ds = duong.get(ten) or [(0, *(lambda p, R: (tuple(p), tuple(quat(R))))(*k.vat_tai(ten, 0)))]; dung_yen = all(np.allclose(d[1], ds[0][1], atol=1e-5) and np.allclose(d[2], ds[0][2], atol=1e-5) for d in ds); cu = None
        for t, p, w in ds[:1] if dung_yen else ds:
            w = np.array(w); w = -w if cu is not None and w @ cu < 0 else w; cu = w; o.location, o.rotation_quaternion = p, w
            if not dung_yen: f = khung_dau+t*60/k.bpm*fps; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
    return ra


def khop_mau(cao=1.6, dau=.2, vai=.125, tay=.41, chan=.47):
    """Bộ khớp chữ T cho thân thử: dau là phần đầu trên cả bề cao, vai nửa bề rộng vai, tay từ vai tới cổ tay, chan bề dài chân (đều theo bề cao)."""
    H = cao; hz = chan*H; vz = (1-dau-.035)*H; v = vai*H; k = {'hong': (0, 0, hz+.03*H), 'dau': (0, 0, (1-dau)*H)}; dz = vz-k['hong'][2]; k['lung'] = (0, 0, k['hong'][2]+dz*.33); k['nguc'] = (0, 0, k['hong'][2]+dz*.66); k['co'] = (0, 0, vz+.005*H); L = tay*H
    for b, g in (('T', 1), ('P', -1)):
        x = v; k[f'vai_{b}'] = (g*x, 0, vz-.02*H); k[f'khuyu_{b}'] = (g*(x+L*.52), 0, vz-.02*H); k[f'co_tay_{b}'] = (g*(x+L), 0, vz-.02*H); m = x+L+.045*L*2; z = vz-.02*H; k[f'ban_tay_{b}'] = (g*m, 0, z); e = .11*L
        for i, n in enumerate(('tro', 'giua', 'ut')): y = (i-1)*.075*L; k[f'ngon_{n}_{b}_1'] = (g*(m+e), y, z); k[f'ngon_{n}_{b}_2'] = (g*(m+e*1.75), y, z)
        k[f'ngon_cai_{b}_1'] = (g*(m+.1*e), -.1*L, z-.01*L); k[f'ngon_cai_{b}_2'] = (g*(m+.65*e), -.155*L, z-.01*L); h = .062*H; k[f'hang_{b}'] = (g*h, 0, hz); k[f'goi_{b}'] = (g*h, -.003*H, hz*.53); k[f'co_chan_{b}'] = (g*h, 0, .045*H); k[f'mui_chan_{b}'] = (g*h, -.085*H, .015*H)
    return {n: tuple(float(c) for c in v) for n, v in k.items()}
