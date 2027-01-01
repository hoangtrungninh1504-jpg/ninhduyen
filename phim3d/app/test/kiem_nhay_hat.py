"""Kiểm nhay_mua.py, hat.py. Chạy: python kiem_nhay_hat.py nhay | nhac | hat   (không cần bpy; phần tự hát cần bộ giọng, thiếu thì bỏ qua và báo)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'))
import am_thanh as A, hat as H, nhay_mua as N


def nguoi(cao=1., chan=1., rong=1., tay=1.):
    K = {k: np.array(v, float) for k, v in N.NGUOI.items()}; R = {}
    for k in sorted(K, key=N._sau):
        c = N.CHA.get(k); o = K[k]-(K[c] if c else 0)
        if k[:4] in ('goi_', 'co_c', 'hang') or k == 'hong': o = o*[1, 1, chan]
        if k[:4] in ('hang', 'vai_'): o = o*[rong, 1, 1]
        if k[:4] in ('khuy', 'co_t'): o = o*tay
        R[k] = o+(R[c] if c else 0)
    dz = min(v[2] for v in R.values()); return {k: tuple((v-[0, 0, dz-.025])*cao) for k, v in R.items()}


def soi(dt, sd):
    """Trượt chân trụ (theo chiều dài chân), góc xoay lớn nhất mỗi khung 1/24 giây."""
    B = np.arange(0, dt['dai'], dt['bpm']/1440); D = [N.lay(dt, b) for b in B]; P = [N.vi_tri_khop(sd, d)[0] for d in D]; tr = 0.
    for k, a, e in dt['cham']:
        q = k.replace('co_chan', 'mui_chan').replace('co_tay', 'ban_tay'); v = np.array([p[q] for p, b in zip(P, B) if a <= b <= e])
        if len(v) > 1: tr = max(tr, float(np.ptp(v, 0).max()))
    g = 0.
    for k in D[0]['xoay']: R = np.array([d['xoay'][k] for d in D]); g = max(g, float(np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n', R[1:], R[:-1])-1)/2, -1, 1))).max()))
    return tr/sd['L'], g, max(float(np.linalg.norm(np.diff([p['hong'] for p in P], 2, axis=0), axis=1).max())/sd['L'], 0)


def nhay():
    assert len(N.DIEU) >= 12
    for ma in N.DIEU:
        than = [N.so_do_tu(None, 'bon_chan')] if ma == 'bon_chan' else [N.so_do_tu(), N.so_do_tu(nguoi(.7, .5, 1.6, .7)), N.so_do_tu(nguoi(1.2, 1.35, .8, 1.2))]
        for sd in than:
            dt = N.nhay(ma, sd, so_cau=5); tr, g, gt = soi(dt, sd); assert tr < .008, f'{ma}: chân trụ trượt {tr:.4f}'; assert g < 72, f'{ma}: giật {g:.0f} độ một khung'; assert gt < .15, f'{ma}: hông giật {gt:.3f}'
            a, b = dt['moc'][0], dt['moc'][-1]; assert max(np.abs(N.ma_tran(a[1][k])-N.ma_tran(b[1][k])).max() for k in a[1]) < 1e-3, f'{ma}: chỗ lặp không khép'; assert np.isfinite([v for m in dt['moc'] for q in m[1].values() for v in q]).all()
        json.dumps(N.goi_gon(dt)); c = N.nhay(ma, than[0], so_cau=12, co_mat=False)['cau']; assert all(x != y for x, y in zip(c, c[1:])) and len(set(c)) >= 4, f'{ma}: bài dài lặp chán'
    kh = nguoi(); del kh['mui_chan_T'], kh['mui_chan_P']; dt = N.nhay('hip_hop', kh, so_cau=2); assert 'mui_chan_T' not in dt['moc'][0][1] and 'vai_T' in dt['moc'][0][1]
    assert N.nhay('hip_hop', N.so_do_tu(None, 'bon_chan'), so_cau=2)['ma'] == 'bon_chan'
    # mặc váy: điệu nào cũng không nhấc đùi cao; hai bàn tay vỗ thì gặp nhau chứ không bắt chéo
    for ma in N.DIEU:
        if ma == 'bon_chan': continue
        sd = N.so_do_tu(vay=True); dt = N.nhay(ma, sd, cau=[(i, 0) for i in range(len(N.DIEU[ma]['cau']))]); tr, g, gt = soi(dt, sd); assert tr < .008 and g < 72; dui = 0.
        for m in dt['moc']: R = N.ma_tran(m[1]['hong']); v = R@N.ma_tran(m[1]['hang_T'])@[0, 0, -1.]; w = R@N.ma_tran(m[1]['hang_P'])@[0, 0, -1.]; dui = max(dui, *(np.degrees(np.arccos(np.clip(-q[2], -1, 1))) for q in (v, w)))
        assert dui < 55, f'{ma}: mặc váy mà đùi nhấc {dui:.0f} độ'
    for kh in (None, nguoi(.7, .5, 1.6, .7), nguoi(1.2, 1.35, .8, 1.2)):
        sd = N.so_do_tu(kh); d = N.lay(N.nhay('thieu_nhi', sd, cau=[(0, 0)]), 1.); P, W = N.vi_tri_khop(sd, d); dau = [P['ban_tay_'+b]+W['ban_tay_'+b]@np.array([s_*.16*sd['tay'], 0, 0]) for b, s_ in (('T', 1), ('P', -1))]; x = (dau[0]-dau[1])[0]/sd['tay']; assert -.12 < x < .22 and P['co_tay_T'][0] > P['co_tay_P'][0], f'vỗ tay mà hai bàn tay lệch {x:.2f}'
    # nhảy đôi: hai người cao thấp khác nhau, tay vẫn chạm nhau ở câu nắm tay
    a, b = N.so_do_tu(), N.so_do_tu(nguoi(.88))
    for ma in ('khieu_vu_doi', 'van_xo_doi'):
        ds = N.nhom(ma, 2, so_do=[a, b], cau=[(0, 0), (1, 0)]); xa = 0.
        for x in np.arange(0, ds[0]['dt']['dai'], .25):
            T = []
            for q, s in zip(ds, (a, b)): p = N.vi_tri_khop(s, N.lay(q['dt'], x))[0]; M = N._truc(2, np.radians(q['huong'])); T.append([M@p['co_tay_'+c]+q['vi_tri'] for c in 'TP'])
            xa = max(xa, np.linalg.norm(T[0][0]-T[1][1]), np.linalg.norm(T[0][1]-T[1][0]))
        assert xa < .02, f'{ma}: tay rời nhau {xa:.3f} m'
    for k in N.KIEU_DOI_HINH:
        for n in (1, 2, 5, 8):
            q = N.doi_hinh(n, k); assert len(q) == n
            if k != 'cap_doi': assert min([np.hypot(x[0]-y[0], x[1]-y[1]) for i, x in enumerate(q) for y in q[:i]] or [9]) > 1.
    for sai in (lambda: N.nhay('khong_co'), lambda: N.doi_hinh(3, 'x')):
        try: sai(); assert False, 'phải báo lỗi'
        except ValueError: pass


def nhac():
    dung = 0; ds = [(k, h) for k in A.KHI for h in (1, 3)]
    for k, h in ds:
        ct = {'loai': 'nhac', 'gia_tri': {'khong_khi': k, 'hat': h, 'dai': 30}}; b = A.soan(ct); x = A.tao(ct, 48000); tre = .37*(h == 3); r = np.random.default_rng(1); x = np.concatenate([np.zeros((int(tre*48000), 2)), x])+r.standard_normal((len(x)+int(tre*48000), 2))*.004
        q = N.bat_nhip((x, 48000)); T = 60/b['nhip']; e = (np.array(q['nhip'])-tre)/T; ok = abs(q['bpm']/b['nhip']-1) < .004 and np.abs(e-np.round(e)).max()*T < .03; pha = ((q['nhip_dau']-tre)/T+.1) % (b['o']/T); dung += ok and q['phach'] == round(b['o']/T) and pha < .2
        if not ok: print('chưa đúng:', k, h, round(b['nhip'], 1), q['bpm'])
    print(f'bắt nhịp đúng cả tốc độ, phách, phách đầu: {dung}/{len(ds)}'); assert dung >= len(ds)-3
    # nhạc nhanh dần từ 100 tới 108: nhịp phải bám theo
    t, moc = .5, []
    while t < 30: moc.append(t); t += 60/(100+8*t/30)
    x = np.zeros(48000*31); n = np.arange(4800)/48000
    for i, t in enumerate(moc): j = int(t*48000); x[j:j+4800] += np.sin(2*np.pi*(90 if i % 4 == 0 else 220)*n)*np.exp(-n*40)
    q = N.bat_nhip((x, 48000)); e = [min(abs(v-w) for w in q['nhip']) for v in moc[2:-2]]; assert max(e) < .05, f'nhịp trôi: lệch {max(e):.3f}'
    im = N.bat_nhip((np.zeros(96000), 48000)); assert im['nhip'] == [] and im['tin'] == 0; dt = N.nhay_theo_nhac('nhay_vui', im); assert np.isfinite(N.nhip_tai(dt, 1.))
    q = N.bat_nhip((A.tao({'loai': 'nhac', 'gia_tri': {'khong_khi': 'vui', 'dai': 40}}), 48000)); dt = N.nhay_theo_nhac('co_dong', q)
    for i in (0, 8, 20): assert abs(N.nhip_tai(dt, dt['nhip_giay'][i])-i) < 1e-6
    assert dt['nhip_giay'][-1] >= q['nhip'][-1]-.1


def hat():
    lrc = '[00:01.00]Nắng lên rồi\n[00:03.50]Dậy thôi nào'; c = H.tung_chu(H.doc_loi(lrc)); assert [q[2] for q in c] == 'Nắng lên rồi Dậy thôi nào'.split() and c[0][0] == 1. and c[3][0] == 3.5
    assert H.doc_loi('1\n00:00:01,500 --> 00:00:03,000\nXin chào\n')[0] == (1.5, 3., 'Xin chào'); assert len(H.doc_loi('[00:01.00]<00:01.00>la <00:01.50>la <00:02.00>la')) == 3
    m = H.mieng_tu_chu([(1., 2., 'bà'), (2., 3., 'mô')]); g = lambda k, t: H.gia_tri(m[k], t); assert g('ham', 1.5) > .7 and g('ham', 1.955) < .15 and g('tron', 2.5) > .7 and g('tron', 1.4) < .1 and g('ham', .5) == 0 and g('ham', 3.3) == 0
    for sai in ('khong_phai_loi', ''):
        try: H.doc_loi(sai); assert False
        except ValueError: pass
    # phép đo cao độ: tín hiệu biết trước đáp án, hòa âm bậc hai, ba mạnh hơn âm gốc; nốt sai thật thì phải báo sai
    n = np.arange(48000)/48000
    for f in (150, 220, 330, 440, 560):
        for ho in ((.15, 1, .1, .3), (1, .5, .3, .2), (.05, .2, 1, .1)):
            for lech in (0, 80, -60, 1200, -1200):
                ph = 2*np.pi*f*2**(lech/1200)*n+.0012*f*np.sin(2*np.pi*5.4*n); d = H.do_cao_do(sum(q*np.sin((i+1)*ph) for i, q in enumerate(ho)), [(0, 1., f, .1)])[0][1]; assert abs(d-lech) < 10, f'đo cao độ sai: {f} Hz, lệch thật {lech}, đo ra {d:.0f}'
    b = H.soan_bai('mua_roi'); assert b['not'][-1][2] == 0 and b == H.soan_bai('mua_roi') and all(abs(x[0]+x[1]) <= y[0]+1e-6 for x, y in zip(b['not'], b['not'][1:]))
    # bài phải vừa số giây đã hẹn; thừa câu thì bỏ câu cuối chứ không hát nhanh tới mức nghe không ra
    loi = ['Con cá vàng bơi lội', 'Trong hồ nước trong xanh', 'Chiếc đuôi dài mềm mại', 'Bơi vòng quanh vòng quanh']
    for giay, so in ((8, 1), (12, 2), (15, 3), (22, 4), (40, 4)):
        for h in range(4): q = H.soan_bai(loi, hat=h, nhip=106, giay=giay); assert len({n[4] for n in q['not']}) >= so and len(q['bo'])+len({n[4] for n in q['not']}) == 4 and q['het']*60/q['nhip'] <= giay and 80 <= q['nhip'] <= H.NHANH_NHAT, (giay, q['nhip'], q['bo'])
    for h in range(12): c = [n[2] for n in H.soan_bai(loi, hat=h)['not']]; assert len(set(c)) >= 4 and max(c)-min(c) >= 7 and not any(x == y == z == w for x, y, z, w in zip(c, c[1:], c[2:], c[3:])), f'giai điệu đều đều: {c}'
    assert H.kieu_hop('Chim nhỏ bay qua') == 'vui' and H.kieu_hop('nho me yeu') == 'em'; q = H.soan_bai('Nắng lên rồi dậy thôi', nhip=106, giay=5); assert q['nhip'] <= 138 and q['not'][0][0] == 0
    for k, n in (('vui', 3), ('em', 2), ('ru', 1)): q = H.soan_bai(loi[:n], nhip=H.KIEU_DEM[k][0], nhanh_nhat=H.KIEU_DEM[k][1], giay=15); assert not q['bo'], f'lời nhắc hứa {n} câu kiểu {k} cho 15 giây mà hát không kịp'
    assert [H.kieu_hop(x) for x in ('Ngủ ngon nhé bé ơi', 'Nhớ mẹ yêu thương', 'Cùng nhảy múa nào', 'Con gà trống')] == ['ru', 'em', 'soi_dong', 'vui']
    for k in H.KIEU_DEM: be = H.nhac_dem(H.soan_bai(loi[:2], phach=3 if k == 'ru' else 4), 62, k); x = sum(be.values()); assert np.isfinite(x).all() and A.do_to(x) > -45, k
    import giong_noi as G
    gh = lambda **v: G.giong_hop({'gia_tri': v}, 'x')['ten']; assert [gh(tuoi=6, gioi='nu'), gh(tuoi=27, gioi='nu'), gh(tuoi=30), gh(tuoi=78), gh(tuoi=74, gioi='nu')] == ['Em bé', 'Cô gái', 'Chàng trai', 'Ông già', 'Bà già'], 'giọng không hợp tuổi, giới'
    assert G.giong_hop({'ten': 'Chị Mai', 'tuoi': 30, 'ao': 'ao_dai'}, 'x')['ten'] == 'Cô gái' and G.giong_hop({'ten': 'Bà Tư', 'tuoi': 70}, 'x')['ten'] == 'Bà già' and G.giong_hop({'ten': 'X', 'tuoi': 30, 'gioi': 'nữ'}, 'x')['ten'] == 'Cô gái' and G.giong_hop({'ten': 'Mẹ', 'tuoi': 32, 'toc': 'dai_thang'}, 'x')['ten'] == 'Cô gái' and G.giong_hop({'ten': 'Chú Nam', 'tuoi': 30}, 'x')['ten'] == 'Chàng trai'
    assert G.giong_hop({'ten': 'Lan'}, 'lan')['ten'] in ('Chàng trai', 'Cô gái') and 100 < G.giong_hop({'ten': 'X', 'mau_ao': '#fff'}, 'x')['f0'] < 260
    cv = lambda ten, loai='hai_chan', **v: G.giong_hop({'loai': loai, 'ten': ten, 'gia_tri': {'giong': 'tu_dong', **v}}, ten)['f0']
    nho, to = [cv(x) for x in ('Mèo Mướp', 'Thỏ Bông', 'Sóc Nâu', 'Chim Sẻ Nâu', 'Chuột Nhắt Anh Hùng', 'Gà Con Chiếp Chiếp')], [cv(x) for x in ('Hổ Lửa', 'Gấu Nâu Bự', 'Voi Xám', 'Hà Mã Bụng Bự', 'Trâu Đồng Làng', 'Cá Voi Bự')]; assert min(nho) > 250 and max(to) < 150, (nho, to)
    assert cv('Voi Con') > cv('Voi Xám')*1.5 and cv('Chuột Túi Mẹ Bế Con') < 260 and cv('Gấu Trúc Non') > 280 and cv('Hổ Lửa') != cv('Hổ Rừng') and cv('Mimi', dau_rieng='ho') < 150 and G.giong_hop({'loai': 'bon_chan', 'ten': 'Mèo', 'gia_tri': {'giong': 'khong_lo'}})['f0'] == 92, 'giọng con vật ngược dáng'
    if not G.co_giong(): print('BỎ QUA phần tự hát: máy chưa có bộ giọng (NTV_GIONG)'); return
    import tempfile; goc, tam = tempfile.mkdtemp, []; tempfile.mkdtemp = lambda *a, **k: tam.append(goc(*a, **k)) or tam[-1]
    w = ['cùng', 'học', 'bài', 'chăm', 'ngoan']; T = H._goc_tieng([w])[0]; dai = [len(x)/G.HZ_GOC for x in T]; assert len(T) == 5 and min(dai) > .15 and .25 < np.median(dai) < .9, f'Piper đọc chậm không như mong đợi: {dai}'      # kéo giãn nhiều là lời lại khó nghe, xem cham_loi_hat.py
    tempfile.mkdtemp = goc; assert tam and not any(map(os.path.exists, tam)), 'còn sót tệp tạm trong bộ giọng'
    # một khe giữa nguyên âm bị coi là vô thanh thì nốt vẫn phải đúng
    g = dict(G.chon_giong('nu'))
    for w_, x in zip(w, T):
        p = H._mo_tieng(x, 1., H._tach_tieng(w_)[2]); M = p['M']/G.HZ; p['V'] = p['V'] & ~((M > p['h0']-.01) & (M < p['h1']+.01)); z, tr = H._hat_tieng(p, .6, lambda t: 247., g, np.random.default_rng(1)); d = H.do_cao_do(z, [(tr/48000, tr/48000+.5, 247., .1)])[0][1]; assert abs(d) < 15, f'chữ {w_!r}: nốt lệch {d:.0f} khi có khe vô thanh'
    x, t = H.tieng_hat(b, 'nu'); q = H.do_cao_do(x, t['cao']); l = np.array([abs(v) for _, v, _ in q]); print(f'nốt hát lệch: giữa {np.nanmedian(l):.1f}, xấu nhất {np.nanmax(l):.1f} phần trăm nửa cung, {int(np.isnan(l).sum())}/{len(l)} nốt không đo được'); assert np.nanmax(l) < 35 and np.isnan(l).sum() <= 1
    k = H.tu_hat(b, 'nu'); json.dumps({s: v for s, v in k.items() if s != 'tieng'}); cau = [[q for q, n in zip(k['chu'], b['not']) if n[4] == i] for i in range(4)]; m = H.nhep((k['tieng'], 48000), loi=[(c[0][0]-.1, c[-1][1]+.2, ' '.join(q[2] for q in c)) for c in cau]); e = [abs(p[0]-q[0]) for p, q in zip(m['chu'], k['chu'])]; print(f'khớp chữ: giữa {np.median(e)*1000:.0f} ms, 90% dưới {np.percentile(e, 90)*1000:.0f} ms'); assert len(e) == len(k['chu']) and np.percentile(e, 90) < .12
    r = H.nhep((k['tieng'], 48000)); t = np.arange(0, k['dai'], .04); co = lambda ds: np.array([any(a <= v < b_ for a, b_, *_ in ds) for v in t]); print(f"chỗ có giọng đoán đúng {(co(r['quang']) == co(k['chu'])).mean():.0%} thời gian"); assert (co(r['quang']) == co(k['chu'])).mean() > .8


def tach():
    """Nhép theo bài hát có nhạc nền. Bộ tách thật (80 MB) có thì thử thật; không có thì kiểm phần quanh nó bằng giọng tách giả."""
    import tempfile
    H_ = 44100; n = np.arange(12*H_)/H_; r = np.random.default_rng(3); hat_ = ((n > 2) & (n < 5)) | ((n > 7) & (n < 10)); bao = hat_*(.55+.45*np.sin(2*np.pi*3*n)); giong = .12*bao*sum(np.sin(2*np.pi*220*k*n)/k for k in range(1, 9))
    ken = .2*sum(np.sin(2*np.pi*f*k*n+k)/k for f in (233, 349, 466) for k in range(1, 8))*(.7+.3*np.sign(np.sin(2*np.pi*2*n))); bai = np.stack([ken+giong, .9*ken+giong], 1).astype('f4'); ri = (.004*ken+.0005*r.standard_normal(len(n))).astype('f4')
    cu, kho, dem = H._tach, H._bo_tach, os.environ.get('NTV_KHO_DEM'); goi = []
    with tempfile.TemporaryDirectory() as d:
        os.environ['NTV_KHO_DEM'] = d; H._bo_tach = lambda: ('uvr', 'gia', [])
        try:
            ty = .9/np.abs(bai).max(); H._tach = lambda x, bo: goi.append(1) or np.stack([giong*ty+ri]*2, 1).astype('f4'); m = H.nhep((bai, H_)); t = np.arange(0, 12, .02); c = np.array([any(a <= v < b for a, b in m['quang']) for v in t]); that = ((t > 2) & (t < 5)) | ((t > 7) & (t < 10)); mo = np.interp(t, *zip(*m['nut']['ham']))
            assert m['tach'] and (c == that).mean() > .95 and mo[~that & (np.abs(t-5) > .3) & (np.abs(t-10) > .3) & (np.abs(t-2) > .2) & (np.abs(t-7) > .2)].max() < .1, 'nhạc rỉ sang mà miệng vẫn mở'
            H.nhep((bai, H_)); assert len(goi) == 1, 'bài đã tách rồi thì không tách lại'
            bai2 = np.stack([ken, ken], 1).astype('f4'); H._tach = lambda x, bo: np.stack([ri*3]*2, 1); m = H.nhep((bai2, H_)); assert m['quang'] == [] and m['tin'] == 1. and max(v for _, v in m['nut']['ham']) == 0, 'nhạc không lời mà vẫn nhép'
            def hong(x, bo): raise RuntimeError('thử')
            H._tach = hong; m = H.nhep((bai2*.5, H_)); assert not m['tach'] and m['tin'] <= .4, 'bộ tách hỏng thì đoán như cũ, không sập'
            H._bo_tach = lambda: ('spleeter', 'gia', []); H._tach = lambda x, bo: goi.append(1) or np.stack([giong*ty+ri*4]*2, 1).astype('f4'); m = H.nhep((bai, H_)); assert len(goi) == 2 and m['tach'] and m['quang'], 'đổi bộ tách thì phải tách lại'
            H._bo_tach = lambda: None; m = H.nhep((bai, H_)); assert not m['tach'] and m['tin'] <= .4
        finally: H._tach, H._bo_tach = cu, kho; os.environ.pop('NTV_KHO_DEM'); dem is None or os.environ.__setitem__('NTV_KHO_DEM', dem)
    with tempfile.TemporaryDirectory() as d:      # chọn bộ tách: có UVR (người dùng tự tải trong Cover) thì UVR, không thì Spleeter, thiếu một tệp thì coi như chưa có
        cu_cc, cu_mt = os.environ.get('NTV_COVER_CONG_CU'), os.environ.get('NTV_MOI_TRUONG'); os.environ['NTV_COVER_CONG_CU'] = d; os.environ['NTV_MOI_TRUONG'] = d
        def tep(t): f = os.path.join(d, *t.split('/')); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w').close()
        try:
            tep('goi/sherpa_onnx/__init__.py'); tep('mo_hinh/spleeter/vocals.fp16.onnx'); assert H._bo_tach() is None
            tep('mo_hinh/spleeter/accompaniment.fp16.onnx'); assert H._bo_tach()[0] == 'spleeter' and len(H._bo_tach()[2]) == 2
            tep('mo_hinh/uvr_hq4.onnx'); assert H._bo_tach()[0] == 'uvr'
        finally:
            for k_, v_ in (('NTV_COVER_CONG_CU', cu_cc), ('NTV_MOI_TRUONG', cu_mt)): os.environ.pop(k_); v_ is None or os.environ.__setitem__(k_, v_)
    if not H.co_tach(): print('BỎ QUA phần tách thật: máy chưa có bộ tách giọng'); return
    import giong_noi as G
    if not G.co_giong(): print('BỎ QUA phần tách thật: máy chưa có bộ giọng'); return
    k = H.tu_hat('mua_roi', 'nu', dem=False); x = k['tieng']; nen = A.tao({'loai': 'nhac', 'gia_tri': {'khong_khi': 'chien_thang', 'dai': len(x)/48000}}, 48000)[:len(x)]; x = x[:len(nen)]; to = lambda v: np.sqrt((v**2).mean()); m = H.nhep((x+nen*to(x)/to(nen)*1.4, 48000)); t = np.arange(0, len(x)/48000, .04); co = lambda ds: np.array([any(a <= v < b for a, b, *_ in ds) for v in t]); dung = (co(m['quang']) == co(k['chu'])).mean(); print(f'nhạc kèn to hơn giọng 3 dB: đúng {dung:.0%} thời gian'); assert dung > .8


if __name__ == '__main__':
    for ten in sys.argv[1:] or ('nhay', 'nhac', 'hat', 'tach'): {'nhay': nhay, 'nhac': nhac, 'hat': hat, 'tach': tach}[ten](); print('đạt', ten)
