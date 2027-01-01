"""Con vật biển: cua (và ốc mượn hồn), rùa biển, hải cẩu, sao biển; thân tôm, mực, sứa, cá ngựa cho loại 'ca'.

con_vat.py nạp tệp này ở cuối và nối vào KHUNG. Mỗi khung nhận (B, g, D) như các khung trong con_vat.py: thêm khối, khớp, xương vào B rồi trả về đầu.
Đơn vị lúc nặn chừng nửa mét, B.S phóng theo cỡ đã chọn."""
import numpy as np
from math import pi, sin, cos, sqrt, radians as rad
from scipy.spatial import cKDTree
import con_vat as C
from thu import A, ell, cap, smin, doi, buoc, ong, nhom
from tu_tao_nv import mau as ma_mau, cau, cham, he, bien
smax = C.smax
# trường mà các loại ở đây không đưa ra cho người dùng chỉnh
CHUNG = dict(tai='khong', tai_to=1., mau_tai='#c98a6b', sung='khong', sung_to=1., mau_sung='#efe0bd', rau='khong', bom='khong', mau_mao='#7a3f1d', long=0, ria=False, nga=0, mu='khong', kinh='khong', mui='khong', mau_mui='#2b1a16', may='khong', mat_kieu='thuong', rang='khong',
             mau_phu_kien='#e23b3b', mau_phu_kien2='#ffd23f')


# ───────────────────────── đồ dùng chung ─────────────────────────
def det(p, a, b, ra, rb, day):
    """Viên thuốc ép dẹt theo chiều đứng: mái chèo, càng. day: dày bằng mấy phần bề ngang."""
    K = A((1, 1, 1/day)); return cap(p*K, A(a, float)*K, A(b, float)*K, ra, rb)*(.5+.5*day)


def san(f, k=.005): return lambda p: smax(k, f(p), -p[:, 2]+.001)


def muot_duong(P, n, lan=3):
    """Đường gấp khúc -> n điểm cong đều."""
    P = A(P, float); t = np.linspace(0, len(P)-1, n); Q = np.stack([np.interp(t, range(len(P)), P[:, i]) for i in range(P.shape[1])], 1)
    for _ in range(lan): Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4
    return Q


def ong_cong(Q, R, k=.006): return lambda p: smin(k, *[cap(p, a, b, x, y) for a, b, x, y in zip(Q, Q[1:], R, R[1:])])


def mat_cuong(d, c, goc, r0=.17):
    """Đưa mắt lên đầu hai cuống. c: tâm mắt, goc: chân cuống (đơn vị của đầu, bên trái)."""
    S = d.s; r = S.mat['r']; S.khoi.pop(); x, y, z = c; u = A((x, y+r*.30, z-r*.12)); S.khoi.append(lambda p: ell(p, u, (r*1.20, r*1.12, r*1.16))); S.nho.append(lambda p: cap(p, goc, (x, y+r*.45, z-r*.55), r0*1.35, r0))
    S.mat['c'] = (x, y, z); d.tam = A((x, y, z)); S.cao.append((x+r*1.5, 0, z+r*1.6)); noi_khung(S)
    if S.g['hoa_van'] == 'dom': S._dom()


def noi_khung(S): S.hop = (-max([1.62]+[x for x, _, _ in S.cao])-.13, S.hop[0][1], S.hop[0][2]), (max([1.62]+[x for x, _, _ in S.cao])+.13, S.hop[1][1], max([4.]+[z for _, _, z in S.cao])+.12)


def _hai_ben(B, ten, a, b, r):
    """Xương chia trọng số ở cả hai sườn cho cùng một khớp giữa."""
    for sg in (-1, 1): B.moc(ten, A(a)*(sg, 1, 1), A(b)*(sg, 1, 1), r)


