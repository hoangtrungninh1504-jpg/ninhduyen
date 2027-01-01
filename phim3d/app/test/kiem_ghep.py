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
    sai('thú bốn chân bắt tay', lambda: p.tuong_tac('bat_tay', 1, a, p.dien_vien('Ngựa Nâu', s=85)), 'không có đủ hai tay'); sai('điệu lạ', lambda: p.nhay('dieu_la', nhom), 'điệu'); p.hoan_tat()
if phan == 'tep':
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
    f = os.path.join(tam, 'hong.dongtac.json'); open(f, 'w').write('{hong'); sai('tệp hỏng', lambda: N.doc(f), 'hỏng'); sai('bốn chân', lambda: p.dien_vien('Ngựa Nâu', s=85).lam(1, t), 'không có hai tay'); p.hoan_tat()
print(json.dumps(dict(loi=loi), ensure_ascii=False))
