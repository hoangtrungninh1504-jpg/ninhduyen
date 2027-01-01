"""Thư viện động tác có tên. Mỗi mục chỉ là dữ liệu tư thế theo nhịp; Claude viết động tác mới cũng bằng đúng cách này."""
from dong_tac_chay import DongTac, _loi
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

them('dam_nhip', 4, {0: dict(hong=(.05, 0, -.10), lung=(5, 0, 0), dau=(6, 0, 0), tay_T=(.30, .55, .05), tay_P=(.30, .55, .05), ngon='nam', khuyu=25), .5: dict(hong=(.05, 0, -.01), lung=(0, 0, 0), dau=(-4, 0, 0), tay_T=(.30, .42, .32), tay_P=(.30, .42, .32)),
    1: dict(hong=(-.05, 0, -.10), lung=(5, 0, 0), dau=(6, 0, 0), tay=(.30, .55, .05)), 1.5: dict(hong=(-.05, 0, -.01), lung=(0, 0, 0), dau=(-4, 0, 0), tay=(.30, .42, .32)), 2: dict(hong=(.12, 0, -.10), hong_x=(0, -8, 0), lung=(0, 8, 12), tay_T=(.25, .25, .92), tay_P='hong', chan_P=(.18, 0, 0), ngon_P='xoe', ngon_T='chi'), 2.5: dict(hong=(.10, 0, -.03)),
    3: dict(hong=(.12, 0, -.10), hong_x=(0, -8, 0), lung=(0, 8, 12), tay_T=(.35, .20, .88), tay_P='hong', chan_P=(.18, 0, .0)), 3.5: dict(hong=(0, 0, -.03), hong_x=(0, 0, 0), lung=(0, 0, 0), chan_P=(0, 0, .10), tay_P=(.30, .42, .1))}, guong=True, bpm=120, ta='nhún, đấm nhịp rồi chỉ tay lên trời kiểu disco', nhom='nhay')
them('vong_tay', 8, {0: dict(tay_T=(.75, .15, .45), tay_P=(.75, .15, .45), long=(0, 1, 0), ngon='xoe', hong=(.10, 0, -.05), chan_T=(.12, 0, 0), chan_P=(.12, 0, 0), lung=(0, 8, 0), dau=(0, 8, 0)), 1: dict(tay_T=(.35, .1, .9), tay_P=(.35, .1, .9), hong=(-.10, 0, -.05), lung=(0, -8, 0), dau=(0, -8, 0)), 2: dict(tay=(.75, .15, .45), hong=(.10, 0, -.05), lung=(0, 8, 0), dau=(0, 8, 0)), 3: dict(tay=(.35, .1, .9), hong=(-.10, 0, -.05), lung=(0, -8, 0), dau=(0, -8, 0)),
    4: dict(tay=('chap', .0), hong=(0, 0, -.12), lung=(10, 0, 0), dau=(5, 0, 0)), 4.5: dict(tay=('chap', 1.6), hong=(0, 0, -.04)), 5: dict(tay=('chap', .0), hong=(0, 0, -.12)), 6: dict(tay=(.55, .55, .35), hong=(0, 0, 0), lung=(-8, 0, 0), dau=(-10, 0, 0), bay=0), 6.4: dict(hong=(0, 0, -.16), tay=(.45, -.1, -.6)), 6.8: dict(bay=.0), 7.1: dict(bay=.28, hong=(0, 0, .02), tay=(.55, .1, .85), ban=(30, 0)), 7.45: dict(bay=0., ban=(8, 0)), 7.6: dict(hong=(0, 0, -.14), ban=(0, 0), tay=(.7, .2, .2))}, bpm=126, ta='vòng tay sang hai bên, vỗ tay, bật nhảy', nhom='nhay')
them('nguoi_may', 8, {0: dict(kieu='giat', tay_T=(.30, .45, .10), tay_P=(.30, .10, -.70), ngon='khep', khuyu=30, dau=(0, 0, 30), lung=(0, 0, 12), chan=(.05, 0, 0)), 1: dict(tay_T=(.30, .10, -.70), tay_P=(.30, .45, .10), dau=(0, 0, -30), lung=(0, 0, -12)), 2: dict(tay_T=(.62, .02, .35), tay_P=(.62, .02, -.35), dau=(0, 14, 0), lung=(0, 0, 0)), 3: dict(tay_T=(.62, .02, -.35), tay_P=(.62, .02, .35), dau=(0, -14, 0)), 4: dict(tay=(.12, .62, .0), dau=(20, 0, 0), lung=(28, 0, 0), hong=(0, -.05, -.08)), 5: dict(lung=(0, 0, 0), dau=(0, 0, 0), hong=(0, 0, 0)), 6: dict(tay=(.5, .3, .55), lung=(0, 0, 22), hong_x=(0, 0, -8)), 7: dict(lung=(0, 0, -22), hong_x=(0, 0, 8))}, kieu='giat', bpm=110, ta='điệu người máy, bật rồi khựng', nhom='nhay')
_VO = {0: dict(bay=1.25, hong=(0, 0, 0), hong_x=(5, 0, 0), dau=(-6, 0, 0), truoc_T=(.05, .35, 1.15), truoc_P=(.05, .35, 1.15), chan_T=(0, 0, .25), chan_P=(0, 0, .25)), .9: dict(bay=1.5, hong_x=(-4, 0, 0), dau=(2, 0, 0), truoc_T=(-.15, -.35, 0), truoc_P=(-.15, -.35, 0), chan_T=(.1, -.1, 0), chan_P=(.1, -.1, 0)), 1.5: dict(truoc_T=(-.10, -.25, .45), truoc_P=(-.10, -.25, .45))}
them('boi_cheo', 2, _VO, bpm=70, truot=True, can=False, di=(0, 3.2), ta='rùa biển, hải cẩu bơi giữa nước, hai vây trước quạt như cánh', nhom='co_ban')
