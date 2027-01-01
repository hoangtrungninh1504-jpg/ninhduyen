from phim import Phim
def tao():
    p = Phim('rung', giay=8)
    xe = p.them('lam_lam', s=330, toc_do=0)
    for i, (m, c) in enumerate((('be_na', 'sau'), ('Thỏ Bông', 'sau_2'), ('Cáo Lém', 'sau_3'), ('anh_tuan', 'sau_4'))):
        n = p.dien_vien(m, s=325.6+.9*(i % 3), ngang=1.1*(i-1.5)); print('XONG', m, n.len_xe(.1*i, xe, c))
    p.may_dung(p.ven_duong(323, -6, 2.4), p.ven_duong(328, 0, .9), 32)
    return p
