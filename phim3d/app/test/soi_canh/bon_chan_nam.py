from phim import Phim
def tao():
    p = Phim('pho', giay=9)
    a = p.dien_vien('Ngựa Nâu', s=200.00, ngang=4, quay=0)
    a.lam(.5,'4 ngồi',den=3.5)
    a.lam(4.5,'4 nằm',den=8)
    a = p.dien_vien('Chó Đốm', s=203.20, ngang=4, quay=0)
    a.lam(.5,'4 ngồi',den=3.5)
    a.lam(4.5,'4 nằm',den=8)
    a = p.dien_vien('Cá Sấu Sông', s=206.40, ngang=4, quay=0)
    a.lam(.5,'4 ngồi',den=3.5)
    a.lam(4.5,'4 nằm',den=8)
    a = p.dien_vien('Tắc Kè Hoa', s=209.60, ngang=4, quay=0)
    a.lam(.5,'4 ngồi',den=3.5)
    a.lam(4.5,'4 nằm',den=8)
    p.may_dung(p.ven_duong(204.80, -7.5, 0.35), p.ven_duong(204.80, 4, 0.6), 30)
    return p
