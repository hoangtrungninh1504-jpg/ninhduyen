from phim import Phim
def tao():
    p = Phim('mau_dao_dua', giay=3)
    a = p.dien_vien('anh_tuan', s=384, ngang=3.2, quay=-90)
    b = p.dien_vien('be_na', s=385.5, ngang=2, quay=-90)
    c = p.dien_vien('be_na', s=387, ngang=3.8, quay=-90)
    p.do_vat('dv_ghecvn', 381, 5.85, xoay=-90)
    p.do_vat('dv_hopqua', 389, 5.3, xoay=-90)
    p.may_dung(p.ven_duong(385, -4, 2), p.ven_duong(385, 4, .6), 26, tu=0, den=1)
    p.may_dung(p.ven_duong(394, 16, 3), p.ven_duong(385, 4, -1), 28, tu=1, den=2)
    p.may_dung(p.ven_duong(377, 1, 2.2), p.ven_duong(386, 5, .3), 30, tu=2, den=3)
    return p