# ───────────────────────── cua ─────────────────────────
def cua(B, g, D):
    """Cua: mai bẹt ngang, hai càng là hai tay (vai, khuyu, co_tay, ban_tay; ngón cái là nửa càng há ra ngậm vào), sáu hoặc tám chân, mắt trên cuống."""
    g.update(mat_kieu='loi', may='khong'); ro, ct, lt = g['than_beo'], g['cang_to'], g['chan_to']; zb = .125+.105*g['chan_dai']; w = .285*ro; k = .172*g['dau_to']; oc = g['mai'] == 'oc'; F = {}; n = {'sau': 3, 'tam': 4}[g['so_chan']]
    c = A((0, -.070, zb+.040)); zm = 2.46+g['cuong_mat']*.62+1.02; S = B.S = g['cao']/(c[2]+(zm+.33*g['mat_to']-2.46)*k)
    B.noi('hong', None, (0, .05, zb)); B.noi('lung', 'hong', (0, .03, zb+.015)); B.noi('nguc', 'lung', (0, .0, zb+.025)); B.noi('co', 'nguc', (0, -.03, zb+.03)); B.noi('dau', 'co', (0, -.05, zb+.035))
    day = .185 if not oc else .15
    F['than'] = lambda p: smin(.035, ell(p, (0, .050, zb+.004), (w, day, .088)), ell(p, (0, .035, zb+.036), (w*.84, day*.90, .098)), cap(p, (w*.80, -.02, zb+.020), (w*.94, -.045, zb+.030), .045, .018))
    # càng: nửa dưới liền bàn tay, nửa trên là ngón cái quay quanh bản lề, dựng sẵn ở thế há
    v = A((w*.80, -.085, zb+.025)); kh = v+A((.105, -.012, .0))*g['tay_dai']; cm = kh+A((.095, .004, 0))*g['tay_dai']; q = .235*ct; ban = cm+A((.10*q, 0, 0)); bl = cm+A((.52*q, 0, 0)); ra = .030*(.6+.4*ct)
    B.hai('vai', 'nguc', v); B.hai('khuyu', 'vai', kh); B.hai('co_tay', 'khuyu', cm); B.hai('ban_tay', 'co_tay', ban); B.hai('ngon_cai_1', 'ban_tay', bl); E = lambda x, z: cm+A((x*q, 0, z*q))
    duoi = [E(.52, -.16), E(.90, -.25), E(1.18, -.19), E(1.42, .02)]; tren = [E(.50, .14), E(.74, .40), E(1.02, .50), E(1.32, .34)]; rd, rt = A((.27, .215, .145, .020))*q, A((.19, .200, .140, .020))*q; K = A((1, 1.45, 1)); KL = 1/1.25
    F['canh_tay'] = lambda p: smin(.012, cap(p, v-A((.04, 0, 0)), kh, ra*1.15, ra*.95), ell(p, kh+A((.006, 0, 0)), (ra*1.25, ra*1.15, ra*1.2)), cap(p, kh, cm+A((.02*q, 0, 0)), ra, ra*.80))
    cang_d = lambda p: smin(.02*ct, ell(p*K, E(.38, 0)*K, (.44*q, .36*q, .37*q)), *[cap(p*K, a*K, b*K, x, y) for a, b, x, y in zip(duoi, duoi[1:], rd, rd[1:])])*KL
    cang_t = lambda p: smin(.02*ct, *[cap(p*K, a*K, b*K, x, y) for a, b, x, y in zip(tren, tren[1:], rt, rt[1:])])*KL
    F['cang'] = lambda p: smin(.006, cang_d(p), cang_t(p)); B.tam.append((E(.7, .08), .85*q, 1.35))
    B.moc('vai', v, kh, ra, True); B.moc('khuyu', kh, cm, ra, True); B.moc('co_tay', cm, ban, ra, True); B.moc('ban_tay', ban, E(.5, -.06), .30*q, True)
    for a, b in zip(duoi, duoi[1:]): B.moc('ban_tay', a, b, .10*q, True)
    for a, b in zip(tren, tren[1:]): B.moc('ngon_cai_1', a, b, .13*q, True)
    # chân: hàng giữa là chân chính, các hàng khác bước theo nó, hàng kề nhau so le
    r1, r2, r3 = .030*lt, .025*lt, .0145*max(lt, 1.); hang = []; B.chan_phu = []; ys = np.linspace(-.045, .165, n)*(1 if not oc else .55); yf = np.linspace(-.13, .31, n)*(1 if not oc else .62)
    for i in range(n):
        x = w*(.80-.10*abs(i-(n-1)/2)/n); a = A((x, ys[i], zb-.030)); xe = (.125, .190, .225, .165)[i] if n == 4 else (.140, .215, .175)[i]; m = A((x+xe*.55, ys[i]*.45+yf[i]*.55, zb+.030+.16*xe+.02*lt)); e = A((x+xe*1.22, yf[i], r3+.0005)); hang.append((a, m, e))
        if i == 1:
            cc = m+(e-m)*.84; B.hai('hang', 'hong', a); B.hai('goi', 'hang', m); B.hai('co_chan', 'goi', cc); B.hai('mui_chan', 'co_chan', m+(e-m)*.93); B.moc('hang', a, m, r1, True); B.moc('goi', m, cc, r2, True); B.moc('co_chan', cc, m+(e-m)*.93, r3, True); B.moc('mui_chan', m+(e-m)*.93, e, r3, True)
        else:
            t = f'phu_chan{"abcd"[i]}'; B.hai(t+'_1', 'hong', a); B.hai(t+'_2', t+'_1', m); B.moc(t+'_1', a, m, r1, True); B.moc(t+'_2', m, e, r2, True)
            for b, sg in (('T', 1), ('P', -1)): B.chan_phu.append((f'{t}_{b}_1', f'{t}_{b}_2', tuple(S*A((sg*e[0], e[1], 0))), 'chan_'+(b if (i-1) % 2 == 0 else 'PT'[b == 'P'])))
    f_chan = [lambda p, a=a, m=m, e=e: smin(.010, cap(p, a-A((.03, 0, 0)), m, r1*1.1, r2), cap(p, m, m+(e-m)*.45, r2*1.05, r2*.80), cap(p, m+(e-m)*.45, e, r2*.80, r3)) for a, m, e in hang]; F['chan'] = san(lambda p: np.minimum.reduce([f(p) for f in f_chan]), .003)
    B.moc('hong', (0, .16, zb), (0, .08, zb), .15*ro); _hai_ben(B, 'hong', (w*.5, .09, zb), (w*.6, .05, zb), .10); B.moc('lung', (0, .06, zb+.02), (0, .03, zb+.02), .15*ro); B.moc('nguc', (0, .01, zb+.03), (0, -.03, zb+.03), .15*ro); _hai_ben(B, 'nguc', (w*.55, -.03, zb+.03), (w*.72, -.07, zb+.025), .08)
    d = D(k, c, (0, -.60, 2.46)); d.khop = B.khop['dau']; B.noi_dau = .045; B.mem = .012; B.than_ = F; mat_cuong(d, (.58+.12*g['mat_xa'], -.86, zm), (.46, -.66, 2.92)); B.k4 = dict(zb=zb, zc=-1, soc=30); B.lop_cuoi = []
    bung = lambda p: np.maximum.reduce([p[:, 2]-zb+.045, abs(p[:, 0])-w*.80, F['than'](doi(p))-.012]); B.bung_f = bung; mv = ma_mau(g['mau_vuot']); B.lop.append((lambda p: buoc(.003, -.003, np.minimum(cap(doi(p)*K, E(1.36, -.05)*K, duoi[3]*K, .11*q, .10*q), cap(doi(p)*K, E(1.25, .40)*K, tren[3]*K, .11*q, .10*q))), mv))
    B.lop.append((lambda p: buoc(.003, -.003, p[:, 2]-.040)*(abs(p[:, 0]) > w*.8), mv)); B.them_kq = dict(chan_phu=B.chan_phu, he_so=dict(dau=.4), tay_nang=dict(goc=(28, 46, 84), ngang=(.90, .44), co=.80, ra=.55), kieu_di='bo_ngang')
    if oc: vo_oc(B, g, zb, ro)
    return d


