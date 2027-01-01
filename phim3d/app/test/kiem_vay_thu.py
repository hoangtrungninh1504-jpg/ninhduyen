"""Thú mặc váy phải luôn kín: quét mọi mẫu thú mặc váy và vài con tự tạo qua mọi động tác, điệu nhảy, cảm xúc, kiểu đi.

    python app/test/kiem_vay_thu.py [i/n | tên mẫu]        # chia n phần chạy song song;  XEM=1: in cả số đo
Ba điều phải đúng:
1. Dưới váy luôn có quần trong dài gần gối, cùng tông màu váy: không còn chỗ da, lông nào ở hông, đùi.
2. Gấu váy luôn nằm theo đùi, tính theo chiều dài đùi; váy lật ngược thì số này tụt xuống dưới không.
3. Đùi nằm trong váy, không đâm xuyên ra ngoài.
4. Mép gấu liền một vòng, không đỉnh nào bị kéo thành gai."""
import sys, os, math, warnings
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(G, 'nguon')); warnings.filterwarnings('ignore')
import numpy as np
from phim import Phim
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import con_vat as C, kho_nv, dong_tac as D, nhay_mua, thu_vien_dt, net_mat
A = np.array
GAU, XUYEN, GAI = .30, .25, .45
GAI_XOAC = .75      # một chân đá, hai đùi xoạc quá 50 độ: vải giữa hai chân căng ra là đúng
GAP_SAU, GAU_GAP, XUYEN_GAP = math.radians(125), .20, .65      # đùi co quá 125 độ là ép sát bụng, vải dồn nếp lẫn vào thân: chỉ cần gấu không lật
MAU = [(t, m) for t, m in C.mau_san().items() if C.du(m)[3].get('trang_phuc') == 'vay']; assert len(MAU) >= 3
_sua = lambda ten, **g: (lambda m: {'ma': 'thu_'+ten, 'loai': m['loai'], 'ten': ten, 'gia_tri': {**m['gia_tri'], 'trang_phuc': 'vay', **g}})
TU_TAO = [_sua(t, mau_ao='#e0567e', mau_quan='#e0567e')(C.mau_san()[t]) for t in ('Thỏ Bông', 'Kỳ Lân Mơ', 'Bướm Xuân')]      # người dùng đổi màu trên thân đã soi đạt
DAT = [t for t, m in C.mau_san().items() if C.mac_vay_duoc(C.du(m)[3])]; assert sorted(DAT) == sorted(['Thỏ Bông', 'Kỳ Lân Mơ', 'Bướm Xuân']), DAT      # thân khác chọn váy thì mặc yếm: soi hình thấy váy Cún, Mèo, Bò, Gấu Trúc còn rách khi nhào lộn
VIEC = [('lam', k) for k in [*D.THU_VIEN, *thu_vien_dt.KHO] if k[:2] != '4 ' and k.split()[0] not in ('chim', 'cá', 'côn')]+[('dang', k) for k in D.DANG]+[('chan', k) for k in D.CHAN_HANG]+[('nhay', k) for k in nhay_mua.DIEU if k != 'bon_chan']+[('cam_xuc', k) for k in net_mat.NET]+[('di', k) for k in ('di', 'chay', 'ron_ren', 'nhun_nhay', 'hung_dung', 'met')]
NGAN = [v for v in VIEC if v[1] in ('ngồi', 'nhảy lên', 'đá bóng', 'nhào lộn', 'lộn trên không', 'đứng thở', 'chạy', 'chay', 'di', 'lăn', 'ngã')]+[v for v in VIEC if v[0] in ('dang', 'chan')]
a = sys.argv[1] if len(sys.argv) > 1 else '1/1'; loi, bang, bo = [], [], []
VIEC = [v for v in VIEC if not os.environ.get('VIEC') or v[1] in os.environ['VIEC'].split(',')]
HET = [(t, v) for t, _ in MAU for v in VIEC]+[(i, v) for i in range(len(TU_TAO)) for v in NGAN]
if '/' in a: i_, n_ = map(int, a.split('/')); CAP = HET[i_-1::n_]
else: CAP = [(int(a) if a.isdigit() else a, v) for v in VIEC]
if os.environ.get('VAY_HONG'): import vay_thu; vay_thu.xoay = lambda *q: {}      # thử chính bài kiểm: tắt khung váy thì phải trượt


