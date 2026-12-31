"""Nét mặt: các mức 0..1 trộn được với nhau, mỗi cảm xúc kèm dáng người. Nhép miệng theo lời và theo tiếng hát.

Kênh mặt: các khẩu hình trong tao_hinh.KHOA_MIENG, thêm
  may_T, may_P  -1..1 lông mày hạ, nhướn     cau_T, cau_P  -1..1  dương: đầu trong chụm xuống (giận), âm: đầu trong nhướn (buồn)
  mi_T, mi_P    0 mở bình thường, 1 nhắm, âm là trợn     hi   0..1 mí dưới đẩy lên (cười tít)
  nhin_x, nhin_z  -1..1  liếc trái (dương), liếc lên"""
import numpy as np
from tao_hinh import KHOA_MIENG
A = np.array
KENH_MAT = (*KHOA_MIENG, 'may_T', 'may_P', 'cau_T', 'cau_P', 'mi_T', 'mi_P', 'hi', 'nhin_x', 'nhin_z')
def _hai(d):      # viết 'cuoi' là cả hai bên
    r = {}
    for k, v in d.items(): r.update({k: v} if k in KENH_MAT else {k+'_T': v, k+'_P': v})
    return r


# tên: (mặt, dáng người cộng thêm, câu tả)
NET = {
    'thuong': (dict(cuoi=.18), {}, 'bình thường'),
    'vui': (dict(cuoi=.85, may=.25, hi=.35), dict(lung=(-3, 0, 0), dau=(-3, 0, 0)), 'cười mỉm tươi'),
    'cuoi': (dict(cuoi=1., mo=.42, may=.35, hi=.6, mi=.12), dict(lung=(-4, 0, 0), dau=(-5, 0, 0)), 'cười toe'),
    'cuoi_tit': (dict(cuoi=1., mo=.55, may=.45, hi=1., mi=.95), dict(lung=(-5, 0, 0), dau=(-7, 0, 0), vai=(.25, .25)), 'cười tít mắt'),
    'nham_hiem': (dict(cuoi_T=.95, cuoi_P=.25, cau=.8, may=-.35, mi=.32, hi=.3), dict(lung=(8, 0, 0), dau=(4, 5, 0)), 'cười nửa miệng, bày trò'),
    'tu_tin': (dict(cuoi_T=.75, cuoi_P=.35, may_T=.5, cau=.25, mi=.2), dict(lung=(-7, 0, 0), dau=(-4, 0, 0)), 'tự tin'),
    'gian': (dict(buon=.65, cau=1., may=-.6, rang=.5, mi=.12), dict(lung=(9, 0, 0), dau=(6, 0, 0), vai=(.35, .35)), 'giận'),
    'buon': (dict(buon=.85, cau=-1., may=.15, mi=.35, nhin_z=-.35), dict(lung=(12, 0, 0), dau=(16, 0, 0), vai=(-.2, -.2)), 'buồn'),
    'khoc': (dict(buon=1., cau=-1., mo=.35, be=.3, mi=.75, hi=.6), dict(lung=(14, 0, 0), dau=(14, 0, 0), vai=(.3, .3)), 'khóc'),
    'ngac_nhien': (dict(tron=.55, mo=.55, may=1., mi=-.4), dict(lung=(-6, 0, 0), dau=(-6, 0, 0), vai=(.3, .3)), 'ngạc nhiên'),
    'so': (dict(be=.6, buon=.45, mo=.18, rang=.4, cau=-.9, may=.8, mi=-.3), dict(lung=(-9, 0, 0), dau=(3, 0, 0), vai=(.8, .8)), 'sợ'),
    'ngu': (dict(cuoi=.1, mo=.10, mi=1., may=.05), dict(lung=(8, 0, 0), dau=(20, 6, 0)), 'buồn ngủ'),
    'met': (dict(mo=.22, buon=.3, mi=.5, cau=-.4), dict(lung=(14, 0, 0), dau=(9, 0, 0), vai=(-.2, -.2)), 'mệt'),
    'nghi_ngo': (dict(buon_T=.35, cuoi_P=.2, may_T=.9, may_P=-.3, cau_P=.5, mi_P=.35), dict(dau=(0, 9, 0)), 'nghi ngờ'),
    'suy_nghi': (dict(tron=.25, buon=.15, may_T=.55, cau_P=.35, nhin_x=.6, nhin_z=.7), dict(dau=(-6, 7, 0)), 'suy nghĩ'),
    'ghet': (dict(rang=.45, buon=.5, cau=.6, may=-.2, mi=.4, phong_ma=.1), dict(lung=(-7, 0, 0), dau=(-4, 0, 12)), 'chê'),
    'ngai': (dict(cuoi=.55, mim=.5, cau=-.5, may=.35, mi=.25, nhin_z=-.4, hi=.3), dict(dau=(9, 9, 0), vai=(.45, .45)), 'ngại ngùng'),
    'yeu': (dict(cuoi=.8, may=.5, cau=-.35, hi=.5, mi=.1), dict(dau=(0, 9, 0)), 'trìu mến'),
    'treu': (dict(cuoi=.8, mo=.35, luoi=1., mi_T=1., may_P=.5, hi=.4), dict(dau=(0, -9, 0)), 'lè lưỡi trêu'),
    'phung_phiu': (dict(phong_ma=1., mim=.7, cau=.6, may=-.3), dict(lung=(4, 0, 0), vai=(.3, .3)), 'phụng phịu'),
    'quyet_tam': (dict(mim=.5, cau=.75, may=-.35, buon=.12), dict(lung=(5, 0, 0), dau=(3, 0, 0)), 'quyết tâm'),
    'huyt_sao': (dict(tron=1., may=.4, nhin_z=.2), {}, 'huýt sáo')}
