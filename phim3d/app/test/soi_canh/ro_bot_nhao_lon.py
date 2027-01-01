from phim import Phim
def tao():
    p = Phim('pho', giay=6)
    a = p.dien_vien('rb_ti_tach', s=200.00, ngang=4, quay=180)
    a.lam(.2,'nhào lộn')
    a.lam(3.2,'ngã',den=5.5)
    a = p.dien_vien('rb_tivi', s=201.90, ngang=4, quay=180)
    a.lam(.2,'nhào lộn')
    a.lam(3.2,'ngã',den=5.5)
    a = p.dien_vien('dv_tra_sua', s=203.80, ngang=4, quay=180)
    a.lam(.2,'nhào lộn')
    a.lam(3.2,'ngã',den=5.5)
    a = p.dien_vien('dv_dua_hau', s=205.70, ngang=4, quay=180)
    a.lam(.2,'nhào lộn')
    a.lam(3.2,'ngã',den=5.5)
    p.may_dung(p.ven_duong(202.85, -3, 0.25), p.ven_duong(202.85, 4, 0.4), 30)
    return p
