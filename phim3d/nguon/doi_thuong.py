"""Việc đời thường: vẽ, viết, câu cá, chụp ảnh, đạp xe, chèo thuyền, quét nhà, rửa bát, ăn, ngủ, đọc sách, chơi đàn, thả diều; thú bốn chân giơ chân, cọ đầu, dụi.

    na.lam(2, 'vẽ', den=7)      # DienVien.lam gọi dat() ở đây; đồ đi kèm tự hiện lúc bắt đầu, tự cất lúc xong

Động tác viết bằng nhịp của dong_tac.py. Đồ vật dựng SAU khi đã giải xong dáng: mỗi món lấy chỗ từ bàn tay, mông, bàn chân thật
của chính nhân vật đó nên cao thấp, béo gầy gì cũng vừa. Đồ là vật bpy có khoá chuyển động, máy vẽ nhanh và Blender cùng thấy.
Toạ độ trong tệp này là của nhân vật: +X bên trái, -Y trước mặt, +Z lên, chưa nhân cỡ.
"""
import math
import numpy as np
from xuong import A, LEN, TRAI, TRUOC, chuan, nhan, quanh, quat, khung, muot, em, bien_da, T_
F_ = 24
_D = 'đứng'
_GHE = dict(dang='ngồi ghế', hong=(0, -.44, -.47), chan=_D)


# ───────────────────────── động tác ─────────────────────────
def _tay(x, y, z, ngon='cầm', long='vào', **k): return dict(o=(x, y, z), ngon=ngon, long=long, **k)


def _dap():
    """Một vòng bàn đạp, tám mốc, hai chân lệch nhau nửa vòng. Chỗ tính bằng bề dài chân."""
    ra = []
    for i in range(9):
        g = i*math.pi/4; f = lambda a: dict(dat=(-.05, .16+.17*math.cos(a), .40+.17*math.sin(a)), got=12-14*math.cos(a), xoay=0)
        ra.append((i*.5, dict(chan_T=f(-g), chan_P=f(math.pi-g), kieu='đều')))
    ra[0][1].update(dang=_D, hong=(.015, -.26, .15), xoay=(16, 0, 2), than=(12, 0, -2), dau=(-20, 0, 0), tay=_tay(.02, .80, -.34, 'nắm', 'xuống'), mat=dict(cuoi=.7))
    ra[4][1].update(hong=(-.015, -.26, .15), xoay=(16, 0, -2), than=(12, 0, 2)); return ra


