"""Động tác là dữ liệu: các tư thế đặt ở từng nhịp. Tả được dáng nào thì dựng được dáng đó.

    dt = DongTac('lac_hong', nhip=4, khoa={0: dict(hong=(.12, 0, -.05), tay=(.4, .5, -.3)), 2: dict(hong=(-.12, 0, -.05)), ...})
Bộ này đổi các tư thế thành KÊNH theo từng khung (xem xuong.py), chồng nhiều lớp lên nhau, rồi tự kiểm và tự sửa.
"""
import math, difflib
import numpy as np
from xuong import *
from xuong import _k

DOI = ('tay', 'khuyu', 'long', 'gap', 'ngon', 'chan', 'ban', 'goi', 'canh', 'truoc', 'ban_truoc')      # viết không có _T, _P là cả hai bên
DO = {k: v for k, v in KENH.items()}
MOC = {      # mốc tay chạm tới: (hướng ngón: ngang ra ngoài, trước, lên), độ nhấc khuỷu, lòng bàn tay cách da bao nhiêu
    'ma': ((-.25, .10, 1), 10, .0), 'tai': ((-.1, .1, 1), 35, .0), 'thai_duong': ((-.55, .35, .8), 45, .0), 'sau_dau': ((-1, .1, .35), 70, .0), 'dinh_dau': ((-1, .2, .1), 60, .0), 'cam': ((-.35, .05, 1), 5, .0), 'mieng': ((-.75, .05, .75), 15, .0), 'mat': ((-.45, .05, 1), 25, .0), 'tran': ((-1, .1, .25), 40, .0),
    'hong': ((-.30, .80, -.45), 42, .0), 'bung': ((-1, .05, -.05), 5, .0), 'nguc': ((-1, .0, .15), 10, .0), 'tim': ((-1, 0, .25), 10, .0), 'vai': ((-.3, -.5, .3), 25, .0), 'mong': ((0, -.2, -1), 10, .0), 'lung': ((-1, 0, -.1), 5, .0), 'goi': ((-.15, .35, -1), 12, .0), 'dui': ((-.1, .6, -1), 10, .0), 'khuyu_tay': ((-1, .2, .1), 5, .0)}
CHAP = {'chap': (.62, -.16), 'chap_nguc': (.40, -.20), 'chap_cao': (.28, .72), 'chap_thap': (.42, -.62)}      # hai lòng bàn tay úp vào nhau trước người: (ra trước, cao) theo chiều dài tay
CHEO = {'vai', 'khuyu_tay', 'tim'}      # tay này chạm bên kia người


class LoiDongTac(ValueError): pass


def _loi(ten, co, gi): g = difflib.get_close_matches(str(ten), co, 4, .4); return LoiDongTac(f"không có {gi} '{ten}'" + (f", gần giống: {', '.join(g)}" if g else f"; chọn trong: {', '.join(co)}"))


def tu_the(d):
    """Tư thế người viết -> {kênh: giá trị hoặc ('moc', tên, cách)}. Báo lỗi rõ khi viết sai."""
    if not isinstance(d, dict): raise LoiDongTac(f'mỗi nhịp là một dict tư thế, đang là {d!r}')
    ra = {}
    for k, v in d.items():
        if k in ('mat', 'kieu'): ra[k] = v; continue
        if k == 'vai' and not isinstance(v, (tuple, list)): v = (v, v)
        ten = [k] if k in DO else [k+'_T', k+'_P'] if k in DOI else None
        if ten is None: raise _loi(k, [*(q for q in DO if q[-2:] not in ('_T', '_P')), *DOI, 'mat'], 'phần thân')
        for q in ten:
            if q[:4] == 'ngon' and isinstance(v, str):
                if v not in BAN_TAY: raise _loi(v, list(BAN_TAY), 'hình bàn tay')
                ra[q] = A(BAN_TAY[v], float); continue
            if q[:3] == 'tay' and (isinstance(v, str) or (isinstance(v, (tuple, list)) and v and isinstance(v[0], str))):
                m, *x = (v,) if isinstance(v, str) else v; x = float(x[0]) if x else 0.
                if m not in MOC and m not in CHAP and m.replace('_kia', '') not in CHEO: raise _loi(m, [*MOC, *CHAP, *(c+'_kia' for c in CHEO)], 'chỗ để tay')
                ra[q] = ('moc', m, x); continue
            x = np.atleast_1d(np.asarray(v, float)) if isinstance(v, (int, float, tuple, list, np.ndarray)) and not isinstance(v, bool) else None
            if x is None or x.shape != (DO[q],) or not np.isfinite(x).all(): raise LoiDongTac(f"'{k}' cần {DO[q]} số, đang là {v!r}")
            ra[q] = x
    return ra


