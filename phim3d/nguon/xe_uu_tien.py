"""Ba xe biết nói đi làm việc: xe cảnh sát tuần tra, xe cứu thương, máy xúc nhỏ. Cách dựng, nút điều khiển y như xe_song.py.
Máy xúc có thêm nút 'gau' 0..1: 0 tay gầu gập gọn bên phải cabin, 1 vươn lên cao, duỗi ra trước và hất gầu."""
import math
import numpy as np
import xe_song as X
from mathutils import Vector
from chung import mesh, vat_the
from xe_song import (Xe, A, pi, Gom, smin, smax, hop3, hop2, elip, tru_x, da_giac, bo_goc, tien, quet, ong, cong, hop, cau, bien, quay,
                     vuong_td, tron_td, kinh_xe, nhieu_min, KINH, CROM, tia, ma_xe)

HONG = ((1, pi / 2), (-1, -pi / 2))      # (bên, góc xoay chữ) cho hông trái, hông phải
QUANH = {1: quay(z=pi / 2), -1: quay(z=-pi / 2), 'truoc': np.eye(3), 'sau': quay(z=pi)}


# ───────────────────────── Đồ dùng chung ─────────────────────────
def _dung(P, r, n=12):
    """Ống chạy theo chiều đứng (ong() bị xoắn khi ống thẳng đứng)."""
    return quet(P, tron_td(r, n), (.02, 1, .03), bo=r)

def _dun(P, day, lui=0.):
    """Đa giác (ngang, đứng) đùn dày day, mép trước vát cho bắt sáng; mặt trước quay về -Y."""
    P = np.asarray(P, float); n = len(P)
    if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(n)) < 0: P = P[::-1]
    e = np.roll(P, -1, 0) - P; e = e / (np.linalg.norm(e, axis=1)[:, None] + 1e-9); m = np.stack([-e[:, 1], e[:, 0]], 1); k = m + np.roll(m, 1, 0); k = k / np.maximum((k * k).sum(1), .5)[:, None] * 2; v_ = min(day * .5, .006); Q = P + k * v_      # thụt vào trong
    v = np.vstack([np.c_[Q[:, 0], np.full(n, lui - day), Q[:, 1]], np.c_[P[:, 0], np.full(n, lui - day + v_), P[:, 1]], np.c_[P[:, 0], np.full(n, lui), P[:, 1]]])
    return v, [tuple(range(n)), tuple(range(2 * n, 3 * n))[::-1]] + [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in (0, 1) for i in range(n)]

def _vanh(s, x, y, z, nga=30, r=.17, he=1.8, cot=.30):
    """Vành lái quay được, trục cắm xuống táp lô."""
    G = s.tay_lai((x, y, z), nga, he); g = math.radians(nga); tr = A(0, math.cos(g), math.sin(g)); len_ = A(0, -math.sin(g), math.cos(g)); c = A(x, y, z)
    t = np.linspace(0, 2 * pi, 36, endpoint=False)
    G.them(quet(c + r * (np.cos(t)[:, None] * A(1, 0, 0) + np.sin(t)[:, None] * len_), tron_td(.017, 10), tuple(tr), True), s.M('nhua'))
    for a in (pi / 2 + 2.1, pi / 2 - 2.1, pi / 2 + pi):
        G.them(ong([c, c - tr * .012 + (r - .008) * (math.cos(a) * A(1, 0, 0) + math.sin(a) * len_)], .011, n=8), s.M('crom'))
    G.them(cau(.040, tuple(c), 16), s.M('crom')); s.g.them(ong([c - tr * .02, c - tr * cot], .020), s.M('nhua'))

def _ghe(s, x, y, z, day, rong=.24, cao=.50, xoay=0., sau=.22, nga=.10):
    """Ghế nệm: mặt ghế đúng độ cao z, chân ghế cắm xuống sàn day, lưng tựa phía sau chỗ mông chừng .2 m."""
    R = quay(z=xoay); o = A(x, y, 0); dem = s.M('dem', mau=(.10, .20, .42), nham=.6)
    def dat(g): s.g.them(bien(g, R, o), dem)
    dat(hop((rong, sau + .03, .06), .05, (0, -.02, z - .06)))
    dat(bien(hop((rong, .055, cao / 2 + .03), .05), quay(x=-nga), (0, sau + .055 + nga * cao * .5, z + cao / 2 - .03)))
    s.g.them(bien(hop((rong * .8, sau * .8, (z - .10 - day) / 2 + .03), .02, (0, 0, (z - .10 + day) / 2)), R, o), s.M('nhua'))

def _den_nhay(s, y, z, hx, hy=.10, cao=.07, mau2=(1., .03, .03)):
    """Dàn đèn nháy trên nóc: bên trái xanh, bên phải đỏ, loa ở giữa."""
    G = s.g; cr = s.M('crom'); x1, x2 = .09, hx - .02; h = (x2 - x1) / 2; c = (x1 + x2) / 2
    G.them(hop((hx, hy + .015, .028), .02, (0, y, z + .018)), cr)
    for sg, ten, mau in ((1, 'den_xanh', (.02, .16, 1.)), (-1, 'den_do', mau2)): G.them(hop((h, hy, cao), cao * .75, (sg * c, y, z + .035 + cao)), s.M(ten, mau, 4.5))
    G.them(hop((.082, hy * .9, cao * .8), .03, (0, y, z + .035 + cao * .8)), s.M('nhua'))
    for i in (-1, 0, 1): G.them(hop((.055, .01, .007), .004, (0, y - hy * .9, z + .04 + cao * .8 + i * .025)), cr)
    for sg in (1, -1): G.them(hop((.03, hy * .8, .06), .015, (sg * hx * .72, y, z - .03)), s.M('thep'))

def _dau_cong(s, huong, u, z, co, p=None):
    """Bảng xanh lá dấu cộng trắng, áp vào mặt xe tại (u, z), hoặc dựng đứng tại p."""
    R = QUANH[huong]
    if p is None: p, R, _, cong_ = _ap(s, huong, u, z, co * 1.05, co * 1.05); s.g.them(bien(_dun(bo_goc([(-co, -co), (co, -co), (co, co), (-co, co)], co * .45), .001, cong_ + .004), R, p), s.M('nhua'))
    bo = lambda a: bo_goc([(-a, -a), (a, -a), (a, a), (-a, a)], a * .45)
    s.g.them(bien(_dun(bo(co * 1.10), .012, .012), R, p), s.M('trang', mau=(.95, .95, .93), nham=.3, phu_bong=.6))
    s.g.them(bien(_dun(bo(co), .012, .002), R, p), s.M('xanh_la', mau=(.02, .50, .20), nham=.3, phu_bong=.6))
    a, b = co * .68, co * .23
    s.g.them(bien(_dun([(-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b)], .012, -.008), R, p), s.M('trang'))