VIEC = {
    'vẽ': dict(bpm=84, lap=True, dai=8, nhip=[
        (0, dict(dang=_D, xoay=(0, 0, -14), than=(3, 0, -14), dau=(0, 0, -16), hong=(.03, 0, -.03), tay_P=_tay(.50, .46, .10, long='trước'), tay_T=_tay(-.16, .48, -.36, 'cầm', 'lên'), mat=dict(cuoi=.5))),
        (.7, dict(tay_P=_tay(.50, .56, .28, long='trước'))), (1.4, dict(tay_P=_tay(.50, .66, .12, long='trước'))), (2.1, dict(tay_P=_tay(.50, .56, -.06, long='trước'), dau=(4, 3, -18))), (2.8, dict(tay_P=_tay(.50, .46, .10, long='trước'))),
        (3.6, dict(hong=(-.03, 0, -.03), tay_P=_tay(.50, .64, .22, long='trước'), than=(6, 0, -18))), (4.4, dict(tay_P=_tay(.50, .46, .22, long='trước'))), (5.2, dict(tay_P=_tay(.50, .64, .02, long='trước'), than=(3, 0, -14))),
        (6, dict(tay_P=_tay(.34, .44, -.14, long='trước'), than=(-5, 0, -8), dau=(-3, 10, -22), mat=dict(cuoi=1))), (7, dict(tay_P=_tay(.34, .44, -.14, long='trước'), dau=(-3, -6, -22)))]),
    'viết': dict(bpm=120, lap=True, dai=8, nhip=[
        (0, dict(**_GHE, than=(15, 0, -3), dau=(20, 4, -3), tay_T=_tay(-.06, .60, -.44, 'thẳng', 'xuống'), tay_P=_tay(.00, .58, -.43, 'cầm', 'vào')))] +
        [(i*.5, dict(tay_P=_tay(.00-.020*i if i < 14 else -.13, .58+(.022 if i % 2 else -.012), -.43, 'cầm', 'vào'))) for i in range(1, 14)] + [(7.4, dict(tay_P=_tay(-.10, .55, -.36, 'cầm', 'vào')))] + [(4, dict(dau=(19, -3, 3), than=(15, 0, 1)))]),
    'câu cá': dict(bpm=90, lap=True, dai=12, nhip=[
        (0, dict(dang=_D, chan='đứng, ra 0.05', hong=(.04, 0, -.04), than=(4, 0, 0), dau=(4, 0, 0), tay_P=_tay(-.10, .46, -.50, 'nắm', 'vào'), tay_T=_tay(-.26, .74, -.30, 'nắm', 'vào'), mat=dict(cuoi=.3))),
        (3.5, dict(hong=(-.04, 0, -.04), dau=(2, 5, 8))), (5.5, dict(dau=(6, 0, -3))), (7, dict(hong=(0, 0, -.04), than=(6, 0, 0), dau=(8, 0, 0), tay_P=_tay(-.10, .46, -.50, 'nắm', 'vào'), tay_T=_tay(-.26, .74, -.30, 'nắm', 'vào'))),
        (7.4, dict(than=(14, 0, 0), hong=(0, .05, -.10), tay_T=_tay(-.26, .80, -.44, 'nắm', 'vào'), kieu='bật', mat=dict(ham=.5, may=1, cuoi=.2))), (8.4, dict(hong=(0, -.12, -.10), xoay=(-6, 0, 0), than=(-8, 0, 0), dau=(-6, 0, 0), tay_P=_tay(-.10, .50, -.40, 'nắm', 'vào'), tay_T=_tay(-.26, .62, .12, 'nắm', 'vào'), kieu='đà bật', mat=dict(cuoi=1, ham=.5))),
        (9.5, dict(hong=(0, -.10, -.07), dau=(-10, 4, 0))), (10.8, dict(hong=(0, -.10, -.07), tay_T=_tay(-.26, .62, .12, 'nắm', 'vào'), tay_P=_tay(-.10, .50, -.40, 'nắm', 'vào'), xoay=(-5, 0, 0), than=(-7, 0, 0), dau=(-10, -4, 0), mat=dict(cuoi=1, ham=.3)))]),
    'chụp ảnh': dict(bpm=90, lap=True, dai=6, nhip=[
        (0, dict(dang=_D, chan_T='đứng, ra 0.05, trước 0.10', chan_P='đứng, ra 0.05, sau 0.06', hong=(0, 0, -.07), than=(8, 0, 0), dau=(0, 0, 0), tay='mắt, trước 0.16, ra 0.05, cầm, lòng vào, khuỷu xuống')), (2, dict(hong=(.03, .02, -.11), than=(11, 4, 0), dau=(-2, 5, 0))),
        (3, dict(hong=(.03, .02, -.11), sk='chụp')), (3.3, dict(than=(10, 4, 0))), (4.2, dict(hong=(-.03, 0, -.07), than=(8, -4, 0), dau=(0, -5, 0), mat=dict(cuoi=1))), (5, dict(hong=(-.03, 0, -.07)))]),
    'đạp xe tại chỗ': dict(tua=True, tho=False, bpm=150, lap=True, dai=4, nhip=_dap()),
    'chèo thuyền': dict(tua=True, bpm=72, lap=True, dai=4, tho=False, nhip=[
        (0, dict(dang='ngồi ghế', hong=(0, -.40, -.50), chan='đứng, trước 0.24, lên 0.13', xoay=(0, 4, 0), than=(12, 6, -22), dau=(-6, -4, 16), tay_T=_tay(.10, .66, -.52, 'nắm', 'xuống'), tay_P=_tay(-.10, .62, .12, 'nắm', 'xuống'), mat=dict(cuoi=.7))),
        (1.1, dict(xoay=(0, 4, 0), than=(2, 6, 16), dau=(-2, -4, -12), tay_T=_tay(.22, .36, -.52, 'nắm', 'xuống'), tay_P=_tay(-.16, .78, .06, 'nắm', 'xuống'))),
        (2, dict(xoay=(0, -4, 0), than=(12, -6, 22), dau=(-6, 4, -16), tay_P=_tay(.10, .66, -.52, 'nắm', 'xuống'), tay_T=_tay(-.10, .62, .12, 'nắm', 'xuống'))),
        (3.1, dict(xoay=(0, -4, 0), than=(2, -6, -16), dau=(-2, 4, 12), tay_P=_tay(.22, .36, -.52, 'nắm', 'xuống'), tay_T=_tay(-.16, .78, .06, 'nắm', 'xuống')))]),
    'quét nhà': dict(bpm=96, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, chan_T='đứng, ra 0.08, trước 0.12', chan_P='đứng, ra 0.08, sau 0.10', hong=(.05, 0, -.06), xoay=(8, 0, 12), than=(14, 0, 16), dau=(6, 0, -10), tay_P=_tay(-.10, .48, -.16, 'nắm', 'vào'), tay_T=_tay(.06, .66, -.56, 'nắm', 'vào'), mat=dict(cuoi=.4))),
        (1, dict(hong=(-.05, 0, -.08), xoay=(8, 0, -14), than=(16, 0, -18), dau=(6, 0, 12), tay_P=_tay(.02, .46, -.10, 'nắm', 'vào'), tay_T=_tay(-.34, .68, -.56, 'nắm', 'vào'), kieu='dồn')), (1.5, dict(hong=(-.05, 0, -.07))),
        (2, dict(hong=(.05, 0, -.06), xoay=(8, 0, 12), than=(14, 0, 16), dau=(6, 0, -10), tay_P=_tay(-.10, .48, -.16, 'nắm', 'vào'), tay_T=_tay(.06, .66, -.56, 'nắm', 'vào'))), (3, dict(hong=(-.05, 0, -.08), xoay=(8, 0, -14), than=(16, 0, -18), dau=(8, 0, 12), tay_P=_tay(.02, .46, -.10, 'nắm', 'vào'), tay_T=_tay(-.34, .68, -.56, 'nắm', 'vào'), kieu='dồn'))]),
    'rửa bát': dict(bpm=110, lap=True, dai=8, nhip=[
        (0, dict(dang=_D, hong=(.04, 0, -.03), than=(9, 0, 0), dau=(18, 3, 0), tay_T=_tay(-.14, .62, -.40, 'cầm', 'vào'), tay_P=_tay(-.10, .56, -.38, 'cầm', 'trước'), mat=dict(cuoi=.6)))] +
        [(i*.5, dict(tay_P=_tay(-.12+.09*math.cos(i*math.pi/2), .56, -.37+.10*math.sin(i*math.pi/2), 'cầm', 'trước'), kieu='đều')) for i in range(1, 12)] +
        [(3, dict(hong=(-.04, 0, -.03), dau=(18, -5, 0))), (6.2, dict(tay_T=_tay(-.14, .64, -.40, 'cầm', 'vào'), dau=(12, 0, 0))), (6.9, dict(tay_T=_tay(-.14, .66, -.20, 'cầm', 'vào'), tay_P=_tay(.10, .54, -.46, 'cầm', 'trước'), dau=(0, 8, 4), than=(3, 0, 0), mat=dict(cuoi=1))), (7.4, dict(tay_T=_tay(-.14, .66, -.20, 'cầm', 'vào')))]),
    'ăn': dict(bpm=84, lap=True, dai=4, nhip=[
        (0, dict(**_GHE, than=(10, 0, 0), dau=(12, 0, 0), tay_T=_tay(-.22, .62, -.30, 'cầm', 'lên'), tay_P=_tay(.06, .62, -.18, 'cầm', 'vào'), mat=dict(ham=0, cuoi=.6))), (.5, dict(tay_P=_tay(.02, .64, -.22, 'cầm', 'vào'))),
        (1.3, dict(tay_P='miệng, trước 0.14, ra 0.10, cầm', dau=(4, 0, -3), mat=dict(ham=.75))), (1.7, dict(tay_P='miệng, trước 0.12, ra 0.10, cầm', dau=(0, 0, -3), mat=dict(ham=.8))), (2.2, dict(tay_P=_tay(.10, .62, -.16, 'cầm', 'vào'), mat=dict(ham=.05, cuoi=1))),
        (2.6, dict(dau=(5, 5, 0), mat=dict(ham=.3))), (3, dict(dau=(4, -4, 0), mat=dict(ham=.05))), (3.4, dict(dau=(8, 3, 0), mat=dict(ham=.3)))]),
    'ngủ': dict(bpm=60, lap=True, dai=4, vao=1.1, ra=.9, nhip=[
        (0, dict(dang='nằm ngửa', dau=(6, 0, 10), than=(4, 0, 0), tay_T='bụng, trước 0.04', tay_P='buông, ra 0.10', mat=dict(nham_mat=1, ham=.05, cuoi=.3))), (2, dict(dang='nằm ngửa', than=(-1, 0, 0), dau=(4, 0, 12), tay_T='bụng, trước 0.07', tay_P='buông, ra 0.10', mat=dict(nham_mat=1, ham=.28, cuoi=.3)))]),
    'đọc sách': dict(bpm=60, lap=True, dai=8, nhip=[
        (0, dict(**_GHE, than=(6, 0, 0), dau=(17, 0, 7), tay=_tay(-.16, .70, -.20, 'cầm', 'vào'), mat=dict(nhin_z=-.4, nhin_x=.5, cuoi=.4))), (2.6, dict(dau=(17, 0, -7), mat=dict(nhin_x=-.5))), (3.2, dict(dau=(20, 0, 7), mat=dict(nhin_x=.5))), (5.6, dict(dau=(20, 0, -7), mat=dict(nhin_x=-.5, cuoi=.9))),
        (6.1, dict(tay_P=_tay(-.16, .70, -.20, 'cầm', 'vào'))), (6.5, dict(tay_P=_tay(-.04, .62, -.08, 'cầm', 'vào'))), (7, dict(tay_P=_tay(-.34, .64, -.06, 'cầm', 'vào'), dau=(14, 4, 0))), (7.5, dict(tay_P=_tay(-.16, .70, -.20, 'cầm', 'vào')))]),
    'chơi đàn': dict(bpm=112, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, chan='đứng, ra 0.06', hong=(.05, 0, -.05), xoay=(0, -3, 0), than=(2, 4, 4), dau=(6, -6, 10), tay_T=_tay(.44, .46, -.14, 'cầm', 'sau'), tay_P=_tay(-.22, .50, -.40, 'cầm', 'sau'), mat=dict(cuoi=.9)))] +
        [(i*.5, dict(tay_P=_tay(-.22, .50, -.40-(.13 if i % 2 else 0), 'cầm', 'sau'))) for i in range(1, 8)] + [(1, dict(hong=(0, 0, -.02))), (2, dict(hong=(-.05, 0, -.05), xoay=(0, 3, 0), than=(2, -4, 4), dau=(-4, 6, 2), tay_T=_tay(.36, .46, -.18, 'cầm', 'sau'))), (3, dict(hong=(0, 0, -.02))), (3.5, dict(tay_T=_tay(.44, .46, -.14, 'cầm', 'sau')))]),
    'thả diều': dict(bpm=70, lap=True, dai=6, nhip=[
        (0, dict(dang=_D, chan_T='đứng, trước 0.16', chan_P='đứng, sau 0.08, ra 0.05', hong=(0, .02, -.03), xoay=(-3, 0, 8), than=(-6, 0, 8), dau=(-20, 0, 8), tay_P=_tay(.00, .66, .34, 'nắm', 'vào'), tay_T=_tay(-.14, .52, -.30, 'nắm', 'vào'), mat=dict(cuoi=1, ham=.25))),
        (1.4, dict(tay_P=_tay(.02, .48, .18, 'nắm', 'vào'), tay_T=_tay(-.14, .56, -.24, 'nắm', 'vào'), hong=(0, -.06, -.07), than=(-9, 0, 4), kieu='dồn')), (2.6, dict(tay_P=_tay(.06, .72, .42, 'nắm', 'vào'), tay_T=_tay(-.14, .50, -.32, 'nắm', 'vào'), hong=(.03, .05, -.02), than=(-5, 0, 10), dau=(-22, 4, 10))),
        (4, dict(tay_P=_tay(-.02, .50, .24, 'nắm', 'vào'), hong=(-.03, -.04, -.06), than=(-8, 0, 6), dau=(-20, -4, 6))), (5, dict(tay_P=_tay(.02, .70, .38, 'nắm', 'vào'), hong=(0, .03, -.03)))]),
}
VIEC4 = {
    'giơ chân trước': dict(than='bon_chan', bpm=100, lap=True, dai=4, nhip=[
        (0, dict(dang='ngồi', tay_P=dict(hang=(.02, .70, -.16), got=24), dau=(24, -8, -6), duoi=(-6, 16, 0), mat=dict(cuoi=1))), (1, dict(tay_P=dict(hang=(.02, .62, -.44), got=40), dau=(28, -4, -6), duoi=(-6, -16, 0))), (2, dict(tay_P=dict(hang=(.02, .70, -.16), got=24), dau=(24, -9, -6), duoi=(-6, 16, 0))), (3, dict(tay_P=dict(hang=(.02, .62, -.44), got=40), dau=(28, -4, -6), duoi=(-6, -16, 0)))]),
    'cọ đầu': dict(than='bon_chan', bpm=80, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, hong=(.05, 0, -.04), xoay=(0, 4, 5), than=(0, 8, 12), dau=(6, 26, 16), duoi=(40, 12, 8), tai=14, mat=dict(nham_mat=1, cuoi=1))), (1, dict(hong=(.08, .06, -.05), than=(0, 11, 17), dau=(-10, 34, 8), duoi=(44, -6, 8))),
        (2, dict(hong=(.05, .02, -.04), than=(0, 8, 12), dau=(10, 20, 24), duoi=(40, -14, 8), mat=dict(nham_mat=1, cuoi=1))), (3, dict(hong=(.08, .06, -.05), than=(0, 11, 16), dau=(-6, 32, 6), duoi=(44, 8, 8)))]),
    'dụi': dict(than='bon_chan', bpm=96, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, hong=(0, -.02, -.03), xoay=(5, 0, 0), than=(6, 0, 0), dau=(30, 0, 0), duoi=(26, 14, 6), mat=dict(nham_mat=1, cuoi=1))), (.8, dict(hong=(0, .08, -.02), xoay=(3, 0, 3), than=(-2, 0, 5), dau=(-4, 14, 8), tai=12, duoi=(30, -14, 6), kieu='dồn')),
        (2, dict(hong=(0, -.02, -.03), xoay=(5, 0, 0), than=(6, 0, 0), dau=(30, 0, 0), tai=0, duoi=(26, 14, 6))), (2.8, dict(hong=(0, .08, -.02), xoay=(3, 0, -3), than=(-2, 0, -5), dau=(-4, -14, -8), tai=12, duoi=(30, -14, 6), kieu='dồn'))]),
    # việc của người mà thú bốn chân làm theo kiểu của nó
    'ngủ': dict(than='bon_chan', bpm=60, lap=True, dai=4, vao=1., ra=.8, nhip=[(0, dict(dang='nằm', dau=(26, 0, 14), duoi=(-14, 24, 14), tai=10, mat=dict(nham_mat=1, cuoi=.3))), (2, dict(dang='nằm', than=(-2, 0, 0), dau=(23, 0, 14), duoi=(-14, 20, 14), tai=10, mat=dict(nham_mat=1, cuoi=.3)))]),
    'ăn': dict(than='bon_chan', bpm=120, lap=True, dai=4, nhip=[
        (0, dict(dang=_D, hong=(0, -.04, -.04), xoay=(12, 0, 0), than=(10, 0, 0), dau=(24, 0, 0), tay='đứng, ra 0.10, trước 0.08', duoi=(24, 14, 6), mat=dict(ham=.6))), (.7, dict(dau=(31, 0, 0), mat=dict(ham=.1))), (1.4, dict(dau=(23, 4, 4), mat=dict(ham=.6))), (2, dict(duoi=(24, -14, 6), dau=(31, 0, 0), mat=dict(ham=.1))), (3, dict(dau=(23, -4, -4), mat=dict(ham=.6)))]),
}
_GOI = {'vẽ': 've tranh|to mau|ve hinh', 'viết': 'viet chu|viet bai|viet thu|hoc bai|lam bai', 'câu cá': 'cau|ngoi cau|cau ca vui', 'chụp ảnh': 'chup hinh|chup|chup anh vui', 'đạp xe tại chỗ': 'dap xe|xe dap|dap xe dap|di xe dap', 'chèo thuyền': 'cheo|cheo xuong|cheo kayak|cheo ghe',
        'quét nhà': 'quet|quet san|quet don|quet lop', 'rửa bát': 'rua chen|rua dia|rua bat dia', 'ăn': 'an com|an uong', 'ngủ': 'nam ngu|di ngu', 'đọc sách': 'doc|doc truyen|xem sach', 'chơi đàn': 'dan|danh dan|gay dan|choi ghi ta|dan ghi ta|choi guitar', 'thả diều': 'choi dieu|dieu',
        'giơ chân trước': 'gio chan|xin chan|4 gio chan truoc|4 gio chan', 'cọ đầu': '4 co dau|co ma', 'dụi': '4 dui|dui dau|dui dui'}
TEN = [*VIEC, *(k for k in VIEC4 if k not in VIEC)]
_BANG = None


