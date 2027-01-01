from phim import Phim
def tao():
    p = Phim('phong', giay=8)
    for i, m in enumerate(['Sóc Nâu Đuôi Xù', 'Rồng Nhí', 'Cáo Lém', 'cong_chua_sen', 'co_dau_ngoc', 'chi_hoa_the_thao', 'co_lan']):
        n = p.dien_vien(m, s=100+2.2*i, ngang=0, quay=90); p.tuong_tac('dua', .5, n)
    p.may_dung(p.ven_duong(106.6, -9.5, 2.2), p.ven_duong(106.6, 0, .9), 24)
    return p
