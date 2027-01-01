"""Bài kiểm cover_dong_tac.py. Phần đầu không cần mô hình: lấy khớp thật chiếu lên ảnh, thêm rung, xem ghép lại có đúng.
Phần sau cần ai-edge-litert và mô hình (NTV_DANG_NGUOI), thiếu thì bỏ qua và nói rõ.   python kiem.py"""
import json, math, os, subprocess, sys, tempfile, unittest
import numpy as np

T = os.path.dirname(os.path.abspath(__file__)); GOC = os.path.abspath(os.path.join(T, '..', '..', '..')); sys.path[:0] = [T, os.path.join(GOC, 'nguon')]
import cover_dong_tac as c, do_sai_so as ds, dung_video as dv

RONG, CAO, TIEU = 640, 360, 32 / 36 * 640


def gia(ham, may, D=3., rung=.004, mau=0, i0=0, cu=0, che=(), hat=1):
    """Vết giả từ đáp án: như mạng dáng trả về, có rung."""
    rs = np.random.default_rng(hat); v = c.Vet(cu, i0, (0, 0, 1, 1)); that = []; troi = []; truoc = None
    for k in range(round(D * 24)):
        t = k / 24; g, dich, h = ham(t, D); p = dv.moc33(dv.fk(g, np.array(dich, float), h)); vt, nhin, f = may(t, D); R = dv.ma_tran_may(vt, nhin); that.append(p); q = (p - np.array(vt)) @ R * (1, -1, -1); w = q - q[[23, 24]].mean(0)
        r = c.quay_ve(q[[23, 24]].mean(0)); w = w @ r                      # mạng nhìn người như ở giữa hình
        a = dv.chieu(p, vt, nhin, f, RONG, CAO); a += rs.normal(0, 1, a.shape) * rung * 200; w = w + rs.normal(0, 1, w.shape) * rung * 2
        # nền là bức tường y = 4,6: điểm giữa hình khung trước chạy đi đâu ở khung này
        if truoc is None: troi.append((0, 0, 1, 0, 1))
        else:
            v0, R0, f0 = truoc; h0 = -R0[:, 2]; o = np.array(v0) + h0 * (4.6 - v0[1]) / h0[1]; troi.append((*(dv.chieu(o, vt, nhin, f, RONG, CAO) - (RONG / 2, CAO / 2)), f / f0, 0, 1))
        truoc = vt, R, f
        if any(a_ <= k < b_ for a_, b_ in che): continue
        hop = np.r_[a.min(0), a.max(0)]; v.k[i0 + k] = dict(q=1, p=a, w=w, t=np.full(33, .95), net=10., hop=hop, mau=np.full(6, float(mau))); v.mau.append(np.full(6, float(mau))); v.sau = i0 + k
    return v, np.array(that), np.array(troi)


def ghep(vs, troi, N): return c.ghep_nguoi(vs, troi, (RONG, CAO), TIEU, [0], N)[:7]


def sai(K, G, that, may):
    r = math.atan2(may[1][0] - may[0][0], may[1][1] - may[0][1]); that = that @ dv.xoay(0, 0, math.degrees(r)).T; g = that[:, [23, 24]].mean(1); k = K - K[:, [23, 24]].mean(1, keepdims=True); d = np.linalg.norm(k - (that - g[:, None]), axis=-1)[:, ds.CHINH].mean()
    return d, np.linalg.norm((G - G.mean(0)) - (g - g.mean(0)), axis=1).mean()


