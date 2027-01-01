"""Người mặc váy phải luôn kín, váy không bao giờ lật: quét mọi mẫu mặc váy qua mọi động tác, điệu nhảy, tương tác, cảm xúc, kiểu đi, ngồi lái xe.

    python app/test/kiem_vay.py [i/n | mẫu]        # chia n phần chạy song song
Ba điều phải đúng:
1. Lưới an toàn: dưới váy luôn có quần trong dài gần gối; không còn mảng da đùi nào phía trên gấu quần để mà lộ.
2. Gấu váy: tính dọc theo đùi, mọi điểm gấu đều nằm quá phần lớn chiều dài đùi (lật ngược là số âm).
3. Đùi nằm trong váy: gần như không chỗ nào của đùi đâm xuyên ra ngoài mặt váy."""
import sys, os, warnings
G = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(G, 'nguon')); warnings.filterwarnings('ignore')
from phim import *
import nguoi, dong_tac as D, nhay_mua, tuong_tac, thu_vien_dt, net_mat, khoang_xe, len_xe
from mathutils.bvhtree import BVHTree
A = np.array
GAU_IT_NHAT, XUYEN = .30, .25      # váy lật ngược thì gấu là số âm
XUYEN_DAI = .36      # váy chấm đất: chỗ xuyên nằm ở mặt dưới đùi, giữa hai lớp vải, tà trước vẫn phủ kín tới chân
GAP_SAU, GAU_GAP, XUYEN_GAP = math.radians(125), .20, .65      # đùi gập quá 125 độ là ép sát bụng ngực: vải dồn nếp, lẫn vào thân; khi đó chỉ cần gấu không lật
CHEO = {'da cao': .55}      # chân đá quá đầu, bắt chéo sang bên kia: thấy mặt dưới đùi, quần trong che
DAI = lambda d: (d.get('quan') or '').startswith('vay') or d.get('ao') in ('vay_lien', 'dam_cong_chua', 'ca_si_nu')
MAU = [m for m, c in nguoi.MAU.items() if DAI(nguoi.day_du(c))]
a = sys.argv[1] if len(sys.argv) > 1 else '1/1'
VIEC = [('lam', k) for k in [*D.THU_VIEN, *thu_vien_dt.KHO, *D.CU_CHI] if k[:2] != '4 ' and k.split()[0] not in ('chim', 'cá', 'côn')]+[('dang', k) for k in D.DANG]+[('chan', k) for k in D.CHAN_HANG]+[('nhay', k) for k in nhay_mua.DIEU if k != 'bon_chan']+[('tuong_tac', k) for k in tuong_tac.TUONG_TAC]+[('cam_xuc', k) for k in net_mat.NET]+[('di', k) for k in ('di', 'chay', 'ron_ren', 'nhun_nhay', 'hung_dung', 'met')]
THAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cover_dong_tac', 'mau_that')
VIEC += [('tep', f) for f in sorted(os.listdir(THAT)) if f.endswith('.dongtac.json')]+[('len_xe', f'{k} {cho}') for k in khoang_xe.CHO for cho in ('lai', 'cuoi')]      # động tác bắt từ người thật; ngồi xe
if '/' in a: i, n_ = map(int, a.split('/')); CAP = [(m, v) for m in MAU for v in VIEC][i-1::n_]
else: CAP = [(a, v) for v in VIEC]
loi, bang, bo = [], [], []

def chuan_bi(x):
    """Lấy lưới thân: đỉnh, trọng số, mặt váy, gấu váy, quần trong."""
    o, w = next((o, w) for o, w in x.t.da if 'vay_0_1' in w); X = x.X; V = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); ten = [k for k in w if k in X.ten]; W = np.stack([np.asarray(w[k], float) for k in ten], 1); I = [X.so(k) for k in ten]
    o.data.calc_loop_triangles(); T = A([t.vertices[:] for t in o.data.loop_triangles]); vl = A([t.material_index for t in o.data.loop_triangles]); tv = [m.name if m else '' for m in o.data.materials]
    vay = W[:, [k.startswith('vay_') for k in ten]].sum(1); mv = (vay[T] > .02).any(1); dui = W[:, [k.startswith('hang_') for k in ten]].sum(1); kh = x.t.r['khop']; zh, zg = kh['hang_T'][2], kh['goi_T'][2]; u = (zh-zg)
    return dict(o=o, V=V, W=W, I=I, T=T, vl=vl, tv=tv, mv=mv, vay=vay, dui=dui, zh=zh, zg=zg, u=u, kh=kh)

