"""Thú mặc váy phải luôn kín: quét mọi mẫu thú mặc váy và vài con tự tạo qua mọi động tác, điệu nhảy, cảm xúc, kiểu đi.

    python app/test/kiem_vay_thu.py [i/n | tên mẫu | doi_ao]        # chia n phần chạy song song;  XEM=1: in cả số đo
Sáu điều phải đúng:
1. Dưới váy luôn có quần trong dài gần gối, cùng tông màu váy: không còn chỗ da, lông nào ở hông, đùi.
2. Gấu váy luôn nằm theo đùi, tính theo chiều dài đùi; váy lật ngược thì số này tụt xuống dưới không.
3. Đùi nằm trong váy, không đâm xuyên ra ngoài.
4. Mép gấu liền một vòng, không đỉnh nào bị kéo thành gai.
5. Mặt váy không có lỗ: đứng nhìn từ mọi phía đều gặp vải, trừ chỗ đuôi; lưới váy liền một tấm.
6. Khi diễn thân không nhô ra ngoài vải, bàn chân không chọc qua váy, nhất là lúc chạy và lúc thụp xuống lấy đà lộn."""
import sys, os, math, warnings
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(G, 'nguon')); warnings.filterwarnings('ignore')
import numpy as np
from phim import Phim
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
import con_vat as C, kho_nv, dong_tac as D, nhay_mua, thu_vien_dt, net_mat
A = np.array
GAU, XUYEN, GAI = .30, .25, .45
LO, CHAN, CHAN_KHUNG = .12, .20, .08      # phần mặt váy bị thân nhô ra che; phần da ống chân, bàn chân cắt qua vải ở khung xấu nhất; tỉ lệ khung có chân chọc váy
GAI_XOAC = .75      # một chân đá, hai đùi xoạc quá 50 độ: vải giữa hai chân căng ra là đúng
GAP_SAU, GAU_GAP, XUYEN_GAP = math.radians(125), .20, .65      # đùi co quá 125 độ là ép sát bụng, vải dồn nếp lẫn vào thân: chỉ cần gấu không lật
MAU = [(t, m) for t, m in C.mau_san().items() if C.du(m)[3].get('trang_phuc') == 'vay']; assert len(MAU) >= 3
_sua = lambda ten, **g: (lambda m: {'ma': 'thu_'+ten, 'loai': m['loai'], 'ten': ten, 'gia_tri': {**m['gia_tri'], 'trang_phuc': 'vay', **g}})
TU_TAO = [_sua(t, mau_ao='#e0567e', mau_quan='#e0567e')(C.mau_san()[t]) for t in ('Cún Đốm', 'Mèo Mướp', 'Bò Sữa Tươi', 'Gấu Trúc Non')]      # người dùng đổi sang váy trên thân đã soi đạt
_goc = lambda ten, moi, **g: (lambda m: {**m, 'ma': 'thu_'+moi.replace(' ', '_'), 'ten': moi, 'gia_tri': {**m['gia_tri'], 'trang_phuc': 'vay', **g}})(C.mau_san()[ten])
DUNG = [(t, m['gia_tri']) for t, m in C.mau_san().items() if m['loai'] in ('hai_chan', 'con_trung')]
DOI = [_goc(t, t+' mặc váy') for t, g in DUNG if C.mac_vay_duoc(g) and g.get('trang_phuc') != 'vay' and t not in ('Cún Đốm', 'Mèo Mướp', 'Bò Sữa Tươi', 'Gấu Trúc Non')]
RIA = [_goc('Heo Hồng', 'Heo béo lùn', than_beo=1.35, bung=1., tay_chan_to=1.3, duoi='to'), _goc('Hươu Cao Ráo', 'Hươu gầy cao', than_beo=.85, bung=0., chan_dai=1.05, tay_chan_to=.75, duoi='soc', duoi_to=1.5), _goc('Ong Mật', 'Ong béo cao', than_beo=1.35, bung=1., chan_dai=1.05, duoi='quat'),
       _goc('Cún Đốm', 'Cún gầy', than_beo=.85, tay_chan_to=.95, duoi='ngua'), _goc('Thỏ Bông', 'Thỏ dài lưng', than_beo=1.35, than_dai=1.4, tay_chan_to=.75)]      # các góc của khoảng vóc trong con_vat.VAY_VOC
