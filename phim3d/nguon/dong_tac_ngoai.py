"""Nhận động tác bắt từ video: tệp *.dongtac.json gồm 33 khớp mỗi khung (định dạng: phim3d/DONG_TAC.md phần 1).

    d = doc('nhay.dongtac.json')           # kiểm khuôn, bù khớp khuất, làm mượt, tìm mặt đất và chân chạm đất
    dt = kenh(d, nv.X)                     # chuyển sang nhân vật tỉ lệ bất kỳ, đặt được vào Lop
    nv.lam(2, 'nhay.dongtac.json')         # hoặc gọi thẳng trong cảnh
Chỉ cần numpy, scipy. Mọi thứ đưa sang nhân vật dưới dạng hướng xương và tỉ lệ nên cao thấp, đầu to, tay ngắn đều dùng được."""
import json, math, os
import numpy as np
from xuong import *

MUI, TAI, MIENG, VAI, KHUYU, CO_TAY, UT, TRO, CAI, HONG, GOI, CO_CHAN, GOT, NGON_CHAN = 0, (7, 8), (9, 10), (11, 12), (13, 14), (15, 16), (17, 18), (19, 20), (21, 22), (23, 24), (25, 26), (27, 28), (29, 30), (31, 32)


class LoiTep(ValueError): pass


def _khuon(j, ten='tệp động tác'):
    if not isinstance(j, dict) or j.get('loai') != 'ntv_dong_tac': raise LoiTep(f'{ten} không phải tệp động tác của app (thiếu "loai": "ntv_dong_tac")')
    if j.get('phien_ban') != 1: raise LoiTep(f'{ten} thuộc phiên bản {j.get("phien_ban")!r}, app này đọc phiên bản 1')
    if j.get('fps') != 24: raise LoiTep(f'{ten} phải ở 24 hình mỗi giây, đang là {j.get("fps")!r}')
    if j.get('he_truc') not in ('app', 'anh'): raise LoiTep(f'{ten}: he_truc phải là "app" hoặc "anh"')
    k = j.get('khop')
    if not isinstance(k, list) or not 2 <= len(k) <= 7200: raise LoiTep(f'{ten} phải có từ 2 đến 7200 khung')
    A_ = np.full((len(k), 33, 4), np.nan)
    for i, f in enumerate(k):
        if not isinstance(f, list) or len(f) != 33: raise LoiTep(f'{ten}: khung {i} phải có đúng 33 khớp')
        for c, q in enumerate(f):
            if q is None: continue
            if not isinstance(q, list) or len(q) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in q): raise LoiTep(f'{ten}: khung {i}, khớp {c} phải là 4 số [x, y, z, độ tin]')
            A_[i, c] = q
    g = j.get('goc')
    if g is not None:
        g = np.array([q if isinstance(q, list) and len(q) == 3 else [np.nan]*3 for q in g], float) if isinstance(g, list) else None
        if g is None or len(g) != len(k): raise LoiTep(f'{ten}: "goc" phải có một chỗ [x, y, z] cho mỗi khung')
    return A_, g


def _bu(X, tin):
    """Khớp khuất: nối từ khung trước, sau. X (n, 3), tin (n,)."""
    ok = (tin >= .3) & np.isfinite(X).all(1); i = np.arange(len(X))
    return np.stack([np.interp(i, i[ok], X[ok, c]) for c in range(3)], 1) if ok.any() else None


def _muot(X, tin):
    """Khử rung: lọc trung vị bỏ khung nhảy vọt rồi làm êm, khớp tin thấp được làm êm nhiều hơn."""
    from scipy.ndimage import gaussian_filter1d, median_filter
    Y = median_filter(X, (5, 1), mode='nearest'); d = np.linalg.norm(X-Y, axis=1, keepdims=True); X = np.where(d > .08, Y, X); a, b = gaussian_filter1d(X, .9, axis=0, mode='nearest'), gaussian_filter1d(X, 2.6, axis=0, mode='nearest'); w = gaussian_filter1d(np.clip((np.nan_to_num(tin)-.3)/.5, 0, 1), 1.5, mode='nearest')[:, None]; return a*w+b*(1-w)


