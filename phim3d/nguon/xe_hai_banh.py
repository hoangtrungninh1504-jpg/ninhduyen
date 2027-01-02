"""Hai xe hai bánh biết nói: Bé Ga (xe tay ga) và Cút Kít (xe đạp có giỏ).

Mặt (mắt, miệng) gắn liền thân nên lúc nào cũng nhìn về trước; chỉ ghi đông, càng, vè và bánh trước quay theo nút lai.
Nút nghieng làm cả xe ngả quanh vệt bánh chạm đất như xe hai bánh thật (xe bốn bánh thì chỉ thân ngả).
Xe đạp: bàn đạp quay theo quang_duong, xem BAN_DAP và goc_dap().
"""
import bpy, math
import numpy as np
import xe_song as X
from xe_song import (Xe, A, pi, Gom, smin, smax, hop3, hop2, elip, tru_x, da_giac, bo_goc, tien, quet, ong, cong, hop, cau, bien, quay,
                     vuong_td, tron_td, nhieu_min, CROM, tia, ma_xe, luoi_vong)

# trục giữa (y, z), chiều dài đùi đĩa, nửa khoảng cách hai bàn đạp, tỉ số bánh / đùi đĩa, góc của đùi TRÁI lúc quang_duong = 0
BAN_DAP = dict(y=.04, z=.305, dai=.135, x=.150, ti_so=2.4, r=.31)
def goc_dap(quang_duong):
    """Góc quay (rad) của đùi đĩa. Bàn đạp TRÁI (x = +.15) ở (y - dai*cos g, z - dai*sin g); bàn đạp phải ngược lại."""
    return quang_duong / (BAN_DAP['r'] * BAN_DAP['ti_so'])


# ───────────────────────── Đồ chung của xe hai bánh ─────────────────────────
def _nga(s, e, z):
    """Cho vật e (con của gốc, tâm ở độ cao z trên mặt giữa xe) ngả theo nút nghieng quanh mặt đất."""
    k = s.he[2]; s.dk(e, 'rotation_euler', f'a*{k:.2f}', 1, a='nghieng'); s.dk(e, 'location', f'{z:.3f}*sin(a*{k:.2f})', 0, a='nghieng')

def _truoc_xe(s, t, y, r, nga):
    """Cụm trước: trục lái ngả 'nga' độ đi qua tâm bánh. Trả về (khung quay theo nút lai, hàm đổi toạ độ xe sang khung đó)."""
    ng = math.radians(90 - nga); e = s.rong(f'NGHIENG_{t}', s.goc, (0, y, r)); e.rotation_euler = (-ng, 0, 0); _nga(s, e, r)
    l = s.rong(f'LAI_{t}', e); s.dk(l, 'rotation_euler', f'a*{s.he[3]:.2f}', 2, a='lai')
    return l, ng, lambda g: ((np.asarray(g[0], float) - A(0, y, r)) @ quay(x=-ng), g[1])

def _sau_xe(s, t, y, r):
    l = s.rong(f'LAI_{t}', s.goc, (0, y, r)); _nga(s, l, r); return l

def _quay_banh(s, t, l, me, r, them=0.):
    q = s.rong(f'QUAY_{t}', l); s.dk(q, 'rotation_euler', f'a/{r}+{them:.4f}', 0, a='quang_duong')
    X.vat_the(f'{s.ten}_BANH_{t}', me, s.col, q); return q

def _vong_yz(c, r, n=48, x=0., a0=0., a1=2 * pi, kin=True):
    a = np.linspace(a0, a1, n, endpoint=not kin); return np.stack([0 * a + x, c[0] + np.cos(a) * r, c[1] + np.sin(a) * r], 1)

def _ve(s, G, y, z, r, a0, a1, rong, vl, sau=.032, day=.005, n=34):
    """Vè cong ôm bánh, tiết diện hình máng úp; góc đo từ +Y lên +Z (độ)."""
    a = np.radians(np.linspace(a0, a1, n)); u = np.linspace(-1, 1, 11)
    mang = np.r_[np.c_[u * rong, -sau * np.abs(u) ** 2.6], np.c_[u[::-1] * (rong - day), -sau * np.abs(u[::-1]) ** 2.6 - day]]
    k = .55 + .45 * np.sqrt(np.clip(np.minimum(np.linspace(0, 1, n), np.linspace(1, 0, n)) / .10, 0, 1))
    V = np.stack([np.stack([mang[:, 0] * k_, y + np.cos(a_) * (r + mang[:, 1]), z + np.sin(a_) * (r + mang[:, 1])], 1) for a_, k_ in zip(a, k)])
    v, f = luoi_vong(V, nap=(True, True)); G.them((v, [q[::-1] for q in f]), vl)