def _ap(s, huong, u, z, du=.1, dz=.1):
    """Chỗ dán phẳng lên mặt xe quanh (u, z): trả (tâm, ma trận xoay, góc ngả, độ cong). u là y với hông (huong 1 trái, -1 phải), là x với 'truoc', 'sau'."""
    uu, zz = [a.ravel() for a in np.meshgrid(np.linspace(u - du, u + du, 7), np.linspace(z - dz, z + dz, 5))]
    if huong == 'truoc': w = -s.truoc(uu, zz)[:, 1]
    elif huong == 'sau': w = np.array([_sau(s, a, b)[1] for a, b in zip(uu, zz)])
    else: w = s.hong_(uu, zz)[:, 0]
    k = np.linalg.lstsq(np.c_[zz - z, np.ones(len(zz))], w, rcond=None)[0][0]; d = w - k * (zz - z); g = math.atan(-k); ra = float(d.max())
    p = {'truoc': (u, -ra, z), 'sau': (u, ra, z)}.get(huong) or (huong * ra, u, z)
    return A(*p), QUANH[huong] @ quay(x=-g), g, float(d.max() - d.min())

def _chu(s, ten, noi, co, huong, u, z, vl, rong):
    """Chữ dán sát mặt xe; rong: bề ngang chữ chừng bao nhiêu mét."""
    p, _, g, cong_ = _ap(s, huong, u, z, rong / 2, co * .4); q = {1: pi / 2, -1: -pi / 2, 'truoc': 0., 'sau': pi}[huong]; n = QUANH[huong] @ A(0, -1, 0)
    s.chu(ten, noi, co, p - n * (cong_ / 2 - .006), (pi / 2 - g, 0, q), vl, day=cong_ / 2 + .008)

def _sau(s, x, z): return tia(s.f0, A((x, s.hi[1] + 1.5, z)), (0, -1, 0), 4.)[0]


