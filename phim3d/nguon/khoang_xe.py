"""Buồng lái khoét rỗng và chỗ ngồi của 6 xe cũ, chỉ dựng khi có diễn viên lên xe (len_xe.py bật xe_song.KHOANG).

Xe mới khai chỗ ngồi ngay trong hàm dựng của mình bằng s.cho_ngoi; xe cũ giữ nguyên từng đỉnh nên chỗ ngồi nằm ở đây.
mo(s): gọi trong Xe.vo, trước khi đúc vỏ: trừ lòng cabin và khoang cửa khỏi SDF, thêm ghế, vô lăng.
"""
import math
import numpy as np
from functools import reduce
A = lambda *a: np.array(a, float)
_lon = lambda *a: reduce(np.maximum, a)
DEM_KINH = (.90, .84, .70)      # màu lót trong cabin


def vanh_lai(s, x, y, z, r=.17, nga=30, he=1.1):
    """Vô lăng quay được: vành, ba nan, trục ngắn."""
    import xe_song as X
    G = s.tay_lai((x, y, z), nga, he); g = math.radians(nga); n = A(0, math.cos(g), math.sin(g)); u, v = A(1, 0, 0), np.cross(n, A(1, 0, 0)); t = np.linspace(0, 2*np.pi, 36, endpoint=False); c = A(x, y, z)
    G.them(X.ong(c+np.cos(t)[:, None]*u*r+np.sin(t)[:, None]*v*r, .016, True), s.M('nhua'))
    for a in (.3, math.pi-.3, 1.5*math.pi): d = math.cos(a)*u+math.sin(a)*v; G.them(X.ong([c-n*.012, c+d*r*.97], .011), s.M('crom'))
    G.them(X.ong([c-n*.02, c+n*.012], .038, n=14), s.M('nhua')); G.them(X.ong([c-n*.20, c-n*.02], .016), s.M('thep'))


def ghe_don(s, x, y, z0, z, rong=.24, sau=.22, lung=.34, vl='nem_ghe', quay=0):
    """Ghế nệm có tựa: z0 sàn, z mặt ghế, y chỗ mông; lung: tựa cao bao nhiêu (0 là không tựa)."""
    import xe_song as X
    m = s.M(vl, mau=(.62, .20, .14), nham=.55); ch = s.M('gam'); R = X.quay(z=quay); dat = lambda g: X.bien((np.asarray(g[0])-A(x, y, 0), g[1]), R, (x, y, 0))
    h = min(.05, max(.025, (z-z0)*.4)); s.g.them(dat(X.hop((rong, sau, h), .03, (x, y-.04, z-h))), m)
    if z-2*h > z0+.01: s.g.them(dat(X.hop((rong*.72, sau*.7, (z-2*h-z0)/2+.01), .02, (x, y-.04, (z-2*h+z0)/2))), ch)
    if lung: s.g.them(dat(X.hop((rong*.96, .045, lung/2+.04), .04, (x, y+sau+.02, z+lung/2-.03))), m)


def _khoet(s, long_, cua, day, mau=DEM_KINH):
    """Trừ lòng cabin và các khoang cửa, cửa kính; mặt trong (từ độ cao day) quét màu sáng."""
    from xe_song import smax
    cu = s.f1; win = s.win
    def f(x, y, z):
        q = long_(x, y, z); c = np.minimum(win(x, y, z), cua(x, y, z)); return smax(smax(cu(x, y, z), -q, .03), -np.maximum(c, -9.), .02)
    s.f1 = f; f0 = s.f0; s.lop = [*s.lop, dict(f=lambda x, y, z: np.maximum(f0(x, y, z)+.031, day-z), mau=mau, nham=.55, bong=.1)]


def _lam_lam(s):
    from xe_song import smax, tru_x, hop2
    f0 = s.f0; om = lambda x, y, z: np.maximum(tru_x(y, z, -.98, .33, .47), np.abs(x)-.36)
    long_ = lambda x, y, z: smax(_lon(f0(x, y, z)+.075, .52-z, y+.44, -1.36-y), -om(x, y, z), .03)
    _khoet(s, long_, lambda x, y, z: np.maximum(np.minimum(hop2(y, z, -.83, 1.40, .34, .31, .10), hop2(y, z, .68, 1.38, .90, .375, .09)), .30-np.abs(x)), .50); ghe_don(s, 0, -.62, .74, .83, .44, .16, .30); vanh_lai(s, 0, -1.0, 1.20, .15)