def _tam_yz(P, x0, x1, bo=0.):
    """Tấm dựng dọc xe: đa giác (y, z) kéo dày từ x0 tới x1, mép vát nhẹ."""
    P = np.asarray(P, float); td = np.c_[-P[:, 0], P[:, 1]]; c = td.mean(0); b = bo or 1e-4; co = c + (td - c) * (1 - b / np.linalg.norm(td - c, axis=1).mean())
    V = np.stack([np.c_[np.full(len(P), x), q] for x, q in ((x0, co), (x0 + b, td), (x1 - b, td), (x1, co))]); V[..., 1] *= -1
    v, f = luoi_vong(V, nap=(True, True)); t = (v[:len(P), 1:] - v[:len(P), 1:].mean(0)); dt = np.sum(t[:, 0] * np.roll(t[:, 1], -1) - np.roll(t[:, 0], -1) * t[:, 1])
    return v, f if dt > 0 else [q[::-1] for q in f]

def _khoi_phu(s, t, f, lo, hi, vx, vl, lop=(), dinh=None):
    o = s.khoi(t, f, lo, hi, vx, s.than, vl, lop, dinh); o.location = (0, 0, -s.tam); return o

def _ma_trong(s, sau, a0, mau, lui=.014, cao=.085):
    """Má trong: dải cong nằm trong lòng hàm hai bên, há miệng ra thì che kẽ hở giữa hàm và thân."""
    a = np.radians(np.linspace(a0, 125, 30)); c = A(0, s.yF + .18, 0); R = []
    for z, k in ((s.mz - cao, 0.), (s.mz + .02, 0.), (s.mz + .02, .010), (s.mz - cao, .010)):
        h = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); q = tia(s.f0, c + A(0, 0, max(z, s.mz - .05)) + h * .8, -h, .8); q[:, 2] = z; q = q - h * (lui + k); m = s.yF + sau; x_ = q[:, 1] > m; q[x_, 1] = m; R.append(q)
    v, f = luoi_vong(np.stack(R, 1), nap=(True, True)); s.g.them((v, f), s.M('matrong', mau=tuple(.55 * k for k in mau), nham=.4), True)

def _canh(s):
    """Thân cũng ngả quanh mặt đất (dịch ngang cho khớp với bánh)."""
    s.dk(s.than, 'location', f'{s.tam}*sin(a*{s.he[2]:.2f})', 0, a='nghieng')


