"""Ba xe đi xa biết nói, cùng họ với xe_song.py: tàu hoả hơi nước Xình Xịch, máy bay cánh quạt Bồng Bềnh, thuyền gỗ cưỡi sóng Lướt Sóng.
Cả ba chạy được trên đường như xe thường (quang_duong, lai, nhun...). Nút riêng, thêm vào các nút chung của xe:
  tau_hoa: không có; thanh truyền và pít tông tự chạy theo quang_duong.
  may_bay: bay 0..1 (0 lăn bánh trên đường, 1 cao 6 m, đang lên thì mũi ngếch); quat 0..1 (cánh quạt quay tại chỗ nhanh chậm, lúc chạy thì tự quay thêm).
  thuyen: song 0..1 (1 cưỡi sóng; 0 sóng thu lại, thuyền hạ xuống bệ bánh xe)."""
import xe_song as X
from xe_song import *
from xe_song import Xe, A, pi, np, math, bpy

DONG_ = (.84, .54, .16)

# ───────────────────────── Đồ dùng chung ─────────────────────────
def _tam_luoi(T, D):
    """Tấm có bề dày: T, D là lưới điểm (nu, nv, 3) mặt trên và mặt dưới."""
    nu, nv = T.shape[:2]; n = nu * nv; F = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a, b, c, d = i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1
            F += [(a, b, c, d), (d + n, c + n, b + n, a + n)]
    vm = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + list(range(nv - 2, 0, -1))
    F += [(b, a, a + n, b + n) for a, b in zip(vm, vm[1:] + vm[:1])]
    return np.vstack([T.reshape(-1, 3), D.reshape(-1, 3)]), F
def _vach(dung, d):
    """Đường kẻ tại d = 0, chỉ vẽ ở chỗ dung; chỗ khác giữ dấu của d để mép vùng không lấm tấm."""
    return np.where(dung, d, np.where(d < 0, -9., 9.))
def _vong(c, r, day, truc='y', n=40, rz=None):
    """Vòng tròn hoặc bầu dục đặt quanh trục."""
    t = np.linspace(0, 2 * pi, n, endpoint=False); k = np.zeros((n, 3)); i, j = dict(x=(1, 2), y=(0, 2), z=(0, 1))[truc]
    k[:, i], k[:, j] = np.cos(t) * r, np.sin(t) * (rz or r)
    return quet(k + A(*c), tron_td(day, 8), dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))[truc], True)
def _vanh_lai(s, c, nga, r, vl, vl2, nan=3, tay=0., truc=.3, he=1.8, day=.016):
    """Vành lái tròn có nan; tay > 0: tay cầm thò ra ngoài kiểu tàu thuỷ; truc: trục lái dài bao nhiêu về phía trước (liền với vành, để dời vành theo tầm tay người lái mà không hở)."""
    G = s.tay_lai(c, nga, he); g = math.radians(nga); e1, e2, k = A(1, 0, 0), A(0, -math.sin(g), math.cos(g)), A(0, math.cos(g), math.sin(g)); c = A(*c)
    t = np.linspace(0, 2 * pi, 36, endpoint=False); G.them(quet(c + np.cos(t)[:, None] * r * e1 + np.sin(t)[:, None] * r * e2, tron_td(day, 8), tuple(k), True), vl)
    for i in range(nan):
        a = pi / 2 + i * 2 * pi / nan; d = math.cos(a) * e1 + math.sin(a) * e2; G.them(ong([c - k * .01, c + d * r], day * .7), vl2)
        if tay: G.them(ong([c + d * (r + .005), c + d * (r + tay)], day * .95), vl2)
    G.them(cau(day * 2.6, c, 16), vl2); G.them(ong([c - k * .01, c - k * truc], .023), s.M('thep'))
def _kinh_chan(G, s, y, z, w, h, cong_=.20, nga=.45):
    """Kính chắn gió cong thấp trước buồng lái hở, viền crom."""
    U = np.linspace(-1, 1, 21); K = np.linspace(0, 1, 7)
    V = np.array([[(u * w * (1 - .12 * k), y + cong_ * u * u + h * nga * k, z(u) + h * k * (1 - .22 * u * u)) for k in K] for u in U]); n1, n2 = V.shape[:2]
    G.them((V.reshape(-1, 3), [(i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j) for i in range(n1 - 1) for j in range(n2 - 1)]), s.M('kinh'))
    G.them(ong(np.vstack([V[0], V[1:-1, -1], V[-1, ::-1]]), .014), s.M('crom')); G.them(ong(V[:, 0], .016), s.M('cao_su'))
def _khung_banh(s, t, x, y, r, me, lai=False, pha=0.):
    l = s.rong(f'LAI_{t}', s.goc, (x, y, r))
    if lai: s.dk(l, 'rotation_euler', f'a*{s.he[3]:.2f}', 2, a='lai')
    q = s.rong(f'QUAY_{t}', l); s.dk(q, 'rotation_euler', f'a/{r}', 0, a='quang_duong')
    vat_the(f'{s.ten}_BANH_{t}', me, s.col, q, xoay=(pha if x >= 0 else -pha, 0, 0 if x >= 0 else pi)); return l
def _banh_sat(s, r, w, mau, nan, chot=0.):
    """Bánh sắt có nan, vành cao su mỏng cho êm đường; chot: bán kính tay quay gắn thanh truyền."""
    nm = f'{s.ten}_SAT_{r:.2f}_{chot:.2f}'; G = Gom(); h = w / 2; sm = s.M('mam', mau=mau, nham=.28, phu_bong=.8); dg = s.M('dong')
    G.them(tien([(r * .90, -h * .9), (r * .97, -h), (r, -h * .7), (r, h * .7), (r * .97, h), (r * .90, h * .9), (r * .90, -h * .9)], 56), s.M('cao_su'))
    G.them(tien([(r * .78, -h * .8), (r * .905, -h * .95), (r * .905, h * .97), (r * .86, h * 1.08), (r * .78, h * .8), (r * .78, -h * .8)], 56), sm)
    G.them(_vong((h * 1.0, 0, 0), r * .885, r * .018, 'x', 48), dg)
    for i in range(nan):
        a = (i + .5) * 2 * pi / nan; d = A(0, math.cos(a), math.sin(a)); G.them(quet([d * r * .12, d * r * .82], vuong_td(r * .045, h * .55, r * .03), len_=(1, 0, 0)), sm)
    if chot:       # đối trọng hình lưỡi liềm và chốt tay quay
        t = np.linspace(-.62, .62, 12) - pi / 2; G.them(quet(np.stack([0 * t, np.cos(t) * r * .68, np.sin(t) * r * .68], 1), vuong_td(r * .13, h * .62, r * .05), len_=(1, 0, 0)), sm)
        G.them(quet([(h * .55, 0, -r * .05), (h * .55, 0, chot + r * .04)], vuong_td(r * .13, h * .35, r * .05), len_=(1, 0, 0)), sm); G.them(bien(tien([(.035, 0), (.035, h + .13), (.02, h + .145), (1e-4, h + .145)], 16), None, (0, 0, chot)), s.M('thep'))
    G.them(tien([(r * .17, -h * .8), (r * .19, h * .7), (r * .14, h * 1.1), (1e-4, h * 1.2)], 24), dg)
    o = G.xong(nm, s.col, None, sac=32); me = o.data; me.name = nm; bpy.data.objects.remove(o); return me