def chuan_bi(x, g):
    """Tách mặt váy theo hình lúc đứng, không dựa vào tên khớp."""
    o, w = x.t.da[0]; V = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); kh = x.t.r['khop']; zh, zg, xh = kh['hang_T'][2], kh['goi_T'][2], kh['hang_T'][0]; ten = [k for k in w if k in x.X.ten]; W = np.stack([np.asarray(w[k], float) for k in ten], 1)
    S = zh/(.20+.20*g['chan_dai']); dt, bo = .40*g['than_dai'], g['than_beo']; q = V/S; h, k_ = zh/S, zg/S; z0, z1 = h+dt*.30+.03, k_+.02; t = np.clip((z0-q[:, 2])/(z0-z1), 0, 1.1); r = (.150*bo+.004)*(1-t)+.262*(.6+.4*bo)*t
    vay = (abs(np.hypot(q[:, 0], q[:, 1]*1.10)-r*(1+.030*np.cos(11*np.arctan2(q[:, 0], -q[:, 1]))*np.clip(t, 0, 1))) < .022) & (q[:, 2] > z1-.006) & (q[:, 2] < h+.03); dui = W[:, [k.startswith('hang_') for k in ten]].sum(1)
    T = np.empty(len(o.data.polygons)*3, 'i'); o.data.polygons.foreach_get('vertices', T); T = T.reshape(-1, 3); mau = np.empty(len(T)*12, 'f'); o.data.color_attributes['Mau'].data.foreach_get('color', mau); mau = mau.reshape(-1, 3, 4)[:, :, :3].mean(1); mv = vay[T].all(1); u = zh-zg; K = V[T].mean(1)
    than = W[:, [k.startswith(('hang_', 'hong', 'goi_')) for k in ten]].sum(1); qv = ~vay[T].any(1) & (abs(K[:, 0]) < xh*3) & (np.hypot(K[:, 0], K[:, 1]*1.1) < .93*S*np.interp(K[:, 2]/S, [z1, z0], [.262*(.6+.4*bo), .150*bo+.004])) & (K[:, 2] > zg+.040*S+.03*u) & (K[:, 2] < zh+.05*S) & (than[T].min(1) > .6); dv = qv & (dui[T].min(1) > .3)      # qv: mông, đùi khuất dưới váy, trên gấu quần; dv: riêng đùi
    return dict(V=V, W=W, I=[x.X.so(k) for k in ten], T=T, mv=mv, mau=mau, qv=qv, dv=dv, zh=zh, zg=zg, u=u, xh=xh, mq=A(C.ma_mau(g['mau_quan'])))


def kiem_quan(ten, c):
    m = c['mau'][c['qv']]
    if len(m) < 60: loi.append(f'{ten}: không đo được đùi dưới váy ({len(m)} mảng)'); return
    k = (m@c['mq'])/(c['mq']@c['mq']); lech = np.linalg.norm(m-k[:, None]*c['mq'], axis=1)/np.linalg.norm(c['mq']); tran = ((lech > .12) | (k < .6) | (k > 1.05)).mean(); print(f'   {ten}: {len(m)} mảng mông, đùi dưới váy, {tran*100:.1f}% không có quần')
    if tran > .02: loi.append(f'{ten}: {tran*100:.0f}% đùi dưới váy không có quần trong')


def do(x, c, so):
    R = x._dung_san()['R']; M = R.ma_tran(); X = x.X; kq = []; gau = np.unique(c['T'][c['mv']]); z = c['V'][gau, 2]; H = gau[z < z.min()+.20*c['u']]; az = np.degrees(np.arctan2(c['V'][:, 0], -c['V'][:, 1])); TV = c['T'][c['mv']]; E = c['T'][c['V'][c['T']][:, :, 2].min(1) < z.min()+.25*c['u']]; E = E[np.isin(E, H).any(1)]; E = np.r_[E[:, :2], E[:, 1:]]; dai = lambda Q: np.linalg.norm(Q[E[:, 0]]-Q[E[:, 1]], axis=1); L0 = dai(c['V']); qs = np.unique(c['T'][c['dv']])[::3]
    for f in np.unique(np.linspace(4, len(M)-3, so).astype(int)):
        P = np.einsum('vj,jab,vb->va', c['W'], M[f][c['I']], np.c_[c['V'], np.ones(len(c['V']))], optimize=True); d = {t: (R.P[f, X.so('hang_'+t)], R.P[f, X.so('goi_'+t)]) for t in 'TP'}; hg = (d['T'][0]+d['P'][0])/2; gg = (d['T'][1]+d['P'][1])/2; h = R.G[f, X.so('hong')]@A((0, 0, -1.)); g = 9.
        for t, dau in (('T', 1), ('P', -1)): i = H[(az[H]*dau > 40) & (az[H]*dau < 120)]; a_, b = d[t]; g = min(g, float(np.percentile((P[i]-a_)@(b-a_), 5)/((b-a_)@(b-a_))))
        for i in (H[abs(az[H]) < 25], H[abs(az[H]) > 155]): g = min(g, float(np.percentile(np.max([(P[i]-hg)@(gg-hg)/max((gg-hg)@(gg-hg), .3*c['u']**2), ((P[i]-hg)@h)/c['u'], *[(P[i]-hg)@(b-a_)/((b-a_)@(b-a_)) for a_, b in d.values()]], 0), 5)))
        cay = BVHTree.FromPolygons(P.tolist(), TV.tolist()); choi = tong = 0
        for j in qs:      # đi từ giữa đùi ra mặt quần mà gặp váy trước là đâm xuyên
            if abs(c['V'][j, 0]) < .45*c['xh']: continue
            a_, b = d['T' if c['V'][j, 0] > 0 else 'P']; e = b-a_; r = P[j]-a_-e*np.clip((P[j]-a_)@e/(e@e), 0, 1); l = np.linalg.norm(r)
            if l < 1e-4: continue
            tong += 1; choi += cay.ray_cast(Vector(P[j]-r*.9), Vector(r/l), l*.9-.004)[0] is not None
        kq.append((any(math.acos(max(-1, min(1, (b-a_)@h/np.linalg.norm(b-a_)))) > GAP_SAU for a_, b in d.values()), g, choi/max(tong, 1), int(f), float((dai(P)-L0).max()/c['u'])*GAI/(GAI_XOAC if math.degrees(math.acos(max(-1, min(1, (lambda p, q: p@q/np.linalg.norm(p)/np.linalg.norm(q))(*[b-a_ for a_, b in d.values()]))))) > 50 else GAI)))
    return kq


