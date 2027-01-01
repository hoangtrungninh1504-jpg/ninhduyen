from phim import Phim, Vector
def tao():
    p = Phim('rung', giay=3)
    p.do_vat('dv_thungr', 252, 5.36)
    p.dien_vien('be_na', s=252, ngang=6.6)
    v=p.do_vat('dv_thungr', 249, 5.36)
    p.may_dung(p.ven_duong(255.5,2.5,1.2), p.ven_duong(252,5.6,.3), 32, tu=0, den=1)
    p.may_dung(p.ven_duong(252,0,.6), p.ven_duong(252,5.4,.3), 32, tu=1, den=2)
    p.may_dung(p.ven_duong(246,3,1.3), p.ven_duong(250.5,5.4,.3), 30, tu=2, den=3)
    return p
