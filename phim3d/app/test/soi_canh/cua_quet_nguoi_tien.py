from phim import Phim
def tao():
    p = Phim('phong', giay=7)
    x = p.them('canh_sat', s=60, lan=0, toc_do=0); a = p.dien_vien('anh_tuan', s=58, ngang=2.4); b = p.dien_vien('be_na', s=61.0, ngang=1.7)
    t = a.len_xe(.2, x, 'lai'); b.lam(t, 'vẫy', den=t+2); print('MOC', a.chuyen_xe[0].t0, t)
    p.may_dung(p.ven_duong(56.8, 4.6, 2.2), p.ven_duong(60.6, 1.0, .9), 36)
    return p
