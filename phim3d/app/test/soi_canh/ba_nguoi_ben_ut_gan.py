from phim import Phim
def tao():
    p = Phim('phong', giay=11)
    xe = p.them('ben_ut', s=60, toc_do=0)
    for i, (m, c) in enumerate((('anh_tuan', 'ben'), ('be_na', 'sau'), ('Cáo Lém', 'sau_2'))):
        n = p.dien_vien(m, s=59.5+i-1.5, ngang=-3.4); n.len_xe(.2, xe, c); n.xuong_xe(7)
    p.may_dung(p.ven_duong(58, -7.5, 5), p.ven_duong(59.3, -2.6, .8), 32)
    return p