cu = None
for m, (loai, k) in sorted(CAP, key=lambda q: (str(q[0]), q[1][0] == 'nhay')):
    if (m, loai == 'nhay') != cu:
        cu = m, loai == 'nhay'; canh = Phim('phong', giay=16 if loai == 'nhay' else 4.); ct = TU_TAO[m] if isinstance(m, int) else dict(C.mau_san()[m]); x = canh.dien_vien(ct if isinstance(m, int) else m, s=94); ten = ct['ten']; g = C.du(ct)[3]; c = chuan_bi(x, {**C.CHUNG, **g})
        if not cu[1]: kiem_quan(ten, c)
    x.lenh, x.di_, x.ke, x.cat, x.lui, x.hat_, x.quay_, x._kq = [], [], [], [], [], [], [], None
    try:
        if loai == 'lam': x.lam(.1, k, den=3.9)
        elif loai == 'dang': x.lam(.1, [(0, dict(dang=k)), (1, dict(dang=k))], bpm=60, den=3.9)
        elif loai == 'chan': x.lam(.1, [(0, {}), (1, dict(chan_T=k)), (2, {}), (3, dict(chan_P=k))], bpm=100, den=3.9)
        elif loai == 'nhay': canh.nhay(k, [x], .1)
        elif loai == 'cam_xuc': x.cam_xuc(.1, k)
        else: x.di(.1, s=97, kieu=k)
        kq = do(x, c, 30 if loai == 'nhay' else 14)
    except (ValueError, KeyError) as e: bo.append(f'{ten} {loai} {k}: {str(e)[:90]}'); continue
    for sau, gm, xm, chu in ((False, GAU, XUYEN, ''), (True, GAU_GAP, XUYEN_GAP, ' (co sát bụng)')):
        q = [z for z in kq if z[0] == sau]
        if not q: continue
        g_, v, f = min(z[1] for z in q), *max((z[2], z[3]) for z in q); gai = max(z[4] for z in q); bang.append((g_, v, f'{ten} {loai} {k}{chu} khung {f}', gai))
        if gai > GAI: loi.append(f'{ten}, {loai} {k}{chu}: mép gấu bị kéo thành gai dài {gai:.2f} chiều dài đùi')
        if g_ < gm: loi.append(f'{ten}, {loai} {k}{chu}: gấu váy chỉ tới {g_:.2f} chiều dài đùi')
        if v > xm: loi.append(f'{ten}, {loai} {k}{chu}: {v*100:.0f}% đùi đâm xuyên váy (khung {f})')
for z in sorted(bang)[:8]+sorted(bang, key=lambda z: -z[1])[:8] if not os.environ.get('XEM') else bang: print(f'   gấu {z[0]:.2f}  xuyên {z[1]*100:.0f}%  gai {z[3]:.2f}  {z[2]}')
if bang: print('   gai dài nhất', *max((round(z[3], 2), z[2]) for z in bang))
for z in bo: print('BỎ QUA', z)
for z in loi: print('LỖI', z)
print(f'XONG {len(CAP)} cảnh, {len(loi)} lỗi, {len(bo)} bỏ qua', flush=True); os._exit(bool(loi))
