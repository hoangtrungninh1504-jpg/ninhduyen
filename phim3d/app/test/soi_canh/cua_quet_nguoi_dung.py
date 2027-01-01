from phim import Phim
def tao():
    p = Phim('phong', giay=5)
    x = p.them('canh_sat', s=60, lan=0, toc_do=0); n = p.dien_vien('be_na', s=60, ngang=-2.6)
    n.len_xe(0, x, 'ben'); d = n.xuong_xe(1); x.toc(d+.9, 0); x.toc(d+2.4, 9); print('MOC', d)
    p.may_dung(p.ven_duong(57.6, -3.6, 1.9), p.ven_duong(60.6, -1.0, .9), 36)
    return p