def _dk_goc(o, duong, i, bt, **bien_):
    """Nối lại một nút lái của o; bien_: tên=(vật, đường dẫn)."""
    o.driver_remove(duong, i); fc = o.driver_add(duong, i)
    for md in list(fc.modifiers): fc.modifiers.remove(md)
    d = fc.driver; d.type = 'SCRIPTED'
    for k, (vat, p) in bien_.items():
        v = d.variables.new(); v.name = k; v.type = 'SINGLE_PROP'; v.targets[0].id = vat; v.targets[0].data_path = p
    d.expression = bt
def _them_vao(s, o, duong, i, them, **bien_):
    """Cộng thêm một phần vào công thức đã có sẵn trên o."""
    d = next(f for f in o.animation_data.drivers if f.data_path == duong and f.array_index == i).driver
    for k, p in bien_.items():
        v = d.variables.new(); v.name = k; v.type = 'SINGLE_PROP'; v.targets[0].id = s.goc; v.targets[0].data_path = f'["{p}"]'
    d.expression += them

# ═════════════════════════ 1. XÌNH XỊCH, tàu hoả hơi nước ═════════════════════════
def tau_hoa(col):
    s = Xe('tau_hoa', col, nh=.35, chui_=.25, ngh=.35, lai=.45); NG = (.005, .36, .24); KEM = (.95, .86, .62); DO = (.62, .06, .035)
    s.lo, s.hi = (-1.06, -3.30, .28), (1.06, 3.32, 3.12); rt, rl, c_ = .34, .50, .20; yl = (-1.25, -.10); bx = .79
    def mai(x, y):
        u, v = np.clip(np.abs(x) / 1.22, 0, 1), np.clip(np.abs(y - .52) / 1.06, 0, 1)
        return 3.10 - .40 * (1 - (1 - u) ** 1.8) + .15 * u ** 3 * v ** 4 + .05 * v ** 4
    def f0(x, y, z):
        ax = np.abs(x); y2 = y - .15 * x * x
        d = hop3(x, y, z, (0, -1.60, 1.27), (.68, 1.42, .55), .34)                       # nồi hơi vuông bo tròn
        d = smin(d, elip(ax, y, z, (.50, -2.72, 1.42), (.35, .40, .36)), .12)            # hai ụ đèn
        m = hop3(x, y2, z, (0, -2.88, .68), (.97, .32, .37), .17); d = smin(d, m, .10)   # hàm trước
        d = np.minimum(d, hop3(x, y, z, (0, -.75, 1.02), (1.0, 2.12, .05), .045))        # sàn chạy hai bên
        d = np.minimum(d, hop3(x, y, z, (0, .2, .74), (.52, 2.9, .27), .05))             # khung gầm
        cb = smax(hop3(x, y, z, (0, .52, 2.05), (.98, .84, 1.10), .10), z - mai(x, y) + .03, .02); d = np.minimum(d, cb)
        return np.minimum(d, hop3(x, y, z, (0, 2.44, 1.14), (.99, .82, .34), .13))       # toa nhỏ
    buong = lambda x, y, z: hop3(x, y, z, (0, .52, 1.84), (.87, .73, .80), .09)
    toa = lambda x, y, z: hop3(x, y, z, (0, 2.44, 1.52), (.88, .71, .62), .08)
    def f1(x, y, z):
        d = smax(f0(x, y, z), -np.minimum(buong(x, y, z), toa(x, y, z)), .03); ax = np.abs(x)
        d = smax(d, -np.maximum(hop2(y, z, .52, 2.06, .62, .52, .16), .7 - ax), .03)                                       # cửa hai bên
        d = smax(d, -np.maximum(hop2(y, z, .52, 1.62, .40, .56, .10), .7 - ax), .03)                                       # lối bước lên: khoét xuống sát sàn buồng lái
        d = smax(d, -np.maximum(np.maximum(hop2(x, z, 0, 2.24, .76, .36, .14), y - .2), -.9 - y), .03)                     # cửa trước
        return smax(d, -np.maximum(np.maximum(hop2(x, z, 0, 1.85, .66, .76, .12), .6 - y), y - 1.5), .03)                  # lưng để ngỏ
    s.f0, s.f1 = f0, f1
    s.lop = [dict(f=lambda x, y, z: np.where(np.abs(x) > .93, np.minimum(hop2(y, z, .52, 1.27, .62, .135, .06), hop2(y, z, 2.44, 1.15, .60, .17, .07)), 9.), mau=KEM, nham=.25, vien=(.020, DONG_, 1.)),
             dict(f=lambda x, y, z: np.minimum(np.maximum(buong(x, y, z) - .012, -9.), np.maximum(toa(x, y, z) - .012, -9.)), mau=(.90, .74, .48), nham=.5, bong=.1),
             dict(f=lambda x, y, z: np.maximum(np.maximum(z - .965, np.abs(x) - .60), -2.45 - y), mau=(.05, .055, .06), nham=.6, bong=0.)]
    s.mieng(.72, .60, .185, sau=.34, ha=.20, ban_le=.95, bulge=.03, lip=.052, mau=X.ma_xe(NG), mau_moi=(.55, .10, .05), rang=(8, 7),
            can=dict(rong=.90, cao=.055, day=.07, z=.425, vl=s.M('dong'), om=.40), khoang=.05)
    s.M('mi', mau=(.01, .34, .22), nham=.25, phu_bong=1); s.M('may', mau=DO, nham=.25, phu_bong=1)
    s.gong = ('dong', 'dinh')
    s.mat(.50, 1.42, .275, mong=(.62, .30, .03), xoe=.08, mo=64, duoi=60, may_day=.10)
    # bánh: sắt có nan, hai cặp lớn nối thanh truyền
    kb = s.tuy.get('banh')
    if kb:
        for t, y, r in (('T', -2.18, rt), ('C1', 1.98, rt), ('C2', 2.90, rt), ('L1', yl[0], rl), ('L2', yl[1], rl)):
            for tn, sg in (('T', 1), ('P', -1)): s.banh(t + tn, sg * bx, y, r, .17, kb, t == 'T', DO)
        G_ = Gom(); G_.them(bien(tien([(.035, 0), (.035, .23), (1e-4, .235)], 14), None, (0, 0, c_)), s.M('thep')); mc = G_.xong('chot', s.col, None); dc = mc.data; bpy.data.objects.remove(mc)
        for i in (1, 2):
            for tn, sg in (('T', 1), ('P', -1)): vat_the(f'{s.ten}_CHOT_{i}{tn}_GAM', dc, s.col, bpy.data.objects[f'{s.ten}_QUAY_L{i}{tn}'], xoay=(0 if sg > 0 else -pi / 2, 0, 0 if sg > 0 else pi))
    else:
        nho, lon = _banh_sat(s, rt, .15, DO, 8), _banh_sat(s, rl, .17, DO, 11, c_)
        for tn, sg in (('T', 1), ('P', -1)):
            for t, y in (('T', -2.18), ('C1', 1.98), ('C2', 2.90)): _khung_banh(s, t + tn, sg * bx, y, rt, nho, t == 'T')
            for i, y in enumerate(yl): _khung_banh(s, f'L{i+1}{tn}', sg * bx, y, rl, lon, pha=0 if sg > 0 else pi / 2)
    for y, r in ((-2.18, rt), (yl[0], rl), (yl[1], rl), (1.98, rt), (2.90, rt)): s.cau_xe(y, r, .72, .035)
    # thanh truyền: thanh ngang nối hai bánh lớn, thanh chéo nối pít tông; bên phải lệch pha một góc vuông
    zx, L = .80, .62; th, dg = s.M('thep'), s.M('dong')
    for tn, sg, ph in (('T', 1, 0.), ('P', -1, pi / 2)):
        g = f'(a/{rl}+{ph:.5f})'; py, pz = f'({yl[0]}-{c_}*sin{g})', f'({rl}+{c_}*cos{g})'
        nx = Gom(); nx.them(quet([(0, 0, 0), (0, yl[1] - yl[0], 0)], vuong_td(.022, .042, .016), len_=(0, 0, 1), bo=.02), th)
        for y in (0, yl[1] - yl[0]): nx.them(bien(tien([(.07, -.028), (.075, 0), (.07, .028)], 20), None, (0, y, 0)), dg)
        o = nx.xong(f'{s.ten}_THANHNOI{tn}_GAM', s.col, s.goc); o.location.x = sg * (bx + .125)
        s.dk(o, 'location', py, 1, a='quang_duong'); s.dk(o, 'location', pz, 2, a='quang_duong')
        ct = Gom(); ct.them(quet([(0, 0, 0), (0, -L, 0)], vuong_td(.020, .036, .014), len_=(0, 0, 1), bo=.02), s.M('crom')); ct.them(tien([(.06, -.026), (.065, 0), (.06, .026)], 20), dg)
        o = ct.xong(f'{s.ten}_THANHCHEO{tn}_GAM', s.col, s.goc); o.location.x = sg * (bx + .18)
        s.dk(o, 'location', py, 1, a='quang_duong'); s.dk(o, 'location', pz, 2, a='quang_duong'); s.dk(o, 'rotation_euler', f'-asin(({zx}-{pz})/{L})', 0, a='quang_duong')
        pt = Gom(); pt.them(hop((.045, .075, .06), .02), dg); pt.them(ong([(0, 0, 0), (0, -.56, 0)], .022), s.M('crom'))
        o = pt.xong(f'{s.ten}_PITTONG{tn}_GAM', s.col, s.goc); o.location = (sg * (bx + .18), 0, zx); s.dk(o, 'location', f'{py}-sqrt({L*L:.5f}-({zx}-{pz})*({zx}-{pz}))', 1, a='quang_duong')
        s.g0.them(bien(tien([(1e-4, -.40), (.10, -.39), (.15, -.34), (.15, -.06), (.165, -.05), (.165, 0), (.05, .02), (1e-4, .02)], 28, 'y'), None, (sg * (bx + .12), -2.16, zx + .02)), s.M('xilanh', mau=NG, nham=.25, phu_bong=1))
        for y in (-2.50, -2.24): s.g0.them(_vong((sg * (bx + .12), y, zx + .02), .152, .012), dg)
    G = s.g; cr = s.M('crom')
    # đai đồng quanh nồi hơi
    def dai(y, day=.016):
        q = [np.linspace(a, a + pi / 2, 9) for a in (0, pi / 2)]; r = .35; P = [(.69 - .35 + 0, 0)]
        P = [(.69, 1.06)] + [(.34 + r * math.cos(a), 1.48 + r * math.sin(a)) for a in q[0]] + [(-.34 + r * math.cos(a), 1.48 + r * math.sin(a)) for a in q[1]] + [(-.69, 1.06)]
        P = np.array([(a, y, b) for a, b in P]); G.them(quet(P, vuong_td(day * 1.6, day * .6, day * .4), len_=(0, 1, 0)), dg)
    for y in (-2.16, -1.30, -.46): dai(y)
    # ống khói loe, chụp cát, còi hơi
    G.them(bien(tien([(.24, 1.76), (.235, 1.84), (.17, 1.90), (.155, 2.14), (.19, 2.30), (.29, 2.47)], 36, 'z'), None, (0, -1.98, 0)), s.M('son2', mau=NG, nham=.25, phu_bong=1))
    G.them(bien(tien([(.275, 2.45), (.31, 2.47), (.325, 2.51), (.31, 2.55), (.26, 2.55), (.19, 2.40), (1e-4, 2.36)], 36, 'z'), None, (0, -1.98, 0)), dg); G.them(_vong((0, -1.98, 1.90), .175, .022, 'z'), dg)
    G.them(bien(cau((.19, .19, .20), n=28, tren=pi * .6), None, (0, -1.60, 1.88)), dg); G.them(_vong((0, -1.60, 1.83), .19, .018, 'z'), dg); G.them(bien(tien([(.02, 2.04), (.02, 2.10), (.045, 2.11), (.05, 2.20), (.03, 2.24), (1e-4, 2.245)], 18, 'z'), None, (0, -1.60, 0)), dg)
    # tay vịn hai bên nồi hơi
    G.them(ong(cong([(.66, -2.20, 1.56), (.75, -2.12, 1.58), (.76, -1.3, 1.58), (.75, -.50, 1.58), (.66, -.42, 1.56)], 20), .016), cr, True); G.them(ong([(.64, -1.3, 1.56), (.76, -1.3, 1.58)], .014), cr, True)
    # mái cong lợp ngói
    hx, hy, cy = 1.22, 1.06, .52; U, V_ = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(-1, 1, 25), indexing='ij'); T = np.stack([U * hx, cy + V_ * hy, mai(U * hx, cy + V_ * hy)], -1)
    ngoi = s.M('mai', mau=(.66, .13, .05), nham=.35, phu_bong=.6); G.them(_tam_luoi(T, T - A(0, 0, .055)), ngoi)
    for v in np.linspace(-.9, .9, 10):
        u = np.linspace(.04, 1.0, 16); P = np.stack([u * hx, 0 * u + cy + v * hy, mai(u * hx, cy + v * hy) + .006], 1); G.them(ong(P, .026, n=8), ngoi, True)
    def bo_mai(P, day): G.them(quet(P, vuong_td(day, day * 1.25, day * .5), bo=day), dg)
    for sg in (1, -1):      # diềm mái và góc đao
        v = np.linspace(-1, 1, 25); bo_mai(np.stack([0 * v + sg * hx, cy + v * hy, mai(hx, cy + v * hy) - .025], 1), .030)
        u = np.linspace(-1, 1, 41); bo_mai(np.stack([u * hx, 0 * u + cy + sg * hy, mai(u * hx, cy + sg * hy) - .025], 1), .030)
        for q in (1, -1): c = A(q * hx, cy + sg * hy, float(mai(hx, cy + hy)) - .02); G.them(ong(cong([c, c + A(q * .05, sg * .04, .05), c + A(q * .07, sg * .05, .13), c + A(q * .03, sg * .02, .17)], 12), .026), dg)
    v = np.linspace(-1, 1, 25); bo_mai(np.stack([0 * v, cy + v * hy * 1.02, 3.12 + .05 * v ** 4 + .07 * np.abs(v) ** 9], 1), .045)
    # đèn lồng đỏ treo bốn góc mái
    dl = s.M('den_long', (.95, .07, .03), .8)
    for y, k in ((cy - hy + .07, -1), (cy + hy - .07, 1)):
        x = 1.12; z = float(mai(x, y)) - .05; G.them(ong([(x, y, z + .02), (x, y, z - .10)], .006), s.M('nhua'), True); G.them(cau((.10, .10, .12), (x, y, z - .21), 20), dl, True)
        for d in (.105, -.105): G.them(bien(tien([(1e-4, -.015), (.05, -.015), (.05, .015), (1e-4, .015)], 16, 'z'), None, (x, y, z - .21 + d)), dg, True)
        G.them(ong([(x, y, z - .32), (x, y, z - .42)], .014), s.M('tua', mau=(.95, .66, .10), nham=.6), True)
    # buồng lái: ghế băng, đồng hồ hơi, cột lái
    nem = s.M('nem', mau=(.60, .10, .06), nham=.5); go = s.M('go', mau=(.42, .21, .08), nham=.5, lem=.4)
    G.them(hop((.80, .19, .175), .03, (0, .88, 1.20)), go); G.them(hop((.80, .22, .035), .03, (0, .87, 1.40)), nem)
    for x in (-.22, .0, .22): G.them(bien(tien([(.075, 0), (.075, .03), (.06, .035)], 20, 'y'), None, (x, -.215, 1.70)), dg); G.them(bien(tien([(.062, .032), (1e-4, .034)], 20, 'y'), None, (x, -.215, 1.70)), s.M('bien', mau=(.95, .93, .86), nham=.4)); G.them(ong([(x, -.178, 1.70), (x + .03, -.178, 1.735)], .006), s.M('muc', mau=(.05, .04, .05), nham=.5))
    VL = (.40, .42, 1.76); _vanh_lai(s, VL, 30, .17, s.M('nhua'), dg, 4, truc=.80)
    # toa nhỏ: ghế gỗ, tựa lưng, viền đồng, móc nối
    G.them(hop((.84, .19, .16), .03, (0, 2.76, 1.05)), go); G.them(hop((.84, .21, .035), .03, (0, 2.75, 1.235)), nem)
    for z in (1.50, 1.62): G.them(quet([(-.86, 3.06, z), (.86, 3.06, z)], vuong_td(.018, .045, .012), bo=.02), go)
    for x in (.84, .28): G.them(hop((.03, .018, .16), .01, (x, 3.085, 1.56)), dg, True)
    for i, (hx_, hy_) in enumerate(((.95, .78),)): P = bo_goc([(-hx_, 2.44 - hy_), (hx_, 2.44 - hy_), (hx_, 2.44 + hy_), (-hx_, 2.44 + hy_)], .14); G.them(quet(np.c_[P, np.full(len(P), 1.487)], vuong_td(.055, .018, .014), kin=True), dg)
    for x in (.25, -.25): G.them(ong([(x, 1.30, .88), (x, 1.68, .88)], .05), s.M('gam'))
    for y in (.52,): G.them(hop((.16, .22, .018), .012, (.93, y, .60)), th, True); G.them(ong([(.90, y - .18, .60), (.90, y - .18, 1.0)], .018), th, True); G.them(ong([(.90, y + .18, .60), (.90, y + .18, 1.0)], .018), th, True)
    # đèn hậu, xi nhan, biển số
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.); s.den_nho((.78, 3.265, 1.18), .07, dh, sg=1); s.den_nho((.60, 3.265, 1.18), .045, xn, sg=1)
    s.den_nho(s.truoc(.84, .90, .005), .05, xn); s.bien_so(3.275, 1.12, 'RAIL–05', rong=.24, cao=.07)
    G.them(quet([(-.80, 3.22, .78), (.80, 3.22, .78)], vuong_td(.05, .05, .03), bo=.04), dg); G.them(hop((.5, .1, .05), .02, (0, 3.12, .78)), s.M('gam'))
    s.cho_ngoi('lai', (.40, .84, 1.435), 1.045, (1.50, .52), (.98, .52, 1.56), ('vanh', *VL, .17, 30, 1.8), truot=(-.10, .05), tran=2.62, mat=2.12, ke=.18, truoc=-.16)
    s.cho_ngoi('ben', (-.40, .84, 1.435), 1.045, (-1.50, .52), (-.98, .52, 1.56), truot=(-.06, .05), tran=2.62, mat=2.12, ke=.18, truoc=-.16)
    s.cho_ngoi('sau', (.42, 2.76, 1.27), .92, (1.50, 2.44), (1.10, 2.44, 2.25), ke=.15, truoc=1.76); s.cho_ngoi('sau_2', (-.42, 2.76, 1.27), .92, (-1.50, 2.44), (-1.10, 2.44, 2.25), ke=.15, truoc=1.76)
    s.cho_['lai']['dich'] = .19
    s.ghe((0, 2.62, 1.275), .55)
    yy = np.linspace(-2.70, -.05, 15); s.dinh_tan(s.hong_(yy, 0 * yy + 1.02, .002), .015, 'dong'); yy = np.linspace(1.74, 3.14, 9)
    for z in (.90, 1.38): s.dinh_tan(s.hong_(yy, 0 * yy + z, .002), .015, 'dong')
    s.nep(1.72, 3.16, 1.02, 'dong', a=.016, b=.010)
    s.vo(NG, .0265, 40000); return s

