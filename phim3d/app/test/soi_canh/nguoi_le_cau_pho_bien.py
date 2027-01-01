from phim import Phim
def tao():
    p = Phim('mau_pho_bien', giay=3)
    a = p.dien_vien('anh_tuan', s=450, ngang=6.2, quay=-90)
    b = p.dien_vien('be_na', s=451.5, ngang=6.2, quay=-90)
    c = p.dien_vien('be_na', s=453, ngang=2, quay=-90)
    p.do_vat('dv_ghecvn', 448, 6.2, xoay=-90)
    p.may_dung(p.ven_duong(450.5, -3, 2), p.ven_duong(450.5, 6, .8), 30, tu=0, den=1)
    p.may_dung(p.ven_duong(462, 24, 3), p.ven_duong(450.5, 6, -2), 30, tu=1, den=2)
    p.may_dung(a, a, 30, tu=2, den=3) if False else p.may_khung(a, t=2.5)
    return p