# ═════════════════════════ 1. BÉ GA: xe tay ga ═════════════════════════
def xe_may(col):
    s = Xe('xe_may', col, nh=.35, chui_=.35, ngh=1., lai=.65); SON = (.90, .10, .24); KEM = (.97, .90, .76)
    s.lo, s.hi = (-.40, -.90, .24), (.40, 1.10, 1.18); r = .235; yt, ys, nga = -.76, .70, 66
    yem = da_giac([(-.56, .98), (-.43, 1.02), (-.335, .42), (-.30, .29), (-.42, .29), (-.455, .42)], [.05, .04, .08, .02, .05, .1])
    duoi = da_giac([(-.07, .29), (-.09, .50), (-.03, .71), (.50, .755), (.98, .80), (1.07, .74), (.96, .60), (.62, .44), (.36, .27), (.0, .25)], [.05, .15, .08, .2, .08, .07, .12, .2, .12, .05])
    def f0(x, y, z):
        ax = np.abs(x)
        d = hop3(x, y, z, (0, -.66, .865), (.315, .19, .265), .165)                        # đầu xe: nơi có mặt
        m = smax(yem(y, z), ax - .31 + .9 * np.maximum(z - .80, 0) ** 1.5 + .35 * np.maximum(.55 - z, 0), .05)     # yếm
        d = smin(d, m, .10)
        d = smin(d, hop3(x, y, z, (0, -.19, .295), (.215, .26, .042), .035), .05)            # sàn để chân
        t = smax(duoi(y, z), ax - .148 - .012 * np.sin(np.clip((y + .1) / 1.1, 0, 1) * pi) + .14 * np.maximum(y - .66, 0) ** 1.4 - .045 * np.clip((.66 - z) / .22, 0, 1), .06)      # thon ở yên cho người ngồi sau thả chân
        return smin(d, t, .06)
    def f1(x, y, z):
        d = f0(x, y, z); ax = np.abs(x)
        d = smax(d, -np.maximum(tru_x(y, z, ys, r, r + .055), ax - .095), .015)               # hốc bánh sau
        return smax(d, -np.maximum(tru_x(y, z, yt, r, r + .045), ax - .20), .02)              # chỗ bánh trước quay qua lại
    s.f0, s.f1 = f0, f1
    canh = da_giac([(.02, .63), (.10, .40), (.40, .42), (.74, .56), (1.02, .72), (.90, .735), (.45, .69)], [.08, .1, .15, .2, .04, .05, .2])
    s.lop = [dict(f=lambda x, y, z: np.where(y > -.02, canh(y, z), 9.), mau=KEM, nham=.2, vien=(.010, CROM, 1.)),
             dict(f=lambda x, y, z: np.maximum.reduce(np.broadcast_arrays(np.abs(x) - .245 + .20 * np.maximum(.5 - z, 0) + .5 * np.maximum(z - .88, 0), (-.505 + .20 * (1. - z)) - y, y + .115, .30 - z, z - .965)),
                  mau=(.16, .15, .17), nham=.55, bong=.1, vien=(.008, CROM, 1.))]          # mặt trong yếm và sàn
    s.mieng(.725, .205, .088, sau=.19, ha=.085, ban_le=.55, bulge=.018, lip=.032, mau=ma_xe(SON), mau_moi=(.45, .03, .07), rang=(6, 5), khoang=.03, rong=.36,
            can=dict(rong=.20, cao=.016, day=.018, z=.612, vl=s.M('crom'), om=.06))
    _ma_trong(s, .235, 48, s.tuy.get('son', SON))
    s.can_P = s.can_P + A(0, .066, 0)        # biển số trước treo sát cản
    s.M('mi', mau=(.62, .07, .15), nham=.25, phu_bong=1); s.M('may', mau=KEM, nham=.25, phu_bong=1)
    s.gong = ('may', 'mong')
    s.mat(.200, .965, .130, mong=(.06, .42, .62), xoe=.12, mo=72, duoi=64, long_mi=True, ra=.05)
    G = s.g; cr, nh, son2, da = s.M('crom'), s.M('nhua'), s.M('son2', mau=SON, nham=.22, phu_bong=1), s.M('da', mau=(.34, .13, .07), nham=.45, phu_bong=.3)
    thep = s.M('thep')
    # bánh, càng, vè trước
    cu = s.tuy; s.tuy = cu or {'_': 1}; s.banh('T', 0., yt, r, .125, 'nan', True, KEM); s.banh('S', 0., ys, r, .135, 'nan', False, KEM); s.tuy = cu      # bỏ nắp vành để thấy màu mâm
    l, ng, doi = _truoc_xe(s, 'TRUOC', yt, r, nga); con = {o.name.split('.')[0]: o for o in s.goc.children_recursive}
    for t, cha in (('T', l), ('S', _sau_xe(s, 'SAU', ys, r))):        # lấy bánh ra khỏi khung mặc định, gắn vào khung biết ngả
        q = con[f'{s.ten}_QUAY_{t}']; q.parent = cha; bpy.data.objects.remove(con[f'{s.ten}_LAI_{t}'])
    T = Gom(); truc = lambda z: yt + (z - r) / math.tan(math.radians(nga))
    _ve(s, T, yt, r, r + .030, 8, 168, .088, son2, .034)
    T.them(quet([(0, yt - .245, r + .135), (0, yt - .262, r + .09)], vuong_td(.020, .008, .005), len_=(0, 1, 0), bo=.006), cr)
    for x in (.088,): T.them(ong(cong([(x, yt, r), (x, truc(.36) + .005, .36), (x * .95, truc(.50) + .01, .50), (x * .8, truc(.60), .60)], 16), .018), thep, True)
    T.them(tien([(.012, -.115), (.026, -.11), (.026, .11), (.012, .115)], 16), cr); n = len(T.v) - 1; T.v[n] = T.v[n] + A(0, yt, r)
    T.v = [doi((v, 0))[0] for v in T.v]; T.xong(f'{s.ten}_VETRUOC_GAM', s.col, l)
    # ghi đông quay cùng bánh
    H = s.tay_lai((0, truc(1.08), 1.08), nga, s.he[3]); yb = truc(1.12)
    H.them(ong([(0, truc(.94), .94), (0, yb, 1.12)], .030), nh)
    H.them(bien(hop((.125, .062, .040), .036), quay(x=-.42), (0, yb - .005, 1.125)), son2)
    H.them(bien(tien([(.040, 0), (.040, .010), (.034, .014), (.0001, .014)], 24, 'z'), quay(x=-.42 + .78), (0, yb + .030, 1.158)), cr)
    H.them(bien(tien([(.033, 0), (.0001, .002)], 24, 'z'), quay(x=-.42 + .78), (0, yb + .0345, 1.1695)), s.M('matso', mau=(.95, .95, .90), nham=.3))
    tay = A(.240, yb + .049, 1.145)
    H.them(ong(cong([(.06, yb, 1.13), (.14, yb + .002, 1.14), (.20, yb + .032, 1.145), (.345, yb + .095, 1.143)], 20), .0135), cr, True)
    H.them(ong([(.205, yb + .034, 1.145), (.33, yb + .0885, 1.143)], .0205), s.M('cao_su'), True); H.them(cau(.023, (.345, yb + .095, 1.143), 12), cr, True)
    H.them(ong(cong([(.175, yb - .012, 1.135), (.23, yb - .010, 1.128), (.315, yb + .030, 1.126)], 12), .0065), cr, True)
    H.them(ong(cong([(.165, yb + .008, 1.15), (.20, yb - .005, 1.25), (.265, yb - .01, 1.315)], 14), .0075), cr, True)        # gương
    for h, c, vl in (((.064, .020, .050), 0., son2), ((.054, .006, .041), .016, s.M('guong', mau=(.75, .82, .86), nham=.03, kim_loai=1))): H.them(bien(cau(h, n=22), quay(z=-.15), (.285 + c * .15, yb - .012 + c, 1.335)), vl, True)
    # yên đôi dài hai bậc
    yn = da_giac([(-.06, .715), (-.055, .765), (.02, .782), (.26, .782), (.36, .825), (.44, .835), (.80, .845), (.89, .83), (.89, .775), (.45, .72)], [.02, .05, .08, .10, .08, .1, .08, .05, .03, .2])
    fy = lambda x, y, z: smax(yn(y, z), np.abs(x) - .150 + .14 * np.maximum(.22 - y, 0) ** 1.1 + .20 * np.maximum(y - .68, 0) ** 1.3, .055)
    _khoi_phu(s, 'YEN', fy, (-.19, -.09, .69), (.19, .92, .87), .0095, da, dinh=7000)
    td = np.linspace(-1, 1, 15)
    for y in (.395, .55, .70): G.them(quet([tia(fy, A((u * .125, y, 1.0)), (0, 0, -1), .4)[0] + A(0, 0, .001) for u in td], tron_td(.004, 6), bo=.003), s.M('chi', mau=(.20, .07, .03), nham=.6))
    # tay dắt sau, đèn hậu, xi nhan, biển số, vè sau
    G.them(ong(cong([(.125, .66, .775), (.155, .76, .815), (.150, .93, .875), (.08, 1.03, .895), (0, 1.045, .897), (-.08, 1.03, .895), (-.150, .93, .875), (-.155, .76, .815), (-.125, .66, .775)], 40), .013), cr)
    dh, xn = s.M('den_hau', (.9, .03, .02), 2.), s.M('den_xn', (1., .38, .03), 1.5); sau_ = lambda x, z: tia(f0, A((x, 2, z)), (0, -1, 0), 2.)[0]
    G.them(quet(np.array([sau_(x, .735) + A(0, .002, 0) for x in np.linspace(-.075, .075, 13)]), tron_td(.014, 10, .027), bo=.012), dh)
    s.den_nho(sau_(.125, .725) + A(0, -.006, 0), .020, xn, sg=1)
    p = tia(f0, A((.285, -1.5, .56)), (0, 1, 0), 2.)[0]; s.den_nho(p + A(-.002, .006, 0), .022, xn)
    _ve(s, G, ys, r, r + .030, 6, 78, .080, nh, .025)
    yd = ys + math.cos(math.radians(24)) * (r + .03); G.them(ong(cong([(0, .93, .62), (0, .985, .52), (0, yd + .01, .36)], 12), .014), nh)
    s.bien_so(1.005, .475, 'GO 02', rong=.088, cao=.046)
    # máy, giảm xóc, pô, gác chân, chống đổ
    G.them(bien(hop((.045, .19, .072), .05), quay(x=.07), (.125, .56, .262)), thep); G.them(bien(tien([(.060, 0), (.060, .012), (.048, .018), (.0001, .018)], 28), None, (.168, .66, .250)), cr); G.them(hop((.10, .14, .07), .05, (0, .40, .285)), s.M('gam'))
    G.them(ong([(.115, .74, .27), (.135, .80, .58)], .011), cr); u = np.linspace(0, 1, 90); G.them(ong(np.stack([.117 + .016 * u + .020 * np.cos(u * 12 * pi), .753 + .038 * u + .020 * np.sin(u * 12 * pi), .33 + .19 * u], 1), .0062, n=6), s.M('loxo', mau=(.95, .72, .12), nham=.3, phu_bong=.8))
    G.them(quet(cong([(-.135, .47, .265), (-.150, .64, .285), (-.155, .96, .345)], 18), tron_td(.043, 16), bo=.02), cr); G.them(bien(tien([(.026, 0), (.026, .012), (.018, .012), (.016, -.01), (.0001, -.01)], 16, 'y'), quay(x=.18), (-.155, .978, .349)), s.M('gam')); G.them(ong(cong([(-.06, .36, .27), (-.11, .40, .255), (-.135, .48, .266)], 10), .018), thep)
    G.them(quet(cong([(-.198, .60, .295), (-.200, .74, .315), (-.200, .86, .335)], 8), vuong_td(.006, .024, .005), bo=.006), nh)
    G.them(ong([(.15, .335, .425), (.345, .325, .425)], .013), nh, True); G.them(cau(.016, (.348, .325, .425), 10), cr, True)
    # viền sàn, gân cao su, móc treo đồ
    for x in (.05, .115): G.them(quet([(x, -.31, .339), (x, -.08, .339)], vuong_td(.012, .006, .004), bo=.006), s.M('cao_su'), True)
    G.them(ong(cong([(0, -.425, .80), (0, -.385, .80), (0, -.372, .775), (0, -.385, .752)], 10), .007), cr)
    s.cho_ngoi('lai', (0, .10, .782), .34, (.72, .05), tay=('can', *map(float, tay), (0, float(truc(1.08)), 1.08), nga, s.he[3]), chan=(.115, -.20, .345), truot=(-.13, .14), truoc=-.38)
    s.cho_ngoi('sau', (0, .58, .842), .44, (.72, .58), chan=(.29, .36, .44), yen=.14, truot=(-.04, .14))
    s.ghe((0, .62, .842), .34)
    _canh(s); s.vo(SON, .0125, 42000); return s