def guong(p):
    """Lật trái phải một tư thế đã đọc."""
    ra = {}
    for k, v in p.items():
        q = k[:-1]+('P' if k[-1] == 'T' else 'T') if k[-2:] in ('_T', '_P') else k
        if q == k and not isinstance(v, (tuple, str, dict)):
            v = np.array(v, float)
            if k == 'hong': v[0] = -v[0]
            elif k in ('hong_x', 'lung', 'dau'): v[1:] = -v[1:]
            elif k == 'vai': v = v[::-1]
            elif k in ('duoi',): v[0] = -v[0]
        ra[q] = v
    return ra


class DongTac:
    """nhip: dài mấy nhịp. khoa: {nhịp: tư thế}. lap: lặp lại; guong: diễn xong thì diễn tiếp bản lật trái phải.
    kieu: 'muot' (mềm, mặc định), 'giat' (bật nhanh rồi khựng, kiểu robot, hip hop), 'deu' (đều tăm tắp), 'nay' (nảy theo nhịp).
    truot: bàn chân được lướt trên sàn (moonwalk). bpm: tốc độ hợp nhất khi không có nhạc. can: có tự giữ thăng bằng không."""
    def __init__(s, ten, nhip, khoa, lap=True, guong_=False, kieu='muot', truot=False, bpm=120, can=True, ta='', nhom='', mem=1., di=None, **bo):
        s.ten, s.lap, s.kieu, s.truot, s.bpm, s.can, s.ta, s.nhom, s.mem = ten, bool(lap), kieu, bool(truot), float(bpm), bool(can), ta, nhom, float(mem); s.di = di      # di: quãng dời (ngang, tới) mỗi vòng, theo bề dài chân
        if bo.get('guong') is not None: guong_ = bo.pop('guong')
        if bo: raise _loi(next(iter(bo)), ['nhip', 'khoa', 'lap', 'guong', 'kieu', 'truot', 'bpm', 'can', 'ta'], 'tuỳ chọn')
        if kieu not in ('muot', 'giat', 'deu', 'nay'): raise _loi(kieu, ['muot', 'giat', 'deu', 'nay'], 'kiểu nối')
        if not khoa: raise LoiDongTac(f"động tác '{ten}' chưa có tư thế nào")
        n = float(nhip); s.khoa = sorted((float(t), tu_the(p)) for t, p in khoa.items())
        if n <= 0 or s.khoa[0][0] < 0 or s.khoa[-1][0] > n+1e-6: raise LoiDongTac(f"động tác '{ten}' dài {n:g} nhịp nên các mốc phải từ 0 đến {n:g}")
        if guong_:
            if s.khoa[-1][0] > n-1e-6: s.khoa = [q for q in s.khoa if q[0] < n-1e-6]
            s.khoa += [(t+n, guong(p)) for t, p in s.khoa]; n *= 2
        s.nhip = n; s._lap()

    def _lap(s):
        s.duong, s.mocs, s.mat = {}, {}, [(t, p['mat']) for t, p in s.khoa if 'mat' in p]; s.kieu_moc = [(t, p.get('kieu', s.kieu)) for t, p in s.khoa]
        for k in dict.fromkeys(k for _, p in s.khoa for k in p if k not in ('mat', 'kieu')):
            ds = [(t, p[k]) for t, p in s.khoa if k in p]
            if any(isinstance(v, tuple) for _, v in ds): s.mocs[k] = [(t, v if isinstance(v, tuple) else None) for t, v in ds]
            s.duong[k] = ds

    def lay(s, k, x, thay=None):
        """Giá trị kênh k ở các nhịp x (mảng). thay: {mốc: tọa độ gần đúng} để tay đi tới mốc theo đường cong đẹp."""
        ds = [(t, (thay(k, v) if isinstance(v, tuple) else v)) for t, v in s.duong[k]]; t = A([a for a, _ in ds]); V = np.stack([v for _, v in ds]); return s._noi(t, V, x)

    def _noi(s, t, V, x):
        n = s.nhip; x = np.asarray(x, float)
        if len(t) == 1: return np.repeat(V, len(x), 0)
        if s.lap and t[-1] < n-1e-6: t = np.r_[t[-1]-n, t, t[0]+n]; V = np.concatenate([V[-1:], V, V[:1]]); vong = True
        else: vong = s.lap
        x = np.mod(x, n) if s.lap else np.clip(x, t[0], t[-1]); i = np.clip(np.searchsorted(t, x, 'right')-1, 0, len(t)-2); h = np.diff(t); u = np.clip((x-t[i])/h[i], 0, 1)[:, None]; a, b = V[i], V[i+1]
        kieu = [next((k for q, k in reversed(s.kieu_moc) if q <= (tt % n if s.lap else tt)+1e-6), s.kieu) for tt in t[1:]]; K = A(kieu)[i]
        d = np.diff(V, axis=0)/h[:, None]; m = np.zeros_like(V)      # độ dốc không vọt quá hai đầu
        if vong: d0, d1 = np.concatenate([d[-1:], d]), np.concatenate([d, d[:1]]); h0, h1 = np.r_[h[-1], h], np.r_[h, h[0]]
        else: d0, d1 = np.concatenate([d[:1]*0, d]), np.concatenate([d, d[-1:]*0]); h0, h1 = np.r_[h[0], h], np.r_[h, h[-1]]
        cung = d0*d1 > 0; w1, w2 = (2*h1+h0)[:, None], (h1+2*h0)[:, None]; m = np.where(cung, (w1+w2)/(w1/np.where(cung, d0, 1)+w2/np.where(cung, d1, 1)), 0.); H = h[i][:, None]
        muot_ = a*(2*u**3-3*u**2+1)+b*(3*u**2-2*u**3)+H*(m[i]*(u**3-2*u**2+u)+m[i+1]*(u**3-u**2)); g = np.clip(u/.38, 0, 1); g = muot(g)+.055*np.sin(np.pi*np.clip((u-.30)/.34, 0, 1))
        ra = np.where((K == 'giat')[:, None], a+(b-a)*g, np.where((K == 'deu')[:, None], a+(b-a)*u, muot_)); return np.where((K == 'nay')[:, None], a+(b-a)*np.where(np.linalg.norm(b, axis=1) > np.linalg.norm(a, axis=1), 1-(1-u[:, 0])**2, u[:, 0]**2)[:, None], ra)

    def trong_moc(s, k, x):
        """{mốc: (độ mạnh (T,), cách (T,))} của tay k."""
        ds = s.mocs[k]; t = A([a for a, _ in ds]); ten = list(dict.fromkeys(v[1] for _, v in ds if v)); ra = {}
        for m in ten: V = A([[float(v is not None and v[1] == m), v[2] if v is not None and v[1] == m else 0.] for _, v in ds]); q = s._noi(t, V, x); w = np.clip(q[:, 0], 0, 1); ra[m] = w, np.where(w > 1e-3, q[:, 1]/np.maximum(w, 1e-3), 0)
        return ra


