from phim import Phim
def tao():
    p = Phim('phong', giay=6)
    for i, (l, c) in enumerate((('co_lan', 'cu_ti'), ('co_lan', 'Thỏ Bông'))):
        x = p.them('xe_may', s=40+i*2.1, lan=0, toc_do=3); p.dien_vien(l, s=40, ngang=2).len_xe(0, x, 'lai'); p.dien_vien(c, s=40, ngang=3).len_xe(0, x, 'sau')
    p.may_dung(p.ven_duong(47.4, 3.6, 1.7), p.ven_duong(47, 0, 1.25), 40)
    return p