# ═════════════════════════ 1. CẢNH SÁT TUẦN TRA ═════════════════════════
def canh_sat(col):
    s = Xe('canh_sat', col, nh=.45, chui_=.45, ngh=.4, lai=.85); TR = (.93, .94, .95); XA = (.02, .14, .62); VA = (.98, .74, .08)
    s.lo, s.hi = (-1.04, -2.24, .22), (1.04, 2.26, 1.98); r = .40; bx = .80; by = (-1.32, 1.50)
    ben = da_giac([(-1.98, .27), (-2.14, .55), (-2.08, .95), (-1.72, 1.13), (-.9, 1.10), (1.5, 1.12), (2.02, 1.08), (2.16, .66), (2.02, .27)], [.1, .25, .25, .35, .3, .3, .25, .25, .12])
    plan = da_giac([(-.66, -2.15), (-.93, -1.70), (-.92, 0.), (-.93, 1.66), (-.68, 2.17), (.68, 2.17), (.93, 1.66), (.92, 0.), (.93, -1.70), (.66, -2.15)], [.3, .5, .5, .5, .3, .3, .5, .5, .5, .3])
    mui = da_giac([(-1.04, .95), (-.55, 1.74), (-.22, 1.94), (.92, 1.94), (1.28, 1.76), (1.66, .95)], [.05, .25, .3, .35, .3, .05])
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(ben(y, z), plan(x, y), .16), ax - .92 + .18 * np.maximum(.55 - z, 0), .08)
        c = smax(mui(y, z), ax - .80 + .20 * np.maximum(z - 1.10, 0), .22)
        d = smin(d, c, .09)
        for b in by: d = smin(d, elip(ax, y, z, (.76, b, .50), (.225, .62, .50)), .10)
        return smax(d, .24 - z, .05)
    lon = da_giac([(-.72, .44), (-.76, 1.02), (-.40, 1.72), (-.18, 1.83), (.88, 1.83), (1.14, 1.66), (1.16, .98), (.96, .56), (.56, .54), (.52, .44)], [.05, .06, .12, .12, .15, .12, .06, .06, .03, .03])
    buong = lambda x, y, z: smax(lon(y, z), np.abs(x) - .755 + .20 * np.maximum(z - 1.10, 0), .08)
    o_truoc = da_giac([(-.66, 1.15), (-.55, 1.71), (.55, 1.71), (.66, 1.15)], .10); o_sau = da_giac([(-.58, 1.20), (-.48, 1.66), (.48, 1.66), (.58, 1.20)], .10)
    o1 = da_giac([(-.72, 1.08), (-.34, 1.70), (.40, 1.72), (.40, 1.08)], .07); o2 = da_giac([(.54, 1.08), (.54, 1.72), (.96, 1.70), (1.27, 1.08)], .07)
    khung = lambda x, y, z: np.minimum(np.minimum(np.maximum(o_truoc(x, z), y - .1), np.maximum(o_sau(x, z), .9 - y)), np.maximum(np.minimum(o1(y, z), o2(y, z)), .45 - np.abs(x)))
    def f1(x, y, z):
        ax = np.abs(x); d = smax(f0(x, y, z), -np.minimum(buong(x, y, z), khung(x, y, z)), .025)
        for b in by: d = smax(d, -np.maximum(tru_x(y, z, b, r, r + .075), (.46 if b < 0 else .54) - ax), .015)
        return d
    s.f0, s.f1 = f0, f1
    song = lambda x, y, z: z - .60 - .16 * np.tanh((y - .95) * 2.6) - .05 * np.sin(y * 2.)         # sóng xanh dâng dần về đuôi
    s.lop = [dict(f=song, mau=XA, nham=.2, vien=(.030, VA, 0.)),
             dict(f=lambda x, y, z: np.maximum(np.abs(x) - .30 - .10 * (y + 2.), np.maximum(1.075 - z, np.maximum(y + .5, z - 1.40))), mau=XA, nham=.2, vien=(.022, VA, 0.)),
             dict(f=lambda x, y, z: np.where(np.abs(x) > .5, da_giac([(-.80, 1.02), (-.36, 1.78), (1.0, 1.77), (1.34, 1.06), (1.02, .82), (.90, .40), (-.66, .40)], .08)(y, z), 9.), khe=.0075),
             dict(f=lambda x, y, z: np.where((np.abs(x) > .5) & (z > .41) & (z < 1.77), y - .47, 9.), khe=.0075),
             dict(f=lambda x, y, z: np.maximum(khung(x, y, z) - .020, .97 - z), mau=(.025, .03, .04), nham=.35, bong=.6),
             dict(f=lambda x, y, z: nhieu_min([lambda x, y, z, b=b: np.maximum(tru_x(y, z, b, r, r + .088), np.abs(x) - 1.2) for b in by])(x, y, z), mau=(.02, .025, .035), nham=.6, bong=0.),
             dict(f=lambda x, y, z: buong(x, y, z) - .026, mau=(.62, .70, .80), nham=.55, bong=.1)]
    s.mieng(.60, .43, .135, sau=.27, ha=.155, ban_le=.90, bulge=.025, lip=.042, mau=ma_xe((.90, .92, .98)), mau_moi=(.80, .26, .26), rang=(8, 7),
            can=dict(rong=.74, cao=.048, day=.055, z=.365, vl=s.M('crom'), om=.40))
    s.M('mi', mau=(.05, .22, .72), nham=.22, phu_bong=1); s.M('may', mau=(.015, .08, .36), nham=.25, phu_bong=1)
    s.gong = (s.M('xanh_d', mau=XA, nham=.25, phu_bong=1), 'kep')
    s.mat(.535, .985, .235, mong=(.10, .42, .80), xoe=.10, mo=70, duoi=64, may_day=.10)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): s.banh(t, x, y, r, .27, 'sao', y < 0, (.74, .76, .80))
    for y in by: s.cau_xe(y, r, .7, .035)
    G = s.g; cr = s.M('crom')
    _den_nhay(s, .02, 1.935, .50)
    # ghế, vành lái, táp lô
    gx, gy, gz = .37, .06, .68
    for x in (gx, -gx): _ghe(s, x, gy, gz, .44, .22, .50)
    G.them(hop((.66, .19, .055), .05, (0, .84, gz - .055)), s.M('dem')); G.them(bien(hop((.64, .05, .26), .05), quay(x=-.16), (0, 1.08, gz + .22)), s.M('dem'))
    G.them(hop((.70, .09, .10), .05, (0, -.66, .97)), s.M('nhua')); _vanh(s, gx, gy - .42, gz + .34)
    # huy hiệu: khiên vàng có dấu tích trắng, trên mui và hai cửa sau
    K = bo_goc([(-.5, .45), (0, .58), (.5, .45), (.46, -.10), (0, -.62), (-.46, -.10)], [.06, .1, .06, .25, .05, .25]); T_ = A((-.26, .02), (-.06, -.20), (.28, .22))
    def khien(huong, u, z, co):
        p, R, _, cong_ = _ap(s, huong, u, z, co * .5, co * .5); G.them(bien(_dun(K * co * .97, .001, cong_ + .004), R, p), s.M('nhua'))
        G.them(bien(_dun(K * co, .012, .012), R, p), s.M('dong_', mau=VA, nham=.25, phu_bong=1)); G.them(bien(_dun(K * co * .80, .010, .002), R, p), s.M('xanh_d', mau=XA, nham=.25, phu_bong=1))
        G.them(bien(quet(np.c_[T_[:, 0], np.full(3, -.010), T_[:, 1]] * A(co, 1, co), vuong_td(co * .075, .006, .004), (0, -1, 0)), R, p), s.M('trang', mau=(.95, .95, .93), nham=.3, phu_bong=.6))
    for sg, _ in HONG: khien(sg, .70, .90, .19)
    khien('truoc', 0., .875, .185)
    # chữ
    xd = s.M('chu', mau=(.015, .10, .48), nham=.35)
    for sg, _ in HONG: _chu(s, f'CHU{sg}', 'POLICE', .19, sg, -.13, .865, xd, .95)
    _chu(s, 'CHUSAU', 'POLICE', .16, 'sau', 0., .935, xd, .8)
    # gương, tay nắm, đèn, cản sau, biển số, ăng ten
    p = s.hong_(-.72, 1.06); s.guong_chieu(p - A(.03, 0, 0), p + A(.10, -.02, .11), (.045, .10, .075), 'xanh_d')
    for y in (.26, 1.02): s.tay_nam(y, 1.00 if y < 1 else 1.0, .055)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    s.den_nho(s.truoc(.80, .60), .040, xn); s.den_nho(_sau(s, .70, .93), .070, dh, sg=1); s.den_nho(_sau(s, .70, .74), .045, xn, sg=1)
    P = np.array([_sau(s, x, .40) + A(0, .03, 0) for x in np.linspace(-.72, .72, 21)]); G.them(quet(P, vuong_td(.05, .05, .03), bo=.04), cr)
    s.bien_so(_sau(s, 0, .62)[1] + .014, .62, 'TT–88', rong=.19, cao=.055)
    p = s.tren(.50, 1.06); G.them(ong(cong([p - A(0, 0, .02), p + A(0, .05, .22), p + A(0, .16, .42)], 10), .008, n=8), s.M('nhua')); G.them(cau(.020, p + A(0, .16, .42), 12), s.M('dong_'))
    G.them(hop((.36, .32, .05), .045, (0, .62, 1.985)), s.M('dem'))      # đệm nóc cho bạn thú
    s.ghe((0, .38, 2.040), .55)
    V = lambda x, y: dict(san=.46, tran=1.82, mat=1.34)
    s.cho_ngoi('lai', (gx, gy, gz), cua=(1.42, -.10), qua=(.90, .08, 1.36), tay=('vanh', gx, gy - .42, gz + .34, .17, 30, 1.8), chan=(.10, gy - .50, .46), truot=(-.08, .0), truoc=-.70, **V(0, 0))
    s.cho_ngoi('ben', (-gx, gy, gz), cua=(-1.42, -.10), qua=(-.90, .08, 1.36), truoc=-.70, **V(0, 0))
    for t, sg in (('sau', 1), ('sau_2', -1)): s.cho_ngoi(t, (sg * .34, .84, gz), cua=(sg * 1.42, 1.04), qua=(sg * .90, 1.04, 1.36), truoc=.46, **V(0, 0))
    s.khung = khung; s.vien_hoc(by, r, r + .112, day=.0115)
    for y0, y1 in ((-.69, .452), (.488, 1.235)): s.nep(y0, y1, 1.040, a=.012, b=.009)      # nẹp dưới cửa kính, rời từng cánh cửa
    s.vo(TR, .0195, 46000); return s


