"""Kiểm đường máy bằng số, không vẽ hình. Cần bpy: python app/test/kiem_may_quay.py. may_quay.test.mjs tự gọi khi máy có bộ dựng hình."""
import os, sys
NGUON = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'nguon')
sys.path.insert(0, NGUON)
import numpy as np
import phim, phan_canh, xuat_nhanh, may_quay as mq
xuat_nhanh.che_do_nhe(); phan_canh.theo_doi(phim)


def dung(noi, giay, nvs, tl=16/9):
    phim.TI_LE = tl; phan_canh.LOI.clear(); p = phim.Phim(noi, giay=giay)
    return p, [p.them(t, s=s, lan=l, toc_do=v) for t, s, l, v in nvs]


def xong(p):
    p.hoan_tat(); return sorted(p._cu_may, key=lambda c: c.tu)


def goc_mat(c, n):
    d = c.r['C']-c._diem(n)[:, 0]; d = mq.xoay(-mq.vet(c.p, n)[c.F][1], d); return np.degrees(np.arctan2(np.abs(d[:, 0]), -d[:, 1]))[c.trong]


def quay_nhanh(c):
    f = mq.truc_nhin(c.r)[0][c.trong]; return np.degrees(np.arccos(np.clip((f[1:]*f[:-1]).sum(1), -1, 1)))*24


def khong_dao(cu):
    for a, b in zip(cu, cu[1:]):
        x, y = a.huong_man(a.r)[a.trong][-1], b.huong_man(b.r)[b.trong][0]
        assert x*y > 0 or min(abs(x), abs(y)) <= .3, f'đảo hướng chạy ở giây {b.tu}: {x:.2f} -> {y:.2f}'


def song_song():
    """Hai xe chạy ngang nhau: qua_vai, goc_nhin phải thấy mặt người đang nói."""
    p, (a, b) = dung('phong', 8, [('lam_lam', 100, -1.9, 6), ('bac_buyt', 100, 1.9, 6)])
    b.noi(2.3, 'Đi thẳng nhé cháu!'); b.noi(6.3, 'Đi cùng bác luôn!')
    p.quay('hai_nguoi', [a, b], tu=0); p.quay('qua_vai', a, toi=b, tu=2); p.quay('ngang_mat', a, tu=4); p.quay('goc_nhin', a, toi=b, tu=6); cu = xong(p)
    for c in (cu[1], cu[3]): assert goc_mat(c, b).max() < 50, (c.kieu, goc_mat(c, b).max()); assert not c.loi, c.loi
    khong_dao(cu)


def tu_dong():
    """App tự dựng: không đảo hướng chạy, mặt giật mình lên hình đúng lúc, không kết bằng máy đứng yên."""
    for tl in (16/9, 9/16):
        p, (l, t) = dung('pho', 15, [('cuu_hoa', 60, -1.7, 12), ('te', 74, -1.7, 12)], tl)
        x = l.noi(.6, 'Anh Tê ơi, đua không?', toc=4.8); t.noi(x+.5, 'Tôi chậm mà chắc!', toc=3.6)
        l.doi_lan(5.2, 1.8, trong=1.4); l.toc(5.6, 12); l.toc(7.4, 21); t.cam_xuc(7, 'ngac_nhien'); t.toc(8.6, 12); t.toc(9.8, 16)
        l.noi(9.6, 'Em thắng rồi nhé!', toc=4.8); l.toc(11.2, 21); l.toc(12.4, 6); t.noi(12.2, 'Giỏi lắm, em trai!', toc=3.8)
        p.dao_dien('tu_dong'); cu = xong(p); khong_dao(cu); c = [c for c in cu if c.tu <= 7][-1]
        assert c.nv is t and 0 <= 7-c.tu <= .3, (c.kieu, c.nv.ten, c.tu); assert cu[-1].kieu != 'nghieng'