class KhongMoHinh(unittest.TestCase):
    def test_may_dung_yen(s):
        for ham, may, gk, gd in ((dv.di, dv.may_dung((0, -5.2, 1.4)), .05, .08), (dv.nhay, dv.may_dung((0, -4.8, 1.3), (0, 0, 1.05)), .05, .05), (dv.mua, dv.may_dung((-1.2, -4., 3.4), (0, 0, .9)), .06, .05)):
            v, that, troi = gia(ham, may); i0, K, T_, G, H, net, tt = ghep([v], troi, 72); d, e = sai(K, G, that, may(0, 3)); s.assertLess(d, gk); s.assertLess(e, gd); s.assertEqual(tt[0]['may'], 'dung_yen')

    def test_may_di_theo_va_may_xoay(s):
        for may, kieu in ((dv.may_theo, 'di_theo'), (dv.may_lia, 'lia')):
            v, that, troi = gia(dv.di, may); _, K, _, G, _, _, tt = ghep([v], troi, 72); d, e = sai(K, G, that, may(0, 3)); s.assertEqual(tt[0]['may'], kieu); s.assertLess(d, .06, kieu); s.assertLess(e, .2, kieu)

    def test_phong_khong_thanh_di_lai(s):
        phong = lambda t, D: ((0, -5., 1.4), (0, 0, .95), 28 + 8 * t); v, that, troi = gia(dv.dung_yen, phong); _, K, _, G, _, _, tt = ghep([v], troi, 72); s.assertLess(np.ptp(G, axis=0).max(), .25)

    def test_may_lui_truoc_nguoi_chay_khong_lam_nguoi_xoay(s):
        # người chạy lại, máy lùi cùng tốc độ: người đứng nguyên trên hình, nền thu nhỏ còn gần một nửa và trôi lệch sang bên
        v, _, _ = gia(dv.dung_yen, dv.may_dung((0, -3., 1.4)), D=6); n = 144; troi = np.tile((1.2, 0, .44 ** (1 / n), 0, 1), (n, 1)); _, K, _, G, _, _, tt = ghep([v], troi, n)
        h = K[:, 11] - K[:, 12]; h = np.degrees(np.unwrap(np.arctan2(h[:, 1], h[:, 0]))); s.assertLess(np.ptp(h), 12); s.assertLess(np.ptp(G, axis=0).max(), .4); s.assertEqual(tt[0]['may'], 'di_theo')

    def test_vet_bi_go_het_khung_khong_lam_dung(s):
        # vết ngắn nằm gọn trong vết dài của cùng một người, cộng một vết thứ ba nối tiếp: gỡ khung trùng xong vết ngắn rỗng; vòng sau từng dừng với "max() iterable argument is empty"
        m = dv.may_dung((0, -5., 1.4)); dai, ngan, ba = (gia(dv.dung_yen, m, D, mau=c_, i0=i)[0] for D, i, c_ in ((2, 0, 5), (.25, 42, 5), (1, 56, 20))); n = c.noi_nguoi([dai, ngan, ba], 4, [0], 640)
        s.assertEqual(len(n), 1); s.assertTrue(all(v.k for v in n[0][0])); s.assertEqual(sum(len(v.k) for v in n[0][0]), len({i for v in n[0][0] for i in v.k}))

    def test_khung_mat_va_nhan_xet(s):
        v, that, troi = gia(dv.di, dv.may_dung((0, -5.2, 1.4)), che=[(20, 44)]); i0, K, T_, G, H, net, tt = ghep([v], troi, 72); T2, dau = c.do_tin(K, T_, H, net, CAO)
        s.assertEqual(T2[20:44].max(), 0); xau, nua, _ = c.nhan_xet(T2, dau, i0, 0.); s.assertEqual([(x['tu'], x['den']) for x in xau], [(round(20 / 24, 3), round(44 / 24, 3))]); s.assertIn('không thấy', xau[0]['ly_do'])
        T3 = T2.copy(); T3[:, 23:] = .1; T3[:20] = .9; xau, nua, _ = c.nhan_xet(np.where(np.arange(72)[:, None] < 44, .9, T3), dict(nho=np.zeros(72, bool), mo=np.zeros(72, bool)), 0, 0.); s.assertFalse(xau); s.assertEqual(len(nua), 1)

    def test_giat_mot_khung(s):
        v, that, troi = gia(dv.vay, dv.may_dung((0, -5., 1.4))); k = v.k[30]; k['w'] = k['w'].copy(); k['w'][15] += (.6, -.5, .4); k['p'] = k['p'].copy(); k['p'][15] += 80
        _, K, T_, _, _, _, _ = ghep([v], troi, 72); s.assertLess(np.linalg.norm(np.diff(K[28:33, 15], axis=0), axis=1).max(), .2); s.assertLess(T_[30, 15], .5)

    def test_nguoi_qua_cho_cat(s):
        m = dv.may_dung((0, -5., 1.4)); a1, b1 = gia(dv.dung_yen, m, 1, mau=0)[0], gia(dv.dung_yen, m, 1, mau=30)[0]; b2, a2 = gia(dv.dung_yen, m, 1.5, mau=28, i0=24, cu=1)[0], gia(dv.dung_yen, m, 1.5, mau=2, i0=24, cu=1)[0]
        n = c.noi_nguoi([a1, b1, b2, a2], 4, [0, 24]); s.assertEqual(sorted(sorted((v.cu, float(v.mau[0][0])) for v in x[0]) for x in n), [[(0, 0.), (1, 2.)], [(0, 30.), (1, 28.)]]); s.assertTrue(all(x[1] > .8 for x in n))
        giong = gia(dv.dung_yen, m, 1.5, mau=15, i0=24, cu=1)[0]; n = c.noi_nguoi([a1, b1, giong], 4, [0, 24]); s.assertTrue(len(n) == 3 or min(x[1] for x in n) < .7)       # màu lưng chừng thì không được nói chắc

    def test_cung_dong_phuc_qua_cho_cat_giu_ben(s):
        # hai người cùng màu áo, đổi góc máy: không còn gì ngoài bên trái phải, phải giữ bên và nói là không chắc
        m = dv.may_dung((0, -5., 1.4)); dung = lambda x: lambda t, D: dv._doi(dv.dung_yen(t, D), x, 0); v = [gia(dung(-.8), m, 1, mau=4)[0], gia(dung(.8), m, 1, mau=6)[0], gia(dung(.9), m, 1.5, mau=4, i0=24, cu=1)[0], gia(dung(-.9), m, 1.5, mau=6, i0=24, cu=1)[0]]
        n = c.noi_nguoi(v, 4, [0, 24], 640); ben = [[float(np.median([k['hop'][0] for k in u.k.values()])) < 320 - 40 for u in vs] for vs, _ in n]; s.assertEqual(sorted(ben), [[False, False], [True, True]]); s.assertTrue(all(x[1] < .9 for x in n))

    def test_di_ngang_qua_nhau_khong_trao_nguoi(s):
        # bộ dò bám nhầm: từ khung 40 hai vết tráo người cho nhau; phải nối lại theo màu áo
        m = dv.may_dung((0, -5., 1.4)); a, b = gia(dv.di, m, mau=0)[0], gia(lambda t, D: dv.di(t, D, 1.1, -90), m, mau=40)[0]
        for i in range(40, 72): a.k[i], b.k[i] = b.k[i], a.k[i]
        n = c.noi_nguoi([a, b], 4, [0]); s.assertEqual(len(n), 2)
        for vs, _ in n: s.assertEqual(len({float(k['mau'][0]) for v in vs for k in v.k.values()}), 1)

    def test_cat_nhay_cung_khung_canh(s):
        m = dv.may_dung((0, -5.2, 1.4)); vs = [gia(dv.di, m, mau=5, i0=i)[0] for i in (0, 72)]; troi = np.tile((0, 0, 1, 0, 1), (144, 1)).astype(float); n = c.noi_nguoi(vs, 4, [0]); s.assertEqual(len(n), 1)
        _, K, _, G, _, _, tt = ghep(n[0][0], troi, 144); s.assertEqual([(d['tu'], d['den']) for d in tt], [(0, 72), (72, 144)]); s.assertLess(np.abs(G[71] - G[0])[0] - np.abs(G[143] - G[72])[0], .1)

    def test_mat_dat_bam_doc_giu_cu_nhay(s):
        # người chạy lại gần, ước cao dần 1 cm mỗi khung, giữa chừng nhảy 0,4 m trong nửa giây
        z = .01 * np.arange(96.); z[40:52] += .4 * np.sin(np.pi * np.arange(12) / 12); d = z - c.mat_dat(z, np.ones(96, bool)); s.assertLess(np.abs(np.r_[d[10:36], d[56:86]]).max(), .06); s.assertGreater(d[44:48].max(), .3)

    def test_che_nguoi_ben_canh(s):
        a = c.Anh(np.full((200, 300, 3), 200, np.uint8)); a.bac[0][:, 150:] = 10; b = c.che_ben(a, (40, 20, 140, 190), [(150, 20, 250, 190)]); s.assertIsNot(a, b); s.assertGreater(b.bac[0][100, 200, 0], 50); s.assertEqual(b.bac[0][100, 90, 0], 200); s.assertEqual(a.bac[0][100, 200, 0], 10)
        s.assertIs(c.che_ben(a, (0, 20, 60, 190), [(240, 20, 290, 190)]), a)

    def test_nguoi_nam_thi_xoay_o_theo_than(s):
        """Chọn một hướng ô cho cả đoạn nằm; cúi, bò, dang tay, hai người chồng nhau, thoáng thấy một lúc thì giữ cách cũ."""
        do = math.radians
        class Bo:
            goc = 78.
            def tim_o(b, anh, h): return None if b.goc is None else (0., 0., 100., do(b.goc))
        bo = Bo(); nam, dung = (0, 0, 480, 140), (0, 0, 150, 400)
        def vet(da_co=False): v = c.Vet(0, 0, nam); v.k = {0: 1} if da_co else {}; return v
        def buoc(v, hop, goc, khac=()): v.thay, bo.goc = np.array(hop, float), goc; return c.huong_nam(v, 1, None, bo, khac)
        v = vet(); s.assertIsNotNone(buoc(v, nam, 78.)); s.assertAlmostEqual(v.nam, do(78))            # thấy lần đầu đã nằm: xoay ngay
        for g in (20., 21.): s.assertIsNone(buoc(v, nam, g))                                        # bộ tìm dáng lỡ vài khung: hướng vẫn giữ
        s.assertIsNotNone(v.nam); s.assertIsNotNone(buoc(v, nam, 80.)); s.assertLess(abs(v.nam - do(78)), do(2))
        for _ in range(3): buoc(v, dung, 3.)
        s.assertIsNone(v.nam)                                                                    # đứng dậy thật thì thôi
        for hop, g, khac in ((dung, 78., ()), ((0, 0, 240, 150), 75., ()), (nam, 5., ()), (nam, None, ()), (nam, 78., [(100, 0, 480, 140)])): v = vet(); s.assertIsNone(buoc(v, hop, g, khac)); s.assertIsNone(v.nam, (hop, g))
        v = vet(True); [buoc(v, nam, 78.) for _ in range(12)]; s.assertIsNone(v.nam)                # đang theo dở mà dẹt thoáng qua nửa giây: chưa đổi
        [buoc(v, nam, 78.) for _ in range(12)]; s.assertIsNotNone(v.nam)

    def test_nham_truoc_sau(s):
        v, that, troi = gia(dv.di, dv.may_dung((0, -5.2, 1.4))); _, K, T_, _, H, net, _ = ghep([v], troi, 72); s.assertFalse(c.do_tin(K, T_, H, net, CAO)[1]['lat'].any()); K[40:] *= (-1, -1, 1); s.assertTrue(c.do_tin(K, T_, H, net, CAO)[1]['lat'].any())

    def test_ben_nhan_chan_khong_tru_thi_di_theo_buoc(s):
        import dong_tac_ngoai as N
        v, that, troi = gia(dv.di, dv.may_dung((0, -5.2, 1.4)), rung=.001); g = that[:, [23, 24]].mean(1); d = dict(P=that - g[:, None], goc=g, ghi_chu=[]); s.assertTrue(N.cham_dat(d)[0].any(1).mean() > .5); s.assertFalse(d['ghi_chu'])
        d = dict(P=that - g[:, None], goc=g * (3.5, 1, 1), ghi_chu=[]); cham, g2, _ = N.cham_dat(d); s.assertTrue(d['ghi_chu']); s.assertGreater(cham.any(1).mean(), .5); s.assertLess(np.ptp(g2[:, 0]), 1.6 * np.ptp(g[:, 0]))

    def test_nen(s):
        rs = np.random.default_rng(3); to = np.kron(rs.integers(0, 255, (40, 60, 3)), np.ones((16, 16, 1))).astype(np.uint8); n = c.NhinNen(); lay = lambda x, y: c.Anh(to[y:y + 360, x:x + 640])
        s.assertFalse(n.moi(lay(100, 100), [])[0]); cat, d = n.moi(lay(106, 97), []); s.assertFalse(cat); np.testing.assert_allclose(d[:2], (-6, 3), atol=.6); s.assertAlmostEqual(d[2], 1, delta=.01)
        cat, _ = n.moi(c.Anh(np.full((360, 640, 3), (30, 90, 200), np.uint8)), []); s.assertTrue(cat)
        n = c.NhinNen(); n.moi(c.Anh(to[:360, :640]), []); p = c.Anh(to).cat((320, 180, 640 / 1.02, 0), 640)[140:500].astype(np.uint8); _, d = n.moi(c.Anh(p), []); s.assertAlmostEqual(d[2], 1.02, delta=.006)

    def test_bao_loi_ro_rang(s):
        with tempfile.TemporaryDirectory(prefix='ntv thử có dấu ') as d:
            chay = lambda *a: subprocess.run([sys.executable, c.__file__, *a], capture_output=True, encoding='utf-8', env={**os.environ, 'NTV_DANG_NGUOI': os.path.join(d, 'trống'), 'PYTHONUTF8': '1'}); r = chay(os.path.join(d, 'không có.mp4'), d); s.assertEqual(r.returncode, 1)
            cuoi = json.loads(r.stdout.strip().splitlines()[-1][6:]); s.assertEqual(cuoi['buoc'], 'loi'); s.assertIn('pose_landmarker_heavy.task', cuoi['loi']); s.assertNotIn('Traceback', r.stderr)
            r = chay('--kiem'); s.assertEqual(r.returncode, 1); s.assertIn('hand_landmarker.task', r.stdout); s.assertEqual(chay('--la').returncode, 1)
            tep = os.path.join(d, 'tiếng.wav'); f = open(tep, 'wb'); f.write(b'khong phai video'); f.close()
            with s.assertRaises(c.Loi): next(c.doc_video(tep))