def _bac_buyt(s):
    from xe_song import smax, tru_x, hop2
    f0 = s.f0; om = lambda x, y, z: np.maximum(np.minimum(tru_x(y, z, -1.38, .60, .80), tru_x(y, z, 1.48, .60, .80)), .40-np.abs(x)); be = lambda x, y, z: np.maximum(z-1.43, y+.62)
    long_ = lambda x, y, z: smax(_lon(f0(x, y, z)+.10, 1.06-z, -2.06-y, y-2.40), -np.minimum(om(x, y, z), be(x, y, z)), .03)
    cua = lambda x, y, z: np.where(x > 0, hop2(y, z, -1.68, 1.94, .34, .46, .12), 9.)
    _khoet(s, long_, lambda x, y, z: np.maximum(cua(x, y, z), .6-np.abs(x)), 1.04)
    for x, y in ((.52, -1.22), (-.52, -1.22)): ghe_don(s, x, y, 1.43, 1.53, .26, .18, .34)
    for x, y in ((.55, -.22), (.55, .60), (-.55, .98), (.55, 1.42), (-.55, 1.78)): ghe_don(s, x, y, 1.06, 1.50, .27, .20, .34)
    vanh_lai(s, .52, -1.66, 1.86)


def _cuu_hoa(s):
    from xe_song import smax, hop2, da_giac
    f0 = s.f0; truoc = da_giac([(-2.16, 1.64), (-2.02, 2.31), (-1.43, 2.31), (-1.43, 1.64)], .1)
    long_ = lambda x, y, z: _lon(f0(x, y, z)+.085, 1.40-z, -2.08-y, y+.42)
    _khoet(s, long_, lambda x, y, z: np.maximum(np.minimum(truoc(y, z), hop2(y, z, -.88, 1.975, .40, .335, .1)), .6-np.abs(x)), 1.38)
    for x in (.50, -.50): ghe_don(s, x, -1.42, 1.40, 1.47, .27, .18, .36); ghe_don(s, x, -.66, 1.40, 1.47, .27, .18, 0)
    vanh_lai(s, .50, -1.82, 1.80)


def _ben_ut(s):
    from xe_song import da_giac
    f0 = s.f0; cua = da_giac([(-1.10, 1.70), (-.97, 2.33), (-.21, 2.33), (-.21, 1.56), (-.50, 1.56), (-.64, 1.70)], .08)      # không thấp hơn mép dưới cánh cửa, kẻo trụ trước của cánh bị cắt rời
    long_ = lambda x, y, z: _lon(f0(x, y, z)+.085, 1.42-z, -1.20-y, y+.07)
    _khoet(s, long_, lambda x, y, z: np.maximum(cua(y, z), .6-np.abs(x)), 1.40)
    for x in (.44, -.44): ghe_don(s, x, -.36, 1.42, 1.50, .25, .17, 0)
    vanh_lai(s, .44, -.80, 1.83)


def _gio(s): vanh_lai(s, .32, -.18, 1.02, .15, 24)


def mo(s):
    k = s.goc.get('kieu_khoang') or s.ten.replace('_khoang', ''); k = k if k in _MO else KIEU
    if k in _MO: _MO[k](s)


