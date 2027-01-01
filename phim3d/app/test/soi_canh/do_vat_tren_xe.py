from phim import Phim, Vector
def Z(z): return Vector((0,0,z))
def tao():
    p = Phim('mau_dao_dua', giay=6)
    a = p.dien_vien('anh_tuan', s=204, ngang=-47, quay=90)
    n = p.dien_vien('be_na', s=207, ngang=-47, quay=90)
    v = p.do_vat('dv_dubien', 205.5, -46, xoay=90)
    p.do_vat('dv_ghebai', 202.5, -46, xoay=90)
    p.do_vat('dv_ruongk', 208.5, -46, xoay=90)
    p.do_vat('dv_ghecvn', 210.5, -46, xoay=90)
    c = p.them('ben_ut', s=230, lan=-1.9, toc_do=6)
    l = p.them('xe_dap', s=222, lan=1.7, toc_do=5)
    p.do_vat('dv_chongq', -1.5, 0, cao=2.7, theo=c)
    p.do_vat('dv_hopqua', -.8, 0, cao=1.2, co=.6, theo=l)
    p.may_dung(v+Vector((0,0,0))+(p.ven_duong(205.5,-54,0)-p.ven_duong(205.5,-46,0))+Z(.6), v, 30, tu=0, den=1)
    p.may_dung(p.ven_duong(200,-41,-.9), v+Z(-.3), 35, tu=1, den=2)
    p.may_theo(c, lech=(6,5,3.4), nhin=(0,0,1.8), tu=2, den=4)
    p.may_theo(l, lech=(3,2.6,1.5), nhin=(0,0,1), tu=4, den=6)
    return p