def vo_oc(B, g, zb, ro):
    """Vỏ ốc xoắn trên lưng ốc mượn hồn: ống cuộn nhỏ dần lên chóp."""
    s = 1.12*(.9+.1*ro); truc = A((.42, .42, .82)); truc /= np.linalg.norm(truc); e1 = np.cross(truc, (0, 1., 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(truc, e1); t = np.linspace(0, 1, 66); goc = -t*2*pi*3.1+2.4; co = (1-t)**1.05; rr = (.030+.145*co)*s; rv = .105*co*s; tam = A((.0, .182, zb+.092)); h = .40*s*(1-(1-t)**1.35)
    Q = tam+np.outer(h, truc)+(np.cos(goc)*rv)[:, None]*e1+(np.sin(goc)*rv)[:, None]*e2; cay = cKDTree(Q)
    def f(p): j = cay.query(p, 8)[1]; return smin(.004, *[np.linalg.norm(p-Q[j[:, i]], axis=1)-rr[j[:, i]] for i in range(8)])
    def f_(p): x, _ = cay.query(p); return np.where(x < .30, f(p), x-.15)
    # khớp riêng cho vỏ (tên có 'vai' nên không bị lắc mềm), để bề dày vỏ không tính vào bụng mà đẩy hai càng ra xa
    B.duoi.append(f_); B.f_duoi = f_; B.kieu_duoi = 'oc'; B.p_duoi = A([tam, tam+truc*.1, tam+truc*.2, tam+truc*.25, tam+truc*.3]); B.noi('phu_vai_oc', 'hong', tam); B.moc('phu_vai_oc', tam, tam+truc*.30*s, .15*s); m = ma_mau(g['mau_mai']); m2 = ma_mau(g['mau_mai2']); than = lambda p: np.minimum.reduce([F_(doi(p)) for F_ in B.than_.values()])
    ky = cKDTree(np.stack([np.interp(np.linspace(0, 65, 1951), range(66), Q[:, i]) for i in range(3)], 1)); Qk, rk = ky.data, np.interp(np.linspace(0, 65, 1951), range(66), rr)
    def ke(p):      # vằn chạy theo đường xoắn
        j = ky.query(p, 24)[1]; x = np.stack([np.linalg.norm(p-Qk[j[:, i]], axis=1)-rk[j[:, i]] for i in range(24)], 1); j = j[np.arange(len(p)), x.argmin(1)]; return ((p-Qk[j])@truc)/rk[j]-.42
    B.lop_cuoi += [(lambda p: buoc(.02, .01, f_(p))*(f_(p) < than(p)+.006), m), (lambda p: buoc(.02, .01, f_(p))*(f_(p) < than(p)+.006)*buoc(-.03, .03, ke(p)), m2)]


# ───────────────────────── rùa biển, hải cẩu ─────────────────────────
def rua_bien(B, g, D):
    """Bốn vây mái chèo, bụng sát đất. Trườn trên cát bằng bốn vây, bơi bằng động tác 'boi_cheo'."""
    if g['than'] == 'hai_cau': return hai_cau(B, g, D)
    bo, vt = g['than_beo'], g['vay_to']; zb = .108; W, L = .255*bo, .335*(.4+.6*g['than_dai']); k = .150*g['dau_to']; F = {}; co = A((0, -L*.86, zb+.030)); E = co+A((0, -.080, .065)); S = B.S = g['cao']/(E[2]+.90*k+.01)
    B.noi('hong', None, (0, .16, zb)); B.noi('lung', 'hong', (0, .03, zb+.005)); B.noi('nguc', 'lung', (0, -.12, zb+.005)); B.noi('co', 'nguc', co); B.noi('dau', 'co', E)
    thu_ = lambda p: np.stack([p[:, 0]/(1-.34*np.clip((p[:, 1]+.02)/L, 0, 1)**1.5), p[:, 1], p[:, 2]], 1)      # mai hình giọt nước, thon về đuôi
    F['than'] = lambda p: smin(.02, smax(.02, ell(thu_(p), (0, .01, zb), (W*.93, L*.95, .088)), .020-p[:, 2]), cap(p, co+A((0, .07, -.005)), E+A((0, .01, .0)), .080, .068))
    mc, R = A((0, .015, zb+.010)), A((W*1.06, L*1.04, .175*(.5+.5*bo))); f = lambda p: smax(.016, ell(thu_(p), mc, R), mc[2]+.006-p[:, 2]); via = lambda p: smax(.008, ell(thu_(p), mc+A((0, 0, .010)), (R[0]*1.09, R[1]*1.07, .042)), mc[2]-.014-p[:, 2]); F['mai'] = lambda p: smin(.004, f(p), via(p))
    o = A([(0, -.80), (0, -.42), (0, -.01), (0, .40), (0, .80)]+[(sg*x, y) for sg in (-1, 1) for x, y in ((.56, -.60), (.66, -.20), (.66, .22), (.56, .62))])*(.92, .92)
    def ke(p): q = ((thu_(p)-mc)/R)[:, :2]; x = np.sort(np.linalg.norm(q[:, None]-o[None], axis=2), 1); return (x[:, 1]-x[:, 0])*.5-.022
    m = ma_mau(g['mau_mai']); vien = lambda p: np.cos(26*np.arctan2(p[:, 0]/R[0], (p[:, 1]-mc[1])/R[1]))+.86
    B.lop += [(lambda p: buoc(.012, .006, F['mai'](doi(p))), ma_mau(g['mau_mai2'])), (lambda p: buoc(.012, .006, f(p))*buoc(-.006, .006, ke(p))*(p[:, 2] > mc[2]+.042), m), (lambda p: buoc(.012, .006, via(p))*buoc(-.02, .02, vien(p))*(p[:, 2] <= mc[2]+.034), m)]
    t = [A(q) for q in ((W*.66, -.155, zb-.012), (W*.66+.135*vt, -.215, .072), (W*.66+.255*vt, -.125, .044), (W*.66+.330*vt, -.010, .028))]; ch = t[3]+A((.050*vt, .105*vt, -.010)); s_ = [A(q) for q in ((W*.44, .225, zb-.030), (W*.44+.070*vt, .285, .052), (W*.44+.120*vt, .355, .034), (W*.44+.150*vt, .415, .024))]; cs = s_[3]+A((.018, .045*vt, -.004))
    F['truoc'] = san(lambda p: smin(.02, det(p, t[0], t[1], .062*vt, .066*vt, .55), det(p, t[1], t[2], .066*vt, .060*vt, .38), det(p, t[2], t[3], .060*vt, .046*vt, .34), det(p, t[3], ch, .046*vt, .020*vt, .34)), .004)
    F['sau'] = san(lambda p: smin(.018, det(p, s_[0], s_[1], .050*vt, .050*vt, .55), det(p, s_[1], s_[2], .050*vt, .055*vt, .36), det(p, s_[2], s_[3], .055*vt, .046*vt, .34), det(p, s_[3], cs, .046*vt, .024*vt, .36)), .004)
    _bon_vay(B, t, ch, s_, cs, .028); F['duoi_cut'] = lambda p: cap(p, (0, L*.80, .060), (0, L*1.10, .034), .034, .010)
    B.moc('hong', (0, .25, zb), (0, .10, zb), .15); B.moc('lung', (0, .06, zb), (0, -.04, zb), .15); B.moc('nguc', (0, -.08, zb), (0, -.22, zb), .15); B.moc('co', co, E-A((0, .01, .012)), .07); _hai_ben(B, 'nguc', (W*.3, -.13, zb), (W*.55, -.15, zb), .08); _hai_ben(B, 'hong', (W*.25, .2, zb), (W*.35, .22, zb), .07)
    d = D(k, E, (0, -.42, 2.14)); d.khop = B.khop['dau']; B.than_ = F; B.mem = .012; B.noi_dau = .03; B.k4 = dict(zb=zb, zc=-1, soc=30); B.co_day = ((co+E)/2, (E-co)/np.linalg.norm(E-co), .078)
    B.bung_f = lambda p: np.maximum(p[:, 2]-.062, abs(p[:, 0])-W*.84)
    if g['van_vay']:      # da vây và đầu rùa biển chia ô sáng tối
        def van(p): q = cay.query(p, 2)[0]; return .0085-(q[:, 1]-q[:, 0])
        r = np.random.RandomState(3); P = r.uniform((0, -.45, 0), (.85, .55, .2), (9000, 3)); P = P[np.minimum(F['truoc'](P), F['sau'](P)) < .012]; giu = []
        for q in P:
            if all(np.linalg.norm(q-x) > .062 for x in giu): giu.append(q)
        cay = cKDTree(A(giu)); B.lop_cuoi = [(lambda p: buoc(-.002, .002, van(doi(p)))*buoc(.004, .0, np.minimum(F['truoc'](doi(p)), F['sau'](doi(p))))*buoc(.02, .035, F['mai'](doi(p)))*(p[:, 2] > .02), ma_mau(g['mau_phu']))]
    B.them_kq = dict(kieu_di='truon'); return d


def _bon_vay(B, t, ch, s_, cs, r):
    for q, e, ten, cha in ((t, ch, ('vai', 'khuyu', 'co_tay', 'ban_tay'), 'nguc'), (s_, cs, ('hang', 'goi', 'co_chan', 'mui_chan'), 'hong')):
        for i, n in enumerate(ten): B.hai(n, ten[i-1] if i else cha, q[i]); B.moc(n, q[i], q[i+1] if i < 3 else e, r, True)


def hai_cau(B, g, D):
    """Hải cẩu: thân thoi trơn, ngực ngẩng, hai vây trước chống đất, hai vây sau chụm như đuôi."""
    bo, vt = g['than_beo'], g['vay_to']; L = .10+.34*g['than_dai']; k = .205*g['dau_to']; F = {}; zn = .165; co = A((0, -.165, zn+.065)); E = co+A((0, -.050, .085)); S = B.S = g['cao']/(E[2]+.90*k+.05)
    Q = muot_duong([(0, -.150, zn+.055), (0, -.085, zn), (0, .060, .150), (0, .200, .118), (0, .340, .080), (0, L+.03, .058)], 21); R = np.interp(np.linspace(0, 5, 21), range(6), A((.118, .148, .158, .120, .078, .050))*bo); R = np.minimum(R, Q[:, 2]*1.12); I = lambda x: Q[int(round(x*4))]
    B.noi('hong', None, I(3.)); B.noi('lung', 'hong', I(2.1)); B.noi('nguc', 'lung', I(1.2)); B.noi('co', 'nguc', co); B.noi('dau', 'co', E); F['than'] = san(lambda p: smin(.02, ong_cong(Q, R, .010)(p), cap(p, co+A((0, .03, -.02)), E, .125*bo, .118)), .012)
    t = [A(q) for q in ((.095*bo, -.120, .118), (.095*bo+.075*vt, -.145, .072), (.095*bo+.120*vt, -.135, .034), (.095*bo+.165*vt, -.105, .022))]; ch = t[3]+A((.060*vt, .055*vt, -.004)); s_ = [A(q) for q in ((.026, L-.01, .058), (.046, L+.055, .046), (.072, L+.115*vt, .032), (.098, L+.165*vt, .024))]; cs = s_[3]+A((.030, .050*vt, -.003))
    F['truoc'] = san(lambda p: smin(.02, det(p, t[0], t[1], .050*vt, .046*vt, .7), det(p, t[1], t[2], .046*vt, .046*vt, .5), det(p, t[2], t[3], .046*vt, .044*vt, .36), det(p, t[3], ch, .044*vt, .022*vt, .36)), .004)
    F['sau'] = san(lambda p: smin(.016, det(p, s_[0], s_[1], .040, .036*vt, .8), det(p, s_[1], s_[2], .036*vt, .042*vt, .42), det(p, s_[2], s_[3], .042*vt, .044*vt, .36), det(p, s_[3], cs, .044*vt, .024*vt, .36)), .004)
    _bon_vay(B, t, ch, s_, cs, .026); B.moc('hong', I(4.9), I(3.), .07); B.moc('lung', I(2.6), I(2.), .13); B.moc('nguc', I(1.5), I(.7), .13); B.moc('co', co, E-A((0, 0, .02)), .11)
    d = D(k, E, (0, -.46, 2.06)); d.khop = B.khop['dau']; B.than_ = F; B.mem = .022; B.noi_dau = .07; B.k4 = dict(zb=.13, zc=-1, soc=30); B.co_day = ((co+E)/2, (E-co)/np.linalg.norm(E-co), .13); cay = cKDTree(Q)
    B.bung_f = lambda p: (lambda x: p[:, 2]-Q[x, 2]+R[x]*.50+.9*np.maximum(0, p[:, 1]+.05)*.25+np.where(np.minimum(F['truoc'](doi(p)), F['sau'](doi(p))) < .006, .2, 0)-.10*buoc(-.06, -.16, p[:, 1]))(cay.query(p)[1]); B.them_kq = dict(kieu_di='truon'); return d


# ───────────────────────── sao biển ─────────────────────────
def sao_bien(B, g, D):
    """Sao biển năm cánh đứng trên hai cánh dưới: hai cánh ngang là tay, cánh trên là chóp đầu, mặt ở giữa."""
    be, k = g['canh_sao'], .205*g['dau_to']; F = {}; c = A((0, 0, .395)); R = .40; S = B.S = g['cao']/(c[2]+.44); a = A((cos(rad(15)), 0, sin(rad(15)))); b = A((.575, 0, -.818)); r = A((.150, .118, .084, .046))*be
    B.noi('hong', None, c+A((0, .01, -.10))); B.noi('lung', 'hong', c+A((0, .01, -.05))); B.noi('nguc', 'lung', c+A((0, .01, 0))); B.noi('co', 'nguc', c+A((0, .0, .03))); B.noi('dau', 'co', c+A((0, -.01, .05)))
    t = [c+a*x+A((0, .01, 0)) for x in (.150, .240, .325, .350)]; ta = c+a*.400+A((0, .01, 0)); s_ = [c+b*x+A((0, .01, 0)) for x in (.140, .265, .385)]; mc = A((s_[2][0]+.012, -.035, .034)); dai = lambda q: [lambda p, i=i: ell_y(p, q[i], q[i+1], r[i], r[i+1]) for i in range(3)]
    def ell_y(p, x, y, ra, rb): K = A((1, 1.22, 1)); return cap(p*K, A(x)*K, A(y)*K, ra, rb)*.9
    F['than'] = lambda p: ell(p, c+A((0, .02, 0)), (.19*be, .125, .19*be)); ft = dai([t[0]-a*.06, t[1], t[2], ta]); fc = dai([s_[0]-b*.05, s_[1], s_[2], c+b*.440+A((0, -.006, .004))]); F['tay'] = lambda p: smin(.02, *[f(p) for f in ft]); F['chan'] = san(lambda p: smin(.02, *[f(p) for f in fc], ell(p, mc+A((0, .004, .002)), (.055, .075, .036))), .010)
    for q, ten, cha in ((t, ('vai', 'khuyu', 'co_tay', 'ban_tay'), 'nguc'), ([*s_, mc], ('hang', 'goi', 'co_chan', 'mui_chan'), 'hong')):
        for i, n in enumerate(ten): B.hai(n, ten[i-1] if i else cha, q[i])
    B.moc('vai', t[0], t[1], r[0]*.8, True); B.moc('khuyu', t[1], t[2], r[1]*.9, True); B.moc('co_tay', t[2], t[3], r[2]*.8, True); B.moc('ban_tay', t[3], ta, r[3], True); B.moc('hang', s_[0], s_[1], r[0]*.8, True); B.moc('goi', s_[1], s_[2], r[1]*.9, True); B.moc('co_chan', s_[2], s_[2]+A((0, -.005, -.02)), r[2]*.6, True); B.moc('mui_chan', mc, mc+A((0, -.03, 0)), .035, True)
    B.moc('hong', c-A((0, 0, .10)), c-A((0, 0, .08)), .11); B.moc('lung', c-A((0, 0, .05)), c-A((0, 0, .03)), .12); B.moc('nguc', c, c+A((0, 0, .03)), .12); d = D(k, c, (0, -.20, 2.44)); St = d.s; d.khop = B.khop['dau']
    St.khoi += [lambda p: cap(p*A((1, 1.15, 1)), A((0, -.35, 2.95)), A((0, -.30, 3.75)), .66*be, .36*be), lambda p: cap(p*A((1, 1.15, 1)), A((0, -.30, 3.75)), A((0, -.30, 4.30)), .36*be, .20*be)]; St.cao.append((0, 0, 4.62)); noi_khung(St)
    B.than_ = F; B.mem = .05; B.noi_dau = .07; B.k4 = dict(zb=.4, zc=-1, soc=30); c2 = ma_mau(g['mau_phu'])
    if g['hoa_van'] == 'hat':      # hạt nhỏ xếp dọc từng cánh
        H = [(c+u*x+A((0, 0, 0)), .0165*(1.15-x/.55)*1.15) for u in (a, a*(-1, 1, 1), b, b*(-1, 1, 1)) for x in (.235, .285, .332, .376)]+[(c+A((x, 0, z)), q) for x, z, q in ((0, .235, .020), (-.035, .275, .013), (.035, .275, .013), (0, .315, .015), (0, .362, .011))]; P, r_ = A([q for q, _ in H]), A([q for _, q in H])
        B.lop_cuoi = [(lambda p: (lambda q: buoc(.0025, -.0025, q[0]-r_[q[1]]))(cKDTree(P[:, [0, 2]]).query(p[:, [0, 2]]))*(p[:, 1] < .0), c2)]
    B.them_kq = dict(he_so=dict(dau=.5), tay_nang=dict(goc=(6, 28, 78), ngang=(1., .12), co=.96, ra=1.4, dai=.97, long=(0, .2, -1.)), kieu_di='nhun_nhay'); return d


# ───────────────────────── thân của loại 'ca' ─────────────────────────
def _truc(B, *P):
    for ten, cha, p in zip(('hong', 'lung', 'nguc', 'co', 'dau'), (None, 'hong', 'lung', 'nguc', 'co'), P): B.noi(ten, cha, p)


def tom(B, g, D):
    """Tôm bơi: giáp đầu ngực, bụng từng đốt cong xuống, quạt đuôi, râu dài, chân nhỏ."""
    bo, dai, vt = g['than_beo'], g['than_dai'], g['vay_to']; g.update(mat_kieu='loi', may='khong'); k = .150*g['dau_to']; S = B.S = g['dai']/1.05; z = .40; F = {}; y = lambda v: v*dai
    Q = muot_duong([(0, y(.02), z+.005), (0, y(.13), z+.035), (0, y(.25), z+.050), (0, y(.37), z+.020), (0, y(.47), z-.055), (0, y(.52), z-.155)], 46); R = np.interp(np.linspace(0, 5, 46), range(6), A((.112, .112, .100, .084, .066, .044))*bo); u = np.linspace(0, 5, 46); dot = (u*1.5) % 1; Rd = R*np.where(u > .6, .93+.11*dot**.8, 1.)
    _truc(B, (0, y(.10), z+.02), (0, y(.05), z+.01), (0, y(.0), z), (0, -.06, z), (0, -.085, z+.005)); F['than'] = lambda p: smin(.004, *[cap(p, a, b, x, x2) for a, b, x, x2 in zip(Q, Q[1:], Rd, Rd[1:])], ell(p, (0, y(.02), z+.002), (.112*bo, .17, .122*bo)))
    I = lambda v: Q[int(round(v*9))]; dd = [I(1.5), I(2.5), I(3.4), I(4.3), I(5)+A((0, .03, -.10))]; B.p_duoi = A(dd); B.kieu_duoi = 'tom'
    for i in range(4): B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else 'hong', dd[i]); B.moc(f'duoi_{i+1}', dd[i], dd[i+1], .06)
    e = I(5); ud = A((0, .34, -.94)); n = A((0, .94, .34)); qt = [C.vay_det(e-ud*.02, ud+A((sx, 0, 0)), n, L*vt, .032, .046, .013) for sx, L in ((0, .135), (.50, .135), (1.05, .115))]; quat = lambda p: smin(.004, *[f(p) for f in qt]); F['quat'] = quat
    # năm đôi chân nhỏ, đôi đầu có càng bé
    cn = []
    for i in range(5):
        yy = -.075+.052*i; a = A((.050, yy, z-.085)); L = 1.25 if i == 0 else 1.; m = a+A((.062, -.030, -.075))*L; q = m+A((-.006, -.030-.02*(i == 0), -.075))*L; B.hai(f'phu_gio{i+1}_1', 'nguc', a); B.hai(f'phu_gio{i+1}_2', f'phu_gio{i+1}_1', m); B.moc(f'phu_gio{i+1}_1', a, m, .012, True); B.moc(f'phu_gio{i+1}_2', m, q, .012, True); cn.append((a, m, q, 1.3 if i == 0 else 1.))
    f_c = lambda p: np.minimum.reduce([smin(.006, cap(p, a+A((-.01, 0, .02)), m, .017*s, .0145*s), cap(p, m, q, .0145*s, .008*s)) for a, m, q, s in cn]+[np.minimum(cap(p, cn[0][2], cn[0][2]+A((.010, -.045, -.020)), .020, .006), cap(p, cn[0][2], cn[0][2]+A((-.012, -.045, .016)), .018, .006))]); F['gio'] = f_c
    B.moc('hong', I(1.4), I(.9), .11); B.moc('lung', I(.8), I(.5), .11); B.moc('nguc', I(.4), (0, -.03, z), .11); d = D(k, (0, -.055, z+.015), (0, -.50, 2.40)); St = d.s; d.khop = B.khop['dau']; B.than_ = F; B.mem = .010; B.noi_dau = .05; x = .48+.08*g['mat_xa']; mat_cuong(d, (x, -1.02, 3.30), (x-.04, -.80, 2.85), .20)
    St.nho.append(lambda p: cap(p, (0, -.85, 3.10), (0, -1.72, 3.62), .17, .03)); mv = ma_mau(g['mau_vay']); B.k4 = dict(zb=z, zc=-1, soc=30); c3 = ma_mau(g['mau_hoa_van']); cay = cKDTree(Q); vach = lambda p: (lambda j: np.cos(2*pi*(u[j]*1.5-.02)))(cay.query(p)[1]); g['hoa_van'] = 'tron' if g['hoa_van'] == 'soc' else g['hoa_van']
    B.bung_f = lambda p: (lambda j: p[:, 2]-Q[j, 2]+R[j]*.52+np.where(u[j] > 3.6, 9, 0))(cay.query(p)[1]); B.lop_cuoi = [(lambda p: buoc(.45, .62, vach(p))*buoc(.5, .55, u[cay.query(p)[1]])*buoc(.02, .012, F['than'](p))*buoc(.0, .01, d(p))*(quat(doi(p)) > .004), c3), (lambda p: buoc(.004, .001, quat(doi(p)))*(p[:, 2] < e[2]+.01), mv), (lambda p: buoc(.005, .002, f_c(doi(p)))*(p[:, 2] < z-.105), mv)]
    ds = []      # râu dài vuốt ra sau
    for sg in (-1, 1):
        M = A((sg, 1, 1)); o = d.ra((.30, -1.50, 2.72)); P = [o*M, (o+A((.05, -.14, .10)))*M, (o+A((.15, -.13, .25)))*M, (o+A((.25, .05, .36)))*M, (o+A((.31, .34, .38)))*M, (o+A((.34, .60, .31)))*M]; ds.append(ong(P, np.interp(np.arange(len(P)*8-7), [0, len(P)*8-8], [.0115, .0035]), 7)); o2 = d.ra((.14, -1.52, 2.80)); P = [o2*M, (o2+A((.02, -.10, .07)))*M, (o2+A((.05, -.19, .17)))*M]; ds.append(ong(P, np.interp(np.arange(17), [0, 16], [.009, .003]), 6))
    B.rau_dai = (ds, 'mau_vay'); return d


def _xuc(B, ten, cha, Q, r, khuc=3):
    """Xúc tu: đường giữa Q, bán kính r; khuc khớp phụ mềm."""
    n = len(Q)-1; m = [int(round(i*n/khuc)) for i in range(khuc+1)]
    for j in range(khuc): t = f'{ten}_{j+1}'; B.noi(t, f'{ten}_{j}' if j else cha, Q[m[j]]); B.moc(t, Q[m[j]], Q[m[j+1]], float(r[m[j]])*.8)


def muc(B, g, D):
    """Mực ống: áo nhọn có hai vây trên đầu, tám tay ngắn và hai tua dài."""
    bo, vt, dai = g['than_beo'], g['vay_to'], g['than_dai']; k = .225*g['dau_to']; S = B.S = g['dai']/1.05; z = .42; F = {}; _truc(B, (0, 0, z), (0, 0, z+.02), (0, 0, z+.04), (0, 0, z+.06), (0, 0, z+.08)); B.moc('hong', (0, 0, z-.02), (0, 0, z+.01), .11); B.moc('co', (0, 0, z+.05), (0, 0, z+.06), .11); T = []
    for i in range(8):
        a = pi/8+i*pi/4; u = A((sin(a), -cos(a), 0)); Q = muot_duong([u*.055+A((0, 0, z)), u*.100+A((0, 0, z-.085)), u*.120+A((0, 0, z-.175)), u*.150+A((0, 0, z-.245)), u*.215+A((0, 0, z-.265))], 13); r = np.interp(np.linspace(0, 4, 13), range(5), A((.044, .039, .032, .024, .011))*(.5+.5*vt)); _xuc(B, f'phu_xuc{i+1}', 'hong', Q, r, 2); T.append((Q, r))
    for sg in (-1, 1):
        Q = muot_duong([(sg*.085, -.01, z-.02), (sg*.185, -.03, z-.130), (sg*.235, -.03, z-.265), (sg*.290, -.05, z-.350), (sg*.370, -.07, z-.345)], 17); r = np.interp(np.linspace(0, 4, 17), (0, 2.6, 3.2, 3.6, 4), A((.018, .016, .034, .034, .010))*(.5+.5*vt)); _xuc(B, f'phu_tua{"T" if sg > 0 else "P"}', 'hong', Q, r, 3); T.append((Q, r))
    F['than'] = lambda p: ell(p, (0, 0, z+.03), (.128*bo, .122*bo, .085)); fx = [ong_cong(q, r, .003) for q, r in T]; xuc = lambda p: np.minimum.reduce([f(p) for f in fx]); B.duoi = []; d = D(k, (0, 0, z+.03), (0, -.55, 1.78)); St = d.s; d.khop = B.khop['dau']; h = 1.35+.9*dai
    ao = lambda p: smin(.22, ell(p, (0, -.52, 2.95), (1.02*bo**.5, .95, .70)), cap(p, (0, -.50, 3.05), (0, -.42, 2.9+h*.62), .92*bo**.5, .56), cap(p, (0, -.42, 2.9+h*.62), (0, -.36, 2.9+h), .56, .10)); zv = 2.9+h*.74; vay = lambda p: smax(.05, cap(p*A((1, 3.2, 1)), A((.25, -.40*3.2, zv)), A((.95*vt, -.36*3.2, zv-.12)), .52, .20), -9*np.ones(len(p)))/1.9
    St.khoi.append(ao); St.nho.append(vay); St.cao.append((1.35*vt, 0, 2.9+h+.25)); noi_khung(St); B.than_ = F; B.noi_dau = .06; B.mem = .03; F['xuc'] = lambda p: np.full(len(p), 9.); B.duoi = [xuc]; B.f_duoi = xuc; B.kieu_duoi = 'xuc'; B.p_duoi = A([(0, 0, z-.1*i) for i in range(5)])
    if g['hoa_van'] == 'dom': St._dom()
    c3, mv = ma_mau(g['mau_hoa_van']), ma_mau(g['mau_vay']); q_ = lambda p: doi(d.vao(p)); gio = lambda p: 2.93+.07*np.cos(6*np.arctan2(p[:, 0], -p[:, 1])); B.lop_cuoi = [(lambda p: buoc(.03, .0, vay(q_(p)))*buoc(.06, .09, ao(q_(p))), mv), (lambda p: buoc(.004, .001, xuc(p))*buoc(z-.215, z-.225, p[:, 2]), mv)]
    return d


def sua(B, g, D):
    """Sứa: chuông tròn có mặt, viền gợn sóng, tua mảnh và dải xoăn thả xuống."""
    bo, vt = g['than_beo'], g['vay_to']; k = .245*g['dau_to']; S = B.S = g['dai']/1.0; z = .52; F = {}; _truc(B, (0, 0, z), (0, 0, z+.02), (0, 0, z+.04), (0, 0, z+.05), (0, 0, z+.06)); B.moc('hong', (0, 0, z-.05), (0, 0, z-.03), .10); B.moc('co', (0, 0, z+.03), (0, 0, z+.04), .12); T = []; r = np.random.RandomState(2); L = .36*vt
    for i in range(10):
        a = pi/10+i*pi/5; u = A((sin(a), -cos(a), 0)); w = A((cos(a), sin(a), 0)); l = L*(1-.18*(i % 2)); Q = muot_duong([u*.225*bo+w*.020*sin(t*6+i*1.7)+u*.012*sin(t*5+i)+A((0, 0, z-.01-l*t)) for t in np.linspace(0, 1, 9)], 17, 1); R = np.interp(np.linspace(0, 1, 17), (0, .5, 1), (.0165, .0135, .0085)); _xuc(B, f'phu_xuc{chr(97+i)}', 'hong', Q, R, 3); T.append((Q, R))
    D_ = []
    for i in range(4):
        a = pi/4+i*pi/2; u = A((sin(a), -cos(a), 0)); w = A((cos(a), sin(a), 0)); l = L*.72; Q = muot_duong([u*(.075+.020*t)+w*.030*sin(t*11+i)+A((0, 0, z-.02-l*t)) for t in np.linspace(0, 1, 11)], 21, 1); R = np.interp(np.linspace(0, 1, 21), (0, .5, 1), (.042, .034, .012)); _xuc(B, f'phu_dai{chr(97+i)}', 'hong', Q, R, 2); D_.append((Q, R))
    F['than'] = lambda p: ell(p, (0, 0, z+.005), (.150*bo, .145*bo, .070)); f1, f2 = [ong_cong(*q, .002) for q in T], [ong_cong(*q, .002) for q in D_]; x1, x2 = lambda p: np.minimum.reduce([f(p) for f in f1]), lambda p: np.minimum.reduce([f(p) for f in f2]); xuc = lambda p: np.minimum(x1(p), x2(p))
    d = D(k, (0, 0, z+.03), (0, -.10, 1.78)); St = d.s; d.khop = B.khop['dau']; w = bo; goc = lambda p: np.arctan2(p[:, 0], -p[:, 1]-.0)
    chuong = lambda p: smax(.10, ell(p, (0, -.12, 2.02), (1.24*w, 1.20*w, 1.42)), 1.80+.07*np.cos(10*goc(p))-p[:, 2])
    def vien(p): a = goc(p+A((0, .12, 0))); R = np.hypot(p[:, 0], p[:, 1]+.12); return np.hypot(R-(1.19*w+.035*np.cos(20*a)), p[:, 2]-1.90-.06*np.cos(10*a))-.145
    St.khoi.append(chuong); St.nho.append(vien); St.cao.append((1.50*w, 0, 3.75)); noi_khung(St); B.than_ = F; B.noi_dau = .03; B.mem = .012; B.duoi = [xuc]; B.f_duoi = xuc; B.kieu_duoi = 'xuc'; B.p_duoi = A([(0, 0, z-.1*i) for i in range(5)])
    if g['hoa_van'] == 'dom': St._dom()
    mv, c2 = ma_mau(g['mau_vay']), ma_mau(g['mau_phu']); q_ = lambda p: d.vao(p); yf = St.yf
    def dai_vien(p): q = q_(p); a = goc(q+A((0, .12, 0))); return buoc(.02, -.02, q[:, 2]-2.07-.05*np.cos(10*a))*buoc(1.02*w, 1.06*w, np.hypot(q[:, 0], q[:, 1]+.12))*buoc(.0, .03, ell(q, (0, yf+.38, 2.04), (.76, .80, .56)))
    B.lop_cuoi = [(dai_vien, mv), (lambda p: buoc(.004, .001, x1(p))*(d(p) > .002), mv), (lambda p: buoc(.005, .002, x2(p))*(x1(p) > .004)*(d(p) > .002), c2)]; return d


def ca_ngua(B, g, D):
    """Cá ngựa: đứng thẳng, cổ cong, bụng tròn có đốt, đuôi cuộn ra trước, vây lưng nhỏ."""
    bo, dai, vt = g['than_beo'], g['than_dai'], g['vay_to']; k = .158*g['dau_to']; S = B.S = g['dai']/1.0; F = {}; z = .62
    goc = [(0, -.060, z+.155), (0, .030, z+.110), (0, .045, z+.020), (0, -.020, z-.090), (0, -.005, z-.200), (0, .055, z-.300), (0, .085, z-.390)]; cu = A((0, -.005, z-.425)); xo = [(0, cu[1]+r*cos(a), cu[2]-r*sin(a)) for a, r in zip(np.linspace(.15, 2*pi*1.12, 12), np.linspace(.088, .030, 12))]; P = A([*goc, *xo]); Q = muot_duong(P, 109, 4); u = np.linspace(0, len(P)-1, 109); R = np.interp(u, (0, 1, 2, 3, 4, 5, 6, 9, len(P)-1), A((.082, .086, .104, .130, .092, .060, .044, .030, .014))*bo); Rd = R*(1+.055*np.cos(2*pi*u*2))
    I = lambda v: Q[int(round(v/(len(P)-1)*108))]; _truc(B, I(3.4), I(2.6), I(1.9), I(1.), (0, -.075, z+.185)); F['than'] = lambda p: smin(.003, *[cap(p, a, b, x, y) for a, b, x, y in zip(Q[::2], Q[2::2], Rd[::2], Rd[2::2])]); m = (4.3, 5.6, 7.5, 11., 17.9); B.p_duoi = A([I(x) for x in m]); B.kieu_duoi = 'cuon'
    for i in range(4):
        B.noi(f'duoi_{i+1}', f'duoi_{i}' if i else 'hong', I(m[i])); q = np.linspace(m[i], m[i+1], 6)
        for a, b in zip(q, q[1:]): B.moc(f'duoi_{i+1}', I(a), I(b), .03)
    B.moc('hong', I(4.1), I(3.1), .11); B.moc('lung', I(2.9), I(2.3), .10); B.moc('nguc', I(2.1), I(1.4), .09); B.moc('co', I(1.1), I(.2), .08); d = D(k, (0, -.055, z+.200), (0, -.42, 2.22)); St = d.s; d.khop = B.khop['dau']; B.noi_dau = .05; B.mem = .012; B.than_ = F
    gl = A((0, I(2.9)[1]+.085, I(2.9)[2])); v = [C.vay_det(gl+A((0, 0, dz)), (0, 1, .15+dz*5), (1, 0, 0), .095*vt, .040, .030, .011) for dz in (-.045, 0, .045)]; lung = lambda p: smin(.006, *[f(p) for f in v]); F['vay_lung'] = lung; vg = A((.070, -.010, z+.125)); ta = C.vay_det(vg, (.8, .55, .12), (.4, -.6, 0), .085*vt, .030, .030, .010); F['vay_ma'] = ta; B.hai('vay', 'nguc', vg); B.moc('vay', vg+A((.02, .012, 0)), vg+A((.07, .045, .01)), .02, True)
    mv, c3 = ma_mau(g['mau_vay']), ma_mau(g['mau_hoa_van']); cay = cKDTree(Q); tr = np.gradient(Q, axis=0); tr /= np.linalg.norm(tr, axis=1)[:, None]; nt = np.stack([0*tr[:, 0], tr[:, 2], -tr[:, 1]], 1); nt = np.where((nt[:, 1] > 0)[:, None] & (u[:, None] < 6), -nt, nt); B.k4 = dict(zb=z, zc=-1, soc=30)
    def bung(p): j = cay.query(p)[1]; return np.where(u[j] < 5.2, R[j]*.55-((p-Q[j])*nt[j]).sum(1), .1)
    B.bung_f = bung; van = lambda p: np.cos(2*pi*u[cay.query(p)[1]]*2+pi); B.lop_cuoi = [(lambda p: buoc(.70, .84, van(p))*buoc(.03, .02, F['than'](p))*buoc(.0, .01, d(p))*(u[cay.query(p)[1]] > .8), c3), (lambda p: buoc(.005, .002, np.minimum(lung(doi(p)), ta(doi(p))))*buoc(.0, .006, F['than'](p)-.002), mv)]; return d


THAN_CA = {'tom': tom, 'muc': muc, 'sua': sua, 'ca_ngua': ca_ngua}
KHUNG = {'cua': (cua, 'hai_chan'), 'rua_bien': (rua_bien, 'bon_chan'), 'sao_bien': (sao_bien, 'hai_chan')}


def phu(B, g, c, T, V, d):
    """Vật gắn cứng riêng của con biển: râu tôm."""
    if getattr(B, 'rau_dai', None): ds, m = B.rau_dai; B.gan.append((nhom(T('rau_dai'), ds, [V('RauDai', ma_mau(g[m]), .5)], c, None), 'dau'))