# ═════════════════════════ 2. CÚT KÍT: xe đạp có giỏ ═════════════════════════
def _banh_manh(s, r, w=.040):
    """Bánh xe đạp: lốp mảnh, vành, hai lớp nan, moay ơ. Xe tự tạo chọn được kiểu mâm khác."""
    G = Gom(); t = np.linspace(0, 2 * pi, 64, endpoint=False); k = s.tuy.get('banh'); h = w / 2; rv = r - w * 1.05
    V = np.stack([np.stack([h * np.cos(b) + 0 * t, (r - h + h * np.sin(b)) * np.cos(t), (r - h + h * np.sin(b)) * np.sin(t)], 1) for b in np.linspace(0, 2 * pi, 12, endpoint=False)])
    v, f = luoi_vong(V, True); G.them((v, f), s.M('cao_su'))
    v, f = luoi_vong(np.stack([np.stack([0 * t + a, b * np.cos(t), b * np.sin(t)], 1) for a, b in ((-.017, rv + .012), (-.019, rv), (-.010, rv - .012), (.010, rv - .012), (.019, rv), (.017, rv + .012))]), True); G.them((v, f), s.M('mam', mau=(.97, .92, .80), nham=.25, phu_bong=.8))
    G.them(tien([(.010, -.052), (.028, -.050), (.028, -.040), (.016, -.036), (.016, .036), (.028, .040), (.028, .050), (.010, .052)], 20), s.M('crom')); sm, cr = s.M('mam'), s.M('crom')
    if k in ('chup', 'lo', 'hoa'):
        for sg in (1, -1):
            d = tien([(rv - .010, .004), (rv * .6, .010), (.03, .034)], 48); d = (d[0], [q for q in d[1] if len(q) < 5]); G.them(d if sg > 0 else X.guong_x(d), sm)
            for i in range({'chup': 0, 'lo': 8, 'hoa': 5}[k]):
                q = i * 2 * pi / (8 if k == 'lo' else 5); e = .62 if k == 'lo' else .55; g = bien(cau((.007, rv * .11, rv * .11) if k == 'lo' else (.010, rv * .30, rv * .20), n=16), quay(x=q), (.011, rv * e * math.cos(q), rv * e * math.sin(q)))
                G.them(g if sg > 0 else X.guong_x(g), s.M('gam') if k == 'lo' else s.M('nhuy', mau=(.95, .6, .08), nham=.25, phu_bong=1))
    elif k == 'nan':
        for i in range(7):
            q = i * 2 * pi / 7; G.them(quet([(0, rv * u * math.cos(q + .6 * u), rv * u * math.sin(q + .6 * u)) for u in np.linspace(.08, .97, 8)], vuong_td(.014, .008, .005), len_=(1, 0, 0)), sm)
    else:
        for i in range(28):
            sg = 1 if i % 2 else -1; q = i * 2 * pi / 28; q0 = q + (.9 if i % 4 < 2 else -.9)
            G.them(quet([(sg * .042, .024 * math.cos(q0), .024 * math.sin(q0)), (sg * .003, (rv - .008) * math.cos(q), (rv - .008) * math.sin(q))], tron_td(.0022, 5)), cr)
    q = 1.1; G.them(quet([(0, (rv - .005) * math.cos(q), (rv - .005) * math.sin(q)), (0, (rv - .045) * math.cos(q), (rv - .045) * math.sin(q))], tron_td(.004, 6)), s.M('nhua'))      # van
    o = G.xong(f'{s.ten}_LOPMANH', s.col, None); me = o.data; bpy.data.objects.remove(o); return me

