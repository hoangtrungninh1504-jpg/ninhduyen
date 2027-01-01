"""Kiểm phần ghép: nhân vật các loại thân, nhảy theo nhạc, đội hình, làm chung, hát, tệp động tác 33 khớp.
    python kiem_ghep.py mau|chung|tep <thư mục tạm>      -> dòng cuối là JSON {"loi": [...]}"""
import copy, json, math, os, sys
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); sys.path.insert(0, os.path.join(G, 'nguon'))
phan, tam = sys.argv[1:3]; os.environ['NTV_KHO_DEM'] = os.path.join(tam, 'kho')
import numpy as np
from phim import *
import xuat_nhanh
from xuong import *
xuat_nhanh.che_do_nhe(); loi = []; tam = os.path.abspath(tam); os.chdir(tam)


def lanh(a, nguong=.06):
    """Ma trận hữu hạn, chân tới đất, không chìm, không xuyên."""
    k = a._dung_san(); b = a.kiem
    if abs(k['R'].P).max() > 6*max(a._cao, a.X.L): loi.append(f'{a.ten}: thân văng ra xa {abs(k["R"].P).max():.1f} m')
    if not np.isfinite(k['R'].ma_tran()).all() or not np.isfinite(k['pos']).all(): loi.append(f'{a.ten}: ma trận hỏng')
    for x in ('hut', 'chim', 'xuyen'):
        if b.get(x, 0) > (.12 if x == 'xuyen' and a.X.kieu == 'bon_chan' else nguong): loi.append(f'{a.ten}: {x} {b[x]:.3f}')
    return k
def sai(ten, f, can):
    try: f()
    except Exception as e:
        if not isinstance(e, ValueError) or can.lower() not in str(e).lower(): loi.append(f'{ten}: báo lỗi lạ {e!r}')
    else: loi.append(f'{ten}: không báo lỗi')


