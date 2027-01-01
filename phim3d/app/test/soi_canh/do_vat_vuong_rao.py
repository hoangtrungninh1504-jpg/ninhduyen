from phim import Phim
def tao():
    p = Phim('mau_rung_dao', giay=9)
    q = p.do_vat('dv_xichdu', 41.5, -6.25, xoay=180)
    p.dien_vien('anh_tuan', s=43.24, ngang=-6.25, quay=90)
    c = p.ven_duong(39.28, -1.81, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=0, den=1)
    q = p.do_vat('dv_leutri', 134.9, 8.57, xoay=90)
    p.dien_vien('anh_tuan', s=136.89, ngang=8.57, quay=-90)
    c = p.ven_duong(132.36, 3.48, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=1, den=2)
    q = p.do_vat('dv_congbb', 286.3, -7.06, xoay=-90)
    p.dien_vien('anh_tuan', s=288.87, ngang=-7.06, quay=90)
    c = p.ven_duong(282.97, -0.40, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=2, den=3)
    q = p.do_vat('dv_xichdu', 271.4, -10.08, xoay=-90)
    p.dien_vien('anh_tuan', s=273.14, ngang=-10.08, quay=90)
    c = p.ven_duong(269.18, -5.64, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=3, den=4)
    q = p.do_vat('dv_leutri', 39.3, 6.49, xoay=-90)
    p.dien_vien('anh_tuan', s=41.28, ngang=6.49, quay=-90)
    c = p.ven_duong(36.76, 1.40, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=4, den=5)
    q = p.do_vat('dv_cautrt', 60.0, 6.6, xoay=90)
    p.dien_vien('anh_tuan', s=62.10, ngang=6.6, quay=-90)
    c = p.ven_duong(57.30, 1.20, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=5, den=6)
    q = p.do_vat('dv_ghecvn', 234.7, -7.38, xoay=-90)
    p.dien_vien('anh_tuan', s=236.05, ngang=-7.38, quay=90)
    c = p.ven_duong(233.01, -4.00, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=6, den=7)
    q = p.do_vat('dv_cupvan', 231.3, -7.4, xoay=90)
    p.dien_vien('anh_tuan', s=232.07, ngang=-7.4, quay=90)
    c = p.ven_duong(229.86, -4.52, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=7, den=8)
    q = p.do_vat('dv_khomho', 350.4, -7.36, xoay=-90)
    p.dien_vien('anh_tuan', s=351.32, ngang=-7.36, quay=90)
    c = p.ven_duong(348.96, -4.48, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=8, den=9)
    return p