def kiem_luoi(m, c, x_):
    da = [i for i, t in enumerate(c['tv']) if t.startswith('NG_da') or 'dinh' in t.lower()]; z = c['V'][c['T']][:, :, 2].max(1); tay = abs(c['V'][c['T']][:, :, 0]).max(1) > abs(c['kh']['vai_T'][0]); g = np.isin(c['vl'], da) & ~c['mv'] & ~tay & (z < c['zh']+.1*c['u']) & (z > x_.t.r['vay']['gau_quan']+.14*c['u'])      # dải 1-2 cm ngay trên gấu nằm khuất trong ống quần
    if g.any(): z_ = c['V'][c['T'][g]].mean(1); print(m, 'da sót', z_.min(0).round(3), z_.max(0).round(3), 'quần tới', round(x_.t.r['vay']['gau_quan'], 3)); loi.append(f"{m}: còn {g.sum()} mảng da đùi trên gấu quần trong")
    q = ~c['mv'] & ~np.isin(c['vl'], da) & (c['dui'][c['T']].min(1) > .5) & (z > x_.t.r['vay']['gau_quan']) & (z < c['zh'])
    if q.sum() < 200: loi.append(f'{m}: không thấy quần trong ({q.sum()} tam giác)')
    return q

def do(x, c, q, tu=6, so=14):
    k = x._dung_san(); R = k['R']; M = R.ma_tran(); F = np.unique(np.linspace(tu, len(M)-3, so).astype(int)); X = x.X; kq = [9., 0., 0]; dai_ = []
    gau = np.unique(c['T'][c['mv']]); zg_ = c['V'][gau, 2]; z1 = zg_.min(); dai = z1 < c['zg']-.2*c['u']; az = np.degrees(np.arctan2(c['V'][:, 0], -c['V'][:, 1]))
    H = gau[zg_ < z1+.06*c['u']] if not dai else gau[abs(zg_-c['zg']) < .16*c['u']]; Hd = gau[zg_ < z1+.06*c['u']] if dai else []      # váy dài: đo vòng vải ngang gối, riêng gấu thì đo theo cẳng chân
    qs = np.unique(c['T'][q])[::7]; TV = c['T'][c['mv']]
    for f in F:
        kq = [9., 0., int(f)]; dai_.append(kq)
        P = np.einsum('vj,jab,vb->va', c['W'], M[f][c['I']], np.c_[c['V'], np.ones(len(c['V']))], optimize=True)
        d = {t: (R.P[f, X.so('hang_'+t)], R.P[f, X.so('goi_'+t)]) for t in 'TP'}; hg = (d['T'][0]+d['P'][0])/2; gg = (d['T'][1]+d['P'][1])/2
        for t, dau in (('T', 1), ('P', -1)):      # gấu phía mỗi chân: so với đùi chân đó; gấu giữa: so với hướng chung hai đùi phương thẳng xuống, hoặc chân đang nâng
            i = H[(az[H]*dau > 40) & (az[H]*dau < 120)]; h, g_ = d[t]; kq[0] = min(kq[0], float(np.percentile((P[i]-h)@(g_-h), 5)/((g_-h)@(g_-h))))
        i = H[abs(az[H]) < 25]; h = R.G[f, X.so('hong')]@A((0, 0, -1.)); tb = np.max([(P[i]-hg)@(gg-hg)/max((gg-hg)@(gg-hg), .3*c['u']**2), ((P[i]-hg)@h)/c['u'], *[(P[i]-hg)@(b-a_)/((b-a_)@(b-a_)) for a_, b in d.values()]], 0); kq[0] = min(kq[0], float(np.percentile(tb, 5)))
        for t, dau in (('T', 1), ('P', -1)) if dai else ():
            i = Hd[(az[Hd]*dau > 40) & (az[Hd]*dau < 120)]; g_ = d[t][1]; c_ = R.P[f, X.so('co_chan_'+t)]; kq[0] = min(kq[0], float(np.percentile((P[i]-g_)@(c_-g_), 5)/((c_-g_)@(c_-g_))))
        # đùi đâm xuyên váy: đi từ giữa đùi ra mặt quần mà gặp váy trước
        cay = BVHTree.FromPolygons(P.tolist(), TV.tolist()); choi = tong = 0
        for j in qs:
            t = 'T' if c['V'][j, 0] > 0 else 'P'; h, g_ = d[t]; e = g_-h; s = np.clip((P[j]-h)@e/(e@e), 0, 1); r = P[j]-(h+e*s); l = np.linalg.norm(r)
            if l < 1e-4 or abs(c['V'][j, 0]) < .45*c['kh']['hang_T'][0]: continue
            tong += 1; r /= l; choi += cay.ray_cast(Vector(P[j]-r*l*.9), Vector(r), l*.9-.004)[0] is not None
        v = choi/max(tong, 1)
        if v > kq[1]: kq[1], kq[2] = v, int(f)
        gx = R.G[f, X.so('hong')]@A((0, 0, -1.)); kq.append(any(math.acos(max(-1, min(1, (b-a_)@gx/np.linalg.norm(b-a_)))) > GAP_SAU for a_, b in d.values()))
    ra = []      # (gấu thấp nhất, xuyên nhiều nhất, khung) của các khung thường và các khung gập sâu
    for g in (False, True): q_ = [z for z in dai_ if z[3] == g]; ra.append((min(z[0] for z in q_), *max((z[1], z[2]) for z in q_)) if q_ else (9., 0., 0))
    return ra