CU = {'cuoi': 'cuoi'}


def _cam_xuc_than(k):
    import cam_xuc_than as C
    if k not in C.CAM_XUC: return None
    c = C.CAM_XUC[k]; n = c['nut']; g = lambda t: float(n.get(t, 0)); q = dict(cuoi=max(g('cuoi'), 0), buon=max(g('buon'), max(-g('cuoi'), 0)), may=g('may'), mi=g('nham_mat'), cau=-.7*g('buon')+max(-g('may'), 0)*.8); f = _hai(q); f.update(mo=g('ham'), tron=g('tron'), nhin_x=g('nhin_x'), nhin_z=g('nhin_z'))
    t = c['than']; than = A(t.get('hong', (0, 0, 0)), float)+A(t.get('lung', (0, 0, 0)), float)+A(t.get('nguc', (0, 0, 0)), float); return f, dict(lung=than, dau=A(t.get('dau', (0, 0, 0)), float))


def mat_cua(ten):
    """Tên cảm xúc, hoặc dict trộn {'vui': .6, 'ngac_nhien': .5}, hoặc kênh riêng {'may_T': 1} -> (mặt, dáng)."""
    import difflib
    if isinstance(ten, str): ten = {ten: 1.}
    m, d = dict.fromkeys(KENH_MAT, 0.), {}
    if not isinstance(ten, dict): raise ValueError(f'nét mặt là tên hoặc dict, đang là {ten!r}')
    co = sum(1 for k in ten if k in NET)
    for k, v in ten.items():
        v = float(v)
        if k in NET and not (k == 'cuoi' and co and len(ten) > 1 and False):
            for a, b in _hai(NET[k][0]).items(): m[a] += b*v
            for a, b in NET[k][1].items(): d[a] = d.get(a, 0)+A(b, float)*v
        elif all(q in KENH_MAT for q in _hai({k: 0})):
            for a, b in _hai({k: v}).items(): m[a] += b
        elif (cx := _cam_xuc_than(k)):      # tên cảm xúc của bộ diễn cả người
            for a, b in cx[0].items(): m[a] += b*v
            for a, b in cx[1].items(): d[a] = d.get(a, 0)+A(b, float)*v
        else: g = difflib.get_close_matches(str(k), [*NET, *KENH_MAT], 4, .4); raise ValueError(f"không có nét mặt '{k}'" + (f", gần giống: {', '.join(g)}" if g else f"; có: {', '.join(NET)}"))
    return {k: float(np.clip(v, -1, 1.15)) for k, v in m.items()}, d
