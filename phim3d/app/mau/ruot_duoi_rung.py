"""Mẫu 1: rượt đuổi đường rừng. Đom Đóm chạy trốn Hổ, lách sang làn trống rồi bứt lên. 9 giây, 3 cú máy."""
from phim import Phim


def tao():
    p = Phim('rung', giay=9)
    # Cùng tốc độ lúc đầu, cách nhau 13 m tính từ tâm xe
    bo = p.them('dom_dom', s=63, lan=-1.6, toc_do=15)
    ho = p.them('ho', s=50, lan=-1.6, toc_do=15)

    # Nhịp 1 (0-3 giây): Hổ đuổi sát và hét
    ho.cam_xuc(0, 'gian', trong=.1)
    bo.cam_xuc(0, 'so', trong=.1)
    ho.noi(.5, 'Đứng lại! Trả bánh cho ta!')

    # Nhịp 2 (3-6 giây): Đom Đóm đáp lại rồi đổi làn
    bo.cam_xuc(3, 'nham_hiem')
    bo.noi(3.4, 'Đuổi kịp thì trả!')
    bo.doi_lan(4.6, -1.6); bo.doi_lan(6, 1.8)

    # Nhịp 3 (6-9 giây): Đom Đóm bứt lên, Hổ ngơ ngác
    bo.toc(5.5, 15); bo.toc(7, 21)
    bo.cam_xuc(6, 'cuoi')
    ho.cam_xuc(6.4, 'ngac_nhien')
    ho.noi(6.8, 'Ơ, nhanh thế!')
    ho.chop(8.4)

    p.may_theo(ho, lech=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32, tu=0, den=3)
    p.may_theo(bo, lech=(2.6, -5, 1.3), lech2=(3.4, -5.4, 1.5), nhin=(-.3, 0, 1.0), tieu_cu=32, tu=3, den=6)
    p.may_theo(ho, lech=(-4.4, -8.0, 2.3), nhin=(0, -.6, 1.9), tieu_cu=32, tu=6, den=9)
    return p