# ═════════════════════════ 2. BỒNG BỀNH, máy bay cánh quạt ═════════════════════════
CAO_BAY = 6.
def may_bay(col):
    s = Xe('may_bay', col, them=dict(bay=(0., 0., 1., f'bay lên, 1 = cao {CAO_BAY:g} m'), quat=(.35, 0., 1., 'cánh quạt quay tại chỗ')), nh=.40, chui_=.45, ngh=.45, lai=.8)
    XA = (.012, .27, .74); KEM = (.95, .91, .78); CA = (.95, .36, .03); s.lo, s.hi = (-2.12, -2.24, .30), (2.12, 2.90, 2.62)
    r, rm = .25, .30; yt, ym, xm, zc = -1.28, .42, .90, 1.11
    zw = lambda x: 1.0 + .07 * np.maximum(np.abs(x) - .7, 0)
    vay = da_giac([(1.96, 1.55), (2.30, 2.40), (2.48, 2.56), (2.74, 2.52), (2.80, 2.30), (2.72, 1.40), (2.3, 1.3)], [.25, .2, .12, .12, .12, .1, .1])
    def f0(x, y, z):
        ax = np.abs(x)
        d = hop3(x, y, z, (0, -1.06, 1.10), (.86, 1.04, .74), .56)
        bung = .58 + .50 * np.clip((y - .1) / 1.9, 0, 1) ** 1.4; hep = .22 * np.clip((y - .7) / 1.3, 0, 1) ** 1.5      # bụng và hông thon dần về đuôi
        d = smin(d, smax(hop3(x, y, z, (0, .35, 1.18), (.76, 1.55, .62), .42), np.maximum((bung - z) * .9, ax - .76 + hep), .30), .35)
        d = smin(d, elip(x, y, z, (0, 1.75, 1.42), (.44, 1.12, .37)), .30)
        d = smin(d, smax(hop2(x, y, 0, -.20, 2.10, .60, .46), np.abs(z - zw(x)) - .105, .13), .12)           # cánh ngắn mập
        d = smin(d, smax(hop2(x, y, 0, 2.42, .86, .29, .24), np.abs(z - 1.50) - .055, .07), .08)              # cánh đuôi ngang
        d = smin(d, smax(vay(y, z), ax - .065, .08), .10)                                                      # đuôi đứng
        return smin(d, smax(elip(ax, y, z, (xm, ym, .46), (.215, .56, .31)), .25 - z, .03), .06)                                    # áo bánh
    khoang = lambda x, y, z: np.minimum(hop3(x, y, z, (0, -.02, 1.98), (.50, .47, .88), .17), hop3(x, y, z, (0, 1.02, 1.98), (.48, .45, .88), .17))
    chan_ = lambda x, y, z: hop3(x, y, z, (0, -.45, 1.31), (.40, .42, .21), .10)      # chỗ duỗi chân dưới nắp trước
    def f1(x, y, z):
        d = smax(f0(x, y, z), -khoang(x, y, z), .035); d = smax(d, -chan_(x, y, z), .02); ax = np.abs(x)
        d = smin(d, smax(hop3(ax, y, z, (xm, ym - .18, .78), (.05, .17, .26), .045), ax - 9, .01), .05)
        d = smax(d, -np.maximum(tru_x(y, z, yt, r, r + .07), ax - .16), .02)
        return smax(d, -np.maximum(np.maximum(tru_x(y, z, ym, rm, rm + .045), np.abs(ax - xm) - .125), z - .635), .015)
    s.f0, s.f1 = f0, f1
    s.lop = [dict(f=lambda x, y, z: z - .86 - .22 * np.clip(y - .2, 0, 2), mau=KEM, nham=.24, vien=(.030, CA, 0.)),
             dict(f=lambda x, y, z: np.where(z < 1.3, 1.66 - np.abs(x), np.where((y > 1.9) & (z > 1.9), 2.18 - z, 9.)), mau=CA, nham=.25, vien=(.035, KEM, 0.)),
             dict(f=lambda x, y, z: _vach((np.abs(x) > .86) & (z > .86), y - .14), khe=.007),
             dict(f=lambda x, y, z: np.minimum(khoang(x, y, z), chan_(x, y, z)) - .012, mau=(.86, .66, .40), nham=.5, bong=.1),
             dict(f=lambda x, y, z: _vach((z > 1.2) & (np.abs(x) < .4), y - 1.62), khe=.006)]
    s.mieng(.65, .44, .145, sau=.28, ha=.17, ban_le=.80, bulge=.025, lip=.042, mau=(.80, .72, .56), mau_moi=(.70, .16, .05), rang=(7, 6),
            can=dict(rong=.50, cao=.036, day=.042, z=.435, vl=s.M('crom'), om=.40), khoang=.05)
    s.M('mi', mau=(.02, .24, .60), nham=.25, phu_bong=1); s.M('may', mau=CA, nham=.25, phu_bong=1)
    s.gong = ('crom', 'loe')
    s.mat(.50, 1.52, .255, mong=(.10, .42, .12), xoe=.12, mo=66, duoi=60, may_day=.09)
    s.banh('T', 0., yt, r, .17, 'tron', True, KEM)
    for t, x in (('ST', xm), ('SP', -xm)): s.banh(t, x, ym, rm, .19, 'tron', False, KEM)
    G = s.g; cr, nh = s.M('crom'), s.M('nhua'); ke = s.M('son3', mau=CA, nham=.25, phu_bong=1)
    for x in (.115, -.115): G.them(ong([(x, yt, r), (x, yt + .03, .62)], .020), s.M('thep'))
    G.them(ong([(-.13, yt, r), (.13, yt, r)], .022), s.M('thep')); G.them(ong([(xm - .13, ym, rm), (xm + .13, ym, rm)], .030), s.M('thep'), True)
    # mũi và cánh quạt ba cánh ngắn
    yn = float(s.truoc(0., zc)[1]); G.them(bien(tien([(.21, .06), (.205, -.01), (.165, -.035), (.15, -.12), (1e-4, -.12)][::-1], 36, 'y'), None, (0, yn, zc)), cr)
    q = s.rong('QUAT', s.than, (0, yn - .17, zc - s.tam)); _dk_goc(q, 'rotation_euler', 1, 'a*.8+frame*k*.7', a=(s.goc, '["quang_duong"]'), k=(s.goc, '["quat"]'))
    Q = Gom(); Q.them(tien([(1e-4, .05), (.125, .05), (.135, .02), (.13, -.04), (.10, -.12), (.055, -.18), (1e-4, -.205)][::-1], 32, 'y'), ke)
    cq = s.M('canh_quat', mau=(.93, .88, .74), nham=.3, phu_bong=.7)
    for i in range(3):
        R = quay(y=i * 2 * pi / 3); v, f = cau((.080, .020, .125), n=22); v = v * (1 + .25 * v[:, 2:] / .125 * A(1, 0, 0)); g = bien((v, f), quay(z=.42), (0, -.02, .205)); m = g[0][:, 2] > .315
        Q.them(bien(g, R), cq); w, f2 = cau((.100, .024, .048), n=18); Q.them(bien(bien((w, f2), quay(z=.42), (0, -.02, .295)), R), ke)
    Q.xong(f'{s.ten}_QUAT_LUOI', s.col, q)
    # hai buồng lái hở: gờ da, kính chắn, ghế
    da = s.M('da', mau=(.45, .17, .06), nham=.45, phu_bong=.2)
    for y, hw, hl in ((-.02, .50, .47), (1.02, .48, .45)):
        P = bo_goc([(-hw, y - hl), (hw, y - hl), (hw, y + hl), (-hw, y + hl)], .20); P = P * A(1.02, 1) ; z = s.tren(P[:, 0], P[:, 1])[:, 2]
        G.them(ong(np.c_[P, z + .004], .034, True, 12), da)
    mt = lambda y, w: (lambda u: s.tren(u * w, y + .20 * u * u)[..., 2] + .01)
    _kinh_chan(G, s, -.66, mt(-.66, .44), .44, .26); _kinh_chan(G, s, .47, mt(.47, .36), .36, .17, .05)
    for y, hw in ((.14, .46), (1.18, .44)):
        G.them(hop((hw, .22, .20), .04, (0, y + .02, 1.29)), da); G.them(hop((hw, .225, .035), .03, (0, y, 1.50)), s.M('da'))
        for i in range(4): G.them(hop((hw * .235, .045, .13), .04, (hw * (-.72 + i * .48), y + .255, 1.66)), da)
    G.them(hop((.36, .03, .07), .025, (0, -.455, 1.70)), nh)
    for x in (-.2, 0, .2): G.them(bien(tien([(1e-4, .012), (.042, .010), (.045, 0)], 16, 'y'), None, (x, -.425, 1.70)), s.M('bien', mau=(.95, .93, .86), nham=.4))
    VL = (0, -.26, 1.84); _vanh_lai(s, VL, 32, .165, nh, cr, 3, truc=.36)
    # dây giằng, ống xả, đèn đầu cánh, đèn đuôi
    for z, y in ((.95, -1.05), (.95, -.90), (.95, -.75)): G.them(bien(tien([(.05, 0), (.05, .09), (.038, .09), (.036, .01), (1e-4, .01)], 16), None, (float(s.hong_(y, 1.30)[0]) - .03, y, 1.30)), cr, True)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    G.them(cau((.05, .08, .05), (2.10, -.20, float(zw(2.1))), 18), xn, True); G.them(cau((.05, .05, .045), (0, 2.83, 1.50), 18), dh)
    for z, y, a in ((1.50, 2.72, 0),): s.den_nho((.50, 2.715, 1.50), .038, dh, sg=1)
    # số hiệu trên đuôi đứng
    mc = s.M('muc', mau=KEM, nham=.4)
    for sg in (1, -1): s.chu(f'CHU{sg}', 'B–09', .17, (sg * .068, 2.50, 1.95), (pi / 2, 0, sg * pi / 2), mc)
    G.them(hop((.135, .17, .016), .012, (.84, .15, 1.109)), s.M('cao_su'), True)      # chỗ giẫm chân lên cánh
    s.cho_ngoi('lai', (0, .14, 1.535), 1.11, (1.25, .92), (.60, .05, 1.82), ('vanh', *VL, .165, 32, 1.8), truot=(-.05, .04), ke=.20, mat=2.10, truoc=-.82)
    s.cho_ngoi('sau', (0, 1.18, 1.535), 1.11, (1.20, 1.25), (.55, 1.05, 1.82), truot=(-.04, .02), ke=.20, mat=2.10, truoc=.60)
    s.ghe((0, .98, 1.56), .42)
    for yy in (-.52, .74): q = np.linspace(.98, 1.50, 7); s.dinh_tan(s.hong_(0 * q + yy, q, .001), .0095, 'crom')      # đường đinh tán thân máy bay
    s.vo(XA, .0265, 46000)
    # nút bay: thân theo công thức sẵn có cộng phần bay; bánh là con của gốc nên tự tính lại chỗ để dính đúng vào thân
    _them_vao(s, s.than, 'location', 2, f'+{CAO_BAY}*b', b='bay'); _them_vao(s, s.than, 'rotation_euler', 0, '-.07*b-.5*b*(1-b)', b='bay')
    for o in [o for o in s.goc.children if o.name.startswith(f'{s.ten}_LAI_')]:
        x, y, z = o.location; w = 'min(1,b*20)'; zr = z - s.tam; B = dict(b=(s.goc, '["bay"]'), p=(s.than, 'rotation_euler[0]'), n=(s.than, 'rotation_euler[1]'), h=(s.than, 'location[2]')); p, n = f'(p*{w})', f'(n*{w})'
        sau_ = f'({y:.4f}*sin{p}+{zr:.4f}*cos{p})'
        def k(i, bt): _dk_goc(o, 'location', i, bt, **{v: B[v] for v in 'bpnh' if v != 'h' or i == 2})
        k(0, f'{x:.4f}*cos{n}+{sau_}*sin{n}'); k(1, f'{y:.4f}*cos{p}-{zr:.4f}*sin{p}'); k(2, f'{s.tam}+{CAO_BAY}*b+(h-{s.tam}-{CAO_BAY}*b)*{w}-{x:.4f}*sin{n}+{sau_}*cos{n}')
        o.rotation_mode = 'ZYX'; _dk_goc(o, 'rotation_euler', 0, p, b=B['b'], p=B['p']); _dk_goc(o, 'rotation_euler', 1, n, b=B['b'], n=B['n'])
    s.hi = (.95, *s.hi[1:])      # cỡ thân để xưởng tính cỡ tai, cờ; không tính sải cánh
    return s