# ───────────────────────── chồng lớp ─────────────────────────
class Lop:
    """Một động tác đặt vào phim: từ giây t0 tới t1, vào và ra êm."""
    def __init__(s, dt, t0, t1, bpm=None, vao=.35, ra=.4, to=1., nhip0=0., chi=None, pha=None): s.dt, s.t0, s.t1, s.bpm, s.vao, s.ra, s.to, s.nhip0, s.chi, s.pha = dt, t0, t1, bpm or dt.bpm, vao, ra, to, nhip0, chi, pha
    def nang(s, t): return muot((t-s.t0+s.vao*.6)/max(s.vao, 1e-3))*(1-muot((t-s.t1+s.ra*.35)/max(s.ra, 1e-3)))
    def nhip(s, t): return s.pha(t) if s.pha else (t-s.t0)*s.bpm/60+s.nhip0


TRE = {'hong': 0, 'hong_x': 0, 'lung': .035, 'dau': .075, 'vai': .03, 'tay_T': .05, 'tay_P': .05, 'long_T': .06, 'long_P': .06, 'gap_T': .11, 'gap_P': .11, 'ngon_T': .10, 'ngon_P': .10}      # phần xa thân tới sau phần gần thân, chuyển động mới mềm


def tron_lop(X, lop, t):
    """Chồng các lớp theo thứ tự: lớp sau phủ lên lớp trước ở những phần thân nó có tả. Trả về (kênh, mốc tay)."""
    T = len(t); K = {k: np.tile(A(v, float), (T, 1)) for k, v in MAC_DINH.items()}; M = {'tay_T': {}, 'tay_P': {}}; truot, can = np.zeros(T), np.ones(T)
    for l in lop:
        w = l.nang(t); g = w > 1e-4
        if not g.any(): continue
        i0, i1 = np.flatnonzero(g)[[0, -1]]; q = slice(i0, i1+1); tq, wq = t[q], w[q][:, None]; dt = l.dt; truot[q] = truot[q]*(1-w[q])+dt.truot*w[q]; can[q] = can[q]*(1-w[q])+dt.can*w[q]
        bu = getattr(l, 'bu', None); giu = np.where(np.arange(len(wq)) <= np.argmax(wq > wq.max()-1e-9), 1, wq[:, 0]/wq.max())[:, None] if bu else None
        thay = lambda k, v: uoc_moc(X, k, v[1], v[2])
        for k in dt.duong:
            if k[0] == '@' and k not in K: K[k] = np.zeros((T, 3))
            if l.chi and k.split('_')[0] not in l.chi and k not in l.chi: continue
            tre = TRE.get(k, 0)*dt.mem if dt.kieu != 'giat' else TRE.get(k, 0)*.3; v = dt.lay(k, l.nhip(tq-tre), thay)
            if l.to != 1 and k in ('hong', 'hong_x', 'lung', 'dau', 'bay', 'gian'): v = v*l.to
            if k in ('hong_x', 'lung', 'dau'):      # vừa lộn trọn vòng thì 360 độ cũng là 0: nối theo đường ngắn, kẻo tiếp đất xong người quay tít ngược lại một vòng
                r0 = np.searchsorted(tq, l.t1-l.ra*.35)-1; v = v+360*np.round((K[k][i0]-v[0])/360)
                if 0 < r0 < len(tq)-1 and wq[r0, 0] > .99: v[r0:] += 360*np.round((K[k][i0+r0]-v[r0])/360)
            K[k][q] = K[k][q]*(1-wq)+v*wq
            if bu and k in bu: K[k][q] -= bu[k][q]*giu      # phần dời đã nằm trong gốc vị trí
            if k in M:
                moi = dt.trong_moc(k, l.nhip(tq-tre)) if k in dt.mocs else {}
                for m, (a, c) in M[k].items(): a[q] *= 1-w[q]
                for m, (a, c) in moi.items(): a0, c0 = M[k].setdefault(m, (np.zeros(T), np.zeros(T))); s_ = a0[q]+a*w[q]; c0[q] = np.where(s_ > 1e-4, (c0[q]*a0[q]+c*a*w[q])/np.maximum(s_, 1e-4), 0); a0[q] = s_
        if not any(k.startswith('tay') for k in dt.duong): continue
        for ben in 'TP':      # lớp có tay mà không tả khuỷu, lòng bàn tay, ngón: về mặc định, khỏi dính của lớp trước
            if 'tay_'+ben in dt.duong:
                for k in ('khuyu_', 'long_', 'gap_', 'ngon_', 'huong_'):
                    if k+ben not in dt.duong: K[k+ben][q] = K[k+ben][q]*(1-wq)+A(MAC_DINH[k+ben], float)*wq
                for k in K:
                    if k[:6] == '@ngon_' and k[-3:-1] == f'{ben}_' and k not in dt.duong: K[k][q] = K[k][q]*(1-wq)      # dáng ngón riêng của lớp trước thì buông ra
    return K, {k: {m: v for m, v in d.items() if v[0].max() > 1e-3} for k, d in M.items()}, truot, can


