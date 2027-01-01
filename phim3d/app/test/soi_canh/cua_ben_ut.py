from phim import Phim
def tao():
    p = Phim('phong', giay=8)
    x = p.them('ben_ut', s=60, lan=0, toc_do=0)
    n = p.dien_vien('anh_tuan', s=60, ngang=-2.5); n.len_xe(0, x, 'ben'); n.xuong_xe(1)
    p.may_dung(p.ven_duong(60.2, -5, 1.6), p.ven_duong(60.2, -0.9, 1.2), 34, tu=0, den=4)
    p.may_dung(p.ven_duong(64, -4, 2.0), p.ven_duong(60, -1.1, 1.2), 42, tu=4, den=5)
    p.may_dung(p.ven_duong(56, -4, 2.0), p.ven_duong(60, -1.1, 1.2), 42, tu=5, den=6)
    p.may_dung(p.ven_duong(60, -1.7, 6.5), p.ven_duong(60.2, -1.0, 1.0), 36, tu=6, den=8)
    return p