# ═════════════════════════ 3. LƯỚT SÓNG, thuyền gỗ ═════════════════════════
def thuyen(col):
    s = Xe('thuyen', col, them=dict(song=(1., 0., 1., 'con sóng dưới thuyền; 0 = chạy bằng bánh xe')), nh=.45, chui_=.5, ngh=.6, lai=.8)
    DO = (.70, .055, .03); XA = (.01, .24, .50); VG = (.96, .68, .10); GO = (.60, .34, .14); s.lo, s.hi = (-1.10, -2.72, .48), (1.10, 2.86, 2.12); ha_ = .10
    cv = lambda a: np.clip(a, 0, 1)
    mep = lambda y: 1.44 + .42 * cv((-.9 - y) / 1.35) ** 1.6 + .52 * cv((y - 1.1) / 1.65) ** 2
    day_ = lambda y: .52 + .10 * cv((-1.9 - y) / .8) ** 2 + .62 * cv((y - 1.5) / 1.25) ** 1.7
    PL = [(-.70, -2.60), (-.96, -2.05), (-1.05, -.9), (-1.04, .5), (-.90, 1.8), (-.52, 2.80), (.52, 2.80), (.90, 1.8), (1.04, .5), (1.05, -.9), (.96, -2.05), (.70, -2.60)]
    BO = [.34, .5, .6, .6, .6, .22, .22, .6, .6, .6, .5, .34]; pl = da_giac(PL, BO)
    thon = lambda z: .30 * np.maximum(1.30 - z, 0) ** 1.35
    def f0(x, y, z):
        d = smax(pl(x, y) + np.where(y < -1.7, thon(z) * (1 - .55 * cv((-1.7 - y) / .7)), thon(z)), day_(y) - z, .22)
        return smax(d, (z - mep(y)) * .95, .05)
    long_ = lambda x, y, z: smax(smax(pl(x, y) + .11 + .8 * thon(z), np.maximum(.98, day_(y) + .10) - z, .06), -1.50 - y, .06)
    def f1(x, y, z): return smax(f0(x, y, z), -long_(x, y, z), .025)
    s.f0, s.f1 = f0, f1
    def mat_ve(x, y, z):       # hình mắt thuyền vẽ quanh đèn, đuôi mắt vuốt về mạn
        u = (np.abs(x) - .47) + (y + 2.60) * .95; k = np.clip((u + .44) / 1.50, 0, 1); cao = .40 * np.sqrt(np.clip(np.sin(pi * np.minimum(k * 1.35, 1) ** .75 * .5 + pi * .5 * np.clip(k * 1.35 - 1, 0, 1) * 2.857), 0, 1)) * np.where(k > .3, 1 - .55 * (np.maximum(k - .3, 0) / .7) ** 1.2, 1)
        return np.where((y < -1.0), np.maximum(np.maximum(np.abs(z - 1.44 - .10 * k) - cao, z - mep(y) + .035), np.maximum(-.44 - u, u - 1.06)), 9.)
    s.lop = [dict(f=lambda x, y, z: np.maximum(mep(y) - .26 - z, -9.), mau=XA, nham=.3, vien=(.032, VG, 0.)),
             dict(f=lambda x, y, z: _vach(y > -1.45, (z - mep(y) + .46) * (z - mep(y) + .68) / .22), khe=.008, mau=(.34, .02, .015)),
             dict(f=mat_ve, mau=(.95, .94, .88), nham=.3, vien=(.032, (.02, .02, .025), 0.)),
             dict(f=lambda x, y, z: np.maximum(long_(x, y, z) - .012, -9.), mau=GO, nham=.55, bong=.1),
             dict(f=lambda x, y, z: _vach((long_(x, y, z) < .03) & (z < np.maximum(.98, day_(y) + .10) + .03), np.sin(x * pi / .22) * .07), khe=.007, mau=(.28, .14, .05), tho_hon=3.)]
    s.mieng(.92, .52, .155, sau=.32, ha=.19, ban_le=.95, bulge=.028, lip=.048, mau=X.ma_xe(DO), mau_moi=(.34, .03, .03), rang=(8, 7),
            can=dict(rong=.64, cao=.045, day=.055, z=.695, vl=s.M('thung', mau=(.80, .62, .34), nham=.8), om=.42, r=.045), khoang=.05)
    s.M('mi', mau=(.60, .045, .025), nham=.25, phu_bong=1); s.M('may', mau=XA, nham=.25, phu_bong=1)
    s.gong = ('dong', 'don')
    s.mat(.47, 1.48, .255, mong=(.05, .28, .55), xoe=.10, mo=64, duoi=60, may_day=.10)
    # bệ bánh xe giấu dưới đáy
    r = .20
    for t, x, y in (('TT', .46, -1.35), ('TP', -.46, -1.35), ('ST', .46, 1.15), ('SP', -.46, 1.15)): s.banh(t, x, y, r, .15, 'tron', y < 0, VG)
    for y in (-1.35, 1.15): s.cau_xe(y, r, .42, .025)
    s.g0.them(hop((.24, 1.62, .045), .03, (0, -.1, .355)), s.M('gam')); s.g0.them(hop((.26, .10, .05), .03, (0, -1.35, .30)), s.M('gam')); s.g0.them(hop((.26, .10, .05), .03, (0, 1.15, .30)), s.M('gam'))
    G = s.g; go = s.M('go', mau=(.44, .22, .09), nham=.5, lem=.45); dg = s.M('dong'); tre = s.M('tre', mau=(.84, .62, .26), nham=.5, lem=.3)
    # be mạn chạy quanh mép
    P = bo_goc(PL, BO) * A(.955, .985); G.them(quet(np.c_[P, mep(P[:, 1]) + .012], vuong_td(.060, .026, .018), kin=True), s.M('vien_man', mau=VG, nham=.35, phu_bong=.6))
    # ván ngang ngồi, vành lái trên bệ
    def rong_(y, z): return float(-np.interp(0, *(lambda t: (long_(t, np.full(200, y), np.full(200, z))[::-1], t[::-1]))(np.linspace(-1.1, 0, 200))))
    for y, z in ((-.78, 1.40), (.04, 1.32), (.86, 1.32)): w = rong_(y, z) + .03; G.them(hop((w, .17, .03), .02, (0, y, z - .03)), go); G.them(hop((.05, .13, (z - 1.01) / 2), .02, (.50, y, .97 + (z - 1.01) / 2)), go, True)
    VL = (0, -1.20, 1.72); _vanh_lai(s, VL, 28, .17, go, tre, 8, .065, truc=.46, day=.018)
    G.them(hop((.05, .05, .31), .02, (0, -1.345, 1.28)), go); G.them(hop((.13, .11, .03), .02, (0, -1.345, .99)), go)
    # mui lá khum
    yy = np.linspace(1.24, 2.34, 12); a = np.linspace(0, pi, 33); ngang = lambda y: np.interp(y, [1.2, 1.8, 2.34], [.895, .845, .655])
    def vom(y, lui=0.): y = np.asarray(y, float); rx, z0 = ngang(y) - lui, mep(y) - .02; return np.stack([np.cos(a) * rx[:, None], np.repeat(y[:, None], 33, 1), z0[:, None] + np.maximum(np.sin(a), 0) ** .85 * (2.30 - lui - z0[:, None] + .05 * np.sin((y[:, None] - 1.24) / 1.1 * pi))], -1)
    la = s.M('la', mau=(.78, .58, .26), nham=.8, lem=.4); T_, D_ = vom(yy), vom(yy, .035); G.them((lambda g: (g[0], g[1]))(_tam_luoi(T_, D_)), la)
    for i in range(2, 31, 2): Q = T_[:, i]; G.them(quet(Q, tron_td(.012, 6), len_=(.02, .03, 1)), s.M('la2', mau=(.62, .43, .17), nham=.8))
    for y in (1.25, 1.60, 1.97, 2.33): G.them(ong(vom([y], -.012)[0], .024), tre)
    G.them(bien(tien([(1e-4, 0), (.12, 0), (.19, .10), (.20, .20), (.13, .32), (.11, .36), (.14, .39), (.10, .39), (.09, .33), (1e-4, .30)], 28, 'z'), None, (.34, 1.74, .97)), s.M('chum', mau=(.50, .20, .09), nham=.5, phu_bong=.4))
    G.them(bien(tien([(1e-4, 0), (.18, 0), (.25, .22), (.26, .25), (.22, .25), (.17, .12), (1e-4, .10)], 24, 'z'), None, (-.32, 1.70, .97)), tre)
    for p in ((-.40, 1.66), (-.24, 1.68), (-.32, 1.80), (-.33, 1.60)): G.them(cau(.085, (*p, 1.20), 16), s.M('cam', mau=(.95, .42, .04), nham=.45))
    # cột và buồm cánh dơi nhỏ xoè trên mui
    yc = 1.20; G.them(ong([(0, yc, .97), (0, yc, 3.28)], .034), go); G.them(cau(.050, (0, yc, 3.30), 16), dg)
    xoay = .50; buom = s.M('buom', mau=(.80, .27, .07), nham=.75); nu, nv = 11, 13
    def dien(u, v):      # u dọc cột, v ra sau
        L = .82 + .42 * math.sin(u * pi * .62 + .35); d = -.24 + v * (L + .24); z = 2.50 + u * (.66 + .10 * v) - .05 * (1 - u) * v; q = .12 * math.sin(max(v, 0) * pi) * (.4 + .6 * math.sin(u * pi)); d -= .05 * v ** 6 * abs(math.sin(u * 4 * pi))
        return A(.045 + math.sin(xoay) * d + math.cos(xoay) * q, yc + math.cos(xoay) * d - math.sin(xoay) * q, z)
    T_ = np.array([[dien(u, v) for v in np.linspace(0, 1, nv)] for u in np.linspace(0, 1, 33)]); n_ = A(math.cos(xoay), -math.sin(xoay), 0) * .007; G.them(_tam_luoi(T_ + n_, T_ - n_), buom)
    for u in (0, .25, .5, .75, 1.): P = np.array([dien(u, v) for v in np.linspace(0, 1.0, 14)]); G.them(ong(P, .017), tre)
    v = np.linspace(0, 1, 10); w_ = np.stack([.05 * np.sin(v * 6) * v, yc + .03 + v * .46, 3.20 + 0 * v], 1); H_ = (1 - v)[:, None] * .09 * A(0, 0, 1); T_ = np.stack([w_ - H_, w_, w_ + H_ * 1.0], 1); G.them(_tam_luoi(T_ + A(.005, 0, 0), T_ - A(.005, 0, 0)), s.M('co_duoi', mau=VG, nham=.6))
    # phao cứu sinh hai mạn, mỏ neo nhỏ, bánh lái, đèn, biển số
    for sg in (1,):
        t = np.linspace(0, 2 * pi, 32, endpoint=False); y0, z0 = .05, 1.14; n0 = s.hong_(y0, z0)[0]
        P = np.stack([0 * t, y0 + np.cos(t) * .165, z0 + np.sin(t) * .165], 1); P[:, 0] = s.hong_(P[:, 1], P[:, 2])[:, 0] + .035
        G.them(quet(P, tron_td(.052, 10), len_=(1, 0, 0), kin=True), s.M('phao', mau=(.95, .93, .88), nham=.4, phu_bong=.4), True)
        for q in range(4): k = np.linspace(q * pi / 2 - .30, q * pi / 2 + .30, 7) + pi / 4; R_ = np.stack([np.interp(k % (2 * pi), np.r_[t, 2 * pi], np.r_[P[:, 0], P[0, 0]]), y0 + np.cos(k) * .165, z0 + np.sin(k) * .165], 1); G.them(quet(R_, tron_td(.056, 10), len_=(1, 0, 0)), s.M('phao2', mau=(.90, .20, .03), nham=.4, phu_bong=.4), True)
    sau_ = lambda x, z: tia(f0, A((x, 4, z)), (0, -1, 0), 3.)[0]; p = sau_(0, 1.45)
    G.them(hop((.03, .15, .46), .025, (0, 2.86, 1.16)), go); G.them(ong([(0, 2.80, 1.55), (0, 2.80, 2.06), (0, 2.58, 2.12)], .024), go)
    xn = s.M('den_xn', (1., .38, .03), 1.5); dh = s.M('den_hau', (.9, .03, .02), 2.)
    s.den_nho(sau_(.40, 1.56), .05, dh, sg=1); s.bien_so(float(sau_(.0, 1.72)[1]) + .03, 1.76, 'GHE–79', rong=.17, cao=.055, x=-.27)
    for x in (.12,): G.them(ong(cong([(x, -1.98, float(mep(-1.98)) - .02), (x, -1.98, float(mep(-1.98)) + .10), (x + .06, -1.98, float(mep(-1.98)) + .12)], 10), .022), dg, True)
    G.them(_vong((0, -1.98, float(mep(-1.98)) + .03), .17, .028, 'z'), s.M('thung')); G.them(_vong((0, -1.98, float(mep(-1.98)) + .075), .165, .028, 'z'), s.M('thung'))
    s.cho_ngoi('lai', (0, -.78, 1.40), .98, (1.60, -.55), (1.05, -.60, 1.52), ('vanh', *VL, .17, 28, 1.8), truot=(-.13, .05), ke=.15, mat=2.0, truoc=-1.46)
    s.cho_ngoi('sau', (0, .04, 1.32), .98, (1.60, .10), (1.05, .10, 1.50), ke=.15, truoc=-.58); s.cho_ngoi('sau_2', (0, .86, 1.32), .98, (1.60, .90), (1.0, .85, 1.50), ke=.15, truoc=.24)
    s.cho_['lai']['dich'] = .20
    s.ghe((0, .55, 1.325), .50)
    _song(s, f0)
    yy = np.linspace(-1.2, 1.9, 15); s.dinh_tan(s.hong_(yy, mep(yy) - .57, .002), .014, 'dong')
    s.vo(DO, .0265, 30000)
    _them_vao(s, s.than, 'location', 2, f'-{ha_}*(1-w)+.022*w*sin(q*1.3)', w='song', q='quang_duong'); _them_vao(s, s.than, 'rotation_euler', 0, '+.022*w*sin(q*.9+1)', w='song', q='quang_duong'); _them_vao(s, s.than, 'rotation_euler', 1, '+.018*w*sin(q*.6)', w='song', q='quang_duong')
    return s