# ───────────────────────── mốc tay trên người ─────────────────────────
def _cho_moc(X, ben, m, cach):
    """(xương, điểm da, hướng ra) của mốc m cho tay ben."""
    sg = BEN[ben]; kia = m.endswith('_kia'); g = m[:-4] if kia else m; b = ('P' if ben == 'T' else 'T') if kia else ben; return X.moc.get(f'{g}_{b}') or X.moc[g]


def uoc_moc(X, k, m, cach):
    """Tọa độ kênh tay gần đúng của mốc, ở dáng dựng hình."""
    ben = k[-1]; c = X.chi[('tay_' if 'tay_T' in X.chi else 'truoc_')+ben]; sg = BEN[ben]; N = X.he_nguc
    if m in CHAP: a = CHAP[m]; p = X.D[c.tren]*(0, 1, 1)+A((sg*(.02+cach*.5*X.do['ban_tay']), 0, 0))+(N[:, 1]*a[0]+N[:, 2]*a[1])*c.dai
    else: _, p, h = _cho_moc(X, ben, m, cach); p = p+h*(.3+cach)*X.do['ban_tay']
    v = (p-X.D[c.tren])/c.dai; v = v*min(1., 1/max(np.linalg.norm(v), 1e-6)); return A((sg*(v@N[:, 0]), v@N[:, 1], v@N[:, 2]))


def dich_tay(X, R, M, K):
    """Mốc -> đích cổ tay đang chuyển động theo thân, và hướng bàn tay để lòng bàn tay áp đúng vào da."""
    ra = {}; bt = X.do['ban_tay']; Gn = R.G[:, X.vai_tro['nguc']] @ X.he_nguc[None]
    for k, ds in M.items():
        ben = k[-1]; ten = ('tay_' if 'tay_T' in X.chi else 'truoc_')+ben
        if not ds or ten not in X.chi: continue
        c = X.chi[ten]; sg = c.ben; P, F, N, W, Q = np.zeros((R.T, 3)), np.zeros((R.T, 3)), np.zeros((R.T, 3)), np.zeros(R.T), np.zeros(R.T)
        for m, (w, cach) in ds.items():
            if m in CHAP:
                a = CHAP[m]; g = nhan(Gn, A((0, a[0], a[1])))*c.dai+(R.P[:, X.chi[ten[:-1]+'T'].tren]+R.P[:, X.chi[ten[:-1]+'P'].tren])/2; h = nhan(Gn, A((sg, 0, 0.))); p = g+h*(.155*bt+cach[:, None]*.5*bt); f = nhan(Gn, A((0, .55, .85 if a[1] > -.5 else .3))); q = 0.
            else:
                b, d, h0 = _cho_moc(X, ben, m, 0); goc = m.replace('_kia', ''); f0, q, _ = MOC[goc]; h = nhan(R.G[:, b], h0); p = R.diem(b, d)+h*(.15+cach[:, None])*bt; Gb = R.G[:, b] if goc not in ('hong', 'mong') else Gn@X.he_nguc.T[None]; f = nhan(Gb, X.he_nguc@A((sg*f0[0], f0[1], f0[2]))); f = f-h*(f*h).sum(1, keepdims=True)*.85
            f = chuan(f); w_ = w[:, None]; P += (p-f*.42*bt)*w_; F += f*w_; N -= h*w_; W += w; Q += q*w
        i = np.maximum(W, 1e-6)[:, None]; ra[ten] = (P/i, np.clip(W, 0, 1), chuan(F/i+1e-9), chuan(N/i+1e-9)); K['khuyu_'+ben] = K['khuyu_'+ben]+Q[:, None]
    return ra