def _cat_may(tep, n):
    """Khung mà video cắt sang cú máy khác (trường cu, bat_dau của bộ bắt động tác). Thiếu hoặc sai thì coi như một cú."""
    try: dau = float(tep.get('bat_dau') or 0); ra = {round((float(c['tu'])-dau)*24) for c in tep.get('cu') or []}
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError): return []
    return sorted(i for i in ra if 1 < i < n-1)


def _tung_cu(X, tin, cat):
    """Làm mượt riêng từng cú máy, không kéo dáng trước chỗ cắt lẫn vào dáng sau."""
    m = [0, *cat, len(X)]; return np.concatenate([_muot(X[a:b], tin[a:b]) for a, b in zip(m, m[1:])])


def doc(tep):
    """Đường dẫn hoặc dict -> dict(P (n, 33, 3) mét hệ app đã sạch, goc (n, 3) hoặc None, tin, ten, bpm, nhip_dau, lap, ghi_chu [câu nhắc])."""
    ten = 'tệp động tác'
    if not isinstance(tep, dict):
        ten = os.path.basename(str(tep))
        if os.path.getsize(tep) > 200e6: raise LoiTep(f'{ten} quá lớn')
        try:
            with open(tep, encoding='utf-8') as f: tep = json.load(f)
        except (ValueError, UnicodeDecodeError): raise LoiTep(f'{ten} hỏng hoặc không phải JSON') from None
    Q, goc = _khuon(tep, ten); nhac = []; tin = np.nan_to_num(Q[..., 3]); P = Q[..., :3]
    if tep['he_truc'] == 'anh': P = np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1); goc = None if goc is None else np.stack([goc[:, 0], goc[:, 2], -goc[:, 1]], 1)
    if tep.get('guong'):
        doi = np.arange(33); doi[1:7] = [4, 5, 6, 1, 2, 3]
        for a in range(7, 33, 2): doi[a], doi[a+1] = a+1, a
        P = P[:, doi]*(-1, 1, 1); tin = tin[:, doi]; goc = None if goc is None else goc*(-1, 1, 1)
    mat = ((tin[:, VAI] < .3).all(1) | (tin[:, HONG] < .3).all(1))      # mất hẳn người
    if mat.all(): raise LoiTep(f'{ten} không thấy rõ người ở khung nào')
    dai = 0; cat = len(P)
    for i, m in enumerate(mat):
        dai = dai+1 if m else 0
        if dai > 48 and cat == len(P): cat = i-48
    if cat < len(P):
        if cat < 12: raise LoiTep(f'{ten}: người khuất quá lâu ngay từ đầu')
        nhac.append(f'từ giây {cat/24:.1f} người khuất quá lâu nên chỉ lấy tới đó'); P, tin, mat = P[:cat], tin[:cat], mat[:cat]; goc = None if goc is None else goc[:cat]
    tin = np.where(mat[:, None], 0, tin); R = np.zeros_like(P); thieu = []; cat_may = _cat_may(tep, len(P))
    for c in range(33):
        x = _bu(P[:, c], tin[:, c])
        if x is None: thieu.append(c)
        else: R[:, c] = _tung_cu(x, tin[:, c], cat_may)
    can = {*VAI, *HONG}
    if can & set(thieu): raise LoiTep(f'{ten} thiếu hẳn vai hoặc hông')
    lay_ = {13: (11, .30), 14: (12, .30), 25: (23, .42), 26: (24, .42)}; co = np.linalg.norm(R[:, VAI].mean(1)-R[:, HONG].mean(1), axis=1); u = float(np.median(co)); duoi = A((0, 0, -1.))
    for c, (cha, k) in lay_.items():
        if c in thieu: R[:, c] = R[:, cha]+duoi*k*u*1.9
    for c, cha, v in ((15, 13, (0, 0, -.5)), (16, 14, (0, 0, -.5)), (27, 25, (0, 0, -.8)), (28, 26, (0, 0, -.8)), (17, 15, (0, 0, -.15)), (18, 16, (0, 0, -.15)), (19, 15, (0, -.03, -.16)), (20, 16, (0, -.03, -.16)), (21, 15, (0, -.08, -.08)), (22, 16, (0, -.08, -.08)), (29, 27, (0, .06, -.08)), (30, 28, (0, .06, -.08)), (31, 27, (0, -.24, -.10)), (32, 28, (0, -.24, -.10))):
        if c in thieu: R[:, c] = R[:, cha]+A(v)*u*2
    if any(c in thieu for c in (0, 7, 8)):
        g = R[:, VAI].mean(1); t = chuan(np.cross(R[:, 11]-R[:, 12], g-R[:, HONG].mean(1))); R[:, 0] = g+(0, 0, .5*u)+t*.2*u; R[:, 7] = g+(0, 0, .5*u)+chuan(R[:, 11]-R[:, 12])*.15*u; R[:, 8] = 2*g+(0, 0, 1.0*u)-R[:, 7]
    if len(thieu) > 12: nhac.append('nhiều khớp không thấy trong cả đoạn, dáng chỉ gần đúng')
    if goc is not None:
        ok = np.isfinite(goc).all(1); goc = np.stack([np.interp(np.arange(len(goc)), np.flatnonzero(ok), goc[ok, c]) for c in range(3)], 1) if ok.any() else None
        if goc is not None:
            for i in cat_may: goc[i:] += goc[i-1]-goc[i]      # qua chỗ cắt máy, đường đi bắt đầu lại từ gốc: nối tiếp chỗ đang đứng
            goc = _muot(goc, np.ones(len(goc)))
    return dict(P=R, goc=goc, tin=tin, ten=str(tep.get('ten') or ten)[:80], bpm=tep.get('bpm'), nhip_dau=float(tep.get('nhip_dau') or 0), lap=bool(tep.get('lap')), ghi_chu=nhac)