TU_TAO += DOI+RIA; assert all(C.mac_vay_duoc(C.du(m)[3]) for m in TU_TAO)
VIEC = [('lam', k) for k in [*D.THU_VIEN, *thu_vien_dt.KHO] if k[:2] != '4 ' and k.split()[0] not in ('chim', 'cá', 'côn')]+[('dang', k) for k in D.DANG]+[('chan', k) for k in D.CHAN_HANG]+[('nhay', k) for k in nhay_mua.DIEU if k != 'bon_chan']+[('cam_xuc', k) for k in net_mat.NET]+[('di', k) for k in ('di', 'chay', 'chay nhanh', 'ron_ren', 'nhun_nhay', 'hung_dung', 'met')]+[('chay_lon', 'chạy rồi nhào lộn')]
NGAN = [v for v in VIEC if v[1] in ('ngồi', 'nhảy lên', 'đá bóng', 'chạy rồi nhào lộn', 'chay nhanh', 'nhào lộn', 'lộn trên không', 'đứng thở', 'chạy', 'chay', 'di', 'lăn', 'ngã')]+[v for v in VIEC if v[0] in ('dang', 'chan')]
a = sys.argv[1] if len(sys.argv) > 1 else '1/1'; loi, bang, bo, thung, bang2 = [], [], [], [], []
VIEC = [v for v in VIEC if not os.environ.get('VIEC') or v[1] in os.environ['VIEC'].split(',')]
VUA = [v for v in VIEC if v[1] in ('ngồi', 'nhảy lên', 'chạy rồi nhào lộn')]
HET = [(t, v) for t, _ in MAU for v in VIEC]+[(i, v) for i in range(len(TU_TAO)) for v in (NGAN if i < 4 else VUA)]
if '/' in a:      # mẫu mặc váy sẵn chia theo động tác, con khác chia trọn con để khỏi dựng lại nhiều lần
    i_, n_ = map(int, a.split('/')); CAP = [q for q in HET if isinstance(q[0], str)][i_-1::n_]+[q for q in HET if not isinstance(q[0], str) and q[0] % n_ == i_-1]
elif a == 'doi_ao': CAP = []
else: CAP = [(int(a) if a.isdigit() else a, v) for v in VIEC]
if os.environ.get('VAY_HONG'): import vay_thu; vay_thu.xoay = lambda *q: {}      # thử chính bài kiểm: tắt khung váy thì phải trượt