# ═════════════════════════ 2. CỨU THƯƠNG ═════════════════════════
def cuu_thuong(col):
    s = Xe('cuu_thuong', col, nh=.55, chui_=.4, ngh=.4, lai=.9); TR = (.95, .95, .93); CA = (.95, .17, .04); XL = (.02, .50, .20)
    s.lo, s.hi = (-1.18, -2.80, .34), (1.18, 2.74, 2.66); r = .47; bx = .90; by = (-1.84, 1.74)
    ben = da_giac([(-2.52, .42), (-2.68, .78), (-2.62, 1.22), (-2.36, 1.49), (-1.92, 1.56), (-1.42, 2.42), (-1.10, 2.60), (2.46, 2.60), (2.64, 2.42), (2.66, .42)], [.1, .25, .3, .25, .12, .25, .3, .25, .18, .1])
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(ben(y, z), hop2(x, y, 0, 0, 1.06, 2.68, .34), .14), ax - 1.06 + .085 * np.maximum(z - 1.4, 0), .16)
        for b in by: d = smin(d, smax(np.maximum(tru_x(y, z, b, r, r + .15), np.abs(ax - .92) - .20), .38 - z, .09), .08)
        return d
    lon = da_giac([(-1.24, .76), (-1.27, 1.10), (-1.76, 1.47), (-1.28, 2.40), (-1.12, 2.47), (-.24, 2.47), (-.24, .76)], [.05, .05, .05, .12, .08, .08, .04])
    buong1 = lambda x, y, z: smax(lon(y, z), np.abs(x) - .93 + .085 * np.maximum(z - 1.4, 0), .08)
    buong2 = lambda x, y, z: smax(hop2(y, z, .44, 1.565, .56, .905, .10), np.abs(x) - .93 + .085 * np.maximum(z - 1.4, 0), .08)
    buong = lambda x, y, z: np.minimum(buong1(x, y, z), buong2(x, y, z))
    o_truoc = da_giac([(-.80, 1.565), (-.70, 2.34), (.70, 2.34), (.80, 1.565)], .13); o1 = da_giac([(-1.66, 1.47), (-1.20, 2.30), (-.38, 2.30), (-.38, 1.47)], .10); cua = lambda y, z: hop2(y, z, .44, 1.52, .47, .80, .13)
    khung = lambda x, y, z: np.minimum(np.minimum(np.maximum(o_truoc(x, z), y + .9), np.maximum(o1(y, z), .5 - np.abs(x))), np.maximum(cua(y, z), .5 - x))
    ksau = lambda x, y, z: np.maximum(hop2(np.abs(x), z, .44, 1.96, .33, .26, .09), 2.2 - y); f0k = kinh_xe(f0, ksau)
    def f1(x, y, z):
        d = smax(f0k(x, y, z), -np.minimum(buong(x, y, z), khung(x, y, z)), .03); ax = np.abs(x)
        for b in by: d = smax(d, -np.maximum(tru_x(y, z, b, r, r + .085), (.50 if b < 0 else .60) - ax), .02)
        return d
    s.f0, s.f1 = f0, f1
    soc = lambda x, y, z: np.maximum(np.abs(z - 1.19 - .10 * np.tanh((y + 1.1) * 4)) - .085, np.maximum(-2.20 - y, .5 - np.abs(x) - np.maximum(y - 2., 0) * 5))
    s.lop = [dict(f=lambda x, y, z: np.minimum(soc(x, y, z), np.maximum(2.43 - z, y - 2.9)), mau=CA, nham=.22),
             dict(f=lambda x, y, z: z - .56, mau=(.16, .19, .24), nham=.45, bong=.3),
             dict(f=lambda x, y, z: np.where((np.abs(x) > .7) & (y < 0), da_giac([(-1.74, 1.42), (-1.22, 2.36), (-.30, 2.36), (-.30, .62), (-1.18, .62), (-1.32, 1.05), (-1.60, 1.30)], .08)(y, z), 9.), khe=.008),
             dict(f=lambda x, y, z: np.where(y > 2.4, hop2(x, z, 0, 1.49, .88, .86, .10), 9.), khe=.008),
             dict(f=lambda x, y, z: np.where((y > 2.4) & (np.abs(z - 1.49) < .86), x, 9.), khe=.008),
             dict(f=lambda x, y, z: khung(x, y, z) - .024, mau=(.03, .035, .045), nham=.35, bong=.6, tho_hon=1.6),
             dict(f=ksau, vien=(.03, (.02, .02, .02), 0.), **KINH),
             dict(f=lambda x, y, z: nhieu_min([lambda x, y, z, b=b: tru_x(y, z, b, r, r + .098) for b in by])(x, y, z), mau=(.02, .025, .03), nham=.6, bong=0.),
             dict(f=lambda x, y, z: buong(x, y, z) - .026, mau=(.66, .80, .80), nham=.55, bong=.1, tho_hon=2.)]
    s.mieng(.78, .60, .185, sau=.34, ha=.21, ban_le=1.15, bulge=.032, lip=.052, mau=ma_xe((1., .93, .90)), mau_moi=(.86, .24, .18), rang=(9, 8),
            can=dict(rong=.92, cao=.062, day=.07, z=.50, vl=s.M('crom'), om=.45))
    s.M('mi', mau=(.90, .15, .035), nham=.22, phu_bong=1); s.M('may', mau=(.90, .15, .035), nham=.22, phu_bong=1)
    s.gong = ('crom', 'mong')
    s.mat(.60, 1.27, .285, mong=(.04, .50, .28), xoe=.09, mo=72, duoi=66, may_day=.10)
    for t, x, y in (('TT', bx, by[0]), ('TP', -bx, by[0]), ('ST', bx, by[1]), ('SP', -bx, by[1])): s.banh(t, x, y, r, .32, 'quat', y < 0, (.95, .95, .93))
    for y in by: s.cau_xe(y, r, .8, .04)
    G = s.g; cr = s.M('crom'); nh = s.M('nhua')
    _den_nhay(s, -.92, 2.60, .66, .12, .085, (1., .10, .02))
    # cabin
    gx, gy, gz = .47, -.74, 1.12; s.M('dem', mau=(.05, .36, .34), nham=.6)
    for x in (gx, -gx): _ghe(s, x, gy, gz, .76, .24, .52, sau=.20)
    G.them(hop((.84, .12, .11), .05, (0, -1.50, 1.36)), nh); _vanh(s, gx, gy - .42, gz + .34, 32, cot=.26)
    # khoang sau: băng ghế quay ra cửa, tủ thuốc, bậc lên
    bx_, by_, bz = -.34, .44, 1.10; _ghe(s, bx_, by_, bz, .66, .38, .50, pi / 2, .21)
    tr = s.M('trang', mau=(.95, .95, .93), nham=.3, phu_bong=.6)
    G.them(hop((.11, .30, .17), .03, (-.76, .44, 2.06)), tr); _dau_cong(s, 1, 0, 0, .11, A(-.646, .44, 2.06))
    G.them(hop((.13, .50, .025), .02, (1.10, .44, .58)), s.M('thep')); G.them(hop((.05, .44, .03), .02, (1.00, .44, .555)), nh)
    G.them(quet(np.array([s.hong_(y, 2.40, .012) for y in np.linspace(-.08, 2.20, 20)]), vuong_td(.022, .012, .006)), cr)       # ray cửa lùa
    # dấu cộng, trái tim có nhịp tim, chữ
    for sg, _ in HONG: _dau_cong(s, sg, 1.74, 2.06, .215)
    _dau_cong(s, 'sau', 0., 1.40, .17)
    t = np.linspace(0, 2 * pi, 44, endpoint=False); tim = np.stack([16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t) + 2.5], 1) / 17
    pq, Rt, _, _ = _ap(s, -1, .42, 1.98, .3, .25); G.them(bien(_dun(tim * .30, .014, .012), Rt, pq), s.M('tim', mau=CA, nham=.25, phu_bong=1))
    nhip = A((-.42, 0), (-.16, 0), (-.09, .09), (-.01, -.17), (.07, .20), (.13, 0), (.42, 0)) * .52; G.them(bien(quet(np.c_[nhip[:, 0], np.full(7, -.010), nhip[:, 1]], vuong_td(.016, .010, .005), (0, -1, 0)), Rt, pq), tr)
    xc = s.M('chu', mau=CA, nham=.35)
    for sg, y, co in ((1, 1.74, .20), (-1, 1.05, .27)): _chu(s, f'CHU{sg}', 'AMBULANCE', co, sg, y, 1.55, xc, co * 6.6)
    p = s.truoc(0., 2.475); G.them(bien(hop((.56, .045, .085), .035), quay(x=-.42), p + A(0, -.005, 0)), s.M('bien2', mau=XL, nham=.3, phu_bong=1))
    s.chu('TEN', 'AMBULANCE', .125, p + A(0, -.050, .018), (pi / 2 - .42, 0, 0), s.M('chu_t', mau=(.97, .97, .95), nham=.35))
    _dau_cong(s, 'truoc', 0., 1.24, .115)
    # gương, tay nắm, đèn, cản sau
    s.guong_chieu(s.hong_(-1.62, 1.44) - A(.03, 0, 0), (1.17, -1.72, 1.70), (.05, .11, .16)); s.tay_nam(-.50, 1.06, .07)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.); dx = s.M('den_xanh')
    s.den_nho(s.truoc(.93, .98), .050, xn); s.den_nho(_sau(s, .955, .98), .050, dh, sg=1); s.den_nho(_sau(s, .955, .83), .042, xn, sg=1); s.den_nho(_sau(s, .78, 2.40), .055, dx, sg=1)
    for x in (.10,): G.them(hop((.02, .025, .09), .012, _sau(s, x, 1.06) + A(0, .02, 0)), cr, True)
    G.them(quet([(-.92, 2.70, .50), (.92, 2.70, .50)], vuong_td(.10, .045, .03), bo=.05), s.M('thep')); s.bien_so(_sau(s, 0, .74)[1] + .014, .74, 'CT–66', rong=.22, cao=.065)
    G.them(hop((.50, .44, .06), .05, (0, .22, 2.645)), s.M('dem')); s.ghe((0, -.10, 2.712), .72)
    c = dict(san=.78, tran=2.46, mat=1.84, truoc=-1.24)
    s.cho_ngoi('lai', (gx, gy, gz), cua=(1.55, -.90), qua=(1.02, -.88, 1.76), tay=('vanh', gx, gy - .42, gz + .34, .17, 32, 1.8), chan=(.10, gy - .44, .78), truot=(-.06, .0), **c)
    s.cho_ngoi('ben', (-gx, gy, gz), cua=(-1.55, -.90), qua=(-1.02, -.88, 1.76), **c)
    s.cho_ngoi('sau', (bx_, by_, bz), san=.68, truoc=-.95, cua=(1.60, .44), qua=(1.04, .44, 1.15), tran=2.46, mat=1.80, quay=90)
    s.khung = lambda x, y, z: np.minimum(np.maximum(o_truoc(x, z), y + .9), np.maximum(o1(y, z), .5 - np.abs(x))); s.vien_hoc(by, r, r + .128, 'nhua', day=.018, lui=.006, t0=-.10)
    s.nep(1.0, 2.5, .60, 'crom', a=.016, b=.010, ben_=(1,)); s.nep(-.20, 1.15, .60, 'crom', a=.016, b=.010, ben_=(-1,))
    s.vo(TR, .0245, 32000); return s