class DocTep(unittest.TestCase):
    """Phần đọc tệp động tác (dong_tac_ngoai.py), không cần bpy."""
    def test_chan_tru_khong_lau_san(s):
        import dong_tac_ngoai as N
        rs = np.random.default_rng(4); n = 60; ch = np.ones(n, bool); ch[40:48] = False; x = np.zeros((n, 3)); x[:, :2] = rs.normal(0, .02, (n, 2)); x[40:48, 0] += np.linspace(.05, .45, 8); x[48:, 0] += .5; y = np.radians(rs.normal(0, 9, n))
        a, g = N._ghim(x, ch, y); s.assertLess(np.ptp(a[:38, :2], axis=0).max(), 1e-6); s.assertLess(np.ptp(g[:38]), 1e-6); s.assertGreater(a[42:46, 2].min(), .03)
        y = np.r_[np.zeros(30), np.full(30, 1.2)]; a, g = N._ghim(np.zeros((n, 3)), np.ones(n, bool), y); quay = np.abs(np.diff(g)) > .02; s.assertTrue(quay.any()); s.assertGreater(np.minimum(a[1:, 2], a[:-1, 2])[quay].min(), .03)      # xoay hẳn người thì nhấc chân mà xoay

    def test_qua_cho_cat_khong_noi_do_cao_khong_noi_dang(s):
        import dong_tac_ngoai as N
        dang = lambda g: (lambda K: K - K[[23, 24]].mean(0))(dv.moc33(dv.fk(g, np.zeros(3)))); ngoi, dung = dang(dv.ngoi(1.7, 3.5)[0]), dang(dv.XUOI); cu = dict(cu=[dict(tu=0, den=2.), dict(tu=2., den=4.)], bat_dau=0.)
        def doc(P2, z2, khuat=False):
            P = np.repeat(ngoi[None], 96, 0); P[48:] = P2; t = np.ones((96, 33)); t[40:48, 25:33] = 0 if khuat else 1; return N.doc(N.ghi(P, goc=np.r_[np.tile((0., 0., .5), (48, 1)), np.tile((.0, 0., z2), (48, 1))], tin=t, **cu))
        r = doc(dung, .9, True); s.assertLess(abs(r['goc'][20, 2] - .5), .01); s.assertLess(abs(r['goc'][80, 2] - .9), .01)      # cú sau đứng thì giữ tầm đứng, không bị kéo xuống tầm ngồi của cú trước
        s.assertLess(np.linalg.norm(r['P'][46, 27] - r['P'][20, 27]), .03)      # khuất ngay trước chỗ cắt: giữ dáng cũ, không trôi dần sang dáng cú sau
        r = doc(ngoi, .62); s.assertLess(abs(r['goc'][80, 2] - r['goc'][20, 2]), .01)      # hai cú cùng ngồi thì một tầm