def sung_te():
    """Cận mặt Tê: góc máy nằm trong khoảng còn thấy đủ hai mắt."""
    p, (t,) = dung('phong', 6, [('te', 100, -1.7, 8)], 9/16); assert mq.goc_ro(t) <= 20
    p.quay('ngang_mat', t, tu=0, co='can'); p.quay('day_vao', t, tu=2); p.quay('zoom_nhanh', t, tu=4)
    for c in xong(p):
        g = goc_mat(c, t); assert g[len(g)//2:].max() <= mq.goc_ro(t)+9, (c.kieu, g.max())
        if c.kieu == 'day_vao': r = c.r; d = np.linalg.norm(r['A']-(r['C']-c.P0), axis=1); m = c.chieu(r, c._khoi(t, 'mat')); q = (m[1].max(1)-m[1].min(1))[c.trong]; assert q[-1] > q[0]*1.15, 'day_vao phải to dần'
    h = phim.Phim('phong', giay=2).them('sau'); assert mq.goc_ro(h) >= 45


def phong_dung_luc():
    """zoom_nhanh phóng theo lúc giật mình, theo giay_phong, hoặc sớm khi không có gì."""
    for dat, gp, muon in ((1.2, None, 1.3), (None, 1.5, 1.5), (None, None, .3)):
        p, (h,) = dung('phong', 3, [('ho', 100, -1.7, 8)])
        if dat: h.cam_xuc(dat, 'ngac_nhien')
        p.quay('zoom_nhanh', h, tu=0, giay_phong=gp); c = xong(p)[0]; l = c.r['lens'][c.trong]; bat = np.argmax(l > l[0]*1.05)/24
        assert -.02 <= bat-muon <= .2, (dat, gp, bat)


def khong_quat():
    """Cú ngắn không xoay quá nhanh, hãm lại trước vết cắt."""
    for k, dai, tran, cuoi in (('vong_quanh', 1.8, 80, 40), ('ne_xe', 1.3, 190, 40), ('ne_xe', 2, 190, 40), ('vuot_dau', 1.8, 150, 40)):
        p, (h,) = dung('phong', dai+2, [('ho', 100, -1.7, 15)]); p.quay(k, h, tu=0); p.quay('ngang_mat', h, tu=dai); w = quay_nhanh(xong(p)[0])
        assert w.max() < tran and w[-5:].max() < cuoi, (k, dai, w.max(), w[-5:].max())


def moi_kieu():
    """Mọi kiểu chạy được ở mọi khung hình, kể cả rất ngắn."""
    for tl in (16/9, 9/16, 1):
        p, (a, b) = dung('phong', len(mq.KIEU)*.8, [('ho', 60, -1.7, 12), ('dom_dom', 74, -1.7, 12)], tl)
        for i, k in enumerate(mq.KIEU): p.quay(k, a, toi=b if i % 2 else None, tu=i*.8)
        for c in xong(p): assert all(np.isfinite(c.r[k]).all() for k in ('C', 'yaw', 'pitch', 'lens', 'net')), c.kieu


def cat_mat():
    """Hai xe sát nhau ở cảnh rộng: xe bên không bị mép khung cắt ở khung đầu, khung cuối."""
    p, (a, b) = dung('phong', 6, [('lam_lam', 100, -1.9, 6), ('bac_buyt', 100, 1.9, 6)]); p.quay('cau_xuong', a, tu=0); p.quay('keo_ra', a, tu=3)
    cu = xong(p); F = [(cu[0], 0), (cu[0], -1), (cu[1], -1)]
    for c, i in F: x, y, _ = c.chieu(c.r, c._khoi(b, 'mat')); j = np.flatnonzero(c.trong)[i]; assert np.abs(x[j]).max() < 1 and np.abs(y[j]).max() < 1, (c.kieu, i)


def dau_that():
    """Diễn viên cõng, cúi: máy tự đặt giữ được hai mắt ở chỗ đầu thật, không phải chỗ đầu lúc đứng thẳng. Cú không có đầu nào bị cắt thì giữ nguyên từng con số."""
    def mat(c, n): q = n._dung_san(); P, h, _ = mq.vet(c.p, n)[c.F]; i = np.clip(c.F+1, 0, len(q['T'])-1); d = n.X.vai_tro['dau']; X = P[:, None]+mq.xoay(h, (q['R'].P[i, d]-n.X.D[d])*n.co)[:, None]+mq.xoay(h, np.repeat(c._than(n).nhin[None], len(h), 0)); x, y, _ = c.chieu(c.r, X); return float(np.maximum(np.abs(x).max(1), np.abs(y).max(1))[c.trong].max())
    phim.TI_LE = 16/9; p = phim.Phim('rung', giay=6); x = p.dien_vien('anh_tuan', s=100, ngang=3.9, quay=90); y = p.dien_vien('be_na', s=100, ngang=2.9, quay=-90); p.tuong_tac('cong', 1, x, y); p.dao_dien(); cu = xong(p); xa = [round(mat(c, c.nv), 2) for c in cu]; assert max(xa) < 1, xa
    for a, b in (('Thỏ Bông', 'Ếch Cốm'), ('Ếch Cốm', 'Ếch Cốm')):      # bốn con đứng sát: cuối cú không cắt mắt con nào đang ở trong hình
        p = phim.Phim('phong', giay=5); ds = [p.dien_vien(m, s=s, ngang=g) for m, s, g in (('Heo Hồng', 60, 0), ('Ếch Cốm', 60, .5), (a, 60.5, -.5), (b, 60.5, 0))]; cu = xong(p); xa = [round(mat(c, n), 2) for c in cu for n in (c.nv, ds[0])]; assert max(xa) < 1, (a, b, xa)
    p = phim.Phim('pho', giay=3); p.dien_vien('anh_tuan', s=100, ngang=1); p.quay('ngang_mat', p.nv[0], tu=0, co='toan'); c = xong(p)[0]; assert c._giu_dau(c.r) is c.r


def dau_canh():
    """Cú mở cảnh: người quay lưng, thú, người đang đi, người ngồi xe, hai người hai hướng đều không làm máy vụt ở 6 khung đầu."""
    phim.TI_LE = 16/9; xau = []
    def mot(ma, **a): return lambda p: [p.dien_vien(ma, s=222, ngang=.2, **a)]
    def di(p): n = p.dien_vien('anh_tuan', s=222, ngang=.2, quay=120); n.di(0, s=226, ngang=.2); return [n]
    def ngoi(p): x = p.them('lam_lam', s=222, lan=-1.9, toc_do=6); n = p.dien_vien('be_na', s=222, ngang=1); n.len_xe(0, x); return [n]
    def hai(p): return [p.dien_vien('anh_tuan', s=222, ngang=0, quay=180), p.dien_vien('be_na', s=222, ngang=1.2, quay=30)]
    for ten, dung_, kieu in (('quay lưng', mot('dau_bep_tam', quay=180), [k for k in mq.KIEU if k not in (*mq.DOI, 'qua_vai')]), ('thú', mot('Chó Đốm', quay=150), ('cau_xuong', 'day_vao', 'bay')), ('đang đi', di, ('cau_xuong', 'bam_ngang')), ('ngồi xe', ngoi, ('cau_xuong', 'ngang_mat')), ('hai người', hai, ('hai_nguoi', 'qua_vai', 'goc_nhin'))):
        for k in kieu:
            p = phim.Phim('pho', giay=3); n = dung_(p); p.quay(k, n[0], toi=n[1] if len(n) > 1 else None, tu=0, den=3, co='toan'); w = quay_nhanh(xong(p)[0])[:6]/24
            if w.max() > 2: xau.append((ten, k, w.round(1).tolist()))
    assert not xau, xau


def bang_va_loi():
    """Gọi noi() bằng tên tham số; hai con cùng loại; cú đầu không từ giây 0."""
    p, (a, b) = dung('phong', 5, [('ho', 60, -1.8, 0), ('ho', 80, 1.8, 0)]); assert a.noi(t=1.2, loi='Chào cả nhà!') > 1.2; b.noi(3, loi='Chào')
    try: a.noi_theo_tieng(1, tep_wav='khong_co.wav'); assert False
    except (ValueError, OSError): pass
    p.quay('ngang_mat', a, tu=1); p.quay('ngang_mat', b, tu=2.8); r = phan_canh.so_lieu(p)
    assert [q['chu'] for q in r['loi']] == ['Chào cả nhà!', 'Chào']; assert r['cu'][0]['tu'] == 0 and len(r['cu']) == 3
    assert any('chưa có cú máy' in s for s in r['nhac']) and not any('không ở trong hình' in s for s in r['nhac']), r['nhac']


if __name__ == '__main__':
    hong = 0
    for f in (song_song, tu_dong, sung_te, phong_dung_luc, khong_quat, moi_kieu, cat_mat, dau_that, dau_canh, bang_va_loi):
        try: f(); print('ĐẠT', f.__name__, flush=True)
        except Exception as e:
            hong += 1; print('HỎNG', f.__name__, type(e).__name__, e, flush=True)
            if not isinstance(e, AssertionError): import traceback; traceback.print_exc()
    sys.stdout.flush(); os._exit(1 if hong else 0)