# ═════════════════════════ 3. MÁY XÚC ═════════════════════════
def may_xuc(col):
    s = Xe('may_xuc', col, dict(gau=(0., 0., 1., 'tay gầu: 0 gập gọn, 1 vươn lên cao, duỗi ra và hất gầu')), nh=.45, chui_=.4, ngh=.35, lai=.5)
    VA = (.98, .56, .02); CA = (.92, .22, .03); DE = (.045, .05, .06); s.lo, s.hi = (-.98, -2.08, .56), (.98, 1.98, 2.84)
    vo = da_giac([(-1.82, .64), (-1.98, .95), (-1.93, 1.46), (-1.66, 1.70), (-.8, 1.66), (.80, 1.66), (.98, 1.90), (1.52, 1.87), (1.82, 1.66), (1.90, 1.05), (1.72, .72)], [.1, .2, .28, .25, .1, .1, .12, .25, .25, .25, .12])
    nap = da_giac([(-1.02, 1.5), (-.84, 2.60), (-.70, 2.77), (.80, 2.77), (.92, 2.62), (.94, 1.5)], [.03, .12, .14, .14, .12, .03])
    def f0(x, y, z):
        ax = np.abs(x)
        d = smax(smax(vo(y, z), hop2(x, y, 0, -.04, .86, 1.95, .30), .12), ax - .86 + .07 * np.clip((-1.25 - y) / .4, 0, 1), .05)
        d = smax(d, -np.maximum(np.maximum(.66 - ax, np.abs(y) - 1.60), z - 1.02), .04)          # chừa chỗ cho hai dải xích
        c = smax(smax(nap(y, z), hop2(x, y, 0, -.04, .83, .99, .18), .07), ax - .83 + .06 * np.maximum(z - 1.7, 0), .05)
        return smin(d, c, .05)
    lon = da_giac([(-.70, .98), (-.80, 1.58), (-.66, 2.64), (.76, 2.64), (.76, .98)], [.06, .05, .08, .08, .06])
    buong = lambda x, y, z: smax(smax(lon(y, z), np.abs(x) - .71 + .06 * np.maximum(z - 1.7, 0), .08), -np.maximum(.60 - np.abs(x), z - 1.12), .04)      # sàn hẹp lại để không thủng xuống dải xích
    o_truoc = da_giac([(-.66, 1.73), (-.60, 2.54), (.60, 2.54), (.66, 1.73)], .09); o1 = da_giac([(-.80, 1.66), (-.66, 2.54), (.72, 2.54), (.72, 1.66)], .10); o_sau = lambda x, z: hop2(x, z, 0, 2.27, .56, .27, .09)
    khung = lambda x, y, z: np.minimum(np.minimum(np.maximum(o_truoc(x, z), y), np.maximum(o_sau(x, z), -y)), np.maximum(o1(y, z), .4 - np.abs(x)))
    s.f0 = f0; s.f1 = f1 = lambda x, y, z: smax(f0(x, y, z), -np.minimum(buong(x, y, z), khung(x, y, z)), .03)
    s.lop = [dict(f=lambda x, y, z: np.maximum(z - .97, -1.45 - y), mau=DE, nham=.4, bong=.3),
             dict(f=lambda x, y, z: np.minimum(2.60 - z, np.maximum(np.abs(z - 1.20) - .075, np.maximum(-1.42 - y, y - 1.50))), mau=CA, nham=.24),
             dict(f=lambda x, y, z: np.maximum(1.50 - y, z - 1.48), mau=DE, nham=.4, bong=.3),
             dict(f=lambda x, y, z: np.where(np.abs(x) > .7, da_giac([(-.90, 1.60), (-.72, 2.58), (.77, 2.58), (.77, 1.06), (-.60, 1.06), (-.72, 1.40)], .09)(y, z), 9.), khe=.008),
             dict(f=lambda x, y, z: np.maximum(khung(x, y, z) - .022, 1.0 - z), mau=DE, nham=.35, bong=.6),
             dict(f=lambda x, y, z: buong(x, y, z) - .026, mau=(.80, .72, .58), nham=.55, bong=.1)]
    s.mieng(1.00, .55, .175, sau=.33, ha=.20, ban_le=1.05, bulge=.030, lip=.050, mau=ma_xe(VA), mau_moi=(.42, .12, .03), rang=(7, 6), rang_duoi=1.3,
            can=dict(rong=.66, cao=.062, day=.07, z=.735, vl=s.M('nhua'), om=.26, r=.04))
    s.M('mi', mau=(.94, .46, .02), nham=.26, phu_bong=1); s.M('may', mau=(.10, .06, .04), nham=.35, phu_bong=.6)
    s.gong = ('cao_su', 'dinh')
    s.mat(.445, 1.475, .265, mong=(.42, .20, .05), xoe=.06, mo=66, duoi=62, may_day=.14)
    G = s.g; cr, th, nh, gm = s.M('crom'), s.M('thep'), s.M('nhua'), s.M('gam'); vg = s.M('son2', mau=VA, nham=.28, phu_bong=1)
    # ---- xích: vòng cao su + guốc; guốc chạy một bước rồi lặp lại nhờ hai khoá hình
    xx, dai, R0, bk = .97, 1.05, .43, .46; cv = 4 * dai + 2 * pi * R0; n = 36; p = cv / n; tx = s.M('xich', mau=(.10, .105, .12), nham=.5, kim_loai=.5)
    def duong(u, R=R0):
        """u mét dọc vòng xích, đi từ dưới ra sau, vòng lên, tới trước -> (y, z, góc)."""
        u = u % cv; c = pi * R0
        if u < 2 * dai: return -dai + u, bk - R, 0.
        u -= 2 * dai
        if u < c: a = u / R0; return dai + R * math.sin(a), bk - R * math.cos(a), a
        u -= c
        if u < 2 * dai: return dai - u, bk + R, pi
        a = (u - 2 * dai) / R0; return -dai - R * math.sin(a), bk + R * math.cos(a), pi + a
    for t, x in (('T', xx), ('P', -xx)):
        def guoc(f):
            V, F = [], []; o = 0
            for i in range(n):
                y, z, a = duong((i + f) * p); R = quay(x=a)
                for g in (hop((.25, p * .40, .026), .012, (0, 0, 0), 1), hop((.25, .016, .012), .006, (0, 0, -.018), 1)):
                    v, m = bien(g, R, (x, y, z)); V.append(v); F += [tuple(k + o for k in q) for q in m]; o += len(v)
            return np.vstack(V), F
        v0, F = guoc(0); me = mesh(f'{s.ten}_BANH_XICH_{t}', v0, F, [tx]); me.set_sharp_from_angle(angle=.6); ob = vat_the(f'{s.ten}_BANH_XICH_{t}', me, s.col, s.goc); ob.shape_key_add(name='Goc')
        for ten_, f, bt in (('nua', .5, f'1-abs(2*(a/{p:.6f}-floor(a/{p:.6f}))-1)'), ('mot', 1., f'max(2*(a/{p:.6f}-floor(a/{p:.6f}))-1,0)')):
            kb = ob.shape_key_add(name=ten_); kb.data.foreach_set('co', guoc(f)[0].astype('f4').ravel()); s.dk(kb, 'value', bt, a='quang_duong')
        P = np.array([(x, *duong(u, .395)[:2]) for u in np.linspace(0, cv, 72, endpoint=False)]); N = Gom()
        N.them(_dai(P, .23, .018), s.M('cao_su')); N.xong(f'{s.ten}_DAI_{t}_GAM', s.col, s.goc)
        for i, y in enumerate((-dai, dai)): s.banh(f'{"TS"[i]}{t}', x, y, .375, .40, 'lo', False, CA, (3, .03, 'vong')).location = (x, y, bk)
        for i, y in enumerate((-.42, 0., .42)): s.banh(f'L{i}{t}', x, y, .145, .36, 'tron', False, CA).location = (x, y, .08 + .145)
    s.g0.them(hop((.13, .66, .11), .04, (xx, 0, .50)), vg, True); s.g0.them(hop((.055, .5, .05), .02, (xx, 0, .36)), gm, True)
    for y in (-.45, .45): s.g0.them(hop((.92, .13, .10), .04, (0, y, .56)), gm)
    s.g0.them(bien(tien([(.52, .50), (.52, .78)], 36, 'z'), None, (0, 0, 0)), gm)
    G.them(hop((.60, 1.40, .07), .04, (0, .05, .74)), gm)
    # ---- buồng lái: ghế, hai cần
    gy, gz = .16, 1.44; s.M('dem', mau=(.50, .12, .04), nham=.6); _ghe(s, 0, gy, gz, .98, .25, .54)
    hx, hy, hz = .25, gy - .42, gz + .30
    for sg in (1, -1):
        G.them(hop((.07, .17, .20), .03, (sg * hx, hy - .06, 1.17)), nh); G.them(bien(tien([(.045, 0), (.030, .035), (.018, .07)], 16, 'z'), None, (sg * hx, hy - .04, 1.36)), s.M('cao_su'))
        G.them(quet(cong([(sg * hx, hy - .04, 1.36), (sg * hx, hy - .03, 1.55), (sg * hx, hy, hz - .05)], 10), tron_td(.013), (1, 0, 0), bo=.01), cr); G.them(quet([(sg * hx, hy, hz - .055), (sg * hx, hy, hz + .055)], tron_td(.024, 14), (1, 0, 0), bo=.024), s.M('nam', mau=CA, nham=.4))
    # ---- nắp máy, ống khói, đèn quay, chữ, đuôi
    for i in range(5): G.them(hop((.30, .018, .012), .008, (0, 1.14 + i * .085, s.tren(0., 1.14 + i * .085)[2] + .006)), nh)
    G.them(quet(cong([(-.58, 1.22, 1.80), (-.58, 1.22, 2.10), (-.58, 1.25, 2.32), (-.58, 1.36, 2.42)], 16), tron_td(.048, 16), (1, 0, 0), bo=.02), cr); G.them(bien(tien([(.065, 0), (.072, .03), (.072, .24), (.065, .27)], 20, 'z'), None, (-.58, 1.22, 1.90)), th)
    G.them(bien(tien([(.085, -.02), (.085, .03), (.07, .04)], 24, 'z'), None, (.52, .46, 2.77)), nh); G.them(cau((.07, .07, .11), (.52, .46, 2.80), 22, tren=pi / 2), s.M('den_cam', (1., .35, .02), 4.))
    for sg, _ in HONG: _chu(s, f'CHU{sg}', 'DIGGER', .155, sg, 1.16, 1.47, s.M('chu', mau=(.10, .05, .03), nham=.4), .72)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    s.den_nho(_sau(s, .62, 1.62), .060, dh, sg=1); s.den_nho(_sau(s, .44, 1.62), .042, xn, sg=1)
    for x in np.linspace(-.66, .66, 7): G.them(quet([_sau(s, x - .05, 1.02) + A(0, .004, 0), _sau(s, x, 1.10) + A(0, .004, 0), _sau(s, x + .05, 1.20) + A(0, .004, 0)], vuong_td(.045, .008, .004), (0, 1, 0)), vg)
    s.bien_so(_sau(s, 0, 1.36)[1] + .014, 1.36, 'MX–09', rong=.20, cao=.06)
    for x in (.56,): G.them(bien(hop((.085, .05, .06), .03), None, (x, -.90, 2.68)), nh, True); s.den_nho((x, -.95, 2.68), .045, s.M('den_lam', (1., .92, .70), 2.5))
    G.them(_dung(cong([(.845, -.62, 1.16), (.93, -.62, 1.22), (.93, -.62, 1.50), (.845, -.62, 1.56)], 18), .016), cr)
    G.them(hop((.40, .40, .05), .045, (0, .26, 2.815)), s.M('dem')); s.ghe((0, .02, 2.872), .62)
    _tay_gau(s, VA, CA, DE)
    s.cho_ngoi('lai', (0, gy, gz), san=1.00, cua=(1.72, -.05), qua=(.86, -.02, 2.02), tay=('can', hx, hy, hz, (0, hy, 1.36), 90, 0), chan=(.11, gy - .55, 1.00), truot=(-.06, 0.), tran=2.63, mat=2.10, truoc=-.72)
    s.khung = khung; s.vl_gioang = 'cao_su'; yy = np.linspace(-1.30, 1.40, 15); s.dinh_tan(s.hong_(yy, 0 * yy + 1.02, .002), .017, 'thep')
    s.vo(VA, .0215, 33000); return s

