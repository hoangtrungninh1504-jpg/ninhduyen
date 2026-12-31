"""Mẫu 4: cận cảnh một nhân vật nói. Sấu kể bí mật với khán giả. 8 giây, 2 cú máy."""
from phim import Phim


def tao():
    p = Phim('rung', giay=8)
    sau = p.them('sau', s=180, lan=-1.5, toc_do=6)

    sau.cam_xuc(0, 'nham_hiem', trong=.1)
    sau.dat(0, nhin_x=-.9); sau.dat(.7, nhin_x=-.9); sau.dat(.9, nhin_x=.4)     # liếc quanh rồi nhìn vào máy
    sau.noi(1.2, 'Suỵt, ta biết một bí mật.', toc=3.8)       # xong khoảng 3,5
    sau.chop(3.7)
    sau.cam_xuc(4, 'cuoi')
    sau.noi(4.5, 'Dưới đầm có kho kẹo khổng lồ!', toc=4)     # xong khoảng 6,6
    sau.dat(6.9, nhin_z=0); sau.dat(7.1, nhin_z=.6); sau.chop(7.2)

    p.may_theo(sau, lech=(3.2, -8.4, 2.6), lech2=(2.6, -7.4, 2.6), nhin=(0, -1, 2.4), tieu_cu=40, tu=0, den=4)
    p.may_theo(sau, lech=(-2.2, -7.0, 2.5), lech2=(-1.8, -6.4, 2.5), nhin=(0, -1.2, 2.4), tieu_cu=40, tu=4, den=8)
    return p