def _khung3(x, z):
    """Trục x (sang trái), z (lên) -> ma trận xoay so với dáng đứng nhìn về -Y."""
    z = chuan(z); x = chuan(x-z*(x*z).sum(-1, keepdims=True)); return np.stack([x, np.cross(z, x), z], -1)


def _tru(g, ban, Q, chan):
    """Chân nào đang trụ (sát đất và gần đứng yên), và độ cao từng bàn chân theo bề dài chân."""
    v = np.linalg.norm(np.gradient(g[:, None]+ban, axis=0), axis=2)*24/chan; cao = np.stack([g[:, 2]+np.minimum(Q[:, GOT[i], 2], Q[:, NGON_CHAN[i], 2]) for i in (0, 1)], 1)/chan; return (cao < .10) & (v < .9), cao


def _di_theo_chan(ban, thap, Q, chan):
    """Đường đi suy từ bàn chân: chân thấp nhất đứng yên, thân dời ngược lại."""
    from scipy.ndimage import gaussian_filter1d
    cao = np.stack([np.minimum(Q[:, GOT[i], 2], Q[:, NGON_CHAN[i], 2])-thap for i in (0, 1)], 1)/chan; w = np.exp(-cao/.03); w = gaussian_filter1d(w/w.sum(1, keepdims=True), 1.2, axis=0, mode='nearest'); vb = np.diff(ban, axis=0); dv = -(vb*((w[1:]+w[:-1])/2)[..., None]).sum(1); g = np.concatenate([np.zeros((1, 3)), np.cumsum(dv, 0)]); g[:, 2] = -thap; return g


def cham_dat(d):
    """Chân nào đang chạm đất, và đường đi của giữa hai hông (n, 3) trong không gian."""
    from scipy.ndimage import gaussian_filter1d
    P = d['P']; n = len(P); H = P[:, HONG].mean(1); Q = P-H[:, None]; chan = float(np.median([np.linalg.norm(P[:, a]-P[:, b], axis=1)+np.linalg.norm(P[:, b]-P[:, c], axis=1) for a, b, c in ((23, 25, 27), (24, 26, 28))]))
    ban = np.stack([(Q[:, GOT[i]]+Q[:, NGON_CHAN[i]])/2 for i in (0, 1)], 1); thap = np.minimum(np.minimum(Q[:, GOT[0], 2], Q[:, NGON_CHAN[0], 2]), np.minimum(Q[:, GOT[1], 2], Q[:, NGON_CHAN[1], 2]))
    if d['goc'] is not None:
        g = d['goc'].copy(); day = g[:, 2]+thap; g[:, 2] -= np.percentile(day, 12); cham, cao = _tru(g, ban, Q, chan)
        # chân nào sát đất cũng trôi theo thân (chạy thẳng về phía máy, người nhỏ: bộ bắt dáng thấy thiếu độ vung chân) thì đi theo bước chân, thà đi ngắn hơn còn hơn trượt
        if cham.any(1).mean() < .25 and (cao < .06).any(1).mean() > .3:
            d['ghi_chu'].append('chân chạy không khớp quãng đường trong video nên đường đi lấy theo bước chân, ngắn hơn bản gốc'); g[:, :2] = _di_theo_chan(ban, thap, Q, chan)[:, :2]; cham, cao = _tru(g, ban, Q, chan)
        return cham, g, chan
    # không có đường đi: chân thấp nhất coi như đang trụ, thân dời ngược lại để chân đó đứng yên
    g = _di_theo_chan(ban, thap, Q, chan); cao = np.stack([np.minimum(Q[:, GOT[i], 2], Q[:, NGON_CHAN[i], 2])-thap for i in (0, 1)], 1)/chan
    # nhảy: hông vọt lên nhanh cùng lúc cả hai chân duỗi thì cả người rời đất, độ cao theo đường ném
    return (cao < .08) & (np.linalg.norm(np.gradient(g[:, None]+ban, axis=0)[..., :2], axis=2)*24/chan < 1.1), g, chan