def kiem_tran(ma, ct):
    """Dựng người theo công thức tự chỉnh: không được còn mảng da nào ở vùng hông, mông, đùi trên."""
    canh_moi(); r = nguoi.dung(ct, bo_suu_tap('T')); k = r['khop']; zh, zg = k['hang_T'][2], k['goi_T'][2]; tran = 0
    for o, _ in r['da']:
        da = [i for i, m in enumerate(o.data.materials) if m and m.name.startswith('NG_da')]; V = A([v.co[:] for v in o.data.vertices]); K = A([V[list(f.vertices)].mean(0) for f in o.data.polygons if f.material_index in da] or [(9, 9, 9)]); tran += int(((K[:, 2] > zh-.15*(zh-zg)) & (K[:, 2] < zh+.10*(zh-zg)) & (abs(K[:, 0]) < k['vai_T'][0])).sum())
    if tran: loi.append(f'{ma}: còn {tran} mảng da ở hông')

if '/' in a:
    import json
    TR = {t['ma']: t for t in json.load(open(os.path.join(G, 'nguon', 'tuy_chon_nguoi.json'), encoding='utf-8'))['loai']['nguoi']['truong']}
    for ten, ct in ([(f"{c['ma']} + không quần", dict(ao=c['ma'], quan='khong', tuoi=8, gioi='nu')) for c in TR['ao']['chon']]+[(f"áo thun + {c['ma']}", dict(ao='ao_thun', quan=c['ma'], tuoi=8, gioi='nu')) for c in TR['quan']['chon']]+[(k, c) for k, c in nguoi.MAU.items()])[i-1::n_]: kiem_tran(ten, ct)
if os.environ.get('VAY_HONG'): nguoi.xoay_vay = lambda *a: {}      # thử chính bài kiểm: tắt khung váy thì phải trượt
cu = None
for m, (loai, k) in CAP:
    if (m, loai in ('nhay', 'tep')) != cu or loai == 'len_xe':      # điệu nhảy cần phim dài cho đủ tám câu
        cu = m, loai in ('nhay', 'tep'); canh = Phim('phong', giay=33 if loai == 'nhay' else 12 if loai == 'tep' else 4.); x = canh.dien_vien(m, s=94); y = canh.dien_vien('anh_tuan', s=94, ngang=1.2); c = chuan_bi(x); q = kiem_luoi(m, c, x)
    for n in (x, y): n.lenh, n.di_, n.ke, n.cat, n.lui, n.hat_, n.quay_, n.ganh, n._kq = [], [], [], [], [], [], [], [], None
    try:
        if loai == 'lam': x.lam(.1, k, den=3.9)
        elif loai == 'dang': x.lam(.1, [(0, dict(dang=k)), (1, dict(dang=k))], bpm=60, den=3.9)
        elif loai == 'chan': x.lam(.1, [(0, {}), (1, dict(chan_T=k)), (2, {}), (3, dict(chan_P=k))], bpm=100, den=3.9)
        elif loai == 'tep': x.lam(.1, os.path.join(THAT, k), den=11.9)
        elif loai == 'len_xe':
            xe_, cho = k.split(); xe = canh.them(xe_, s=94, lan=0, toc_do=0); cu = None; x.len_xe(0, xe, 'lai' if cho == 'lai' else list(len_xe.cac_cho(xe))[-1])
        elif loai == 'nhay': canh.nhay(k, [x], .1)
        elif loai == 'tuong_tac': canh.tuong_tac(k, .1, *([y, x] if tuong_tac.TUONG_TAC[k][1] == 2 else [x]))
        elif loai == 'cam_xuc': x.cam_xuc(.1, k)
        else: x.di(.1, s=97, kieu=k)
    except (ValueError, KeyError) as e: bo.append(f'{m} {loai} {k}: {str(e)[:90]}'); continue
    xd = XUYEN_DAI if c['V'][np.unique(c['T'][c['mv']]), 2].min() < c['zg']-.2*c['u'] else XUYEN
    for (g, v, f), gm, xm, chu in zip(do(x, c, q, so=70 if loai == 'nhay' else 40 if loai == 'tep' else 14), (GAU_IT_NHAT, GAU_GAP), (max(xd, CHEO.get(k, 0)), XUYEN_GAP), ('', ' (gập sâu)')):
        if g > 8: continue
        bang.append((g, v, m, loai, k+chu, f))
        if g < gm: loi.append(f'{m}, {loai} {k}{chu}: gấu váy chỉ tới {g:.2f} chiều dài đùi')
        if v > xm: loi.append(f'{m}, {loai} {k}{chu}: {v*100:.0f}% đùi đâm xuyên váy (khung {f})')
for z in sorted(bang)[:6]+sorted(bang, key=lambda z: -z[1])[:8]: print(f'   gấu {z[0]:.2f}  xuyên {z[1]*100:.0f}%  {z[2]} {z[3]} {z[4]} khung {z[5]}')
for z in bo: print('BỎ QUA', z)
for z in loi: print('LỖI', z)
print(f'XONG {len(CAP)} cảnh, {len(loi)} lỗi, {len(bo)} bỏ qua', flush=True); os._exit(bool(loi))
