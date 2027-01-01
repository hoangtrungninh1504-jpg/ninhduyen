from phim import Phim
def tao():
    p = Phim('phong', giay=11)
    xe = p.them('lam_lam', s=60, toc_do=0)
    for i, (m, c) in enumerate((('anh_tuan', 'sau'), ('be_na', 'sau_2'), ('Cáo Lém', 'sau_3'))):
        n = p.dien_vien(m, s=55.2+i, ngang=.9*(i-1)); n.len_xe(.2, xe, c); n.xuong_xe(7)
    p.may_dung(p.ven_duong(55, -3.4, 2.2), p.ven_duong(58.4, -.4, 1.2), 38)
    return p
