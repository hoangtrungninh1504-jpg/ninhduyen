"""Tựa nhau và đi trên mình nhau: đo lún, hở trên lưới Blender. Cách chạy: kiem_tua.py --tua 'kieu|con|con' ... | --tren 0 1 ... | --loi"""
import json, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nguon'), os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from phim import Phim
import do_tua, tua_nhau

TREN = [('goi_dau', ['Heo Hồng', 'Ếch Thể Thao', 'Ếch Thể Thao'], 'Mèo Vàng', .45, dict(tu='chân', toi='ngực')), ('gac_len', ['Gấu Nâu Bự', 'be_na'], 'Chuột Nhắt Anh Hùng', .4, dict(tu='hông', toi='ngực')),
        ('goi_dau', ['anh_tuan', 'cu_ti'], 'Mèo Vàng', .4, dict(cho='ngực')), ('gac_len', ['Voi Con', 'Thỏ Bông'], 'Cún Đốm', .4, dict(tu='mông', toi='ngực')), ('goi_dau', ['Heo Hồng', 'Ếch Cốm'], 'be_na', .4, dict(cho='bụng'))]
may = lambda p: p.may_dung((60, -4, 2), (60, 0, .5), 35)


def tua(ca):
    k, *t = ca.split('|'); p = Phim('phong', giay=5); ds = [p.dien_vien(m, s=60+i*.1, ngang=i*.5) for i, m in enumerate(t)]; p.tua_nhau(0, ds, kieu=k); may(p); p.hoan_tat(); r = [do_tua.do(ds, f)[0] for f in (2, 40, 84)]
    return dict(lun=max(x[c][0] for x in r for c in x), ho=max(min(x[min(i, j), max(i, j)][1] for j in range(len(ds)) if j != i) for x in r for i in range(1, len(ds))))


def cho(ca):
    """'con|con>0:vai>dáng|...': mỗi con tựa đúng phần thân của con số mấy."""
    p = Phim('phong', giay=5); ds, tu, ghi = [], [], []
    for i, x in enumerate(ca.split('|')):
        m, *q = x.split('>'); ds.append(p.dien_vien(m, s=60+i*.1, ngang=i*.5)); c = q[0].split(':') if q and q[0] else None
        if c: ghi.append((i, int(c[0]), tua_nhau.ten_phan(c[1])))
        tu.append((ds[i], *((ds[int(c[0])], c[1]) if c else (None, None)), *q[1:]) if q else ds[i])
    p.tua_nhau(0, tu); may(p); p.hoan_tat(); r = [do_tua.do(ds, f)[0] for f in (2, 40, 84)]
    return dict(lun=max(x[c][0] for x in r for c in x), ho=max([x[min(i, g), max(i, g)][1] for x in r for i, g, _ in ghi]), dung_cho=max([do_tua.cham_phan(ds[i], ds[g], [ds[g].X.ten[j] for j in tua_nhau.khop_phan(ds[g].X, k)], f) for i, g, k in ghi for f in (2, 40, 84)]))


def tren(ca):
    """Nhảy lên ở giây 1, xuống xong ở giây 6."""
    k, t, nho, co, kw = ca; p = Phim('phong', giay=7); ds = [p.dien_vien(m, s=60+i*.1, ngang=i*.5) for i, m in enumerate(t)]; p.tua_nhau(0, ds, kieu=k); c = p.dien_vien(nho, s=58, ngang=1, co=co); c.di_tren(1, ds[0], den=6, **kw); may(p); p.hoan_tat(); n = len(ds)
    r = [do_tua.do([*ds, c], f)[0] for f in (42, 56, 72, 90, 108, 124)]; cao = []; kq = c._dung_san(); v = np.linalg.norm(np.diff(kq['pos'][:168], axis=0), axis=1)
    for f in range(1, 80, 6): bpy.context.scene.frame_set(f); V, _ = do_tua.luoi(ds[0], bpy.context.evaluated_depsgraph_get()); q = ds[0].tua[0]; g = (q.goc+(q.d.P[q.d.m.X.vai_tro['lung'][0]] if q.d.m.X.vai_tro['lung'] else q.d.P[0])@np.array([[np.cos(q.huong), np.sin(q.huong), 0], [-np.sin(q.huong), np.cos(q.huong), 0], [0, 0, 1]]))[:2]; cao.append(float(V[np.linalg.norm(V[:, :2]-g, axis=1) < .12][:, 2].max()))
    return dict(lun=max(x[a, n][0] for x in r for a in range(n)), ho=max(min(x[a, n][1] for a in range(n)) for x in r), tho=max(cao)-min(cao), nhanh=float(v.max()*24), cuoi=float(kq['pos'][150:168, 2].max()))


LEN = [('Heo Hồng', 'Mèo Vàng', .45, 'bụng', 'sấp'), ('Gấu Nâu Bự', 'be_na', .5, 'bụng', 'ngửa'), ('Bò Sữa Đồng Cỏ', 'Cún Đốm', .45, 'bụng', 'sấp'), ('cv_heo', 'cv_ech', .5, 'ngực', 'sấp'), ('Voi Con', 'Chuột Nhắt Anh Hùng', .5, 'lưng', 'nghiêng'), ('anh_tuan', 'Mèo Vàng', .45, 'bụng', 'sấp'), ('Cá Sấu Sông', 'Ếch Cốm', .4, 'lưng', 'sấp'), ('Gấu Trúc Non', 'cv_ech', .45, 'bụng', 'ngồi')]