def _song(s, vo):
    """Con sóng riêng của thuyền: khối nước ôm đáy, hai vai sóng uốn cao ở mũi, bọt trắng. Nút song thu phóng cả khối."""
    e = s.rong('SONG', s.goc)
    for i in range(3): s.dk(e, 'scale', '.02+.98*w', i, w='song')
    s.dk(e, 'location', '.34*(1-w)*(1-w)*(1-w)', 2, w='song')
    G_ = lambda a, r: np.exp(-(a / r) ** 2)
    def cao(x, y):
        ax = np.abs(x)
        return .70 + .54 * G_(ax - 1.10, .30) * G_(y + 2.02, .62) + .16 * G_(ax - 1.10, .34) * G_(y + .55, .48) + .17 * G_(ax - 1.06, .36) * G_(y - 1.0, .5) + .10 * G_(ax - .7, .5) * G_(y - 2.4, .5) - .30 * G_(x, .62) * G_(y + 2.95, .62) - .30 * G_(x, .5) * G_(y - 3.1, .4)
    nen = da_giac([(-.80, -3.02), (-1.20, -2.55), (-1.22, -1.0), (-1.20, 1.2), (-1.10, 2.5), (-.66, 3.08), (.66, 3.08), (1.10, 2.5), (1.20, 1.2), (1.22, -1.0), (1.20, -2.55), (.80, -3.02)], [.3, .5, .6, .6, .6, .3, .3, .6, .6, .6, .5, .3])
    def f(x, y, z):
        xe = x / (1 + .11 * np.clip((z - .45) / .5, 0, 1.3) * G_(y + 2.0, .75))         # vai sóng ngả ra ngoài
        loe = .06 * np.sin(y * 5.2 + 1.2) * np.clip(1 - z / .5, 0, 1) - .05 * np.clip(1 - z / .22, 0, 1)
        return smax(smax(nen(xe, y) + loe, (z - cao(xe, y)) * .85, .24), .03 - z, .03)
    gon = lambda x, y: .030 * np.sin(x * 9 + y * 7) + .022 * np.sin(y * 15 - x * 4)
    TR = (.94, .97, .98)
    lop = [dict(f=lambda x, y, z: .36 - z + .05 * np.sin(y * 4.3 + 1) + .02 * np.sin(y * 11), mau=(.05, .50, .80), nham=.12),
           dict(f=lambda x, y, z: cao(x, y) - .13 - z + .035 * np.sin(y * 6 + 2), mau=(.22, .74, .90), nham=.12),
           dict(f=lambda x, y, z: np.minimum(vo(x, y, np.maximum(z, .60)) - .085 - gon(x, y), np.maximum(.93 - z, cao(x, y) - .17 - z) + gon(x, y)), mau=TR, nham=.45, bong=.3),
           dict(f=lambda x, y, z: z - .085 - .8 * gon(x, y * .8), mau=TR, nham=.45, bong=.3)]
    o = s.khoi('SONG_GAM', f, (-1.42, -3.12, .02), (1.42, 3.16, 1.34), .032, e, son_xe(f'{s.ten}_SONNUOC', (.015, .30, .66), lop, nham=.10), lop, 16000, vong=2)
    # cụm bọt tròn ở đầu hai vai sóng, sau đuôi, dọc chân sóng
    b = s.M('bot', mau=(.96, .98, .99), nham=.5, phat_sang=.10); B = Gom(); rd = np.random.default_rng(5)
    def cum(x, y, z, r, n=5, tai=.55):
        for i in range(n): a = i * 2.4; k = r * (.95 - .10 * i); B.them(cau(k, (x + math.cos(a) * r * tai * (i > 0), y + math.sin(a) * r * 1.3 * (i > 0), max(z + .35 * r * math.sin(a * 1.7) * (i > 0), k * .6)), 11), b, True)
    cum(1.20, -2.15, 1.02, .105); cum(1.18, -1.80, .98, .085, 4); cum(1.12, -2.52, .70, .085, 4); cum(.92, -2.84, .28, .085, 4); cum(1.18, -1.1, .12, .085, 4); cum(1.17, .2, .12, .08, 4); cum(1.16, 1.5, .12, .09, 4)
    cum(.62, 2.95, .30, .15, 6); cum(.22, 3.00, .20, .14, 5); cum(.95, 2.62, .24, .12, 5); cum(.35, -2.98, .10, .07, 4)
    B.xong(f'{s.ten}_BOT_GAM', s.col, e)