class KenhNgoai:
    kieu, truot, can, mem, nhom = 'muot', False, False, 0., ''
    def __init__(s, d, b, K, bpm): s.ten = s.ta = d['ten']; s.b, s.duong, s.mocs, s.kieu_moc, s.mat, s.di = b, K, {}, [], (), (0, 0, 0); s.bpm, s.lap, s.nhip = bpm, d['lap'], float(b[-1])
    def lay(s, k, x, thay=None): x = np.asarray(x, float); x = np.mod(x, s.nhip) if s.lap else np.clip(x, 0, s.nhip); V = s.duong[k]; return np.stack([np.interp(x, s.b, V[:, i]) for i in range(V.shape[1])], 1)


def _goc_gap(u, m, be, dau, han, s=2.):
    """Khuỷu, gối chĩa về đâu: góc quanh trục gốc-ngọn so với hướng gập tự nhiên be. Tay chân gần thẳng thì hướng này vô nghĩa (nhiễu vài xăng ti mét là quay vòng)
    nên kéo dần về hướng tự nhiên; làm êm trên véc tơ, không trên góc, để nhiễu không làm quay vòng."""
    dai = np.linalg.norm(u, axis=1); u = chuan(u); vg = lambda q: q-u*(q*u).sum(1, keepdims=True); a = chuan(vg(be)); b = vg(m)
    z = np.stack([(a*b).sum(1)+.05*dai, (np.cross(a, b)*u).sum(1)], 1); z = em(z, s); g = np.degrees(np.unwrap(np.arctan2(z[:, 1], z[:, 0])))*dau; g -= 360*np.round(np.median(g)/360); return em(np.clip(g, -han, han), 1)[:, None]