def len_(i):
    """Con nhỏ nằm hẳn trên mình con lớn. Số 8: nhảy lên giữa phim, nằm, giật mình nhảy xuống, có hai con khác đang tựa."""
    if i < 8:
        a, b, co, cho_, dg = LEN[i]; p = Phim('phong', giay=5); A_ = p.dien_vien(a, s=60); B_ = p.dien_vien(b, s=60, co=co); p.tua_nhau(0, [A_, (B_, A_, 'trên '+cho_, dg)]); may(p); p.hoan_tat(); r = [do_tua.do([A_, B_], f) for f in (2, 40, 84)]
        return dict(lun=max(x[0][0, 1][0] for x in r), ho=max(x[0][0, 1][1] for x in r), day=min(-x[1][1] for x in r)/A_.L)
    p = Phim('phong', giay=9); heo = p.dien_vien('cv_heo', s=60); e1, e2 = [p.dien_vien('cv_ech', s=60, ngang=x) for x in (1, -1)]; p.tua_nhau(0, [heo, (e1, heo, 'bụng'), (e2, heo, 'đầu')]); m = p.dien_vien('Mèo Vàng', s=58, ngang=-1, co=.4); m.nam_tren(1.2, heo, cho='bụng', den=7.6, day='giật mình'); may(p); p.hoan_tat()
    r = [do_tua.do([heo, e1, e2, m], f) for f in (76, 90, 110, 130)]; k = m._dung_san(); v = np.linalg.norm(np.diff(k['pos'][:210], axis=0), axis=1)*24; return dict(lun=max(x[0][i, 3][0] for x in r for i in range(3)), ho=max(x[0][0, 3][1] for x in r), day=min(-x[1][3] for x in r)/heo.L, nhanh=float(v.max()), cuoi=float(k['pos'][190:210, 2].max()), ngang=float(k['R'].P[100, m.X.vai_tro['nguc'], 2]))


def dau():
    """Nằm tựa mà vẫn quay đầu, nói, chớp mắt; giây 6,5 giật mình dậy."""
    p = Phim('phong', giay=8); a, b, c = [p.dien_vien(m, s=60+i) for i, m in enumerate(('cv_heo', 'cv_ech', 'be_na'))]; p.tua_nhau(0, [a, (b, a, 'bụng'), (c, a, 'lưng', 'ngồi')], den=6.5, day='giật mình'); b.cam_xuc(1, 'vui'); b.noi(2, 'Chào bạn heo, bạn ngủ ngon không?'); b.lam(3.5, 'lắc đầu', den=5); b.chop(1.9); c.lam(3.5, 'gật đầu', den=5); may(p); p.hoan_tat(); ra = {}
    k = b._dung_san(); G = k['R'].G[:, b.X.vai_tro['dau']]; goc = lambda f: float(np.degrees(np.arccos(np.clip((np.trace(G[40].T@G[f])-1)/2, -1, 1)))); z = k['R'].P[:, b.X.vai_tro['dau'], 2]; cuoi = z[-12]; r = [do_tua.do([a, b, c], f)[0] for f in range(50, 155, 10)]
    return dict(quay=max(goc(f) for f in range(84, 122)), mieng=float(b.F['mo'][48:80].max()-b.F['mo'][30]), chop=float(b.F['mi_T'][44:56].max()), lun=max(x[q][0] for x in r for q in x), day=float(np.argmax(z[157:] > .93*cuoi)/24), dung=float(cuoi/b.X.D[b.X.vai_tro['dau']][2]))


def loi():
    ra = {}
    def thu(ten, f):
        try: f(); ra[ten] = ''
        except ValueError as e: ra[ten] = str(e)
    p = Phim('phong', giay=5); a, b, c = (p.dien_vien(m, s=60+i, co=co) for i, (m, co) in enumerate((('Heo Hồng', 1), ('Ếch Cốm', 1), ('Mèo Vàng', .4))))
    thu('kieu', lambda: p.tua_nhau(0, [a, b], kieu='gối đầuu')); thu('mot_con', lambda: p.tua_nhau(0, [a])); thu('chua_nam', lambda: c.di_tren(0, a, cho='bụng')); thu('dang', lambda: a.nam(0, 'treo ngược'))
    thu('phan', lambda: p.tua_nhau(0, [a, (b, a, 'cánh quạt')])); thu('vong', lambda: p.tua_nhau(0, [(a, b, 'vai'), (b, a, 'vai')])); thu('ngoai', lambda: p.tua_nhau(0, [a, (b, c, 'vai')]))
    thu('tren', lambda: p.tua_nhau(0, [a, (c, b, 'trên bụng')]))
    p.tua_nhau(0, [a, b], kieu='gối đầu'); thu('ngan', lambda: c.nam_tren(1, a, den=3)); thu('tua_lai', lambda: p.tua_nhau(2, [a, b])); thu('cho', lambda: c.di_tren(0, a, cho='mũi')); thu('to_qua', lambda: p.dien_vien('Gấu Nâu Bự', s=61).di_tren(0, a, cho='bụng')); return ra


if __name__ == '__main__':
    q, ds = sys.argv[1], sys.argv[2:]
    if q == '--dau': print(json.dumps(dau()))
    elif q == '--loi': print(json.dumps(loi(), ensure_ascii=False))
    else:
        for x in ds: print('@@'+json.dumps({x: tua(x) if q == '--tua' else cho(x) if q == '--cho' else len_(int(x)) if q == '--len' else tren(TREN[int(x)])}, ensure_ascii=False), flush=True)