XE = {'tau_hoa': (tau_hoa, 'Xình Xịch', 6.7, 'tàu hoả già vui tính, đúng giờ'), 'may_bay': (may_bay, 'Bồng Bềnh', 5.4, 'máy bay mơ mộng, thích ngắm mây'),
      'thuyen': (thuyen, 'Lướt Sóng', 6.4, 'thuyền gỗ gan dạ, kể chuyện biển')}
KIEU = {
    'tau_hoa': dict(vl=dict(mi='than', may='phu', son2='than', xilanh='than', mai='phu', nem='phu'), lop={0: 'ke'}, vien={}, mu=(-2.62, None, .30), noc=(-.86, 1.835, .30, .28), co=(.84, 3.12), tai=(.44, -2.55), bien=(.27, .075)),
    'may_bay': dict(vl=dict(mi='than', may='phu', son3='phu', canh_quat='ke', muc='ke'), lop={0: 'ke', 1: 'phu'}, vien={0: 'phu', 1: 'ke'}, mu=(-1.45, None, .32), noc=(1.72, 1.815, .19, .20), co=(.30, 1.70), tai=(.50, -1.30), bien=(.20, .052)),
    'thuyen': dict(vl=dict(mi='than', may='phu', vien_man='ke', buom='ke', co_duoi='phu'), lop={0: 'phu'}, vien={0: 'ke'}, mu=(-2.28, None, .30), noc=(-1.76, 1.665, .24, .20), co=(.62, 2.62), tai=(.50, -2.15), bien=(.24, .062))}