def xe_dap(col):
    s = Xe('xe_dap', col, nh=.10, chui_=.20, ngh=1., lai=.65); XANH = (.03, .38, .84); MAY = (.90, .62, .27); NAU = (.38, .17, .07); KEM = (.97, .92, .80)
    s.lo, s.hi = (-.34, -.90, .70), (.34, -.40, 1.14); r = BAN_DAP['r']; yt, ys, nga = -.60, .56, 68; truc = lambda z: yt + (z - r) / math.tan(math.radians(nga))
    yg, zd, zt = -.665, .735, 1.065        # giỏ: tâm, đáy, miệng giỏ
    def gio_(x, y, z, lui=0.):
        k = np.clip((z - zd) / (zt - zd), 0, 1.2); return hop2(x, y, 0, yg, .222 + .040 * k - lui, .168 + .022 * k - lui, .095 - lui * .5)
    def f0(x, y, z): return smax(gio_(x, y, z), np.abs(z - (zd + zt) / 2) - (zt - zd) / 2, .05)
    dan = lambda x, y, z: np.sin(np.arctan2(x, -(y - yg)) * 18) * np.sin((z - zd) * pi / .0415)      # mắt đan
    def f1(x, y, z):
        d = f0(x, y, z) + .0045 * dan(x, y, z) * np.clip((z - zd) / .05, 0, 1)
        return smax(d, -np.maximum(gio_(x, y, z, .022), .985 - z), .010)                             # lòng giỏ hở miệng
    s.f0, s.f1 = f0, f1
    may = s.tuy.get('lop', {}).get(0, MAY)
    s.lop = [dict(f=lambda x, y, z: 0 * (x + y + z) - 1., mau=MAY, nham=.5, bong=.15), dict(f=lambda x, y, z: dan(x, y, z) * .02, mau=tuple(.74 * v for v in may), nham=.55, bong=.1)]
    s.mieng(.845, .180, .073, sau=.17, ha=.070, ban_le=.42, bulge=.016, lip=.030, mau=tuple(.66 * v for v in MAY), mau_moi=(.55, .10, .07), rang=(6, 5), khoang=.02, rong=.31,
            can=dict(rong=.155, cao=.010, day=.012, z=.752, vl=s.M('crom'), om=.05))
    _ma_trong(s, .205, 52, may)
    s.can_P = s.can_P + A(0, .066, 0)
    s.M('mi', mau=(.05, .33, .66), nham=.25, phu_bong=1); s.M('may', mau=XANH, nham=.25, phu_bong=1)
    s.gong = (s.M('ke', mau=KEM, nham=.3, phu_bong=.8), 'kep')
    s.mat(.172, 1.045, .118, mong=(.30, .55, .08), xoe=.10, mo=74, duoi=64, ra=.05)
    G = s.g; cr, kh, nau = s.M('crom'), s.M('khung', mau=XANH, nham=.2, phu_bong=1), s.M('da', mau=NAU, nham=.5, phu_bong=.3); kem = s.M('ke', mau=KEM, nham=.3, phu_bong=.8)
    # vành miệng giỏ và đáy giỏ bện to
    def vong(z, lui, day, vl):
        t = np.linspace(0, 2 * pi, 72, endpoint=False); k = (z - zd) / (zt - zd); P = bo_goc([(a * (.222 + .040 * k - lui), yg + b * (.168 + .022 * k - lui)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .125)
        G.them(quet(np.c_[P, np.full(len(P), z)], tron_td(day, 10), kin=True), vl)
    vien = s.M('vien', mau=NAU, nham=.5); vong(zt - .004, .011, .017, vien)
    # rau, hoa trong giỏ
    la = s.M('la', mau=(.16, .50, .10), nham=.6); rng = np.random.default_rng(3)
    G.them(hop((.215, .145, .02), .015, (0, yg, .985)), la)
    for i in range(16):
        x, y = rng.uniform(-.17, .17), yg + rng.uniform(-.06, .11); G.them(bien(cau((.045, .045, .022), n=12), quay(rng.uniform(-.6, .6), rng.uniform(-.6, .6)), (x, y, 1.02 + rng.uniform(-.005, .025))), la)
    for x, y, z, m in ((-.115, -.60, 1.115, (.95, .30, .45)), (.0, -.64, 1.135, (.98, .80, .15)), (.12, -.60, 1.11, (.96, .95, .92)), (-.045, -.54, 1.10, (.96, .95, .92)), (.065, -.545, 1.105, (.95, .30, .45))) if s.tuy.get('rau', True) else ():      # đội mũ thì cất hoa
        c = A(x, y, z); R = quay(x=.35 * (1 if y > -.6 else -1), y=x * 3); hm = s.M(f'hoa{m[1]:.2f}', mau=m, nham=.5); G.them(ong([c - A(x * .2, 0, .11), c], .005), la)
        for i in range(6): q = i * pi / 3; G.them(bien(cau((.026, .016, .007), (.027, 0, .002), 12), R @ quay(z=q), c), hm)
        G.them(bien(cau((.015, .015, .011), n=12), R, c + R[:, 2] * .005), s.M('nhuy2', mau=(.95, .55, .06), nham=.4))
    # bánh, càng trước, vè trước
    me = _banh_manh(s, r); l, ng, doi = _truoc_xe(s, 'TRUOC', yt, r, nga); _quay_banh(s, 'T', l, me, r, ng); _quay_banh(s, 'S', _sau_xe(s, 'SAU', ys, r), me, r)
    T = Gom(); _ve(s, T, yt, r, r + .020, 20, 150, .036, kh, .020, .004)
    T.them(ong(cong([(.060, yt, r), (.060, truc(.45) + .012, .45), (.052, truc(.60) + .010, .60), (.030, truc(.675), .675), (0, truc(.685), .685)], 24), .012), kh, True); T.them(ong([(0, truc(.66), .66), (0, truc(.76), .76)], .017), cr)
    T.them(tien([(.006, -.078), (.013, -.076), (.013, .076), (.006, .078)], 12), cr); T.v[-1] = T.v[-1] + A(0, yt, r)
    for a in (30,): T.them(ong([(.062, yt, r), (.034, yt + math.cos(math.radians(a)) * (r + .012), r + math.sin(math.radians(a)) * (r + .012))], .0035), cr, True)
    T.v = [doi((v, 0))[0] for v in T.v]; T.xong(f'{s.ten}_VETRUOC_GAM', s.col, l)
    # khung ống cong, xích đu
    B = BAN_DAP; by, bz = B['y'], B['z']; dau, chan_ = A(0, truc(.94), .94), A(0, truc(.72), .72); yen_c = A(0, .205, .655)
    G.them(ong([chan_, dau], .026), kh); [G.them(ong([p - (dau - chan_) * .03, p + (dau - chan_) * .03], .030), cr) for p in (dau, chan_)]
    G.them(ong(cong([dau - (dau - chan_) * .55, (0, -.24, .56), (0, -.10, .37), (0, by, bz)], 30), .024), kh)                     # ống cong thấp, dễ bước qua
    G.them(ong(cong([dau - (dau - chan_) * .22, (0, -.17, .66), (0, .0, .50), (0, by + .065, .455)], 30), .017), kh)
    G.them(ong([(0, by, bz), yen_c], .022), kh); G.them(ong([yen_c, A(0, .223, .715)], .015), cr)
    G.them(ong([(.052, ys, r), (.030, by + .10, bz + .005), (.012, by, bz)], .011), kh, True); G.them(ong(cong([(.052, ys, r), (.050, .42, .50), (.034, .27, .62), (.012, .200, .640)], 20), .010), kh, True)
    G.them(tien([(.030, -.045), (.032, -.04), (.032, .04), (.030, .045)], 20), cr); G.v[-1] = G.v[-1] + A(0, by, bz); G.them(tien([(.006, -.076), (.013, -.074), (.013, .074), (.006, .076)], 12), cr); G.v[-1] = G.v[-1] + A(0, ys, r)
    # giá đỡ giỏ bắt vào cổ xe
    G.them(ong(cong([(0, truc(.78), .78), (0, -.47, .755), (0, -.55, .735)], 10), .011), cr); G.them(ong(cong([(.0, truc(.90), .90), (.05, -.42, .90), (.09, -.475, .90)], 12), .008), cr, True); G.them(hop((.16, .12, .007), .006, (0, yg + .03, .730)), vien)
    # yên lò xo
    ym = da_giac([(-.17, 0), (-.16, -.045), (-.02, -.075), (.07, -.118), (.13, -.105), (.145, 0), (.13, .105), (.07, .118), (-.02, .075), (-.16, .045)], .05); zy = .742
    fyen = lambda x, y, z: smax(ym(y - .235, x), np.abs(z - .722 - .10 * np.maximum(y - .30, 0)) - .026 + .6 * x * x, .025)
    _khoi_phu(s, 'YEN', fyen, (-.13, .05, .68), (.13, .40, .77), .007, nau, dinh=3000)
    for x in (.060,): G.them(quet([(x + .016 * math.cos(u), .315 + .016 * math.sin(u), .655 + .045 * u / (8 * pi)) for u in np.linspace(0, 8 * pi, 50)], tron_td(.004, 5)), cr, True)
    G.them(ong([(.062, .315, .652), (.0, .215, .668)], .007), cr, True)
    # vè sau, gác-ba-ga, đệm ngồi sau, phản quang
    _ve(s, G, ys, r, r + .020, 2, 150, .036, kh, .020, .004)
    for a in (12, 50): G.them(ong([(.055, ys, r), (.034, ys + math.cos(math.radians(a)) * (r + .012), r + math.sin(math.radians(a)) * (r + .012))], .0035), cr, True)
    zr = .680; P = bo_goc([(-.085, .36), (.085, .36), (.085, .88), (-.085, .88)], .05); G.them(ong(np.c_[P, np.full(len(P), zr)], .0085, True), cr)
    for x in (0, .042): G.them(ong([(x, .365, zr), (x, .875, zr)], .0055), cr, x > 0)
    G.them(ong([(.058, ys, r), (.085, .47, zr)], .007), cr, True); G.them(ong([(.058, ys, r), (.085, .80, zr)], .007), cr, True); G.them(ong([(.018, .222, .625), (.060, .365, zr)], .007), cr, True)
    fd = lambda x, y, z: hop3(x, y, z, (0, .635, zr + .034), (.105, .215, .030), .028); _khoi_phu(s, 'DEM', fd, (-.12, .40, .66), (.12, .87, .76), .009, s.M('dem', mau=(.90, .30, .16), nham=.6), dinh=2500)
    G.them(tien([(.024, 0), (.024, .010), (.018, .016), (.0001, .018)], 20, 'y'), s.M('den_hau', (.9, .03, .02), 2.)); G.v[-1] = G.v[-1] + A(0, .889, zr); G.them(ong([(.066, ys, r - .002), (.175, ys, r - .002)], .012), s.M('nhua'), True)        # gác chân người ngồi sau
    # hộp xích hai bên (bên trái có tên)
    yx = np.linspace(-pi / 2, pi / 2, 14); hx = np.r_[np.c_[by - .078 * np.cos(yx), bz + .078 * np.sin(yx)], np.c_[ys + .048 * np.cos(yx[::-1]), r + .048 * np.sin(yx[::-1])]]
    G.them(_tam_yz(hx, .070, .088, .005), kem); G.them(bien(tien([(.045, 0), (.042, .006), (.0001, .008)], 24), None, (.087, by, bz)), cr); s.chu('TEN', 'SQUEAKY', .052, (.0885, .285, bz + .005), (pi / 2, 0, pi / 2), s.M('chu', mau=XANH, nham=.4), day=.0015)
    # ghi đông, tay nắm, chuông, tua
    H = s.tay_lai((0, truc(1.0), 1.0), nga, s.he[3]); yb = truc(1.03); tay = A(.245, yb + .072, 1.0745)
    H.them(ong([(0, truc(.90), .90), (0, yb, 1.03)], .015), cr); H.them(cau(.024, (0, yb, 1.03), 14), cr)
    H.them(ong(cong([(0, yb, 1.03), (.07, yb - .012, 1.035), (.15, yb - .005, 1.066), (.205, yb + .040, 1.078), (.325, yb + .135, 1.066)], 36), .0115), cr, True)
    H.them(ong([(.212, yb + .046, 1.0775), (.325, yb + .135, 1.066)], .0185), nau, True); H.them(cau(.021, (.330, yb + .139, 1.0655), 12), kem, True)
    H.them(ong(cong([(.178, yb + .0, 1.065), (.235, yb + .025, 1.055), (.30, yb + .080, 1.046)], 10), .005), cr, True)
    for i, m in enumerate(((.95, .30, .45), (.98, .80, .15), (.06, .42, .80))):
        vt = s.M(f'tua{i}', mau=m, nham=.5); q = (i - 1) * .5; e = A(.335, yb + .143, 1.065); H.them(quet(cong([e, e + A(.030 + .01 * i, .024, -.015), e + A(.040 + .018 * i, .034 + .02 * q, -.060), e + A(.040 + .020 * i, .036 + .03 * q, -.115)], 10), vuong_td(.005, .0025, .002)), vt, True)
    c = A(-.125, yb + .004, 1.082); H.them(bien(cau((.031, .031, .026), n=24, duoi=0, tren=pi / 2), None, c), s.M('dong')); H.them(tien([(.032, -.004), (.032, .0), (.0001, 0)], 24, 'z'), cr); H.v[-1] = H.v[-1] + c; H.them(ong([c - A(0, 0, .03), c], .009), cr); H.them(cau(.006, c + A(0, 0, .027), 10), cr); H.them(ong([c + A(0, .03, -.002), c + A(.02, .052, .006)], .004), cr)
    s.cho_ngoi('lai', (0, .245, zy + .006), .17, (.62, .22), tay=('can', *map(float, tay), (0, float(truc(1.0)), 1.0), nga, s.he[3]), chan=(B['x'], by + .08, bz + .012), yen=.09, truot=(-.15, .10))
    s.cho_ngoi('sau', (0, .64, zr + .064), .32, (.62, .66), chan=(.13, ys + .05, r + .012), yen=.10, truot=(-.02, .12))
    s.ghe((0, .68, zr + .064), .29)
    _canh(s); s.vo(XANH, .0085, 200000)      # giỏ đan: giữ đủ điểm cho ô đan vuông vức
    # đùi đĩa và bàn đạp quay theo quãng đường
    k = B['r'] * B['ti_so']; q = s.rong('DUIDIA', s.than, (0, by, bz - s.tam)); s.dk(q, 'rotation_euler', f'a/{k:.4f}', 0, a='quang_duong'); D = Gom()
    for sg in (1, -1):
        D.them(quet([(sg * .098, 0, 0), (sg * .100, -sg * B['dai'], 0)], vuong_td(.006, .012, .005), bo=.008), cr); D.them(ong([(sg * .100, -sg * B['dai'], 0), (sg * .118, -sg * B['dai'], 0)], .008), cr)
    D.them(tien([(.012, -.102), (.014, -.10), (.014, .10), (.012, .102)], 14), cr); D.xong(f'{s.ten}_DUIDIA_LUOI', s.col, q)
    for sg, t in ((1, 'T'), (-1, 'P')):
        e = s.rong(f'BANDAP_{t}', q, (sg * B['x'], -sg * B['dai'], 0)); s.dk(e, 'rotation_euler', f'-a/{k:.4f}', 0, a='quang_duong'); D = Gom()
        D.them(hop((.036, .030, .009), .007), s.M('nhua')); [D.them(hop((.034, .005, .013), .004, (0, y_, 0)), s.M('cao_su')) for y_ in (-.022, 0, .022)]; D.them(hop((.006, .031, .005), .003, (sg * .035, 0, 0)), s.M('den_hau')); D.xong(f'{s.ten}_BANDAP_{t}_LUOI', s.col, e)
    return s


KIEU = {
    'xe_may': dict(vl=dict(mi='than', may='phu', son2='than', da='ke'), lop={0: 'phu'}, vien={}, mu=(-.69, None, .15), noc=(.60, .842, .15, .22), co=(.12, .93), tai=(.17, -.56), bien=(.105, .034)),
    'xe_dap': dict(vl=dict(mi='than', may='than', khung='than', da='ke', dem='ke', vien='ke', chu='than'), lop={0: 'phu'}, vien={}, mu=(-.60, 1.10, .17), noc=(.64, .745, .14, .20), co=(.16, -.50), tai=(.20, -.52), bien=(.095, .030))}
XE = {'xe_may': (xe_may, 'Bé Ga', 2.1, 'xe tay ga nhanh nhảu, hay tíu tít'), 'xe_dap': (xe_dap, 'Cút Kít', 1.85, 'xe đạp hiền lành, thích đi dạo')}