def _dai(P, a, b):
    """Dải xích phẳng khép vòng trong mặt phẳng YZ, nửa rộng a, nửa dày b."""
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([0 * T[:, 0], T[:, 2], -T[:, 1]], 1); V = np.stack([P + sx * A(a, 0, 0) + sn * N * b for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    v, f = X.luoi_vong(V, True); return v, [k[::-1] for k in f]

def _tay_gau(s, VA, CA, DE):
    """Tay gầu bên phải: ba khớp (gốc, khuỷu, gầu) nối nút 'gau', ba ống thuỷ lực tự nhắm vào nhau."""
    x0 = -1.165; G = s.g; cr, th, nh = s.M('crom'), s.M('thep'), s.M('nhua'); vg = s.vl['son2']; cm = s.M('nam')
    a0, a1, a2 = A(x0, -.50, 1.42), A(x0, -1.02, 3.04), A(x0, -1.93, 2.25); r = math.radians
    e1 = s.rong('GAU1', s.than, a0 - A(0, 0, s.tam)); e2 = s.rong('GAU2', e1, a1 - a0); e3 = s.rong('GAU3', e2, a2 - a1)
    s.dk(e1, 'rotation_euler', f'{r(7):.4f}*a', 0, a='gau'); s.dk(e2, 'rotation_euler', f'-{r(74):.4f}*a', 0, a='gau'); s.dk(e3, 'rotation_euler', f'-{r(56):.4f}*a*a', 0, a='gau')
    chot = lambda c, rr, hw: bien(tien([(rr * .7, -hw), (rr, -hw + .01), (rr, hw - .01), (rr * .7, hw)], 20), None, tuple(c))
    # bệ đỡ bắt vào hông xe
    G.them(hop((.19, .30, .17), .05, (-.95, -.42, 1.33)), nh); G.them(hop((.18, .05, .05), .02, (-1.01, -.86, 1.26)), nh); G.them(hop((.06, .25, .05), .02, (-.90, -.68, 1.26)), nh)
    for dx in (-.155, .155): G.them(bien(_dun(bo_goc([(-.30, -.20), (.22, -.20), (.14, .10), (-.10, .10)], .07), .03, .015), QUANH[1], A(x0 + dx, -.50, 1.42)), vg)
    G.them(chot(a0, .05, .19), cr)
    # cần chính: cổ ngỗng
    B = Gom(); P = cong([a0, a0 + A(0, .02, .55), a0 + A(0, -.16, 1.10), a1], 22); B.them(quet(P, vuong_td(.10, .125, .035), (0, -1, .2), bo=.05), vg)
    for dx in (-.115, .115): B.them(bien(tien([(.15, -.012), (.15, .012)], 24), None, tuple(a1 + A(dx, 0, 0))), vg); B.them(bien(tien([(.14, -.012), (.14, .012)], 24), None, tuple(a0 + A(dx, 0, 0))), vg)
    B.them(chot(a1, .055, .16), cr); m1, m2 = a0 + A(0, -.20, .50), a0 + A(0, .17, .86)
    B.them(hop((.05, .10, .06), .03, tuple(m1 + A(0, .07, 0))), nh); B.them(hop((.05, .09, .06), .03, tuple(m2 + A(0, -.06, 0))), nh)
    B.them(hop((.103, .129, .07), .02, tuple(a0 + A(0, .012, .30))), cm)
    B.xong(f'{s.ten}_CANGAU1', s.col, e1, tuple(a0))
    # tay gầu, có sừng phía sau khuỷu cho ống đẩy
    C = Gom(); d = (a2 - a1) / np.linalg.norm(a2 - a1); sung = a1 - d * .26 + A(0, .06, .0)
    C.them(quet([a1 - d * .22, a1, a1 + d * .6, a2], vuong_td(.082, .095, .03), (0, -1, 0), bo=.04), vg); C.them(chot(a2, .045, .15), cr); m3, m4 = a1 + d * .20 + A(0, -.14, 0), a2
    C.them(hop((.045, .07, .05), .025, tuple(m3 + A(0, .05, 0))), nh);
    C.xong(f'{s.ten}_CANGAU2', s.col, e2, tuple(a1))
    # gầu: vỏ rỗng miệng quay về phía xe, răng thép
    ngoai = da_giac([(.17, .05), (-.13, .07), (-.36, -.10), (-.38, -.42), (-.16, -.66), (.24, -.60)], [.03, .08, .14, .18, .16, .02], .005); w = .22
    def fg(x, y, z):
        u, v, h = y - a2[1], z - a2[2], np.abs(x - x0); d_ = smax(ngoai(u, v), h - w, .03); t = smax(smax(ngoai(u - .10, v) + .035, h - w + .035, .03), -9 * np.ones_like(h), .01); t2 = np.maximum(np.maximum(ngoai(u, v) + .035, h - w + .035), -9); mo = smin(t, t2, .01)
        return smax(d_, -mo, .012)
    s.khoi('GAU', fg, (x0 - .26, a2[1] - .44, a2[2] - .72), (x0 + .26, a2[1] + .30, a2[2] + .12), .0125, e3, s.M('gau_', mau=CA, nham=.3, phu_bong=.8), (), 5000, goc=tuple(a2))
    D = Gom()
    for dx in np.linspace(-.175, .175, 4): D.them(bien(hop((.036, .085, .022), .012), quay(x=.15), a2 + A(dx, .27, -.585)), th)
    for dx in (-.10, .10): D.them(hop((.018, .07, .09), .015, tuple(a2 + A(dx, -.02, .02))), nh)
    m5 = a2 + A(0, -.20, .10); D.them(hop((.035, .07, .05), .02, tuple(m5 + A(0, .02, -.05))), nh); D.xong(f'{s.ten}_GAUCT', s.col, e3, tuple(a2))
    # ống thuỷ lực: vỏ và cần có độ dài cố định, lồng vào nhau nên co duỗi tự nhiên
    for t, ca, ga, pa, cb, gb, pb in (('1', s.than, A(0, 0, s.tam), A(x0, -.84, 1.28), e1, a0, m1), ('2', e1, a0, m2, e2, a1, sung), ('3', e2, a1, m3, e3, a2, m5)):
        k0 = float(np.linalg.norm(A(*pb) - A(*pa))); lv, lc = k0 * .66, k0 * .80
        ea, eb = s.rong(f'ONG{t}A', ca, A(*pa) - ga), s.rong(f'ONG{t}B', cb, A(*pb) - gb); ma, mb = s.rong(f'ONG{t}MA', ca, A(*pa) - ga), s.rong(f'ONG{t}MB', cb, A(*pb) - gb)
        for e, dich in ((ea, mb), (eb, ma)): c = e.constraints.new('DAMPED_TRACK'); c.target = dich; c.track_axis = 'TRACK_Z'
        for e, rr, L, m, ten in ((ea, .052, lv, nh, 'VO'), (eb, .028, lc, cr, 'CAN')):
            o = Gom(); o.them(tien([(rr * .7, 0), (rr, .015), (rr, L - .01), (rr * .8, L)], 18, 'z'), m); o.them(cau(rr * 1.15, n=14), m); o.xong(f'{s.ten}_ONG{t}{ten}', s.col, e)


XE = {'canh_sat': (canh_sat, 'Chú Tuần Tra', 4.4, 'xe cảnh sát nghiêm mà tốt bụng'), 'cuu_thuong': (cuu_thuong, 'Cô Cứu Thương', 5.7, 'xe cứu thương ân cần, luôn vội'),
      'may_xuc': (may_xuc, 'Bác Máy Xúc', 4.2, 'máy xúc khoẻ mạnh ham việc')}

KIEU = {
    'canh_sat': dict(vl=dict(mi='phu', may='phu', xanh_d='phu', chu='phu', dong_='ke', dem='ke'), lop={0: 'phu', 1: 'phu'}, vien={0: 'ke', 1: 'ke'}, mu=(.40, 2.035, .19), noc=(.80, 2.035, .32, .20), co=(.62, 1.30), tai=(.46, -.16), bien=(.20, .055)),
    'cuu_thuong': dict(vl=dict(mi='phu', may='phu', chu='phu', tim='phu', bien2='ke', dem='ke'), lop={0: 'phu'}, vien={}, mu=(-.48, None, .32), noc=(.36, 2.705, .46, .42), co=(.80, 2.30), tai=(.62, -.62), bien=(.25, .070)),
    'may_xuc': dict(vl=dict(mi='than', son2='than', nam='phu', gau_='phu', dem='ke'), lop={0: 'ke', 1: 'phu', 2: 'ke'}, vien={}, mu=(-.38, None, .30), noc=(.28, 2.865, .36, .36), co=(.60, 1.50), tai=(.50, -.58), bien=(.20, .060))}