if phan == 'mau':
    p = Phim('phong', giay=5); ds = {m: p.dien_vien(m, s=90, ngang=i*1.2-4) for i, m in enumerate(('co_lan', 'rb_tho_han', 'Ngựa Nâu', 'Rắn Lục', 'Cá Heo Xanh', 'Ong Mật', 'Vịt Vàng', 'dv_tra_sua', 'Ếch Cốm', 'Cá Sấu Sông'))}
    for a in ds.values(): a.di(.2, s=92); a.cam_xuc(1, 'vui')
    ds['co_lan'].lam(2.6, 'vẫy', den=4); ds['Ngựa Nâu'].lam(2.8, '4 lắc mình'); ds['dv_tra_sua'].dien(3, 'buon', den=4.8); ds['rb_tho_han'].lam(2.8, [(0, dict(tay_P='giơ cao')), (1, dict(tay_P='hông'))], den=4.6, bpm=100)
    for a in ds.values():
        k = lanh(a)
        if math.dist(k['pos'][4][:2], k['pos'][-1][:2]) < 1.5: loi.append(f'{a.ten}: không đi tới nơi')
    r = p.dien_vien({'mau': 'ban_bin', 'ten': 'Bạn Tí', 'tuoi': 8, 'mau_ao': '#3fa7ff'}, s=94)
    if r.ten != 'Bạn Tí': loi.append('công thức riêng không giữ tên')
    n = len(ds['Rắn Lục']._dung_san()['T']); q = ds['Rắn Lục']._dung_san()['R'].G; 
    if np.ptp(q[10:50, len(ds['Rắn Lục'].X.ten)//2], axis=0).max() < .05: loi.append('Rắn đi mà thân không uốn')
    sai('tên lạ', lambda: p.dien_vien('ho_lua_bay', s=90), 'không có nhân vật'); sai('động tác lạ', lambda: r.lam(1, 'xoay vũ trụ'), 'không'); sai('ngoài đường', lambda: p.dien_vien('be_na', s=9999), 'nằm ngoài đường')
    z = p.dien_vien('be_na', s=70); z.di(0, s=74); H = z._dung_san()['R'].P[:, z.X.vai_tro['hong'], 2]
    if H[1:30].min() < .9*np.median(H[40:60]): loi.append('đi ngay từ đầu phim thì khuỵu gối')
    o = p.dien_vien('ong_noi', s=80, quay=180); f = o.truc_mat(40)[2]; hd = p.duong(80)[1]
    if f @ Vector((-math.sin(hd), math.cos(hd), 0)) < .7: loi.append('hướng mặt sai')
    p.hoan_tat()
if phan == 'chung':
    p = Phim('phong', giay=8); nhom = p.doi_hinh(['co_lan', 'be_na', 'rb_ti_tach'], s=90, kieu='chu_v', cach=1.4)
    if min(math.hypot(a.s0-b.s0, a.lan-b.lan) for i, a in enumerate(nhom) for b in nhom[:i]) < 1: loi.append('đội hình đứng sát nhau quá')
    p.nhac('nhac_vui', to=.6); p.nhay('nhay_vui', nhom, t=1, nhac='nhac_vui'); bpm = dien_vien_bpm = __import__('dien_vien')._nhac_cua(p, 'nhac_vui')['bpm']
    if not 60 <= bpm <= 200: loi.append(f'nhịp nhạc lạ {bpm}')
    a, b = p.dien_vien('anh_tuan', s=95, ngang=0, quay=90), p.dien_vien('chi_linh', s=95, ngang=2.5); het = p.tuong_tac('bat_tay', 3, a, b)
    ka, kb = lanh(a), lanh(b); W = [k['pos']+nhan(quanh(LEN, k['h']), k['R'].P[:, x.X.chi['tay_P'].ban]) for x, k in ((a, ka), (b, kb))]; gan = float(np.linalg.norm(W[0]-W[1], axis=1)[int(3*24):int(het*24)].min())
    if gan > .25: loi.append(f'bắt tay mà hai bàn tay cách nhau {gan:.2f} m')
    for x in nhom: lanh(x)
    c = p.dien_vien('Hổ Lửa', s=98); p.tuong_tac('go_cua', 1, c); lanh(c)
    h = p.hat(nhom[0], 1, bai='Nắng lên rồi, ta cùng hát nhé')
    if not h > 2: loi.append('hát xong quá sớm')
    if not (p._gio_hat and 1 <= p._gio_hat[0][2][0][0] < 5): loi.append('không báo giờ bắt đầu có giọng hát')
    xe = p.them('lam_lam', s=100, toc_do=0); h = p.hat([*nhom, xe], 1, bai='Nắng lên rồi dậy thôi / Mình cùng hát vang lời'); p.nhay('nhay_vui', nhom, t=1, den=h, nhac=h)
    if not (h <= p.giay and h.cau and xe.loi.get(xe.mat.name) and all(len(n.nut_dt) for n in nhom) and h.nhip['bpm'] > 60): loi.append('cả nhóm hát mà có người không mở miệng, hoặc quá giờ')
    import phim as PH      # phim nhiều đoạn: đoạn sau hát thì nhạc mở từ đoạn trước phải im
    im = lambda **k: dict(giay=6, tao={}, mon={}, ten={}, lop=[], **k); kg = PH.gop_ke_hoach([(0, 72, {**im(), 'lop': [dict(kieu='nhac', ten='nhac_vui', t=0., den=3., mo=True, to=1.)]}), (72, 144, im(hat=[[1., 5.]]))])
    xg = PH.tron_lop(kg, ['.'], lambda l, o, e: loi.append(f'{o}: {e}')); muc = lambda a_, b_: float(np.abs(xg[int(a_*48000):int(b_*48000)]).max())
    if not (kg['hat'] == [[4., 8.]] and muc(1, 3) > .05 and muc(4.1, 7.9) < 1e-3): loi.append(f"đang hát mà nhạc nền đoạn trước vẫn kêu: {kg['hat']}, {muc(4.1, 7.9):.3f}")
    import contextlib, io      # cách gọi cũ vẫn phải chạy, chỉ cảnh báo
    for ten, f, can in (('hát không có lời', lambda: p.hat(nhom[0], 1), 'không có lời'), ('hát lúc gần hết phim', lambda: p.hat(nhom[0], 7, bai='a b c'), 'ít nhất 3 giây'), ('hát sau khi hết phim', lambda: p.hat(nhom[0], 9), 'ít nhất 3 giây')):
        with contextlib.redirect_stdout(io.StringIO()) as r1, contextlib.redirect_stderr(io.StringIO()) as r2: f()
        if can not in r1.getvalue()+r2.getvalue(): loi.append(f'{ten}: không cảnh báo')
    sai('kiểu nhạc lạ', lambda: p.hat(nhom[0], 1, bai='a b c', kieu='rock'), 'kiểu nhạc')
    sai('thú bốn chân bắt tay', lambda: p.tuong_tac('bat_tay', 1, a, p.dien_vien('Ngựa Nâu', s=85)), 'không có đủ hai tay'); sai('điệu lạ', lambda: p.nhay('dieu_la', nhom), 'điệu'); p.hoan_tat()
if phan == 'tep':
    G_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cover_dong_tac', 'mau_that')
    import dong_tac_ngoai as N
    p = Phim('phong', giay=4); a = p.dien_vien('anh_tuan', s=90); a.lam(.5, 'vẫy', den=3.5); t = os.path.join(tam, 'vay.dongtac.json'); k = lanh(a); P, goc = N.tu_nhan_vat(a.X, k['R'], k['pos'], k['h'], a.co); N.ghi(P, t, ten='Vẫy', goc=goc)
    j = json.load(open(t, encoding='utf-8'))
    for m in ('chi_linh', 'dv_tra_sua'): b = p.dien_vien(m, s=92); b.lam(.2, t); lanh(b)
    def sua(**k): return {**copy.deepcopy(j), **k}
    for ten, d, can in (('sai loại', sua(loai='x'), 'không phải tệp động tác'), ('sai fps', sua(fps=30), '24 hình'), ('thiếu khớp', sua(khop=[f[:20] for f in j['khop']]), '33 khớp'), ('không thấy người', sua(khop=[[None]*33 for f in j['khop']]), 'không thấy rõ'), ('chữ thay số', sua(khop=[[['a', 0, 0, 1]]*33 for f in j['khop']]), '4 số')): sai(ten, lambda: N.doc(d), can)
    m = len(j['khop'])//2; g = np.cumsum(np.full((len(j['khop']), 3), (0, -.03, 0)), 0); g[m:] -= g[m]; gc = N.doc(sua(goc=g.tolist(), bat_dau=1., cu=[dict(tu=1., den=1+m/24), dict(tu=1+m/24, den=9.)]))['goc']
    if np.linalg.norm(np.diff(gc, axis=0), axis=1).max() > .05: loi.append('qua chỗ cắt máy thì người nhảy về gốc')
    if len(N.doc(sua(cu='x', bat_dau=[]))['P']) != len(j['khop']): loi.append('trường cu hỏng làm hỏng cả tệp')
    q = sua(); [q['khop'][i].__setitem__(15, None) for i in range(20, 30)]
    if not np.isfinite(N.doc(q)['P']).all(): loi.append('khớp khuất không được bù')
    # ngón tay, nét mặt, nửa người, chỗ cắt đổi góc máy, người khuất giữa chừng, khử rung
    n = len(j['khop']); ok_ = [.5, .6, 0., .05, .05, .9]; tay = [ok_ if i < n//2 else [.9, .95, 1., 1., 1., .9] for i in range(n)]; tay[5] = None
    mat = dict(nut=['cuoi', 'ham', 'la_lung'], gia_tri=[[.8, .5, 9.] if i < n//2 else None for i in range(n)])
    d = N.doc(sua(ngon={'T': tay}, net_mat=mat)); K = N.kenh(d, b.X); q = K.duong['ngon_T']
    if not (q[n//4, 1] > .5 and q[n//4, 2:5].max() < .1 and q[-8, 1:5].min() > .9): loi.append(f'ngón tay trong tệp không tới bàn tay: {q[n//4].round(2)} {q[-8].round(2)}')
    if set(K.nut) != {'cuoi', 'ham'}: loi.append(f'nét mặt trong tệp không tới nhân vật: {set(K.nut)}')
    for hong in ({'T': 'x'}, 5, {'T': [[1, 2]]*n}, {'P': [[float('nan')]*6]*n}): N.kenh(N.doc(sua(ngon=hong, net_mat=hong, nua_tren=hong, cu=hong)), b.X)
    c = p.dien_vien('co_lan', s=95); c.lam(.2, N.kenh(d, c.X)); lanh(c)
    if {x for x, _ in getattr(c, 'nut_dt', [])} != {'cuoi', 'ham'}: loi.append('nét mặt bắt từ video không đi cùng động tác')
    q = sua(cu=[dict(tu=0., den=m/24), dict(tu=m/24, den=9.)]); Z = quanh(LEN, math.radians(140.)); q['khop'][m:] = [[[*(Z@np.array(x[:3])), x[3]] for x in f] for f in q['khop'][m:]]; d = N.doc(q); h = d['P'][:, 23]-d['P'][:, 24]; h = np.degrees(np.unwrap(np.arctan2(h[:, 1], h[:, 0])))
    if np.abs(np.diff(h)).max() > 12 or not any('góc máy' in x for x in d['ghi_chu']): loi.append(f'đổi góc máy làm người xoay giật {np.abs(np.diff(h)).max():.0f} độ')
    dai_ = sua(khop=j['khop']*3, goc=None); dai_['khop'][n:2*n] = [[None]*33]*n; d = N.doc(dai_)
    if len(d['P']) != 3*n or not any('giữ dáng' in x for x in d['ghi_chu']): loi.append('người khuất giữa phim làm mất cả phần sau')
    rg = np.random.default_rng(2); P0 = np.array([[x[:3] for x in f] for f in j['khop']], float); r = N.doc(N.ghi(P0+rg.normal(0, .015, P0.shape)))['P']; rung = lambda x: np.linalg.norm(np.diff(x[5:-5], n=3, axis=0), axis=-1).mean()
    if rung(r) > .12*rung(P0+rg.normal(0, .015, P0.shape)) or np.linalg.norm(r-P0, axis=-1).mean() > .03: loi.append(f'khử rung kém {rung(r):.4f}, lệch {np.linalg.norm(r-P0, axis=-1).mean():.3f}')
    K = N.kenh(N.doc(sua(nua_tren=[dict(tu=0, den=99)])), b.X).duong
    if max(K['chan_T'][:, 2].max(), np.ptp(K['chan_T'][:, :2], axis=0).max()) > .02: loi.append('chỉ thấy nửa người trên mà chân vẫn ngọ nguậy')
    g = N._ghim(np.stack([np.linspace(0, .5, 60), 0*np.zeros(60), np.zeros(60)], 1), np.ones(60, bool)); v = np.linalg.norm(np.diff(g[:, :2], axis=0), axis=1) > 1e-4
    if (v & (g[1:, 2] < .005) & (g[:-1, 2] < .005)).any() or not v.any(): loi.append('chân trôi trên mặt đất thay vì nhấc lên bước')
    # đi bộ có nhiễu như bắt từ video: lúc chân trụ, gót hoặc mũi phải đứng yên
    from scipy.ndimage import gaussian_filter1d
    a2 = p.dien_vien('anh_tuan', s=70); a2.di(0, s=76); k = a2._dung_san(); P0, g0 = N.tu_nhan_vat(a2.X, k['R'], k['pos'], k['h'], a2.co); P0, g0 = P0[:84], g0[:84]; nh = lambda *c: rg.normal(0, .012, c)+4*gaussian_filter1d(rg.normal(0, .03, c), 4, axis=0)
    F = g0[:, None]+P0[:, 29:33]; that = (np.linalg.norm(np.gradient(F[..., :2], axis=0), axis=2)*24 < .12) & (F[..., 2] < F[..., 2].min()+.03); that = np.stack([that[:, i] | that[:, i+2] for i in (0, 1)], 1)
    c2 = p.dien_vien('chi_linh', s=70); c2.lam(0, N.kenh(N.doc(N.ghi(P0+nh(84, 33, 3), goc=g0+.5*nh(84, 3))), c2.X)); k2 = c2._dung_san(); R = k2['R']; v = []; Z2 = quanh(LEN, k2['h'])      # đo ngoài đời: gốc vị trí cũng đi theo người
    for q, t_ in enumerate('TP'):
        l = c2.X.chi['chan_'+t_]; F = np.stack([R.diem(l.ban, np.array(l.got_diem)), R.diem(l.ban, np.array(l.mui_diem))], 1); F = (np.einsum('tij,tkj->tki', Z2, F)*c2.co+k2['pos'][:, None])[:84]; v.append(np.linalg.norm(np.gradient(F[..., :2], axis=0), axis=2).min(1)[12:76][that[12:76, q]]*24)
    print(f'chân trụ lết {np.concatenate(v).mean()*100:.2f} cm/s', file=sys.stderr)
    if np.concatenate(v).mean() > .13: loi.append(f'đi bộ theo tệp động tác mà chân lết {np.concatenate(v).mean()*100:.0f} cm/s')
    # động tác hết lúc đang ngồi: ngồi nguyên tới việc sau, đứng lên từ từ
    a3 = p.dien_vien('anh_tuan', s=70); a3.lam(0, [(0, dict(dang='đứng')), (1.2, dict(dang='ngồi xổm')), (4, dict(dang='ngồi xổm'))], den=4, bpm=60); k = a3._dung_san(); P0, g0 = N.tu_nhan_vat(a3.X, k['R'], k['pos'], k['h'], a3.co); d = N.doc(N.ghi(P0[:48], goc=g0[:48]))
    for viec in (None, 'di', 'nhay'):
        c3 = p.dien_vien('chi_linh', s=70); c3.lam(0, N.kenh(d, c3.X))
        if viec == 'di': c3.di(2.6, s=73)
        if viec == 'nhay': p.nhay('nhay_vui', [c3], t=2.6)
        z = lanh(c3)['R'].P[:, c3.X.so('dau'), 2]; len_ = np.diff(z[:95]).max()*24; cao_ = z[92]-z[45]
        if viec is None and abs(cao_) > .05: loi.append(f'hết động tác ngồi thì bật dậy {cao_:.2f} m')
        if viec and not (cao_ > .25 and len_ < 1.15): loi.append(f'ngồi rồi {viec}: đứng lên {cao_:.2f} m, nhanh {len_:.2f} m/s')
    # gập bụng, nằm duỗi chân: gối và cẳng chân không lật
    a4 = p.dien_vien('anh_tuan', s=70); a4.lam(0, [(0, dict(dang='nằm ngửa')), (1.2, dict(dang='ngồi bệt')), (2.4, dict(dang='nằm ngửa')), (4, dict(dang='nằm ngửa'))], den=4, bpm=60); k = a4._dung_san(); P0, g0 = N.tu_nhan_vat(a4.X, k['R'], k['pos'], k['h'], a4.co)
    c4 = p.dien_vien('chi_linh', s=70); c4.lam(0, N.kenh(N.doc(N.ghi(P0[6:84]+nh(78, 33, 3), goc=g0[6:84])), c4.X))
    for ten, c in (('thư viện', a4), ('bắt từ video', c4)):
        G = c._dung_san()['R'].G[10:70][:, [q for t_ in 'TP' for q in (c.X.chi['chan_'+t_].tren, c.X.chi['chan_'+t_].duoi, c.X.chi['tay_'+t_].ban)]]; goc_ = np.degrees(np.arccos(np.clip((np.einsum('tkij,tkij->tk', G[1:], G[:-1])-1)/2, -1, 1))).max()
        M = c._dung_san()['R'].ma_tran()[12:70:6, :, 2]; D, J, W = c._mau_da(); san_ = np.einsum('tvkj,vk,vj->tv', M[:, J], W, D).min(1)
        if san_.max() > .04 or san_.min() < -.04: loi.append(f'gập bụng ({ten}): thân cách sàn {san_.min():.2f} tới {san_.max():.2f} m')
        if goc_ > 45: loi.append(f'gập bụng ({ten}): tay chân lật {goc_:.0f} độ trong một khung')
    # người mặc váy, kể cả đầm dài: ngồi, nằm thì thân (không tính váy) sát sàn, không lơ lửng trên lớp vải
    for ten, ct in (('đầm dài', dict(mau='chi_linh', ma='thu_dam', ten='thu_dam', ao='dam_cong_chua')), ('váy ngắn', 'chi_linh')):
        for dang in ('ngồi bệt', 'ngồi xổm', 'nằm ngửa'):
            c6 = p.dien_vien(ct, s=70); c6.lam(0, [(0, dict(dang=dang)), (2, dict(dang=dang))], den=4, bpm=60); M = c6._dung_san()['R'].ma_tran()[24:70:6]; cao = np.inf
            for o in c6.luoi:
                g = [c6.X.so(v.name) for v in o.vertex_groups]
                for v in list(o.data.vertices)[::5]:
                    q = [(g[x.group], x.weight) for x in v.groups]
                    if not q or any(c6.X.ten[j].startswith('vay_') for j, _ in q): continue
                    cao = np.minimum(cao, sum(w*(M[:, j, 2]@np.array((*v.co, 1.))) for j, w in q)/sum(w for _, w in q))
            if np.max(cao) > .05 or np.min(cao) < -.05: loi.append(f'mặc {ten} {dang}: thân cách sàn {np.min(cao):.2f} tới {np.max(cao):.2f} m')
    c6 = p.dien_vien('cong_chua_sen', s=70); c6.lam(0, 'ngồi'); R = c6._dung_san()['R']; ch = min(float(R.diem(c6.X.chi['chan_'+t_].ban, np.array(c6.X.chi['chan_'+t_].got_diem))[50, 2]) for t_ in 'TP')
    if ch > .05: loi.append(f'mặc đầm dài mà ngồi thì người lơ lửng {ch:.2f} m')
    # tệp khớp bắt từ người quay thật: ngồi thì ngồi suốt qua chỗ cắt, hít đất không bật dậy, nhảy không lật tay chân
    for ten, thap_, cao_ in (('hai_nguoi_ngoi_cat_1', .6, .8), ('quy_va_hit_dat_2', .15, .5), ('nhay_dang_1', .7, 1.0)):
        c5 = p.dien_vien('anh_tuan', s=70); d = N.doc(os.path.join(G_, ten+'.dongtac.json')); c5.lam(0, N.kenh(d, c5.X)); R = c5._dung_san()['R']; m = min(len(d['P'])-3, 92); h = R.P[4:m, 0, 2]; g = R.G[4:m][:, [q for t_ in 'TP' for q in (c5.X.chi['chan_'+t_].duoi, c5.X.chi['tay_'+t_].ban)]]; lat = np.degrees(np.arccos(np.clip((np.einsum('tkij,tkij->tk', g[1:], g[:-1])-1)/2, -1, 1))).max()
        if h.min() < thap_ or h.max() > cao_ or lat > 50: loi.append(f'{ten}: hông {h.min():.2f} tới {h.max():.2f} m, lật {lat:.0f} độ')
    f = os.path.join(tam, 'hong.dongtac.json'); open(f, 'w').write('{hong'); sai('tệp hỏng', lambda: N.doc(f), 'hỏng'); sai('bốn chân', lambda: p.dien_vien('Ngựa Nâu', s=85).lam(1, t), 'không có hai tay'); p.hoan_tat()
print(json.dumps(dict(loi=loi), ensure_ascii=False))