def kenh(d, X, giu_cho=True):
    """Đổi sang kênh tư thế của bộ xương X. giu_cho: hông dời theo video; False thì nhảy tại chỗ."""
    from nv_ghep import goc_cnx
    P = d['P']; n = len(P); cham, g, L = cham_dat(d); T, F = (lambda i: P[:, i]), {}; hg, va = P[:, HONG].mean(1), P[:, VAI].mean(1)
    Gh = _khung3(P[:, 23]-P[:, 24], (va-hg)*.35+A((0, 0, 1.))*np.linalg.norm(va-hg, axis=1, keepdims=True)*.65); Gn = _khung3(P[:, 11]-P[:, 12], va-hg); tai = P[:, 7]-P[:, 8]; ng = P[:, 0]-(P[:, 7]+P[:, 8])/2; ng = chuan(ng); y = -ng; x = chuan(tai-y*(tai*y).sum(1, keepdims=True)); Gd = np.stack([x, y, np.cross(x, y)], -1)@quanh(TRAI, math.radians(-8))
    yaw = np.unwrap(np.arctan2(Gh[:, 1, 0], Gh[:, 0, 0])); yaw0 = yaw[0]; Z0 = quanh(LEN, -yaw0); g = nhan(np.broadcast_to(Z0, (n, 3, 3)), g-g[0]*(1, 1, 0)); xo = lambda M: Z0@M; Gh, Gn, Gd = xo(Gh), xo(Gn), xo(Gd); V = nhan(np.broadcast_to(Z0, (n, 33, 3, 3)), P-hg[:, None])
    co_ban = float(np.median([np.linalg.norm(P[:, c]-(P[:, a]+P[:, b])/2, axis=1)*.5 for a, b, c in ((29, 31, 27), (30, 32, 28))]))
    # tầm đứng: cả đoạn chỉ ngồi, quỳ hay nằm thì hông chưa bao giờ lên tới đó, phải tính từ bề dài chân chứ không lấy chỗ cao nhất trong đoạn
    dung = np.percentile(g[:, 2], 85); dung = dung if dung > 1.01*(L+co_ban) else 1.08*(L+co_ban);      # đo trên 23 người quay thật: đứng, đi, chạy từ 1,06 trở lên, ngồi dưới 0,96
    he = np.stack([g[:, 0], -g[:, 1], g[:, 2]-dung], 1)/L; san = dung-L*1.0
    if not giu_cho: he[:, :2] -= em(he[:, :2], 36)
    K = {'hong': he.copy(), 'hong_x': goc_cnx(Gh), 'lung': goc_cnx(T_(Gh)@Gn), 'dau': np.clip(goc_cnx(T_(Gn)@Gd), -65, 65), 'giu_dau': np.zeros((n, 1))}
    N = Gn @ np.stack([TRAI, TRUOC, LEN], 1)[None]; hx = float(np.median(np.linalg.norm(P[:, 23]-P[:, 24], axis=1)))/2
    for j, t in enumerate('TP'):
        sg = BEN[t]; a, m, e = V[:, VAI[j]], V[:, KHUYU[j]], V[:, CO_TAY[j]]; l = float(np.median(np.linalg.norm(m-a, axis=1)+np.linalg.norm(e-m, axis=1))); w = nhan(T_(N), chuan(e-a))*np.clip(np.linalg.norm(e-a, axis=1)/l, 0, 1)[:, None]; K['tay_'+t] = w*(sg, 1, 1)
        be = nhan(N, np.broadcast_to(A((sg*.42, -.62, -.62)), (n, 3))); K['khuyu_'+t] = _goc_gap(e-a, m-a, be, -sg, 150)
        f = V[:, TRO[j]]*.5+V[:, UT[j]]*.5-e; n_ = np.cross(V[:, TRO[j]]-e, V[:, UT[j]]-e)*(-sg); K['long_'+t] = nhan(T_(N), chuan(em(n_, 2)))*(sg, 1, 1); f = chuan(f); c = np.clip((f*chuan(e-m)).sum(1), -1, 1); K['huong_'+t] = nhan(T_(N), chuan(em(f, 1)))*(sg, 1, 1); K['ngon_'+t] = np.tile(A((.2, .15, .2, .25, .3, .1)), (n, 1))
        # chân: chỗ bàn chân trên sàn, tính theo bề dài chân
        W = g+V[:, CO_CHAN[j]]; got, mui = g+V[:, GOT[j]], g+V[:, NGON_CHAN[j]]; day = np.minimum(got[:, 2], mui[:, 2])-san; f = mui-got; pit = np.degrees(np.arctan2(-f[:, 2], np.maximum(np.linalg.norm(f[:, :2], axis=1), 1e-3))); nen = np.percentile(pit, 40) if cham[:, j].any() else 0.; pit = pit-np.median(pit[cham[:, j]]) if cham[:, j].sum() > 5 else pit-nen; hh = nhan(Gh, np.broadcast_to(TRUOC, (n, 3)))*A((1, 1, 0.)); l_ = np.linalg.norm(f, axis=1, keepdims=True); fh = em(f*A((1, 1, 0.))+hh*(l_-np.linalg.norm(f[:, :2], axis=1, keepdims=True)), 2); yc = np.unwrap(np.arctan2(fh[:, 0], -fh[:, 1])); z = np.maximum(day-np.percentile(day[cham[:, j]], 50) if cham[:, j].sum() > 3 else day-day.min(), 0); z = np.where(cham[:, j], 0, z); z = em(z, 1)
        K['chan_'+t] = np.stack([sg*(W[:, 0]-sg*hx)/L, -W[:, 1]/L, z/L], 1); pit = np.where(cham[:, j] & (abs(pit) < 16), 0, pit); K['ban_'+t] = np.stack([em(np.clip(pit, -35, 60), 1), sg*np.degrees(em(yc, 2))], 1); hip, goi, co = V[:, HONG[j]], V[:, GOI[j]], V[:, CO_CHAN[j]]
        Zf = np.stack([np.sin(yc), -np.cos(yc), 0*yc], 1); hh = chuan(nhan(Gh, np.broadcast_to(TRUOC, (n, 3)))*A((1, 1, .3))); K['goi_'+t] = _goc_gap(co-hip, goi-hip, chuan(Zf*.55+hh*.45), -sg, 70)
    if not giu_cho:
        for t in 'TP': c = K['chan_'+t]; c0 = g[:, :2]/L; c[:, 0] -= BEN[t]*em(c0[:, :1], 36)[:, 0]; c[:, 1] += em(c0[:, 1:], 36)[:, 0]
    # chân đang trụ thì ghim một chỗ
    for j, t in enumerate('TP'):
        c = K['chan_'+t]; i = 0
        while i < n:
            if not cham[i, j]: i += 1; continue
            k = i
            while k+1 < n and cham[k+1, j] and np.linalg.norm(c[k+1, :2]-c[i, :2]) < .16: k += 1
            if k-i > 2: c[i:k+1, :2] = np.median(c[i:k+1, :2], 0)
            i = k+1
        c[:, :2] = em(c[:, :2], 1)
    bpm = float(d['bpm'] or 120); return KenhNgoai(d, np.arange(n)/24*bpm/60, K, bpm)