def chuan_bi(x, g):
    """Gộp da và tấm váy; nhận mặt váy theo lưới riêng, bản cũ nặn chung thì nhận theo hình lúc đứng, không dựa vào tên khớp."""
    VV, WW, TT, MM, tam, ten, d0 = [], [], [], [], [], x.X.ten, 0
    for k, (o, w) in enumerate(x.t.da):
        rieng = o.name.split('.')[0].endswith('_vay')
        if k and not rieng: continue
        V = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); T = np.empty(len(o.data.polygons)*3, 'i'); o.data.polygons.foreach_get('vertices', T); mau = np.empty(len(T)*4, 'f'); o.data.color_attributes['Mau'].data.foreach_get('color', mau)
        VV.append(V); WW.append(np.stack([np.asarray(w.get(n, np.zeros(len(V))), float) for n in ten], 1)); TT.append(T.reshape(-1, 3)+d0); MM.append(mau.reshape(-1, 3, 4)[:, :, :3].mean(1)); tam.append(np.full(len(T)//3, rieng)); d0 += len(V)
    V, W, T, mau, tam = (np.concatenate(q) for q in (VV, WW, TT, MM, tam)); dung = np.flatnonzero(W.max(0) > 0); W = W[:, dung]; ten = [ten[i] for i in dung]; kh = x.t.r['khop']; zh, zg, xh = kh['hang_T'][2], kh['goi_T'][2], kh['hang_T'][0]; khop = lambda *k: W[:, [n.startswith(k) for n in ten]].sum(1)
    S = zh/(.20+.20*g['chan_dai']); dt, bo = .40*g['than_dai'], g['than_beo']; q = V/S; h, k_ = zh/S, zg/S; z0, z1 = h+dt*.30+.03, k_+.02; lau = h+dt*.30-.055; dui = khop('hang_'); u = zh-zg; K = V[T].mean(1)
    if tam.any(): mv = tam
    else: t = np.clip((z0-q[:, 2])/(z0-z1), 0, 1.1); r = (.150*bo+.004)*(1-t)+.262*(.6+.4*bo)*t; vay = (abs(np.hypot(q[:, 0], q[:, 1]*1.10)-r*(1+.030*np.cos(11*np.arctan2(q[:, 0], -q[:, 1]))*np.clip(t, 0, 1))) < .022) & (q[:, 2] > z1-.006) & (q[:, 2] < h+.03); mv = vay[T].all(1)
    than = khop('hang_', 'hong', 'goi_'); khac = (khop('duoi_', 'vai', 'khuyu', 'co_tay', 'ban_tay', 'ngon', 'canh') > .15)[T].any(1); qv = ~mv & (abs(K[:, 0]) < xh*3) & (np.hypot(K[:, 0], K[:, 1]*1.1) < .93*S*np.interp(K[:, 2]/S, [z1, z0], [.262*(.6+.4*bo), .150*bo+.004])) & (K[:, 2] > zg+.040*S+.03*u) & (K[:, 2] < zh+.05*S) & (than[T].min(1) > .6); dv = qv & (dui[T].min(1) > .3)      # qv: mông, đùi khuất dưới váy, trên gấu quần; dv: riêng đùi
    kin = ~mv & ~khac & (K[:, 2] > (z1+.01)*S) & (K[:, 2] < (lau-.02)*S)      # bụng, mông, đùi phải khuất hẳn dưới váy
    chan = np.flatnonzero(~mv & (khop('goi_', 'co_chan_', 'mui_chan_')[T].min(1) > .9) & (V[T][:, :, 2].max(1) < zg-.04*S))      # từ dưới gối trở xuống
    return dict(V=V, W=W, I=[x.X.so(k) for k in ten], T=T, mv=mv, mau=mau, qv=qv, dv=dv, kin=kin, chan=chan, khac=khac, rieng=tam.any(), zh=zh, zg=zg, u=u, xh=xh, S=S, z1=z1*S, lau=lau*S, mq=A(C.ma_mau(g['mau_quan'])), mp=A(C.ma_mau(g['mau_phu_kien'])))


def kiem_lo(ten, c):
    """Lúc đứng: nhìn từ ngoài vào, từ gấu áo tới gấu váy chỗ nào cũng phải gặp vải, trừ chỗ đuôi, tay. Lưới váy phải liền một tấm. Ghi lại các điểm trên vải để đo khi diễn."""
    V, T, S = c['V'], c['T'], c['S']; cay = BVHTree.FromPolygons(V.tolist(), T.tolist()); tong = lo = 0; diem, cao = [], []; vai = c['mv'] | (np.minimum(abs(c['mau']-c['mq']).max(1), abs(c['mau']-c['mp']).max(1)) < .01)
    for z in np.r_[c['z1']+.015*S, np.linspace(c['z1']+.03*S, c['lau']-.035*S, 9)]:
        for a in np.arange(0, 360, 5)+2.5:
            r = A((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)); q, _, j, _ = cay.ray_cast(Vector(r*S+A((0, 0, z))), Vector(-r), S)
            if j is not None and c['khac'][j]: continue
            tong += 1
            if j is None or not vai[j] or (A(q)[:2]@r[:2]) < .09*S: lo += 1; cao.append(z); continue
            B = np.linalg.lstsq(np.r_[V[T[j]].T, np.ones((1, 3))], np.r_[A(q), 1], rcond=None)[0]; diem.append((j, B))
    if c['rieng']:
        t = T[c['mv']]; e, so = np.unique(np.sort(np.r_[t[:, :2], t[:, 1:], t[:, [2, 0]]], 1), axis=0, return_counts=True); d = np.unique(t); n = connected_components(csr_matrix((np.ones(len(e)), (np.searchsorted(d, e[:, 0]), np.searchsorted(d, e[:, 1]))), (len(d),)*2), False)[0]
        if (so != 2).any() or n != 1 or len(d)-len(e)+len(t) != 0: loi.append(f'{ten}: lưới váy không liền một vòng: {(so != 2).sum()} cạnh hở, {n} mảnh, số Ơle {len(d)-len(e)+len(t)}')
    print(f'   {ten}: {lo}/{tong} chỗ nhìn lọt qua mặt váy lúc đứng')
    if lo: loi.append(f'{ten}: mặt váy thủng {lo}/{tong} chỗ lúc đứng, cách gấu {min(cao)/S-c["z1"]/S:.2f} tới {max(cao)/S-c["z1"]/S:.2f}')
    for k, q in (('vay', c['mv']), ('kin', c['kin']), ('chan', c['chan'])): u, i = np.unique(T[q], return_inverse=True); c['gon_'+k] = u, i.reshape(-1, 3).tolist()
    c['dj'] = A([j for j, _ in diem])[::3]; c['db'] = A([b for _, b in diem])[::3]


def kiem_quan(ten, c):
    m = c['mau'][c['qv']]
    if len(m) < 60: loi.append(f'{ten}: không đo được đùi dưới váy ({len(m)} mảng)'); return
    k = (m@c['mq'])/(c['mq']@c['mq']); lech = np.linalg.norm(m-k[:, None]*c['mq'], axis=1)/np.linalg.norm(c['mq']); tran = ((lech > .12) | (k < .6) | (k > 1.05)).mean(); print(f'   {ten}: {len(m)} mảng mông, đùi dưới váy, {tran*100:.1f}% không có quần')
    if tran > .02: loi.append(f'{ten}: {tran*100:.0f}% đùi dưới váy không có quần trong')


def cay_bvh(P, u, tg): return BVHTree.FromPolygons(P[u].tolist(), tg)


def do(x, c, so, het):
    R = x._dung_san()['R']; M = R.ma_tran(); X = x.X; kq = []; thung.clear(); gau = np.unique(c['T'][c['mv']]); z = c['V'][gau, 2]; H = gau[z < z.min()+.20*c['u']]; az = np.degrees(np.arctan2(c['V'][:, 0], -c['V'][:, 1])); TV = c['T'][c['mv']]; E = c['T'][c['V'][c['T']][:, :, 2].min(1) < z.min()+.25*c['u']]; E = E[np.isin(E, H).any(1)]; E = np.r_[E[:, :2], E[:, 1:]]; dai = lambda Q: np.linalg.norm(Q[E[:, 0]]-Q[E[:, 1]], axis=1); L0 = dai(c['V']); qs = np.unique(c['T'][c['dv']])[::3]
    can = np.union1d(c['T'][c['mv'] | c['kin'] | c['dv']], np.r_[c['T'][c['chan']].ravel(), E.ravel()]); Wc, Vc, P = c['W'][can], c['V'][can], np.zeros(c['V'].shape)      # chỉ nắn các đỉnh cần đo
    for f in np.unique(np.linspace(4, min(len(M)-3, het), so).astype(int)):
        B_ = (Wc@M[f][c['I']][:, :3].reshape(len(c['I']), 12)).reshape(-1, 3, 4); P[can] = (B_[:, :, :3]*Vc[:, None]).sum(2)+B_[:, :, 3]; d = {t: (R.P[f, X.so('hang_'+t)], R.P[f, X.so('goi_'+t)]) for t in 'TP'}; hg = (d['T'][0]+d['P'][0])/2; gg = (d['T'][1]+d['P'][1])/2; h = R.G[f, X.so('hong')]@A((0, 0, -1.)); g = 9.
        for t, dau in (('T', 1), ('P', -1)): i = H[(az[H]*dau > 40) & (az[H]*dau < 120)]; a_, b = d[t]; g = min(g, float(np.percentile((P[i]-a_)@(b-a_), 5)/((b-a_)@(b-a_))))
        for i in (H[abs(az[H]) < 25], H[abs(az[H]) > 155]): g = min(g, float(np.percentile(np.max([(P[i]-hg)@(gg-hg)/max((gg-hg)@(gg-hg), .3*c['u']**2), ((P[i]-hg)@h)/c['u'], *[(P[i]-hg)@(b-a_)/((b-a_)@(b-a_)) for a_, b in d.values()]], 0), 5)))
        cay = cay_bvh(P, *c['gon_vay']); choi = tong = 0
        Q = P[c['T'][c['dj']]]; N = np.cross(Q[:, 1]-Q[:, 0], Q[:, 2]-Q[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; Q = np.einsum('ij,ijk->ik', c['db'], Q); tk = cay_bvh(P, *c['gon_kin']); lo = 0
        for p_, n_ in zip(Q, N): _, m_, _, _ = tk.ray_cast(Vector(p_+n_*.002*c['S']), Vector(n_), .12*c['S']); lo += m_ is not None and m_.dot(Vector(n_)) > 0      # vải nằm lọt trong thân: nhìn vào thấy da thay vì thấy váy
        cat = cay_bvh(P, *c['gon_chan']).overlap(cay); chan = len({j for j, _ in cat})/len(c['chan'])      # ống chân, bàn chân cắt ngang mặt vải: chân chọc qua váy
        thung.append((lo/len(Q), chan, int(f)))
        for j in qs:      # đi từ giữa đùi ra mặt quần mà gặp váy trước là đâm xuyên
            if abs(c['V'][j, 0]) < .45*c['xh']: continue
            a_, b = d['T' if c['V'][j, 0] > 0 else 'P']; e = b-a_; r = P[j]-a_-e*np.clip((P[j]-a_)@e/(e@e), 0, 1); l = np.linalg.norm(r)
            if l < 1e-4: continue
            tong += 1; choi += cay.ray_cast(Vector(P[j]-r*.9), Vector(r/l), l*.9-.004)[0] is not None
        kq.append((any(math.acos(max(-1, min(1, (b-a_)@h/np.linalg.norm(b-a_)))) > GAP_SAU for a_, b in d.values()), g, choi/max(tong, 1), int(f), float((dai(P)-L0).max()/c['u'])*GAI/(GAI_XOAC if math.degrees(math.acos(max(-1, min(1, (lambda p, q: p@q/np.linalg.norm(p)/np.linalg.norm(q))(*[b-a_ for a_, b in d.values()]))))) > 50 else GAI)))
    return kq


def kiem_doi_ao():
    """Vóc chưa mặc váy được thì mặc yếm mang đúng màu áo người dùng chọn, và app nhắc đúng một lần; thân ngả trước vẫn hiện đồ."""
    import dien_vien; nhac = []; dien_vien.canh_bao = nhac.append; canh = Phim('phong', giay=2); hong_ = '#ff4fa0'
    def co(ten, **g): m = C.mau_san()[ten]; nhac.clear(); x = canh.dien_vien({'ma': f'doi_{len(canh.nv)}', 'loai': m['loai'], 'ten': ten, 'gia_tri': {**m['gia_tri'], 'mau_ao': hong_, 'mau_quan': '#20d0c0', **g}}, s=94+len(canh.nv)); x._dung_san(); x._kq = None; x._dung_san(); c = [q for o, _ in x.t.da for q in [np.empty(len(o.data.polygons)*12, 'f')] if 'Mau' in o.data.color_attributes and not o.data.color_attributes['Mau'].data.foreach_get('color', q)]; M = np.concatenate(c).reshape(-1, 4)[:, :3]; return {k: float((abs(M-A(C.ma_mau(k))).max(1) < .02).mean()) for k in (hong_, '#20d0c0')}, [n for n in nhac if ten in n]
    q, n = co('Hổ Lửa', trang_phuc='vay', nga_truoc=.95)
    if q[hong_] < .05 or q['#20d0c0'] > .001: loi.append(f'Hổ Lửa: yếm thay váy không mang màu áo đã chọn {q}')
    if len(n) != 1 or 'váy' not in n[0]: loi.append(f'Hổ Lửa: đổi váy sang yếm phải nhắc đúng một lần, đang nhắc {n}')
    for k in ('vay', 'yem', 'ao_quan'):      # váy thì đổi sang yếm hồng và nhắc, món khác mặc đúng món đã chọn
        q, n = co('Khủng Long Bạo Chúa Nhí', trang_phuc=k)
        if q[hong_ if k == 'vay' else '#20d0c0'] < .03 or len(n) != (k == 'vay'): loi.append(f'Khủng Long Bạo Chúa Nhí chọn {k}: không hiện đồ {q} {n}')
    q, n = co('Ngỗng Quàng Quạc', trang_phuc='yem')
    if len(n) != 1: loi.append(f'Ngỗng Quàng Quạc: không mặc được đồ thì phải nhắc một lần, đang nhắc {n}')


if a in ('1/1', 'doi_ao'): kiem_doi_ao()
cu = None
dai = lambda m, loai: 16 if loai == 'nhay' else 6 if loai == 'chay_lon' or isinstance(m, int) and m > 3 else 4      # con tự tạo diễn chung một cảnh cho đỡ dựng lại
for m, (loai, k) in sorted(CAP, key=lambda q: (str(q[0]), dai(q[0], q[1][0]))):
    if (m, dai(m, loai)) != cu:
        cu = m, dai(m, loai); canh = Phim('phong', giay=cu[1]); ct = TU_TAO[m] if isinstance(m, int) else dict(C.mau_san()[m]); x = canh.dien_vien(ct if isinstance(m, int) else m, s=94); ten = ct['ten']; g = C.du(ct)[3]; c = chuan_bi(x, {**C.CHUNG, **g})
        loi_truoc = len(loi); kiem_quan(ten, c); kiem_lo(ten, c)
        if cu[1] != 4 and any(q[0] == m and dai(m, q[1][0]) == 4 for q in CAP): del loi[loi_truoc:]      # đã báo ở lượt trước
    x.lenh, x.di_, x.ke, x.cat, x.lui, x.hat_, x.quay_, x._kq = [], [], [], [], [], [], [], None
    try:
        if loai == 'lam': x.lam(.1, k, den=3.9)
        elif loai == 'dang': x.lam(.1, [(0, dict(dang=k)), (1, dict(dang=k))], bpm=60, den=3.9)
        elif loai == 'chan': x.lam(.1, [(0, {}), (1, dict(chan_T=k)), (2, {}), (3, dict(chan_P=k))], bpm=100, den=3.9)
        elif loai == 'nhay': canh.nhay(k, [x], .1)
        elif loai == 'chay_lon': x.di(.2, s=102, den=3, kieu='chay'); x.lam(3.3, 'nhào lộn', den=5.4)
        elif loai == 'cam_xuc': x.cam_xuc(.1, k)
        else: x.di(.1, s=104 if 'nhanh' in k else 97, den=3.9, kieu=k.split(' nhanh')[0])      # nhanh: sải dài, gót hất cao sau lưng váy
        kq = do(x, c, 30 if loai == 'nhay' else 24 if loai == 'di' else 62 if loai == 'chay_lon' else 14, 96 if dai(m, loai) == 6 and loai != 'chay_lon' else 999)
    except (ValueError, KeyError) as e: bo.append(f'{ten} {loai} {k}: {str(e)[:90]}'); continue
    lo_, xau, ti = max(z[0] for z in thung), max(thung, key=lambda z: z[1]), float(np.mean([z[1] > .03 for z in thung])); bang2.append((lo_, xau[1], xau[2], f'{ten} {loai} {k}', ti))
    if lo_ > LO: loi.append(f'{ten}, {loai} {k}: thân nhô ra che {lo_*100:.0f}% mặt váy')
    if xau[1] > CHAN or len(thung) > 20 and ti > CHAN_KHUNG: loi.append(f'{ten}, {loai} {k}: chân chọc qua váy ở {ti*100:.0f}% khung, nặng nhất {xau[1]*100:.0f}% da chân (khung {xau[2]})')
    for sau, gm, xm, chu in ((False, GAU, XUYEN, ''), (True, GAU_GAP, XUYEN_GAP, ' (co sát bụng)')):
        q = [z for z in kq if z[0] == sau]
        if not q: continue
        g_, v, f = min(z[1] for z in q), *max((z[2], z[3]) for z in q); gai = max(z[4] for z in q); bang.append((g_, v, f'{ten} {loai} {k}{chu} khung {f}', gai))
        if gai > GAI: loi.append(f'{ten}, {loai} {k}{chu}: mép gấu bị kéo thành gai dài {gai:.2f} chiều dài đùi')
        if g_ < gm: loi.append(f'{ten}, {loai} {k}{chu}: gấu váy chỉ tới {g_:.2f} chiều dài đùi')
        if v > xm: loi.append(f'{ten}, {loai} {k}{chu}: {v*100:.0f}% đùi đâm xuyên váy (khung {f})')
for z in sorted(bang)[:8]+sorted(bang, key=lambda z: -z[1])[:8] if not os.environ.get('XEM') else bang: print(f'   gấu {z[0]:.2f}  xuyên {z[1]*100:.0f}%  gai {z[3]:.2f}  {z[2]}')
if bang: print('   gai dài nhất', *max((round(z[3], 2), z[2]) for z in bang))
for z in sorted(bang2)[::-1][:12]+sorted(bang2, key=lambda z: -z[1])[:12] if not os.environ.get('XEM') else bang2: print(f'   thân lộ qua váy {z[0]*100:.0f}%  chân chọc {z[1]*100:.0f}%  khung {z[2]}  ({z[4]*100:.0f}% khung)  {z[3]}')
for z in bo: print('BỎ QUA', z)
for z in loi: print('LỖI', z)
print(f'XONG {len(CAP)} cảnh, {len(loi)} lỗi, {len(bo)} bỏ qua', flush=True); os._exit(bool(loi))