# ───────────────────────── bước chân ─────────────────────────
DANG_DI = {      # sải (theo chiều dài chân ở tốc độ chuẩn), phần chạm đất, nhấc cao, nhịp nhún, bay, nghiêng tới
    'di': dict(sai=1.62, cham=.60, cao=.13, nhun=.035, bay=0., cui=3., lac=.045, chuan=1.6), 'chay': dict(sai=2.9, cham=.34, cao=.38, nhun=.05, bay=.10, cui=11., lac=.02, chuan=4.2), 'ron_ren': dict(sai=.95, cham=.68, cao=.26, nhun=.05, bay=0., cui=14., lac=.05, chuan=.8), 'nhun_nhay': dict(sai=1.5, cham=.40, cao=.26, nhun=.05, bay=.16, cui=4., lac=.03, chuan=2.2), 'hung_dung': dict(sai=1.35, cham=.56, cao=.22, nhun=.05, bay=0., cui=-3., lac=.08, chuan=1.7), 'met': dict(sai=.85, cham=.70, cao=.07, nhun=.04, bay=0., cui=14., lac=.07, chuan=.9),
    'bo_ngang': dict(sai=.80, cham=.58, cao=.20, nhun=.025, bay=0., cui=0., lac=.0, chuan=1.1), 'truon': dict(sai=1.25, cham=.62, cao=.20, nhun=.05, bay=0., cui=0., lac=.06, chuan=.75)}      # cua bò ngang; rùa biển, hải cẩu trườn bằng vây