KIEU = None      # kiểu gốc của xe tự tạo đang dựng (len_xe.py đặt)
_MO = dict(lam_lam=_lam_lam, bac_buyt=_bac_buyt, cuu_hoa=_cuu_hoa, ben_ut=_ben_ut, gio=_gio, **dict.fromkeys(('canh_sat', 'cuu_thuong', 'may_xuc'), lambda s: None))      # ba xe sau vốn đã rỗng, chỉ tách cửa (cua_xe.py)
# Chỗ ngồi: khoá như Xe.cho_ngoi. dich: vô lăng được dời tối đa mấy mét cho vừa người lái.
_v = lambda x, y, z, r=.17, nga=30: ('vanh', x, y, z, r, nga, 1.1)
_qua_buyt = lambda y, giua=.20: round(((giua-.336*.22-.176*y)/.487+(.22+y)/2)/2, 3)      # đường nhảy là đường cong: chọn điểm giữa sao cho lúc lọt qua vách người ở đúng giữa cửa
def _buyt(x, y): return dict(ngoi=(x, y, 1.50), san=1.06, cua=(-1.75, .22), qua=(-1.0, _qua_buyt(y), 1.75), tran=2.66, mat=2.10, ke=.35, truoc=y-.62)
CHO = {
    'dom_dom': {'lai': dict(ngoi=(0, .10, .655), san=.60, cua=(1.15, .05), tay=('can', .19, -.455, .935, (0, -.46, .9), 90, 0.), truot=(-.10, .22), truoc=-.38),
                'sau': dict(ngoi=(0, .66, .99), san=.62, cua=(1.15, .45), chan=(.36, .34, .62), yen=.20, truot=(0., .1))},
    'lam_lam': {'lai': dict(ngoi=(0, -.60, .83), san=.52, cua=(1.15, -.64), qua=(.62, -.60, 1.25), tay=_v(0, -1.0, 1.20, .15), dich=.16, chan=(.45, -1.02, .55), truot=(-.02, .03), tran=1.775, mat=1.46, ke=.22, truoc=-1.36),
                **{k: dict(ngoi=(.42*g, y, .945), san=.68, cua=(0, 2.30), qua=(0, 1.55, 1.30), quay=-90*g, truoc=-.55, tran=1.77) for k, g, y in (('sau', 1, .20), ('sau_2', -1, .60), ('sau_3', 1, 1.05), ('sau_4', -1, 1.25))}},
    'bac_buyt': {'lai': dict(ngoi=(.52, -1.20, 1.53), san=1.43, cua=(1.75, -1.68), qua=(1.05, -1.68, 1.95), tay=_v(.52, -1.66, 1.86), dich=.14, truot=(-.03, .06), tran=2.70, mat=2.12, ke=.28, truoc=-2.05),
                 'ben': dict(ngoi=(-.52, -1.20, 1.53), san=1.43, cua=(-1.75, .22), qua=(-1.0, _qua_buyt(-1.20, .17), 1.75), tran=2.70, mat=2.12, ke=.28, truoc=-2.05), 'sau': _buyt(.55, -.22), 'sau_2': _buyt(.55, .60), 'sau_3': _buyt(-.55, .98), 'sau_4': _buyt(.55, 1.42)},
    'cuu_hoa': {'lai': dict(ngoi=(.50, -1.40, 1.47), san=1.40, cua=(1.65, -1.78), qua=(1.05, -1.66, 1.90), tay=_v(.50, -1.82, 1.80), dich=.14, truot=(-.03, .06), tran=2.43, mat=2.0, ke=.25, truoc=-2.07),
                'ben': dict(ngoi=(-.50, -1.40, 1.47), san=1.40, cua=(-1.65, -1.78), qua=(-1.05, -1.66, 1.90), tran=2.43, mat=2.0, ke=.25, truoc=-2.07),
                'sau': dict(ngoi=(-.50, -.66, 1.47), san=1.40, cua=(-1.65, -.87), qua=(-1.05, -.78, 1.90), tran=2.43, mat=2.0, ke=.25, truoc=-1.16), 'sau_2': dict(ngoi=(.50, -.66, 1.47), san=1.40, cua=(1.65, -.87), qua=(1.05, -.78, 1.90), tran=2.43, mat=2.0, ke=.25, truoc=-1.16)},
    'ben_ut': {'lai': dict(ngoi=(.44, -.34, 1.50), san=1.42, cua=(1.50, -.56), qua=(.95, -.56, 1.95), tay=_v(.44, -.80, 1.83), dich=.14, truot=(-.03, .04), tran=2.46, mat=2.08, ke=.25, truoc=-1.18),
               'ben': dict(ngoi=(-.44, -.34, 1.50), san=1.42, cua=(-1.50, -.56), qua=(-.95, -.56, 1.95), tran=2.46, mat=2.08, ke=.25, truoc=-1.18),
               'sau': dict(ngoi=(.30, 1.35, 2.80), san=2.80, cua=(-1.65, 1.35), qua=(-1.0, 1.35, 3.25)), 'sau_2': dict(ngoi=(-.34, 1.50, 2.80), san=2.80, cua=(-1.65, 1.35), qua=(-1.0, 1.35, 3.25))},
    'gio': {'lai': dict(ngoi=(.32, .38, .71), san=.66, cua=(1.45, .10), tay=_v(.32, -.18, 1.02, .15, 24), dich=.14, truot=(-.10, .04), truoc=-.42, co_goi=.62), 'ben': dict(ngoi=(-.32, .38, .71), san=.66, cua=(-1.45, .10), truoc=-.42, co_goi=.62),
            'sau': dict(ngoi=(0, .88, 1.10), san=.76, cua=(-1.45, .75), truoc=.35)}}
# Xe bánh lớn của thú (Hổ, Sói, Tê, Sấu, thú tự tạo): ngồi trên chắn bùn sau, quay mặt ra ngoài, chân buông xuống cạnh bánh. Lưng cách mình thú và ống xả ít nhất 5 cm.
CHO_THU = {k: dict(ngoi=(1.60*g, 1.36, 2.04), san=1.52, cua=(2.55*g, 1.36), qua=(2.0*g, 1.36, 2.75), quay=90*g, truoc=-.56) for k, g in (('sau', 1), ('sau_2', -1))}