def ghi(P, tep=None, ten='', goc=None, tin=None, **k):
    """Ghi tệp đúng khuôn từ mảng (n, 33, 3) hệ app."""
    P = np.asarray(P, float); t = np.ones(P.shape[:2]) if tin is None else tin; d = dict(loai='ntv_dong_tac', phien_ban=1, ten=ten, fps=24, he_truc='app', khop=[[[*(round(float(v), 4) for v in q), round(float(w), 3)] for q, w in zip(f, s)] for f, s in zip(P, t)], **k)
    if goc is not None: d['goc'] = [[round(float(v), 4) for v in q] for q in goc]
    if tep:
        with open(tep, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    return d


def tu_nhan_vat(X, R, pos, h, co=1.):
    """33 khớp của một nhân vật đang diễn, để tự kiểm vòng đi về. Trả về (P quanh hông, goc)."""
    v = X.vai_tro; Z = quanh(LEN, h); D = lambda i, p: R.diem(i, A(p, float)); d = v['dau']; c, k = X.tam_dau, X.co_mat; P = np.zeros((R.T, 33, 3)); m = X.mat['c']; P[:, 0] = D(d, c+(0, -1.05*k, -.1*k))
    for j, sg in enumerate((1, -1)):
        for i in ((1, 2, 3), (4, 5, 6))[j]: P[:, i] = D(d, m*(sg, 1, 1))
        t = 'TP'[j]; P[:, 7+j] = D(d, c+(sg*k, 0, -.1*k)); P[:, 9+j] = D(d, c+(sg*.3*k, -.95*k, -.5*k)); q, l = X.chi['tay_'+t], X.chi['chan_'+t]; P[:, 11+j], P[:, 13+j], P[:, 15+j] = R.P[:, q.tren], R.P[:, q.duoi], R.P[:, q.ban]; B, E = X.D[q.ban], X.C[q.ban]; u = chuan(E-B); n = X.long0[t]; f = TRUOC; b = X.do['ban_tay']
        P[:, 17+j], P[:, 19+j], P[:, 21+j] = D(q.ban, B+u*.55*b-f*.2*b), D(q.ban, B+u*.6*b+f*.2*b), D(q.ban, B+u*.3*b+f*.35*b); P[:, 23+j], P[:, 25+j], P[:, 27+j] = R.P[:, l.tren], R.P[:, l.duoi], R.P[:, l.ban]; P[:, 29+j] = D(l.ban, l.got_diem); P[:, 31+j] = D(l.ban, l.mui_diem)
    W = pos[:, None]+nhan(Z[:, None], P*co); g = W[:, [23, 24]].mean(1); return W-g[:, None], g