class DuongDi:
    """Đường đi của gốc nhân vật theo khung và chỗ đặt từng bàn chân. pos (T,3), h (T,), kieu (T,) tên dáng đi."""
    def __init__(s, X, t, pos, h, kieu, to=1., rieng=(), phang=()): s.rieng = list(rieng); s.phang = {(max(a-1, 0), b) for a, b in phang}; s.X, s.t, s.pos, s.h, s.kieu, s.to = X, t, pos, h, kieu, to; s.dt = t[1]-t[0] if len(t) > 1 else 1/24; s._pha()      # phang: quãng thân tự bay đi (nhào lộn, nhảy xa), không nhón gót lấy đà

    def _pha(s):
        X, L = s.X, s.X.L*s.to; v = np.gradient(s.pos[:, :2], s.dt, axis=0) if len(s.t) > 1 else np.zeros((1, 2)); v = np.linalg.norm(v, axis=1); w = abs(np.gradient(np.unwrap(s.h), s.dt)) if len(s.t) > 1 else v*0; s.v = v
        for a, b in s.rieng: v[a:b+1] = 0; w[a:b+1] = 0      # đoạn đi theo động tác riêng: bước chân do động tác đó lo
        g = lambda k: A([DANG_DI[q][k] for q in s.kieu]); chuan_ = g('chuan')*math.sqrt(L/.8)*1.0; ti = np.clip(v/np.maximum(chuan_*L/.8, 1e-3), .02, 4); sai = g('sai')*(.74 if X.kieu == 'bon_chan' else 1.)*L*np.clip(ti, .15, 2.4)**.45; f = np.maximum(v/sai, np.minimum(w/math.radians(95), 1.6) if not getattr(X, 'chan_them', ()) else np.minimum(w/math.radians(34), 3.2)); f = np.where(v+w*.2 < .02, 0, f); ch = g('cham'); ph = np.zeros(len(v)); nho = 99
        for i in range(1, len(v)):      # cất bước: một chân nhấc lên ngay, vài bước đầu ngắn và nhanh hơn
            nho = nho+1 if f[i] > 0 else 0; ph[i] = ph[i-1]+(f[i]+f[i-1])/2*s.dt*(1.45 if nho < .45/s.dt and i > 2 else 1)
            if nho == 1 and i > 2: ph[i] += (ch[i]-.02-ph[i]) % .5
        s.cham_, s.cao_, s.nhun_, s.bay_, s.cui_, s.lac_ = (em(g(k), 4) for k in ('cham', 'cao', 'nhun', 'bay', 'cui', 'lac')); s.di = em(np.clip(np.maximum(v/(.25*L*2), w/1.2), 0, 1), 3); s.ph = ph; s.ti = np.clip(ti, 0, 2)

    def chan(s, lech):
        """Bàn chân có lệch pha lech (0..1). Trả về hàm(san (3,)) -> (chỗ ngoài đời (T,3), hướng, nhấc gót độ, chạm 0..1)."""
        T = len(s.t); ph = s.ph+lech; X = s.X; L = X.L*s.to; ra = np.zeros(T); tong = ph[-1]
        # quãng chân ở trên không: pha phần lẻ từ cham tới 1; mỗi quãng chạy trọn kể cả khi người đã dừng
        doi = np.flatnonzero(np.diff(np.floor(ph-s.cham_)) > 0)+1; quang = []
        for i in doi:
            n = math.floor(ph[i]-s.cham_[i]); het = np.flatnonzero(ph >= n+1); j = int(het[0]) if len(het) else None
            f = max(np.gradient(s.ph)[min(i, T-1)]/s.dt, .5); toi_da = int(max(4, min(.65, (1-s.cham_[i])/f*1.35)/s.dt)); j = min(j if j is not None else i+toi_da, i+toi_da); quang.append((i-1, j))
        if lech % 1 > s.cham_[len(ph)//2] and ph[-1] > ph[0]+.05:      # bắt đầu chạy: chân này bước ngay
            i = int(np.flatnonzero(ph > ph[0]+.02)[0]); j = int(np.flatnonzero(ph >= math.floor(lech)+1)[0]) if ph[-1] >= math.floor(lech)+1 else i+6; quang.insert(0, (max(i-1, 0), min(max(j, i+3), i+int(.4/s.dt))))
        return [q for k, q in enumerate(quang) if k == 0 or q[0] > quang[k-1][1]]

    def _buoc_gon(s, quang, san, thu_tu):
        """Dừng lại rồi mà chân còn trước sau thì bước thêm một bước ngắn cho gọn."""
        T = len(s.t); L = s.X.L*s.to; yen = np.convolve(s.di < .04, np.ones(3), 'same') > 2; i = 0; cho = lambda f: s.pos[f]+nhan(quanh(LEN, s.h[f]), san); n = int(.30/s.dt)
        while i < T:
            if not yen[i]: i += 1; continue
            j = i
            while j+1 < T and yen[j+1]: j += 1
            truoc = [q for q in quang if q[0] < i+2]
            if truoc and i > 0:
                a = truoc[-1]; sau = min([q[0] for q in quang if q[0] >= i+2], default=T-1); m = min((a[1]+sau)//2, T-1); k = max(a[1]+2, i)+int((.04+.20*thu_tu)/s.dt); g = min(min(a[1], T-1)+1, T-1)
                if m < i and np.linalg.norm(cho(m)-cho(j)) > .05*L and k+n < min(j, sau): quang.append((k, k+n))
                elif k+n < min(j, sau) and a[1] < i and np.linalg.norm(cho((a[1]+k)//2)-cho(j)) > .05*L: quang.append((k, k+n))
            i = j+1
        return sorted(quang)

    def giai(s):
        """{tên chân: (chỗ ngoài đời, hướng rad, nhấc gót độ, chạm, cao)}. Chân chạm đất đứng yên tuyệt đối."""
        X = s.X; T = len(s.t); L = X.L*s.to; ds = [*(c for c in X.chi.values() if c.loai == 'chan'), *getattr(X, 'chan_them', ())]; lech = {**lech_chan(X, s.kieu), **{c.ten: c.lech for c in getattr(X, 'chan_them', ())}}; ra = {}      # chân thừa của nhện, bọ cũng có chỗ đặt riêng
        for so, c in enumerate(ds):
            san = A((X.D[c.ban][0], X.D[c.ban][1], 0.))*s.to; quang = s._buoc_gon(s.chan(lech[c.ten]), san, so); quang = s._chen(quang); cho = lambda f: s.pos[min(max(int(f), 0), T-1)]+nhan(quanh(LEN, s.h[min(max(int(f), 0), T-1)]), san); P = np.empty((T, 3)); H = np.empty(T); G = np.zeros(T); cham = np.ones(T); cao = np.zeros(T)
            moc = [0, *[(b+a2)//2 if b < a2 else b for (_, b), (a2, _) in zip(quang, quang[1:])], *([T-1] if quang else [])]      # chỗ đặt chân: ngay dưới người ở giữa quãng chạm đất
            dat, hd = [cho(0)], [s.h[0]]
            for m in moc[1:]: dat.append(cho(m)); hd.append(s.h[m])
            i0 = 0
            for k, (a, b) in enumerate(quang):
                P[i0:a+1] = dat[k]; H[i0:a+1] = hd[k]; b_ = min(b, T-1); f = np.arange(a, b_+1); u = (f-a)/max(b-a, 1); e = muot(np.clip(u*1.06-.02, 0, 1)); P[f] = dat[k]+(dat[k+1]-dat[k])*e[:, None]; H[f] = hd[k]+(hd[k+1]-hd[k])*e; n = np.linalg.norm((dat[k+1]-dat[k])[:2]); z = s.cao_[a]*L*(.35+.65*min(1, n/(.5*L))); cao[f] = z*np.sin(np.pi*np.clip(u, 0, 1)**.85)**1.2; cham[f] = np.where((u > 0) & (u < 1), 0, 1)
                nhanh = min(1, n/(.8*L)) if (a, b) not in s.phang else 0.; toi = np.sign(((dat[k+1]-dat[k])[:2]@A((math.sin(hd[k]), -math.cos(hd[k])))) or 1); g = np.interp(u, [0, .25, .62, .9, 1], [26, 42, 6, -14, -9]); g = g if toi > 0 else np.interp(u, [0, .3, .8, 1], [-4, 8, 20, 12]); G[f] = g*nhanh; t0 = max(i0, a-max(2, int(.13/s.dt))); fr = np.arange(t0, a); G[fr] = 26*nhanh*(toi > 0)*muot((fr-t0+1)/max(a-t0+1, 1)); t1 = min(T-1, b_+max(2, int(.08/s.dt))); fs = np.arange(b_, t1+1); i0 = b_+1
                if len(fs) and b_ < T-1: G[fs] = G[b_]*(1-muot((fs-b_)/max(t1-b_, 1)))
            if i0 < T: P[i0:] = dat[-1] if len(dat) == len(quang)+1 else dat[len(quang)]; H[i0:] = hd[len(quang)]
            for a, b in s.rieng:
                P0, H0, G0, z0 = P[a-1].copy(), H[a-1], G[a-1], cao[a-1]; P[a:b+1] = s.pos[a:b+1]+nhan(quanh(LEN, s.h[a:b+1]), san); H[a:b+1] = s.h[a:b+1]; G[a:b+1] = 0; cham[a:b+1] = 1; cao[a:b+1] = 0
                l = P0-P[a]; l[2] = 0; d = np.linalg.norm(l); m = min(int(.25/s.dt), b-a)
                if a < 1 or m < 3 or not .05*L < d < 1.2*L: continue      # bước đi dở dang: chân còn ở phía sau thì bước nốt cho gọn, không nhảy cóc về dưới thân
                f = np.arange(a, a+m); u = (f-a+1)/(m+1); e = 1-muot(u); P[f] += l*e[:, None]; H[f] += (np.remainder(H0-s.h[a]+math.pi, 2*math.pi)-math.pi)*e; G[f] = G0*e; cao[f] = z0*e+.30*min(d, .5*L)*np.sin(math.pi*u); cham[f] = 0
            ra[c.ten] = (P, H, G, cham, cao)
        return ra

    def _chen(s, quang):
        quang = [q for q in quang if not any(q[0] < b and q[1] > a for a, b in s.rieng)]; return sorted(quang+[(max(a-1, 0), b) for a, b in s.rieng])

    def than(s):
        """Hông, thân, tay đung đưa theo bước: (kênh cộng thêm, độ mạnh)."""
        X = s.X; p = s.ph*2*math.pi; w = s.di; C = np.cos(p-.25); tru = np.cos(p-1.88); chay = np.clip((s.bay_-.02)/.08, 0, 1); K = {}; ti = np.clip(s.ti, .4, 1.3)      # pha 0: chân trái vừa chạm đất phía trước; tru: 1 lúc người dồn lên chân trái
        nh = -s.nhun_*np.cos(2*p-.63-1.5*chay)*ti; K['hong'] = np.stack([s.lac_*tru, 0*p, nh-.030-.05*chay-(.05 if X.kieu == 'bon_chan' else 0.)], 1)*w[:, None]; K['bay'] = (s.bay_*np.maximum(0, np.cos(2*p-5.28))*w)[:, None]
        K['hong_x'] = np.stack([s.cui_*.35, -3.*tru, -7*C*ti], 1)*w[:, None]; K['lung'] = np.stack([s.cui_*.65, 4.*tru, 13*C*ti], 1)*w[:, None]; K['dau'] = np.stack([-s.cui_*.2+2*np.cos(2*p-.9), 0*p, 0*p], 1)*w[:, None]; K['gian'] = (-.022*np.cos(2*p-.63-1.5*chay)*ti*w*(1+chay))[:, None]
        for ben, sg in BEN.items():      # tay ngược chân; chạy thì gập khuỷu
            d = -sg*C*ti; di = np.stack([.20+.02*abs(d), .10+.44*d, -.93+.13*d*d], 1); ch = np.stack([.13-.22*np.maximum(d, 0), .16+.40*d, -.42+.30*np.maximum(d, 0)-.10*np.maximum(-d, 0)], 1); K['tay_'+ben] = di*(1-chay[:, None])+ch*chay[:, None]; K['long_'+ben] = np.stack([-1+0*d, .1+0*d, .15*chay], 1); K['ngon_'+ben] = A(BAN_TAY['tha'])*(1-chay[:, None])+A((.6, .75, .8, .85, .9, 0))*chay[:, None]; K['gap_'+ben] = np.stack([6-14*np.cos(p+(0 if sg < 0 else math.pi)), 0*p], 1); K['khuyu_'+ben] = (18*chay)[:, None]
        return K, w


def lech_chan(X, kieu):
    k = kieu[len(kieu)//2] if len(kieu) else 'di'; chan = [c for c in X.chi.values() if c.loai == 'chan']
    if len(chan) == 2: return {'chan_T': .0, 'chan_P': .5}
    if X.kieu == 'bon_chan': return dict(chan_T=0., truoc_T=.25, chan_P=.5, truoc_P=.75) if k != 'chay' or getattr(X, 'chan_them', ()) else dict(chan_T=0., chan_P=.10, truoc_T=.48, truoc_P=.60)
    return {c.ten: (.5*((i//2+i) % 2)) for i, c in enumerate(chan)}


# ───────────────────────── tự kiểm, tự sửa ─────────────────────────
def giu_chan(P, z, L, dt, truot, bao=None):
    """Bàn chân trên sàn: đứng thì đứng yên hẳn, muốn dời chỗ thì phải nhấc lên. P (T,3) ngoài đời, z độ cao; truot (T,): 1 là cho lướt.
    Trả về (P mới, độ nhấc thêm). bao: dict ghi lại đã sửa bao nhiêu."""
    T = len(P); P = P.copy()
    if T < 3: return P, z*0
    v = np.linalg.norm(np.gradient(P[:, :2], dt, axis=0), axis=1); dat = z < .02*L; nh = muot((v/L-.25)/.75)*(1-truot); them = em_tran(np.where(z < .10*L, nh*np.clip(v/L*.045, .0, .11)*L, 0), 1); dung = dat & (nh < .02) & (truot < .5); i = 0; neo = []; truoc = 0.
    while i < T:
        if not dung[i]: i += 1; continue
        j = i
        while j+1 < T and dung[j+1] and np.linalg.norm(P[j+1, :2]-P[i, :2]) < .22*L: j += 1
        if j-i >= 2: q = P[i:j+1, :2].copy(); truoc = max(truoc, float(np.linalg.norm(q-q.mean(0), axis=1).max())); neo.append((i, j, q[len(q)//2]))
        i = j+1
    if neo:
        c = np.zeros((T, 2)); co = np.zeros(T, bool)
        for a, b, q in neo: c[a:b+1] = q-P[a:b+1, :2]; co[a:b+1] = True
        k = np.flatnonzero(co); P[:, :2] += np.stack([np.interp(np.arange(T), k, c[k, j]) for j in (0, 1)], 1)
    if bao is not None: bao['truot'] = max(bao.get('truot', 0), truoc/L)
    return P, np.maximum(them-z, 0)


def khoi_va(X):
    """Các khối viên thuốc bọc thân để dò tay xuyên người: [(xương, a, b, bán kính)]."""
    v = X.vai_tro; ds = []
    for i in (v['hong'], *v['lung'], v['nguc']): ds.append((i, X.D[i]*(0, 1, 1), X.C[i]*(0, 1, 1), X.r[i]*.92))
    d = X.tam_dau; r = X.co_mat; ds.append((v['dau'], d+A((0, 0, -.22*r)), d+A((0, 0, .18*r)), r*.98)); return ds


def cach_doan(p, a, b):
    d = b-a; t = np.clip(((p-a)*d).sum(-1)/np.maximum((d*d).sum(-1), 1e-9), 0, 1); q = a+d*t[..., None]; w = p-q; l = np.linalg.norm(w, axis=-1); return l, w/np.maximum(l, 1e-6)[..., None]


def day_ra(X, R, mien):
    """Bàn tay, cẳng tay cắm vào thân, đầu: độ đẩy cổ tay (T,3) cho từng tay và phần xuyên sâu nhất. mien: {tên tay: (T,) đang cố ý chạm người}."""
    khoi = X.khoi_va = getattr(X, 'khoi_va', None) or khoi_va(X); ra, sau = {}, 0.
    for c in X.chi.values():
        if c.loai != 'tay' and X.kieu != 'bon_chan' or c.ten.startswith('chan'): continue
        W, E = R.P[:, c.ban], R.P[:, c.duoi]; H = R.diem(c.ban, X.D[c.ban]+(X.C[c.ban]-X.D[c.ban])*1.1); r = X.r[c.duoi]*.72; day = np.zeros((R.T, 3)); m = 1-mien.get(c.ten, np.zeros(R.T))
        for p, rp, k in ((W, r, 1.), (H, X.r[c.ban]*.55, 1.), ((W+E)/2, r, 1.5)):
            for b, a0, b0, rk in khoi:
                l, n = cach_doan(p, R.diem(b, a0), R.diem(b, b0)); x = np.maximum(rk+rp-l, 0)*m; x = np.where(x > .004, x, 0); sau = max(sau, float(x.max())); q = n*(x*k)[:, None]; day = np.where(np.linalg.norm(q, axis=1, keepdims=True) > np.linalg.norm(day, axis=1, keepdims=True), q, day)
        ra[c.ten] = day
    return ra, sau