def tim(ten):
    """Tên gõ có dấu, không dấu hay gọi khác -> tên trong VIEC, VIEC4; không phải việc ở đây thì None."""
    global _BANG
    from dong_tac import chuan as bo_dau
    if _BANG is None: _BANG = {bo_dau(k): k for k in TEN}; _BANG.update({q: k for k, v in _GOI.items() for q in v.split('|')})
    return _BANG.get(bo_dau(ten))


def dat(nv, t, ten, den=None, bpm=None, lan=None, to=1., vao=.5, ra=.5):
    """Đặt một việc vào phim cho diễn viên nv. Trả về giây xong."""
    import dong_tac as D, nv_ghep
    from dong_tac_chay import Lop
    bon = nv.X.kieu == 'bon_chan'; bang = VIEC4 if bon else VIEC
    if not nv.ghep or (not bon and (nv.X.kieu != 'hai_chan' or 'tay_T' not in nv.X.chi or 'chan_T' not in nv.X.chi)): raise ValueError(f"{nv.ten} không có đủ hai tay hai chân để '{ten}'")
    if ten not in bang: raise ValueError(f"{nv.ten} đi bốn chân nên không '{ten}' được; làm được: {', '.join(VIEC4)}" if bon else f"'{ten}' là động tác của thú bốn chân, {nv.ten} làm được: {', '.join(VIEC)}")
    q = dict(bang[ten]); vao, ra = q.pop('vao', vao), q.pop('ra', ra); nhip = D._gop(q.pop('nhip')); q.pop('than', None); kho = nv.p.__dict__.setdefault('_dt_kho', {}); k = (nv.ma, 'doi_thuong', ten)
    if k not in kho: kho[k] = nv_ghep.kenh_tu_dt(nv.X, D.lam(ten, nhip, so_do=nv.so_do('bon_chan' if bon else None), **q))
    kc = kho[k]; b = float(bpm or kc.bpm); dai = kc.nhip*60/b; het = float(den) if den is not None else t+dai*(lan or 1); D_ = max(het-t, .1); vao, ra = min(vao, D_*.35), min(ra, D_*.35)
    nhip0 = max(0., 10.6-D_*b/60) if ten == 'câu cá' else 0.      # quay ngắn thì vào thẳng khúc cuối để vẫn thấy giật được cá
    nv.lenh.append(Lop(kc, t, het, b, vao, ra, to, nhip0)); nv.cat.append((t, het, True)); nv._kq = None
    for nut, m in kc.nut.items():      # nét mặt đi theo nhịp, lặp cùng động tác
        if len(m): g = np.arange(0, D_+1e-6, .1); v = np.interp(np.mod(g*b/60+nhip0, kc.nhip), [x[0] for x in m], [x[1] for x in m]); nv._them_nut(nut, [(t+float(a), float(c)) for a, c in zip(g, v)])
    if not hasattr(nv, '_dinh_cung'):      # chỗ các khối cứng lúc dựng, lấy trước khi phim có chuyển động
        cam = {o.name for o, *_ in nv.cam_do}; nv._dinh_cung = [(nv_ghep._dinh(q), g) for o, g in nv.t.cung if g != 'dau' and g in nv.X.ten for q in [o, *o.children_recursive] if q.type == 'MESH' and q.name not in cam and len(q.data.vertices)]
    nv.viec_dt = getattr(nv, 'viec_dt', [])+[dict(ten=ten, t=t, den=het, vao=vao, ra=ra, bpm=b, nhip0=nhip0, dai=kc.nhip)]
    return round(het, 3)


