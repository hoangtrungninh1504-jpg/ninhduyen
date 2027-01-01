from phim import Phim
def tao():
    p = Phim('phong', giay=5)
    x = p.them('cuu_thuong', s=60, lan=0, toc_do=0)
    n = p.dien_vien('anh_tuan', s=59.5, ngang=2.6); t = n.len_xe(.2, x, 'sau'); print('TRA', t, 'XUONG', n.xuong_xe(t+.4))
    p.may_dung(p.ven_duong(61.0, 7.0, 2.0), p.ven_duong(59.5, 0.8, 1.35), 40)
    return p
