from phim import Phim, Vector
def Z(z): return Vector((0,0,z))
def tao():
    p = Phim('pho', giay=3)
    p.do_vat('dv_leutri', 236, 6.48)
    p.do_vat('dv_cayoel', 232, 5.82)
    p.do_vat('dv_ghecvn', 240, 5.85)
    p.dien_vien('anh_tuan', s=234, ngang=7)
    p.may_dung(p.ven_duong(242,1,1.8), p.ven_duong(236,6.5,.6), 32, tu=0, den=1)
    p.may_dung(p.ven_duong(235,2.5,.9), p.ven_duong(232,5.8,.3), 32, tu=1, den=2)
    p.may_dung(p.ven_duong(242.5,3.5,.8), p.ven_duong(240,5.85,.35), 32, tu=2, den=3)
    return p
