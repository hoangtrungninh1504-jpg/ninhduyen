"""Thư viện động tác có tên. Mỗi mục chỉ là dữ liệu tư thế theo nhịp; Claude viết động tác mới cũng bằng đúng cách này."""
from dong_tac import DongTac, _loi
KHO, _dem = {}, {}


def them(ten, nhip, khoa, **k): KHO[ten] = (nhip, khoa, k)
def lay(ten, X=None):
    if ten not in KHO: raise _loi(ten, list(KHO), 'động tác')
    if ten not in _dem: n, k, t = KHO[ten]; _dem[ten] = DongTac(ten, n, k, **t)
    return _dem[ten]


BUONG = (.17, .06, -.95)
them('dung_tho', 4, {0: dict(hong=(0, 0, 0), lung=(0, 0, 0), tay=BUONG, gian=.0), 2: dict(hong=(.012, 0, -.012), lung=(-1.6, 0, 0), tay=(.19, .07, -.94), gian=.008)}, bpm=60, ta='đứng thở nhẹ', nhom='co_ban')
them('vay_tay', 2, {0: dict(tay_P=(.42, .22, .62), long_P=(0, 1, 0), ngon_P='xoe', khuyu_P=0, gap_P=(0, 22), lung=(0, 4, 0), dau=(0, 6, 0)), 1: dict(tay_P=(.62, .22, .52), long_P=(0, 1, 0), gap_P=(0, -24), lung=(0, 5, 0), dau=(0, 8, 0))}, bpm=150, ta='vẫy tay chào', nhom='co_ban')
them('lac_hong', 4, {0: dict(hong=(.13, 0, -.07), hong_x=(0, -9, 8), lung=(3, 9, -10), dau=(0, -6, 0), tay_T=(.34, .42, -.30), tay_P=(.26, .60, .08), ngon='nam', long=(-1, 0, .2), chan=(.10, 0, 0)), .5: dict(hong=(.10, 0, -.02)),
    1: dict(hong=(-.13, 0, -.07), hong_x=(0, 9, -8), lung=(3, -9, 10), dau=(0, 6, 0), tay_T=(.26, .60, .08), tay_P=(.34, .42, -.30), chan=(.10, 0, 0)), 1.5: dict(hong=(-.10, 0, -.02)),
    2: dict(hong=(.13, 0, -.07), hong_x=(0, -9, 8), lung=(3, 9, -10), dau=(0, -6, 0), tay_T=(.55, .30, .55), tay_P=(.34, .42, -.30), chan=(.10, 0, 0)), 2.5: dict(hong=(.10, 0, -.02)), 3: dict(hong=(-.13, 0, -.07), hong_x=(0, 9, -8), lung=(3, -9, 10), dau=(0, 6, 0), tay_T=(.34, .42, -.30), tay_P=(.55, .30, .55), chan=(.10, 0, 0)), 3.5: dict(hong=(-.10, 0, -.02))}, bpm=120, ta='lắc hông, hai tay thay nhau đưa lên', nhom='nhay')
