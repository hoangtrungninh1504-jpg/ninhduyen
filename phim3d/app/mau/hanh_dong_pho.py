"""Mẫu 15 giây nhiều hành động: mở màn bay qua dốc, bứt tốc, trượt đuôi, nổ quay chậm, kết nhảy múa."""
from phim import Phim


def tao():
    p = Phim('pho', giay=15)
    ho = p.them('ho', s=18, lan=-1.6, toc_do=13)
    te = p.them(('te', 'ben_ut'), s=40, lan=2, toc_do=13)
    ho.cam_xuc(0, 'gian'); te.cam_xuc(0, 'cuoi')

    # 0 - 2,3: mở màn, Bến Út bay qua dốc lao tới máy, tên phim rơi xuống
    te.nhay(.2, cao=1.5)
    p.chu(.3, 'ĐUA BÁNH MÌ!', dai=2)
    # 2,3 - 4,9: hổ quát rồi bứt tốc
    ho.noi(2.4, 'Trả bánh cho ta!', toc=5.2)
    ho.tang_toc(3.6, dai=1.2, them=7); p.chu(3.75, 'VÚT!', kieu='vut', cho='tren_trai')
    # 4,9 - 7,4: tê trượt đuôi trêu lại
    te.truot(5.2, 'trai', dai=1.3); te.noi(6.1, 'Đuổi kịp thì cho!', toc=5)
    # 7,4 - 10: cao trào, nổ bên cạnh, quay chậm
    te.giat_minh(8); p.hieu_ung(8, 'no', tai=te, to=1.2); p.cham_lai(8.1, .9)
    p.chu(8.05, 'BÙM!', cho=(.62, .55), mau='do')
    # 10 - 12,2: hổ phanh cháy lốp, hoa mắt
    te.toc(9.6, 13); te.toc(11, 5)
    ho.phanh(10.1, .8, con=5); ho.xoay(11.1); ho.noi(10.9, 'Ối ối!')
    # 12,2 - 15: làm hòa, nhảy múa
    ho.cam_xuc(12.2, 'cuoi'); te.cam_xuc(12, 'cuoi')
    te.lac_lu(12.3, 15); ho.lac_lu(12.3, 15)
    p.hieu_ung(12.6, 'phao_giay', tai=te, to=1.3); te.bieu_tuong(13.4, 'tim')

    p.may_dung(p.ven_duong(72, 4.8, .9), te, 24, tu=0, den=2.3)
    p.may_theo(ho, lech=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32, tu=2.3, den=4.9)
    p.may_theo(te, lech=(5, -7, 1.4), lech2=(1.5, -10, 2.4), nhin=(0, -.3, 1.8), tieu_cu=28, tu=4.9, den=7.4)
    p.may_theo(te, lech=(4, -8, 2.4), nhin=(0, -.3, 2.1), tieu_cu=26, tu=7.4, den=10)
    p.may_theo(ho, lech=(-5, -8, 1.3), nhin=(0, -.2, 1.8), tieu_cu=28, tu=10, den=12.2)
    p.may_theo(te, lech=(.5, -11, 2.8), lech2=(-1.6, -10, 2.4), nhin=(-1.4, 0, 2.3), tieu_cu=32, tu=12.2, den=15)
    return p