# ───────────────────────── nặn đồ vật ─────────────────────────
def _mau(h): h = h.lstrip('#'); return tuple(((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0, 2, 4))
MAU = dict(go='#c98a4b', go_dam='#8a5630', go_sang='#e7b878', trang='#fbf7ee', giay='#fffaf0', den='#2d2f3a', xam='#9aa3b2', bac='#d5dbe6', do='#f0503c', cam='#ff9a3c', vang='#ffcf3f', xanh='#3f9df0', xanh_dam='#2a66c8', luc='#4fc16b', hong='#ff8fb5', tim='#9b6cf0', da_troi='#9fdcff', com='#fffdf5', kinh='#5fc4f5', rom='#e6c163', bong='#e9f7ff')


class Khoi:
    """Gom các khối tròn trịa thành một lưới nhiều màu."""
    def __init__(s): s.V, s.F, s.M, s.n, s.mau = [], [], [], 0, []
    def _them(s, V, F, mau):
        if mau not in s.mau: s.mau.append(mau)
        s.V.append(np.asarray(V, float)); s.F += [tuple(int(i)+s.n for i in f) for f in F]; s.M += [s.mau.index(mau)]*len(F); s.n += len(V); return s
    def ong(s, P, r, mau, kin=False, m=12):
        """Ống đi qua các điểm P, hai đầu bo."""
        P = np.asarray(P, float); N = len(P); R = np.broadcast_to(np.asarray(r, float), N); d = np.roll(P, -1, 0)-np.roll(P, 1, 0) if kin else np.gradient(P, axis=0); d = chuan(d); g = np.arange(m)*2*math.pi/m; u = None; Q = []
        if not kin: P = np.concatenate([P[:1]-d[:1]*R[0]*.35, P, P[-1:]+d[-1:]*R[-1]*.35]); d = np.concatenate([d[:1], d, d[-1:]]); R = np.r_[R[0]*.55, R, R[-1]*.55]; N += 2
        for i in range(N): G = khung(d[i], u if u is not None else LEN if abs(d[i][2]) < .9 else TRAI); u = G[:, 1]; Q.append(P[i]+R[i]*(np.cos(g)[:, None]*G[:, 1]+np.sin(g)[:, None]*G[:, 2]))
        F = [(i*m+j, i*m+(j+1) % m, ((i+1) % N)*m+(j+1) % m, ((i+1) % N)*m+j) for i in range(N if kin else N-1) for j in range(m)]
        return s._them(np.concatenate(Q), F+([] if kin else [tuple(range(m))[::-1], tuple(range((N-1)*m, N*m))]), mau)
    def tien(s, ho_so, mau, tam=(0, 0, 0), m=28, truc=LEN):
        """Khối tiện: hồ sơ [(bán kính, cao)] từ dưới lên, quay quanh truc."""
        H = [(max(a, 1e-4), b) for a, b in ho_so]; g = np.arange(m)*2*math.pi/m; G = khung(chuan(A(truc, float)), TRAI if abs(truc[0]) < .9 else LEN); V = np.concatenate([b*G[:, 0]+a*(np.cos(g)[:, None]*G[:, 1]+np.sin(g)[:, None]*G[:, 2]) for a, b in H])+A(tam, float)
        return s._them(V, [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(len(H)-1) for j in range(m)], mau)
    def cau(s, tam, r, mau, m=16): a = np.linspace(-math.pi/2, math.pi/2, 9); k = Khoi(); k.tien([(math.cos(x), math.sin(x)) for x in a], mau, m=m); return s._them(k.V[0]*A(np.broadcast_to(r, 3), float)+A(tam, float), k.F, mau)
    def hop(s, tam, nua, mau, G=None, vat=.18):
        """Hộp vát cạnh. nua: nửa cỡ ba chiều; G: hướng."""
        h = A(nua, float); b = min(h)*vat; P, F = [], []
        for i in range(3):
            for sg in (-1, 1):
                u, w = (i+1) % 3, (i+2) % 3; d = len(P)
                for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1)): x = np.zeros(3); x[i], x[u], x[w] = sg*h[i], a*(h[u]-b), e*(h[w]-b); P.append(x)
                F.append((d, d+1, d+2, d+3) if sg > 0 else (d+3, d+2, d+1, d))
        P = A(P); S = np.sign(P); huong = lambda f: f if np.cross(P[f[1]]-P[f[0]], P[f[2]]-P[f[0]])@P[list(f)].mean(0) > 0 else f[::-1]; goc = {}
        for j, x in enumerate(S): goc.setdefault(tuple(x), []).append(j)
        ds = list(goc.items()); F += [huong(tuple(j)) for _, j in ds]
        for x, (sa, ja) in enumerate(ds):
            for sb, jb in ds[x+1:]:
                kh = [i for i in range(3) if sa[i] != sb[i]]
                if len(kh) == 1: ia, ib = (sorted((j for j in q if j//8 != kh[0]), key=lambda j: j//8) for q in (ja, jb)); F.append(huong((ia[0], ia[1], ib[1], ib[0])))
        return s._them(P@(np.eye(3) if G is None else np.asarray(G)).T+A(tam, float), F, mau)
    def vat(s, ten, cot, muot_=True):
        from chung import mesh, vat_lieu, vat_the
        vl = [vat_lieu(f'DT_{m}', _mau(MAU.get(m, m)), .25 if m in ('bac', 'kinh') else .5, phu_bong=.3 if m in ('do', 'xanh', 'vang', 'bac', 'kinh', 'bong') else 0.) for m in s.mau]; o = vat_the(ten, mesh(ten, np.concatenate(s.V), s.F, vl, s.M, muot=muot_), cot); o.rotation_mode = 'QUATERNION'; return o


class Canh:
    """Một việc đang làm: chỗ tay, đầu, mông, chân đã giải của nhân vật, và cách đặt đồ vào phim."""
    def __init__(s, nv, k, v):
        s.nv, s.X, s.R, s.T, s.v = nv, nv.X, k['R'], k['T'], v; s.Z = quanh(LEN, k['h']); s.pos = k['pos']; X = s.X; s.n = len(s.T); s.L = X.L; s.b = X.do['ban_tay']; s.cot = nv.p.cot; s.ds = []
        t0, t1 = v['t']+v['vao']*.5, v['den']-v['ra']*.7; g = np.flatnonzero((s.T >= t0) & (s.T <= t1)); i = min(int(np.searchsorted(s.T, (v['t']+v['den'])/2)), s.n-1); s.g = g if len(g) else A([i]); s.i = int(s.g[len(s.g)//2])
        s.nhip = (s.T-v['t'])*v['bpm']/60+v['nhip0']; s.pha = np.mod(s.nhip, v['dai']); s.hien = muot((s.T-v['t']+.12)/.3)*(1-muot((s.T-v['den']+.22)/.3)); s.W = {c: X.chi[c] for c in X.chi}; s.H = float(nv._cao/nv.co); s.day = s.b*.085      # day: bán kính cán đồ vừa nắm tay
        s.u = X.do['tay'] if 'tay_T' in X.chi else X.L
    def ban(s, t):
        """(giữa lòng bàn tay (T,3), hướng ngón, hướng lòng, hướng ngón cái) của tay t."""
        c = s.X.chi['tay_'+t]; D, f = s.X.D[c.ban], chuan(s.X.C[c.ban]-s.X.D[c.ban]); n = s.X.long0[t]; G = s.R.G[:, c.ban]; cai = chuan(np.cross(n, f))*c.ben; return s.R.P[:, c.ban]+nhan(G, f*.50*s.b+n*.12*s.b), nhan(G, f), nhan(G, n), nhan(G, cai)
    def dau(s, p): i = s.X.vai_tro['dau']; return s.R.diem(i, p), s.R.G[:, i]
    def mieng(s): m = s.X.mat; return s.dau((0, m['c'][1]-m['r']*.6, s.X.mieng_z))[0]
    def da(s, i, khop=None):
        """Đỉnh da ở khung i. khop: chỉ lấy phần da chủ yếu theo các khớp này."""
        M = s.R.ma_tran()[i]; ra = []
        for (o, w), V in zip(s.nv.t.da, s.nv.t.V):
            ten = [k for k in w if k in s.X.ten]; Q = np.stack([np.asarray(w[k], float) for k in ten], 1); j = np.argsort(-Q, 1)[:, :4]; q = np.take_along_axis(Q, j, 1); q = q/np.maximum(q.sum(1, keepdims=True), 1e-9); so = A([s.X.so(k) for k in ten]); P = bien_da(V, so[j], q, M)
            g = np.ones(len(V), bool) if khop is None else sum((Q[:, c] for c, k in enumerate(ten) if k in khop), np.zeros(len(V))) > .5; ra.append(P[g])
        if khop is None or 'dau' in khop:
            d = M[s.X.vai_tro['dau']]; V = s.nv._V[sum(map(len, s.nv.t.V)):]/s.nv.co; ra.append(V@d[:, :3].T+d[:, 3])      # mắt, mũ, tóc gắn cứng trên đầu
        for V, k in s.nv._dinh_cung:      # robot, đồ vật: thân, chân là khối cứng gắn vào khớp
            if khop is None or k in khop: m = M[s.X.so(k)]; ra.append(V@m[:, :3].T+m[:, 3])
        ra = [r for r in ra if len(r)]
        if not ra: ra = [np.concatenate([s.R.P[i, s.X.so(k)]+s.X.r[s.X.so(k)]*A(((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))) for k in khop if k in s.X.ten])]
        return np.concatenate(ra)
    def mong(s):
        """(giữa mông (3,), nửa bề ngang) ở dáng ngồi."""
        P = s.da(s.i, ('hong', 'hang_T', 'hang_P')); h = s.R.P[s.i, s.X.vai_tro['hong']]; q = P[(np.abs(P[:, 0]-h[0]) < .6*s.L) & (P[:, 1] > h[1]-.10*s.L)]; q = q if len(q) > 8 else P; z = float(np.percentile(q[:, 2], 1.5)); return A((h[0], h[1], max(z, .03*s.L))), float(max(np.ptp(q[:, 0])*.5, .12*s.L))
    def dat(s, ten, khoi, P, G=None, co=1., muot_=True):
        """Đặt một món: P (3,) hoặc (T,3), G hướng, co phóng theo khung; tự hiện lúc vào, tự cất lúc xong."""
        from dien_vien import ghi_khoa
        n, nv = s.n, s.nv; o = khoi.vat(f"DT_{nv.ma}_{len(nv.viec_dt_xong)}_{ten}", s.cot, muot_); P = np.broadcast_to(np.asarray(P, float), (n, 3)); G = np.broadcast_to(np.eye(3) if G is None else np.asarray(G, float), (n, 3, 3)); co = np.asarray(co, float); co = np.broadcast_to(co[:, None] if co.ndim == 1 and len(co) == n else co, (n, 3))
        ghi_khoa(o, 'location', s.pos+nhan(s.Z, P)*nv.co); ghi_khoa(o, 'rotation_quaternion', quat(s.Z@G)); ghi_khoa(o, 'scale', np.maximum(co*s.hien[:, None]*nv.co, 1e-3)); s.ds.append((ten, o)); return o
    def mat_nuoc(s, p):
        """Câu ở biển thì phao nổi trên mặt biển; chỗ khác giữ nguyên độ cao p."""
        from may_quay import can
        b = can(s.nv.p); b = b if b is not None and b.bien is not None else None; i = s.i
        if b is None: return p[2]
        w = s.pos[i]+s.Z[i]@p*s.nv.co; return p[2] if b.cao_dat(w[0], w[1], w[2]+3) > b.bien else float((b.bien+.04-s.pos[i, 2])/s.nv.co)
    def tb(s, P): return P[s.g].mean(0)


def _thanh(a, b, gan=None): d = chuan(b-a); return khung(d, np.broadcast_to(LEN if gan is None else gan, d.shape))


def _ghe(c, mau='cam'):
    m, r = c.mong(); r = min(r*.95, .34*c.L); z = m[2]; k = Khoi(); d = min(.07*c.L, z*.5); k.tien([(0, -d), (r*.92, -d), (r, -d*.7), (r, -d*.25), (r*.9, 0), (0, .004)], mau)
    for g in (45, 135, 225, 315):
        x, y = math.cos(math.radians(g)), math.sin(math.radians(g)); a = .035*c.L
        if z > 2.2*d: k.ong([(x*r*.6, y*r*.6, -d), (x*r*.92, y*r*.92, -z+a*.3)], a, 'go_sang')
    c.dat('ghe', k, m)


def _ve(c):
    tay, *_ = c.ban('P'); g = chuan(A((-.97, .05, .0))); tam = c.tb(tay)+g*.62*c.u; f = A((.10, -.05, .0)); G = khung(-g, chuan(np.cross(LEN, -g))); G = np.stack([G[:, 1], G[:, 2], G[:, 0]], 1)      # cột: ngang khung, lên, ra phía người vẽ
    if G[2, 1] < 0: G[:, 1] *= -1; G[:, 0] *= -1
    w, h = .62*c.u, .50*c.u; tam = A((tam[0], tam[1], max(tam[2], h*1.25))); k = Khoi(); e = .03*c.u; k.hop((0, 0, 0), (w+e, h+e, e*.7), 'go'); k.hop((0, 0, e*.5), (w, h, e*.5), 'giay')
    for x in (-1, 1): k.ong([(x*w*.25, h*1.35, -e*1.5), (x*w*.95, -tam[2], e*2.5)], e*.75, 'go_dam')
    k.ong([(0, h*1.35, -e*1.5), (0, -tam[2], -w*1.1)], e*.75, 'go_dam'); k.hop((0, -h-e*1.6, e*1.4), (w*1.02, e*.7, e*1.7), 'go_dam'); k.cau((0, h*1.35, -e*1.5), e*1.3, 'go_dam'); c.dat('gia_ve', k, tam, G, muot_=False)
    tien = np.clip((c.T-c.v['t'])/max(c.v['den']-c.v['t']-.6, .5), 0, 1)      # bức tranh hiện dần theo nét cọ: đồi, nhà, mặt trời, cây, hoa
    m = Khoi(); z0 = e*1.05; ds = []
    m.cau((0, 0, 0), (w*.62, h*.42, e*.30), 'luc'); ds.append((m, (-w*.30, -h*.55))); m = Khoi(); m.cau((0, 0, 0), (w*.50, h*.34, e*.34), '#7ad66a'); ds.append((m, (w*.44, -h*.62)))
    m = Khoi(); m.cau((0, 0, 0), (h*.22, h*.22, e*.36), 'vang'); [m.ong([(math.cos(a)*h*.28, math.sin(a)*h*.28, 0), (math.cos(a)*h*.38, math.sin(a)*h*.38, 0)], h*.03, 'cam', m=6) for a in np.arange(8)*math.pi/4]; ds.append((m, (w*.52, h*.46)))
    m = Khoi(); m.hop((0, 0, 0), (w*.17, h*.20, e*.5), 'do'); m.ong([(-w*.22, h*.20, e*.2), (0, h*.46, e*.2), (w*.22, h*.20, e*.2)], h*.055, 'go_dam', m=8); m.hop((0, -h*.06, e*.4), (w*.045, h*.11, e*.3), 'vang'); ds.append((m, (-w*.34, -h*.10)))
    m = Khoi(); m.cau((0, 0, 0), (w*.16, h*.10, e*.3), 'da_troi'); m.cau((w*.12, h*.05, 0), (w*.13, h*.11, e*.3), 'da_troi'); ds.append((m, (-w*.45, h*.58)))
    for j, (q, (x, y)) in enumerate(ds): s_ = .12+.13*j; c.dat(f'net_{j}', q, tam+G@A((x, y, z0)), G, np.stack([muot((tien-s_)/.12)]*2+[muot((tien-s_)/.06)], 1)*.999+.001)
    mat_ = tam+G[:, 2]*z0; d = ((tay-mat_)@G[:, 2]); dau_ = tay-np.outer(d, G[:, 2])-A((0, 0, .03*c.u)); l = np.median(np.linalg.norm(dau_-tay, axis=1)[c.g]); k = Khoi(); r = c.day*.8; k.ong([(-.42*l, 0, 0), (-.1*l, 0, 0), (.62*l, 0, 0)], [r*.6, r, r*.9], 'go_sang'); k.ong([(.60*l, 0, 0), (.74*l, 0, 0)], r*1.15, 'bac'); k.ong([(.74*l, 0, 0), (.86*l, 0, 0), (.99*l, 0, 0)], [r*1.1, r*1.35, r*.3], 'do'); c.dat('co_ve', k, tay, _thanh(tay, dau_))
    p, f, n, cai = c.ban('T'); k = Khoi(); R = .34*c.u; a = np.arange(40)*2*math.pi/40; k.tien([(0, 0), (R*.95, 0), (R, .02*c.u), (R*.95, .045*c.u), (0, .045*c.u)], 'go_sang')
    for j, m in enumerate(('do', 'vang', 'xanh', 'luc', 'hong', 'trang')): k.cau((math.cos(j*.9+.4)*R*.62, math.sin(j*.9+.4)*R*.62, .05*c.u), (R*.17, R*.17, R*.09), m)
    k.V = [v*A((1, .8, 1)) for v in k.V]; c.dat('bang_mau', k, p+A((-.02, -.14, .035))*c.u, quanh(TRAI, .30))


def _ban_go(c, z, tam, nua, chan=True):
    k = Khoi(); d = .035*c.L; k.hop((0, 0, -d), (nua[0], nua[1], d), 'go')
    for x in (-1, 1):
        for y in (-1, 1): k.ong([(x*(nua[0]-2*d), y*(nua[1]-2*d), -2*d), (x*(nua[0]-2*d), y*(nua[1]-2*d), -z+d*.3)], d*.9, 'go_dam')
    c.dat('ban', k, (tam[0], tam[1], z), muot_=False)


def _viet(c):
    _ghe(c); (T, *_), (P, *_) = c.ban('T'), c.ban('P'); z = min(float(np.percentile(T[c.g, 2], 10)), float(np.percentile(P[c.g, 2], 10))-.10*c.u)-.07*c.u; x, y = (c.tb(T)+c.tb(P))[:2]/2; bt = -float(c.da(c.i, ('lung', 'nguc', 'hong'))[:, 1].min()); sau = -bt-.03*c.u; dai = .46*c.u; yb = min(sau-dai, y-.02); _ban_go(c, z, (x, yb), (.95*c.u, dai))
    k = Khoi(); w, h = .25*c.u, .34*c.u; d = .018*c.u; k.hop((0, 0, d*.5), (2*w, h, d*.5), 'xanh'); [k.hop((s_*w, 0, d*1.5), (w*.95, h*.95, d), 'giay', quanh(TRUOC, s_*.05)) for s_ in (-1, 1)]; [k.hop((s_*w, h*(.7-.28*j), d*2.45), (w*.72, h*.018, d*.12), 'xam', quanh(TRUOC, s_*.05)) for s_ in (-1, 1) for j in range(6) if not (s_ < 0 and j > 2)]; so = A((c.tb(P)[0]+.30*c.u, y-.06*c.u, z)); c.dat('vo', k, so, quanh(LEN, .06), muot_=False)
    ngoi = P+A((-.05, -.16, 0))*c.u; ngoi[:, 2] = z+d*2.6+np.clip(P[:, 2]-np.percentile(P[c.g, 2], 40), 0, 1); dau_ = P+(P-ngoi)*1.0+A((.05, .04, .12))*c.u; l = float(np.median(np.linalg.norm(dau_-ngoi, axis=1)[c.g])); k = Khoi(); r = c.day*.85; k.ong([(.16*l, 0, 0), (.9*l, 0, 0)], r, 'vang', m=8); k.ong([(.9*l, 0, 0), (l, 0, 0)], r*1.1, 'hong'); k.ong([(.0, 0, 0), (.16*l, 0, 0)], [r*.2, r], 'go_sang', m=8); c.dat('but', k, ngoi, _thanh(ngoi, dau_))
    k = Khoi(); r = .10*c.u; k.tien([(0, 0), (r*.9, 0), (r, .02*c.u), (r, .24*c.u), (r*.85, .24*c.u), (r*.85, .05*c.u), (0, .05*c.u)], 'hong'); [k.ong([(x_*r*.3, y_*r*.3, .05*c.u), (x_*r, y_*r, (.40+.04*j)*c.u)], r*.17, m, m=8) for j, (x_, y_, m) in enumerate(((.7, .1, 'do'), (-.5, .5, 'luc'), (-.1, -.6, 'xanh')))]; c.dat('ong_but', k, (x+.72*c.u, yb-dai*.35, z))


def _cau(c):
    a, *_ = c.ban('P'); b, *_ = c.ban('T'); keo = muot((c.pha-7.9)/.7)*(1-muot((c.pha-11.2)/.8)); giat = muot((c.pha-6.8)/.15)*(1-muot((c.pha-7.8)/.3)); nh = np.radians(26-16*giat+30*keo); hd = np.stack([.16+0*nh, -np.cos(nh), np.sin(nh)], 1); G = _thanh(a, a+hd*.72+chuan(b-a)*.28); l = 2.6*c.u; cach_ = float(np.median(np.linalg.norm(b-a, axis=1)[c.g])); r = c.day; con = lambda x: .28*c.u*np.clip((x-cach_)/l, 0, 1)**2
    k = Khoi(); k.ong([(-.22*c.u, 0, 0), (0, 0, 0), (cach_*1.15, 0, 0)], r*1.25, 'go_dam'); X_ = np.linspace(cach_*1.15, cach_+l, 9); k.ong([(x, 0, -con(x)) for x in X_], np.linspace(r*.95, r*.35, 9), 'rom'); k.tien([(0, -r), (r*2.4, -r), (r*2.4, r), (0, r)], 'xam', (cach_*.5, 0, -r*2.6), truc=(0, 1, 0)); k.ong([(cach_*.5, r*1.2, -r*2.6), (cach_*.5, r*3, -r*2.6), (cach_*.5, r*3, -r*5)], r*.4, 'do', m=8); c.dat('can_cau', k, a, G)
    ngon = a+nhan(G, A((cach_+l, 0, -con(cach_+l)))); nen = ngon[c.g][np.argsort(keo[c.g])[:max(3, len(c.g)//4)]].mean(0); nuoc = A((nen[0], nen[1]-.25*c.u, .05*c.u)); nuoc[2] = c.mat_nuoc(nuoc)
    phao = nuoc+np.stack([.02*c.u*np.sin(c.T*1.7), .015*c.u*np.cos(c.T*1.3), .025*c.u*np.sin(c.T*3.1)-giat*(.05*c.u+.03*c.u*np.sin(c.T*30))], 1); treo = ngon+A((0, 0, -.95*c.u))+np.stack([.10*c.u*np.sin(c.T*5), 0*c.T, 0*c.T], 1); phao = phao*(1-keo[:, None])+treo*keo[:, None]
    d = phao-ngon; k = Khoi(); k.ong([(0, 0, 0), (.5, 0, 0), (1, 0, 0)], .003*c.H, 'trang', m=6); dl = np.linalg.norm(d, axis=1); c.dat('day_cau', k, ngon, _thanh(ngon, phao), np.stack([dl, 0*dl+1, 0*dl+1], 1))
    k = Khoi(); R = .055*c.u; k.tien([(0, -R), (R*.8, -R*.6), (R, 0)], 'trang'); k.tien([(R, 0), (R*.8, R*.6), (0, R)], 'do'); k.ong([(0, 0, R*.8), (0, 0, R*1.9)], R*.2, 'do', m=8); c.dat('phao', k, phao)
    k = Khoi(); a_ = np.linspace(0, 2*math.pi, 29)[:-1]; [k.ong(np.stack([np.cos(a_)*R_, np.sin(a_)*R_, 0*a_], 1), .012*c.u, 'bong', True, 6) for R_ in (.16*c.u, .29*c.u)]; song = np.mod(c.T, 1.2)/1.2; c.dat('gon_nuoc', k, nuoc-A((0, 0, .035*c.u)), None, ((.55+.6*song)*(1-keo)*np.clip(6*(1-song), 0, 1)+.001))
    k = Khoi(); r = .17*c.u; k.cau((0, 0, -r*1.5), (r*.38, r*.62, r*1.15), 'cam'); k.cau((0, 0, -r*1.5), (r*.40, r*.34, r*.95), '#ffc27a'); k.ong([(0, 0, -r*2.5), (0, r*.55, -r*3.25)], [r*.16, r*.34], 'do'); k.ong([(0, 0, -r*2.5), (0, -r*.55, -r*3.25)], [r*.16, r*.34], 'do'); [k.cau((x*r*.33, -r*.18, -r*.85), r*.17, 'trang') for x in (-1, 1)]; [k.cau((x*r*.46, -r*.2, -r*.85), r*.09, 'den') for x in (-1, 1)]
    c.dat('con_ca', k, phao, quanh(LEN, .5*np.sin(c.T*6))@quanh(TRUOC, .28*np.sin(c.T*19)), muot((keo-.1)/.4)*.999+.001); k = Khoi(); R = .20*c.u; k.tien([(0, 0), (R*.8, 0), (R, .36*c.u), (R*1.06, .36*c.u), (R*1.06, .33*c.u), (R*.95, .30*c.u)], 'xanh'); k.tien([(0, .26*c.u), (R*.93, .26*c.u)], 'kinh'); g = np.linspace(0, math.pi, 13); k.ong(np.stack([np.cos(g)*R, 0*g, .36*c.u+np.sin(g)*R*.9], 1), .012*c.u, 'bac', m=8); c.dat('xo', k, (c.X.do['vai_x']+.55*c.u, -.10*c.u, 0))


def _chup(c):
    a, *_ = c.ban('T'); b, *_ = c.ban('P'); tam = (a+b)/2; _, Gd = c.dau((0, 0, 0)); doc = khung(chuan(a-b), nhan(Gd, np.broadcast_to(TRUOC, (c.n, 3)))); G = np.stack([doc[..., 0], -doc[..., 1], doc[..., 2]*-1], -1); G[..., 2] = np.cross(G[..., 0], G[..., 1]); w = max(float(np.median(np.linalg.norm(a-b, axis=1)[c.g]))*.40, .16*c.u); h = w*.62; d = w*.36; k = Khoi()
    k.hop((0, 0, 0), (w, d, h), 'den', vat=.3); k.hop((0, 0, h*.62), (w*1.01, d*1.02, h*.26), 'bac'); k.hop((0, 0, h*1.12), (w*.34, d*.8, h*.22), 'den', vat=.3); R = h*.74; k.tien([(0, 0), (R, 0), (R, d*1.3), (R*.9, d*1.5), (R*.78, d*1.5), (R*.7, d*1.15), (0, d*1.1)], 'xam', (0, -d*.8, -h*.1), truc=(0, -1, 0)); k.cau((0, -d*1.95, -h*.1), (R*.66, R*.18, R*.66), 'kinh'); k.cau((w*.66, 0, h*.95), (h*.17, h*.17, h*.15), 'do'); k.hop((-w*.66, -d*.95, h*.62), (w*.16, d*.15, h*.14), 'bong')
    c.dat('may_anh', k, tam+nhan(G, A((0, -.02*c.u, 0))), G, muot_=False); x = c.pha-3; chop = np.clip(1-np.abs(x-.10)/.28, 0, 1); k = Khoi(); [k.ong([-v_*w*1.1, (0, 0, 0), v_*w*1.1], [w*.01, w*.14, w*.01], 'trang', m=8) for v_ in (A((1, 0, 0)), A((0, 0, 1)), A((.55, 0, .55)), A((.55, 0, -.55)))]; c.dat('den_chop', k, tam+nhan(G, A((-w*.66, -d*1.6, h*.8))), G, chop*.999+.001)


def _xe_dap(c):
    X, L = c.X, c.L; m, r = c.mong(); (T, *_), (P, *_) = c.ban('T'), c.ban('P'); tay = (c.tb(T)+c.tb(P))/2; chan = {t: c.R.diem(X.chi['chan_'+t].ban, (A(X.chi['chan_'+t].mui_diem)+A(X.chi['chan_'+t].got_diem)*.35)/1.35) for t in 'TP'}; g = c.g; truc_ = (chan['T'][g].mean(0)+chan['P'][g].mean(0))/2; yc, zc = truc_[1], truc_[2]; bx = abs(c.tb(chan['T'])[0]-c.tb(chan['P'])[0])/2; rx = .035*L; R = float(np.clip(zc*.98, .22*L, .46*L)); rd = float(np.median([np.linalg.norm((chan[t][g]-truc_)[:, 1:], axis=1) for t in 'TP']))
    ys, zs = m[1]+.02*L, m[2]; ysau = max(yc+.20*L+R*.75, ys+.12*L); ytr = min(tay[1]-.12*L, yc-.30*L-R); zt = tay[2]; sau, tr, giua = A((0, ysau, R)), A((0, ytr, R)), A((0, yc, zc)); co = A((0, tay[1]-.02*L, max(zt-.10*L, zc+.2*L))); coyen = A((0, ys, zs-.07*L)); k = Khoi(); o_ = lambda p, q, mau='do', r_=rx: k.ong([p, (A(p)+A(q))/2, q], r_, mau)
    o_(giua, coyen); o_(giua, co-A((0, 0, .10*L))); o_(coyen-A((0, 0, .10*L)), co-A((0, 0, .03*L)))
    for x in (-1, 1): e = A((x*.045*L, 0, 0)); o_(sau+e, giua+e*.5, 'do', rx*.6); o_(sau+e, coyen-A((0, 0, .12*L))+e*.3, 'do', rx*.6); o_(tr+e, co-A((0, 0, .08*L))+e*.4, 'bac', rx*.65)
    o_(co-A((0, 0, .12*L)), co+A((0, 0, .09*L)), 'bac', rx*.9); w = abs(c.tb(T)[0]-c.tb(P)[0])/2; top = co+A((0, 0, .09*L)); k.ong([(-w-.07*L, tay[1], tay[2]), (-w*.55, tay[1]-.01*L, tay[2]), (0, top[1], top[2]), (w*.55, tay[1]-.01*L, tay[2]), (w+.07*L, tay[1], tay[2])], rx*.72, 'bac'); [k.ong([(x*(w-.05*L), tay[1], tay[2]), (x*(w+.08*L), tay[1], tay[2])], rx*1.05, 'den') for x in (-1, 1)]
    k.cau((0, ys+.03*L, zs-.05*L), (min(r*.62, .17*L), .20*L, .055*L), 'den'); k.hop((0, co[1]-.17*L, co[2]-.06*L), (.14*L, .10*L, .09*L), 'go_sang'); k.cau((0, co[1]-.30*L, co[2]-.06*L), (.045*L, .035*L, .045*L), 'vang')
    for y_, z_ in ((ysau, R), (ytr, R)): a = np.linspace(.15, 1.15 if y_ == ysau else 1.0, 12)*math.pi*(1 if y_ == ysau else 1); k.ong(np.stack([0*a, y_+np.cos(a)*(R+.05*L), z_+np.sin(a)*(R+.05*L)], 1)[2 if y_ == ysau else 0:], .032*L, 'vang', m=8)
    for x in (-1, 1): k.ong([(x*.05*L, ysau, R), (x*.20*L, ysau+.10*L, .015*L)], rx*.6, 'xam')      # chân chống hai bên: đạp tại chỗ xe vẫn đứng vững
    c.dat('khung_xe', k, (0, 0, 0)); goc = np.unwrap(np.arctan2(chan['T'][:, 2]-zc, chan['T'][:, 1]-yc)); k = Khoi(); k.tien([(0, -.02*L), (.10*L, -.02*L), (.10*L, .02*L), (0, .02*L)], 'bac', truc=(1, 0, 0)); [k.ong([(x*bx*.62, 0, 0), (x*bx*.62, x*rd, 0)], rx*.6, 'bac', m=8) for x in (1, -1)]; k.ong([(-bx*.62, 0, 0), (bx*.62, 0, 0)], rx*.6, 'bac'); c.dat('dui_dia', k, giua, quanh(TRAI, goc))
    for t, x in (('T', 1), ('P', -1)): k = Khoi(); k.hop((0, 0, -.012*L), (.075*L, .07*L, .018*L), 'den'); k.ong([(-x*bx*.38, 0, -.012*L), (0, 0, -.012*L)], rx*.5, 'bac', m=8); c.dat('ban_dap_'+t, k, chan[t])
    for ten, p in (('banh_sau', sau), ('banh_truoc', tr)):
        k = Khoi(); a = np.arange(36)*2*math.pi/36; k.ong(np.stack([0*a, np.cos(a)*(R-.035*L), np.sin(a)*(R-.035*L)], 1), .036*L, 'den', True); k.ong(np.stack([0*a, np.cos(a)*(R-.075*L), np.sin(a)*(R-.075*L)], 1), .016*L, 'bac', True, 8); [k.ong([(0, -math.cos(x)*(R-.07*L), -math.sin(x)*(R-.07*L)), (0, math.cos(x)*(R-.07*L), math.sin(x)*(R-.07*L))], .007*L, 'bac', m=6) for x in np.arange(5)*math.pi/5]; k.ong([(-.05*L, 0, 0), (.05*L, 0, 0)], .035*L, 'xam'); c.dat(ten, k, p, quanh(TRAI, goc*1.9))


def _cheo(c):
    m, r = c.mong(); L = c.L; P = c.da(c.i); cot_ = c.da(c.i, ('co_chan_T', 'co_chan_P', 'mui_chan_T', 'mui_chan_P', 'goi_T', 'goi_P')); truoc = float(cot_[:, 1].min()); rong = max(r*1.35, float(np.abs(cot_[:, 0]).max())*1.15, .30*L); d0, d1 = truoc-.85*L, m[1]+.95*L; cao = max(m[2]*.9, .24*L); N, H = 25, []; k = Khoi()
    u = np.linspace(0, 1, N); be = rong*np.maximum(np.sin(np.pi*u), 0)**.55+.012*L; mep = cao+.34*L*np.abs(2*u-1)**2.6; day_ = .02*L+.20*L*np.abs(2*u-1)**3.; y = d0+(d1-d0)*u; M_ = 17; g = np.linspace(-1, 1, M_); day_g = .045*L
    def vo(he, nang): return np.stack([np.stack([he*be[i]*np.sign(g)*np.abs(np.sin(g*math.pi/2))**.8, np.full(M_, y[i]*1+(1-he)*(m[1]-y[i])*.25), day_[i]+nang+(mep[i]-day_[i]-nang)*np.abs(g)**2.4], 1) for i in range(N)]).reshape(-1, 3)
    F = [(i*M_+j, i*M_+j+1, (i+1)*M_+j+1, (i+1)*M_+j) for i in range(N-1) for j in range(M_-1)]; k._them(vo(1., 0.), F, 'do'); k._them(vo(.90, day_g), [f[::-1] for f in F], 'go_sang')
    for sg in (0, M_-1): q = vo(1., 0.).reshape(N, M_, 3)[:, sg]; k.ong(q, .045*L, 'trang')
    k.hop((0, m[1], m[2]-.035*L), (rong*.90, .16*L, .035*L), 'go_dam'); nh = c.nhip*math.pi/2; lac = quanh(TRUOC, .035*np.sin(nh)); c.dat('thuyen', k, (0, 0, 0), lac)
    (T, *_), (Q, *_) = c.ban('T'), c.ban('P'); G = _thanh(Q, T); k = Khoi(); l = max(1.45*c.u, rong+.72*c.u); k.ong([(-l, 0, 0), (0, 0, 0), (l, 0, 0)], c.day*1.1, 'go_sang'); [k.cau((x*(l+.17*c.u), 0, 0), (.30*c.u, .035*c.u, .15*c.u), 'vang') for x in (-1, 1)]; [k.ong([(x*(l-.2*c.u), 0, 0), (x*(l-.1*c.u), 0, 0)], c.day*1.5, 'do') for x in (-1, 1)]; c.dat('mai_cheo', k, (T+Q)/2, G)


def _quet(c):
    a, *_ = c.ban('P'); b, *_ = c.ban('T'); d = chuan(b-a); d = d*A((1, 1, 1)); l = (b[:, 2]-.02*c.u)/np.maximum(-d[:, 2], .25); dau_ = b+d*l[:, None]; dai = float(np.median(l[c.g])); cach_ = float(np.median(np.linalg.norm(b-a, axis=1)[c.g])); h = min(.50*c.u, dai*.62); k = Khoi(); r = c.day; x1 = cach_+dai; k.ong([(-.45*c.u, 0, 0), (0, 0, 0), (x1-h, 0, 0)], r*1.1, 'go_sang'); k.ong([(x1-h*1.06, 0, 0), (x1-h*.86, 0, 0)], [r*1.7, r*2.6], 'do')
    w = .24*c.u; V, F = [], []
    for j, (x, y, z) in enumerate(((x1-h*.88, r*2.3, r*2.1), (x1-h*.55, w*.55, r*2.9), (x1-.02*h, w, r*3.4))): g = np.arange(24)*2*math.pi/24; V.append(np.stack([x+0*g, np.cos(g)*y, np.sin(g)*z], 1))
    F = [(i*24+j, i*24+(j+1) % 24, (i+1)*24+(j+1) % 24, (i+1)*24+j) for i in range(2) for j in range(24)]+[tuple(range(48, 72))]; k._them(np.concatenate(V), F, 'rom'); [k.ong([(x1-h*.84, y*r*1.8, s_*r*1.9), (x1-h*.02, y*w*.8, s_*r*3.45)], r*.28, 'go', m=6) for y in (-.9, -.45, 0, .45, .9) for s_ in (-1, 1)]; ngang = np.cross(d, A((0, -1., .0))); c.dat('choi', k, a, khung(d, chuan(np.stack([np.ones(c.n), .15*np.ones(c.n), 0*c.T], 1))))
    q = c.tb(dau_); van = np.gradient(dau_[:, 0], 1/F_); nhanh = np.clip(-van/(1.6*c.u), 0, 1); 
    for j, (x, y, mau) in enumerate(((-.30, -.10, 'cam'), (-.42, .06, 'luc'), (-.36, -.26, 'vang'), (-.55, -.12, 'do'))):      # vài chiếc lá bị chổi lùa qua
        k = Khoi(); k.cau((0, 0, 0), (.10*c.u, .055*c.u, .012*c.u), mau); day_ = np.cumsum(nhanh)/F_; hop_ = em(nhanh, 2)*(.10+.05*j)*c.u; c.dat(f'la_{j}', k, np.stack([q[0]+x*c.u-hop_*1.6, 0*hop_+q[1]+y*c.u, .025*c.u+hop_], 1), quanh(LEN, .8*j+2.2*hop_/c.u)@quanh(TRUOC, 4*hop_/c.u))


def _rua(c):
    (T, fT, nT, _), (P, *_) = c.ban('T'), c.ban('P'); bt = -float(c.da(c.i, ('lung', 'nguc', 'hong'))[:, 1].min()); z = max(min(float(np.percentile(T[c.g, 2], 10)), float(np.percentile(P[c.g, 2], 10)))-.26*c.u, .25*c.L); x, y = (c.tb(T)+c.tb(P))[:2]/2; dai = .42*c.u; yb = min(-bt-.05*c.u-dai, y-.10*c.u); k = Khoi(); w = 1.15*c.u
    k.hop((0, 0, -.5*z), (w*.94, dai*.90, .5*z), 'da_troi', vat=.06); [k.hop((s_*w*.47, -dai*.90, -.52*z), (w*.40, .02*c.u, .38*z), 'trang', vat=.3) for s_ in (-1, 1)]; [k.cau((s_*w*.14, -dai*.95, -.35*z), .03*c.u, 'vang') for s_ in (-1, 1)]; k.hop((0, 0, -.02*c.u), (w, dai, .035*c.u), 'go_sang'); R = .40*c.u
    k.tien([(R*1.0, .015*c.u), (R*1.08, .05*c.u), (R*1.02, .075*c.u), (R*.90, .05*c.u), (R*.86, .02*c.u)], 'bac', (0, -.02*c.u, 0)); k.V[-1] = (k.V[-1]-A((0, -.02*c.u, 0)))*A((1, .86, 1))+A((0, -.02*c.u, 0)); k.tien([(0, .03*c.u), (R*.9, .03*c.u)], 'kinh', (0, -.02*c.u, 0)); k.V[-1] = (k.V[-1]-A((0, -.02*c.u, 0)))*A((1, .86, 1))+A((0, -.02*c.u, 0)); yv = -dai*.78; k.ong([(-R*.0, yv, 0), (0, yv, .46*c.u), (0, yv+.06*c.u, .54*c.u), (0, yv+.16*c.u, .54*c.u), (0, yv+.21*c.u, .46*c.u)], .030*c.u, 'bac'); c.dat('bon_rua', k, (x, yb, z), muot_=False)
    k = Khoi(); [k.tien([(0, j*.035*c.u), (.13*c.u, j*.035*c.u), (.24*c.u, j*.035*c.u+.05*c.u), (.235*c.u, j*.035*c.u+.065*c.u), (.12*c.u, j*.035*c.u+.02*c.u), (0, j*.035*c.u+.02*c.u)], 'trang' if j % 2 else 'xanh') for j in range(4)]; c.dat('chong_dia', k, (x+.78*c.u, yb, z+.015*c.u))
    rng = np.random.default_rng(4)
    for j in range(3):
        k = Khoi(); [k.cau((a, b_, h_), r_, 'bong', 12) for a, b_, h_, r_ in zip(rng.uniform(-.25, .25, 7)*c.u, rng.uniform(-.20, .20, 7)*c.u, rng.uniform(-.02, .05, 7)*c.u, rng.uniform(.05, .10, 7)*c.u)]; c.dat(f'bot_{j}', k, (x+(.16*(j-1))*c.u, yb-.02*c.u+.08*c.u*(j % 2), z+.05*c.u), None, .85+.15*np.sin(c.T*(3+j)+j*2))
    k = Khoi(); R = .27*c.u; k.tien([(0, 0), (R*.55, 0), (R, .05*c.u), (R*.98, .075*c.u), (R*.55, .03*c.u), (0, .03*c.u)], 'trang'); k.tien([(R*.60, .039*c.u), (R*.80, .060*c.u), (R*.80, .066*c.u), (R*.60, .045*c.u)], 'xanh'); huong = chuan(A((-.50, .72, .34))); G = khung(huong, TRAI); G = np.stack([G[:, 1], G[:, 2], G[:, 0]], 1); dia = T+A((-.20, -.02, .04))*c.u; c.dat('dia', k, dia, G)
    k = Khoi(); k.hop((0, 0, 0), (.10*c.u, .065*c.u, .035*c.u), 'vang', vat=.5); k.hop((0, 0, -.035*c.u), (.10*c.u, .065*c.u, .012*c.u), 'luc', vat=.5); [k.cau((a*.07*c.u, b_*.06*c.u, -.05*c.u), .035*c.u, 'bong', 10) for a, b_ in ((-1, -.5), (0, .6), (1, -.3), (.3, -1))]; c.dat('mieng_rua', k, P-A((0, 0, 0)), G)


def _an(c):
    _ghe(c); p, *_ = c.ban('T'); R = .24*c.u; bat_ = p+A((-.06, -.06, .05))*c.u; k = Khoi(); k.tien([(0, -.16*c.u), (R*.42, -.16*c.u), (R*.45, -.12*c.u), (R*.86, -.02*c.u), (R, .08*c.u), (R*.94, .08*c.u), (R*.80, 0)], 'xanh'); k.tien([(R*.93, .055*c.u), (R*1.012, .083*c.u), (R*.95, .085*c.u)], 'trang'); k.tien([(R*.90, .03*c.u), (R*.74, .10*c.u), (R*.4, .145*c.u), (0, .16*c.u)], 'com'); k.cau((R*.3, -R*.2, .14*c.u), (.05*c.u, .05*c.u, .035*c.u), 'luc'); k.cau((-R*.35, .1*R, .14*c.u), (.06*c.u, .045*c.u, .035*c.u), 'do'); c.dat('bat_com', k, bat_)
    q, *_ = c.ban('P'); mg = c.mieng(); x = c.pha; gap = muot((x-.4)/.9)*(1-muot((x-1.9)/.5)); dich = bat_+A((0, 0, .17*c.u)); mgt = mg+A((0, -.03*c.u, 0)); dich = dich*(1-gap[:, None])+mgt*gap[:, None]; d = dich-q; l = float(np.median(np.linalg.norm(d, axis=1)[c.g])); l = min(max(l, .30*c.u), .62*c.u); k = Khoi(); G = _thanh(q, dich)
    for s_ in (-1, 1): k.ong([(-.16*c.u, s_*.035*c.u, 0), (l, s_*.012*c.u, 0)], [c.day*.6, c.day*.42], 'go_dam', m=8)
    c.dat('dua', k, q, G); k = Khoi(); k.cau((0, 0, 0), (.055*c.u, .05*c.u, .04*c.u), 'do'); an_ = muot((x-.45)/.1)*(1-muot((x-1.55)/.12)); c.dat('mieng_an', k, q+nhan(G, A((l, 0, 0))), G, an_*.999+.001)


def _ngu(c):
    i = c.i; than_ = c.da(i); D = c.da(i, ('dau',)); co_ = c.da(i, [k for k in c.X.ten if not k.startswith(('dau', 'co', 'tai', 'phu', 'duoi')) or k.startswith(('co_tay', 'co_chan'))]); lo, hi = np.percentile(than_, 1, 0), np.percentile(than_, 99, 0); x = (lo[0]+hi[0])/2; w = max((hi[0]-lo[0])/2+.08*c.H, .26*c.H); d = .03*c.H; k = Khoi(); k.hop((0, 0, d*.5-.0*d), (w, (hi[1]-lo[1])/2+.16*c.H, d*.5), 'xanh', vat=.5); k.hop((0, 0, d*.55), (w*.92, (hi[1]-lo[1])/2+.12*c.H, d*.5), 'da_troi', vat=.5); c.dat('dem', k, (x, (lo[1]+hi[1])/2, 0))
    gx, gy = (D.min(0)+D.max(0))[:2]/2; z = max(float(np.percentile(D[:, 2], 2))+.02*c.H, d*1.6); k = Khoi(); k.cau((0, 0, 0), (min(.17*c.H, w*.9), .10*c.H, max(z-d*.6, .03*c.H)*.62), 'trang'); cy = float(D[:, 1].max()*.55+D[:, 1].min()*.45); c.dat('goi', k, (gx, cy, d+max(z-d, .02*c.H)*.40))
    # chăn: mặt vải phủ lên đúng thân đang nằm, từ ngực xuống quá bàn chân
    nguc = float(c.R.P[i, c.X.vai_tro['nguc'], 1]); y1, y0 = nguc-.00*c.H, float(lo[1])-.10*c.H; nx, ny = 33, 37; X_, Y_ = np.linspace(x-w*.97, x+w*.97, nx), np.linspace(y0, y1, ny); Zm = np.full((ny, nx), 0.); ix = np.clip(np.round((co_[:, 0]-X_[0])/(X_[1]-X_[0])).astype(int), 0, nx-1); iy = np.round((co_[:, 1]-Y_[0])/(Y_[1]-Y_[0])).astype(int); ok = (iy >= 0) & (iy < ny); np.maximum.at(Zm, (iy[ok], ix[ok]), co_[ok, 2])
    from scipy.ndimage import maximum_filter, gaussian_filter
    Zm = maximum_filter(Zm, 5); Zm = np.maximum(gaussian_filter(Zm, 2.), gaussian_filter(Zm, 1.)*.9)+.045*c.H; mep = np.minimum(1, (1-np.abs(np.linspace(-1, 1, nx)))*6); Zm = d*1.3+(np.maximum(Zm-d*1.3, 0))*(muot(mep)[None]*muot(np.linspace(0, 1, ny)*7)[:, None])+.006*c.H*np.sin(np.linspace(0, 19, nx))[None]*np.sin(np.linspace(0, 11, ny))[:, None]
    V = np.stack([np.broadcast_to(X_, (ny, nx)), np.broadcast_to(Y_[:, None], (ny, nx)), Zm], -1).reshape(-1, 3); k = Khoi(); F = [(a*nx+b, a*nx+b+1, (a+1)*nx+b+1, (a+1)*nx+b) for a in range(ny-1) for b in range(nx-1)]; o_ = A((x, (y0+y1)/2, 0)); V2 = V.copy(); V2[:, 2] = np.maximum(V2[:, 2]-.022*c.H, d*.9); k._them(V-o_, F, 'tim'); k._them(V2-o_, [f[::-1] for f in F], 'hong'); vien = [*range(nx), *(a*nx+nx-1 for a in range(1, ny)), *range((ny-1)*nx+nx-2, (ny-1)*nx-1, -1), *(a*nx for a in range(ny-2, 0, -1))]; m = nx*ny; n_ = len(vien); E = np.concatenate([V[vien], V2[vien]])-o_; k._them(E, [(j, j+n_, (j+1) % n_+n_, (j+1) % n_) for j in range(n_)], 'hong'); k.V = [v for v in k.V]
    bien = V[(ny-1)*nx:(ny-1)*nx+nx]-o_; k.ong(bien+A((0, 0, -.004*c.H)), .022*c.H, 'trang'); rng = np.random.default_rng(2)
    for a, b in rng.integers((3, 4), (ny-4, nx-4), (16, 2)): p = V[a*nx+b]-o_; k.cau(p, (.022*c.H, .022*c.H, .010*c.H), 'vang', 10)
    o = c.dat('chan', k, o_, None, np.stack([0*c.T+1, 0*c.T+1, 1+.035*np.sin(c.nhip*math.pi/2-math.pi/2)], 1)); o.data.attributes.new('sang_min', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(o.data.vertices), .8, 'f'))      # nếp chăn lõm không bị sạm


def _doc(c):
    _ghe(c); (T, *_), (Q, *_) = c.ban('T'), c.ban('P'); on = np.median(Q[c.g], 0)*0+Q; tam = (T+np.broadcast_to(np.median(Q[c.g]-T[c.g], 0), T.shape)*.5+0*on)+A((0, -.02, .09))*c.u; mat_, _ = c.dau(c.X.mat['c']*(0, 1, 1)); nhin = chuan(mat_-tam); nhin = chuan(nhin*A((0, 1, 1))+A((0, .30, .0))); ngang = np.broadcast_to(TRAI, nhin.shape); G = np.stack([ngang, np.cross(nhin, ngang), nhin], -1); w, h = .27*c.u, .24*c.u; d = .03*c.u; k = Khoi()
    for s_ in (-1, 1): Gb = quanh(A((0, 1., 0)), -s_*.20); k.hop(Gb@A((s_*w, 0, -d)), (w, h*1.05, d*.35), 'do', Gb); k.hop(Gb@A((s_*w*.95, 0, -d*.2)), (w*.94, h*.97, d*.55), 'giay', Gb); [k.hop(Gb@A((s_*w*.95, h*(.62-.26*j), d*.40)), (w*.66, h*.035, d*.06), 'xam', Gb) for j in range(6) if not (s_ > 0 and j in (0, 1, 2))]; s_ > 0 and k.hop(Gb@A((s_*w*.95, h*.38, d*.40)), (w*.55, h*.32, d*.08), 'da_troi', Gb) and k.cau(Gb@A((s_*w*.95, h*.38, d*.5)), (w*.20, h*.22, d*.10), 'vang')
    k.cau(A((w*.9, h*.1, -d*1.45)), (w*.3, h*.3, d*.3), 'vang'); k.cau(A((-w*.9, h*.1, -d*1.45)), (w*.3, h*.3, d*.3), 'vang'); c.dat('sach', k, tam, G, muot_=False); x = c.pha; lat = muot((x-6.35)/.95); mo = (x > 6.3) & (x < 7.35); k = Khoi(); k.hop((w*.94, 0, 0), (w*.92, h*.95, d*.05), 'giay'); c.dat('trang_lat', k, tam+G[..., 2]*d*.5, G@quanh(A((0, 1., 0)), -(.18+(math.pi-.36)*(1-lat))), np.where(mo, 1., .001), muot_=False)


def _dan(c):
    i = c.X.vai_tro['nguc']; (T, *_), (P, *_) = c.ban('T'), c.ban('P'); g = c.g; Gn = c.R.G[:, i]; vao = lambda p: nhan(T_(Gn), p-c.R.P[:, i]); t_, p_ = vao(T)[g].mean(0), vao(P)[g].mean(0); D = c.da(c.i, [k for k in c.X.ten if k.split('_')[0] in ('hong', 'lung', 'nguc', 'co', 'dau')]); D = D[D[:, 2] < c.R.P[c.i, c.X.chi['tay_P'].tren, 2]]; than_ = nhan(T_(Gn[c.i][None]), (D if len(D) else c.da(c.i))-c.R.P[c.i, i]); bt = float(than_[:, 1].min())      # chỗ đàn tính theo ngực nên đàn đi cùng thân
    day_ = .085*c.u; tam = p_+A((.02, .0, .02))*c.u; tam[1] = min(bt-day_*1.25, p_[1]+.10*c.u); co_ = t_+A((0, .035*c.u, 0)); truc_ = chuan(co_-tam); ra_ = chuan(TRUOC-truc_*(TRUOC@truc_)); G = np.stack([truc_, np.cross(ra_, truc_), ra_], 1); l = float(np.linalg.norm(co_-tam)); k = Khoi(); R = max(.34*c.u, .26*l)
    def hinh(he, z0, z1, mau):
        a = np.arange(56)*2*math.pi/56; x = np.cos(a); rr = np.where(x < 0, 1., .78)*(1-.20*np.exp(-((a-1.45)/.34)**2)-.20*np.exp(-((a-2*math.pi+1.45)/.34)**2)); v = np.stack([x*rr*R*1.22*he, np.sin(a)*rr*R*he], 1); V = np.concatenate([np.c_[v, np.full(56, z0)], np.c_[v, np.full(56, z1)]]); k._them(V, [(j, (j+1) % 56, (j+1) % 56+56, j+56) for j in range(56)]+[tuple(range(56))[::-1], tuple(range(56, 112))], mau)
    hinh(1., -day_, day_*.8, 'go_dam'); hinh(.94, day_*.5, day_*.98, 'cam'); k.tien([(0, 0), (R*.32, 0), (R*.32, .008*c.u), (0, .008*c.u)], 'den', (R*.25, 0, day_*.98)); k.tien([(R*.32, 0), (R*.40, 0), (R*.40, .008*c.u), (R*.32, .008*c.u)], 'vang', (R*.25, 0, day_*.985)); k.hop((-R*.62, 0, day_*1.05), (.02*c.u, R*.34, .018*c.u), 'den'); x1 = max(l+.28*c.u, R*1.9); k.hop(((R*.85+x1)/2, 0, day_*.75), ((x1-R*.85)/2, .050*c.u, .030*c.u), 'go_dam', vat=.5); k.hop((x1+.11*c.u, 0, day_*.65), (.13*c.u, .075*c.u, .030*c.u), 'do', vat=.4); [k.cau((x1+(.05+.07*j)*c.u, s_*.095*c.u, day_*.65), .026*c.u, 'vang', 10) for j in range(3) for s_ in (-1, 1)]; [k.ong([(-R*.62, y*.011*c.u, day_*1.05+.022*c.u), (x1, y*.011*c.u, day_*.75+.036*c.u)], .0035*c.u, 'trang', m=5) for y in (-2.5, -.9, .9, 2.5)]
    c.dat('dan', k, c.R.P[:, i]+nhan(Gn, tam), Gn@G, muot_=False)


def _dieu(c):
    q, *_ = c.ban('P'); T = c.T; d = 2.1*c.H; tam = c.tb(q)+A((.66, -.40, .52))*d+np.stack([.16*np.sin(T*1.5)+.05*np.sin(T*3.7), .05*np.sin(T*1.1), .09*np.sin(T*2.1+.6)], 1)*c.H; s_ = .34*c.H; k = Khoi(); e = .012*c.H; D = A([(0, 1.15, 0), (.85, .25, 0), (0, -1.25, 0), (-.85, .25, 0)])*s_; M = A((0, .25, 0))*s_
    for j, m in enumerate(('do', 'vang', 'xanh', 'luc')): a, b = D[j], D[(j+1) % 4]; V = np.stack([M, a, b]); k._them(np.concatenate([V+A((0, 0, e)), V-A((0, 0, e))]), [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], m)
    k.ong([D[0], M, D[2]], e*.9, 'go_dam', m=8); k.ong([D[3], M, D[1]], e*.9, 'go_dam', m=8); k.cau((-.25*s_, .38*s_, e*1.2), s_*.09, 'den'); k.cau((.25*s_, .38*s_, e*1.2), s_*.09, 'den'); g = np.linspace(math.pi*1.15, math.pi*1.85, 9); k.ong(np.stack([np.cos(g)*.28*s_, .12*s_+np.sin(g)*.20*s_, 0*g+e*1.3], 1), s_*.035, 'den', m=8)
    huong = chuan(c.tb(q)-c.tb(tam)+A((0, 0, .2))*d); ngang = chuan(np.cross(LEN, huong)); G = np.stack([ngang, np.cross(huong, ngang), huong], 1); G = G@quanh(LEN, .16*np.sin(T*1.5+.9)); c.dat('dieu', k, tam, G); duoi = tam+nhan(G, D[2])
    for j in range(5): k = Khoi(); r = s_*(.16-.015*j); k.cau((-r*.9, 0, 0), (r, r*.5, r*.35), ('vang', 'hong', 'da_troi', 'cam', 'luc')[j]); k.cau((r*.9, 0, 0), (r, r*.5, r*.35), ('vang', 'hong', 'da_troi', 'cam', 'luc')[j]); k.cau((0, 0, 0), r*.4, 'trang'); pj = duoi+nhan(G, np.stack([.20*s_*(j+1)*.6*np.sin(T*4-j*.9), 0*T-(j+1)*.42*s_, 0*T], 1)); pj[:, 2] -= 0; c.dat(f'no_{j}', k, pj, G@quanh(LEN, .5*np.sin(T*4-j*.9)))
    noi = tam+nhan(G, M); dl = np.linalg.norm(noi-q, axis=1); k = Khoi(); k.ong([(0, 0, 0), (.5, 0, 0), (1, 0, 0)], .003*c.H, 'trang', m=6); c.dat('day_dieu', k, q, _thanh(q, noi), np.stack([dl, 0*dl+1, 0*dl+1], 1)); p, *_ = c.ban('T'); k = Khoi(); k.ong([(-.13*c.u, 0, 0), (.13*c.u, 0, 0)], .05*c.u, 'do'); k.ong([(-.07*c.u, 0, 0), (.07*c.u, 0, 0)], .085*c.u, 'trang'); [k.tien([(0, 0), (.11*c.u, 0), (.11*c.u, .02*c.u), (0, .02*c.u)], 'go_sang', (x*.10*c.u-.01*c.u, 0, 0), truc=(1, 0, 0)) for x in (-1, 1)]; c.dat('cuon_day', k, p, quanh(TRAI, T*3.))


def _an4(c):
    mg = c.mieng(); q = c.tb(mg); R = .30*c.X.co_mat*2; z = max(float(np.percentile(mg[c.g, 2], 5))-.10*R, 0); h = .5*R; ke = z-h; k = Khoi(); k.tien([(0, 0), (R*.95, 0), (R*.82, h), (R*.72, h), (R*.66, h*.55), (0, h*.5)], 'do'); [k.cau((math.cos(j*2.4)*R*.42*(j % 3)/2, math.sin(j*2.4)*R*.42*(j % 3)/2, h*.72), R*.17, ('go_sang', 'cam', 'go')[j % 3], 10) for j in range(9)]; tu = A((q[0], q[1]-.10*R, max(ke, 0))); c.dat('to_an', k, tu)
    if ke > .15*R: k = Khoi(); k.hop((0, 0, -ke/2), (R*1.05, R*1.05, ke/2), 'go', vat=.1); [k.hop((0, 0, -ke*x), (R*1.08, R*1.08, ke*.05), 'go_dam', vat=.3) for x in (.12, .88)]; c.dat('ke_to', k, tu, muot_=False)      # con cao thì kê tô lên cho vừa miệng


DO = {'vẽ': _ve, 'viết': _viet, 'câu cá': _cau, 'chụp ảnh': _chup, 'đạp xe tại chỗ': _xe_dap, 'chèo thuyền': _cheo, 'quét nhà': _quet, 'rửa bát': _rua, 'ăn': _an, 'ngủ': _ngu, 'đọc sách': _doc, 'chơi đàn': _dan, 'thả diều': _dieu}
DO4 = {'ăn': _an4}


def chay(nv, k):
    """Dựng đồ của mọi việc nv đã đặt, sau khi giải xong dáng k. DienVien._chay gọi."""
    nv.viec_dt_xong = []
    for v in nv.viec_dt:
        ham = (DO4 if nv.X.kieu == 'bon_chan' else DO).get(v['ten'])
        if v['t'] > k['T'][-1] or not ham: continue
        c = Canh(nv, k, v); ham(c); nv.viec_dt_xong.append((v, c))