try: import bpy  # noqa: F401
except Exception: bpy = None


@unittest.skipIf(bpy is None, 'Python này không có bpy')
class TrenNhanVat(unittest.TestCase):
    """Nhân vật của app diễn theo tệp khớp bắt từ người quay thật."""
    def dien(s, tep, sau=None, giay=12):
        from phim import Phim
        from xuong import A, LEN, nhan, quanh
        p = Phim('phong', giay=giay); a = p.dien_vien('anh_tuan', s=90); het = a.lam(0, os.path.join(T, 'mau_that', tep)); sau and sau(a, het); k = a._dung_san(); R, X, pos = k['R'], a.X, k['pos']; Z = quanh(LEN, k['h']); tr = []; m = int(het * 24) - 2
        for c_ in X.chi.values():
            if c_.loai != 'chan': continue
            W = [(pos + nhan(Z, R.diem(c_.ban, A(q))) * a.co)[10:m] for q in (c_.mui_diem, c_.got_diem)]; cao = np.minimum(W[0][:, 2], W[1][:, 2]); v = np.minimum(*[np.linalg.norm(np.diff(w[:, :2], axis=0), axis=1) for w in W]); tr += list(v[(cao[1:] < .03) & (cao[:-1] < .03)] * 2400)
        return float(np.mean(tr)), (pos + nhan(Z, R.P[:, X.vai_tro['hong']]) * a.co)[:, 2], het

    def test_chan_khong_truot(s):
        for t in ('nhay_dang_1', 'chay_ngang_1', 'hai_nguoi_chay_cat_1', 'hai_nguoi_chay_cat_2', 'hai_nguoi_ngoi_cat_1', 'hai_nguoi_ngoi_cat_2'): s.assertLess(s.dien(t + '.dongtac.json')[0], 5, t)

    def test_mo_phim_da_nam_thi_nam_san(s):
        for t in ('quy_va_hit_dat_1', 'chong_day_1', 'hai_nguoi_ngoi_cat_2'): H = s.dien(t + '.dongtac.json')[1]; s.assertLess(np.abs(np.diff(H[:12])).max(), .02, t)

    def test_nam_ngua_thi_lung_phang(s):
        """Người thật nằm phẳng rồi ngồi dậy: lưng nhân vật cũng phẳng, không nửa nằm nửa ngồi, rồi ngồi lên thật."""
        from phim import Phim
        tep = os.path.join(T, 'mau_that', 'nam_roi_ngoi_day_1.dongtac.json'); a = Phim('phong', giay=8).dien_vien('anh_tuan', s=90); a.lam(0, tep); R, X = a._dung_san()['R'], a.X
        giua = lambda loai: R.P[:, [q.tren for q in X.chi.values() if q.loai == loai]].mean(1)
        u = giua('tay') - giua('chan'); g = np.degrees(np.arcsin(u[:, 2] / np.linalg.norm(u, axis=1))); s.assertLess(np.abs(g[58:82]).max(), 10); s.assertGreater(g[95:112].max(), 30)

    def test_dang_ngoi_thi_dung_len_tu_ton(s):
        for t in ('hai_nguoi_ngoi_cat_2', 'quy_va_hit_dat_1', 'quy_va_hit_dat_2', 'chong_day_1'):
            for ten, sau in (('đi', lambda a, h: a.di(h + .8, s=93)), ('vẫy', lambda a, h: a.lam(h + .1, 'vẫy', den=h + 2.5))):
                _, H, het = s.dien(t + '.dongtac.json', sau); e = int(het * 24); s.assertLess(np.diff(H[e - 12:e + 80]).max() * 24, 1.1, f'{t} rồi {ten}')
            _, H, het = s.dien(t + '.dongtac.json'); e = int(het * 24); s.assertLess(abs(H[e + 40] - H[e - 6]), .06, f'{t}: hết động tác thì phải ngồi nguyên')


THIEU = c.thieu()


@unittest.skipIf(THIEU, 'chưa có mô hình dáng người: ' + ', '.join(THIEU))
class CoMoHinh(unittest.TestCase):
    def test_video_co_dap_an(s):
        """Người đi ngang 3 giây: khuôn tệp đúng DONG_TAC.md, sai số trong ngưỡng đo được."""
        with tempfile.TemporaryDirectory(prefix='ntv thử có dấu ') as d:
            kq = c.bat(os.path.join(T, 'di_ngang.mp4'), d); s.assertEqual(len(kq['nguoi']), 1); tep = os.path.join(d, kq['nguoi'][0]['tep']); x = json.load(open(tep, encoding='utf-8'))
            s.assertEqual((x['loai'], x['phien_ban'], x['fps'], x['he_truc']), ('ntv_dong_tac', 1, 24, 'app')); s.assertEqual(len(x['khop']), len(x['goc'])); s.assertTrue(all(len(k) == 33 and all(p is None or len(p) == 4 for p in k) for k in x['khop']))
            r = ds.do(json.load(open(os.path.join(T, 'di_ngang.that.json'))), tep); s.assertLess(r['khop_cm'], 11); s.assertLess(r['di_cm'], 15); s.assertLess(r['huong_do'], 12); s.assertGreater(r['khung'], 68)
            s.assertFalse([n for n in os.listdir(os.path.join(d, 'dong_tac')) if not n.endswith('.json')])


if __name__ == '__main__': unittest.main(verbosity=2)
