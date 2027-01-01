from phim import Phim
def tao():
    p = Phim('mau_rung_dao', giay=8)
    q = p.do_vat('dv_biendg', 162.0, -5.42, xoay=90)
    p.dien_vien('anh_tuan', s=162.93, ngang=-5.42, quay=90)
    c = p.ven_duong(159.79, -0.99, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=0, den=1)
    q = p.do_vat('dv_thungr', 236.3, -7.38, xoay=0)
    p.dien_vien('anh_tuan', s=237.16, ngang=-7.38, quay=90)
    c = p.ven_duong(234.86, -4.50, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=1, den=2)
    q = p.do_vat('dv_bephao', 515.4, -7.15, xoay=180)
    p.dien_vien('anh_tuan', s=516.88, ngang=-7.15, quay=90)
    c = p.ven_duong(513.54, -3.44, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=2, den=3)
    q = p.do_vat('dv_leutri', 539.1, -11.27, xoay=90)
    p.dien_vien('anh_tuan', s=541.09, ngang=-11.27, quay=90)
    c = p.ven_duong(536.56, -6.18, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=3, den=4)
    q = p.do_vat('dv_xehang', 498.2, -11.76, xoay=0)
    p.dien_vien('anh_tuan', s=499.70, ngang=-11.76, quay=90)
    c = p.ven_duong(496.18, -7.71, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=4, den=5)
    q = p.do_vat('dv_buicay', 378.4, 8.69, xoay=-90)
    p.dien_vien('anh_tuan', s=379.87, ngang=8.69, quay=-90)
    c = p.ven_duong(376.55, 4.99, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=5, den=6)
    q = p.do_vat('dv_ghebai', 519.2, -11.66, xoay=0)
    p.dien_vien('anh_tuan', s=520.55, ngang=-11.66, quay=90)
    c = p.ven_duong(517.51, -8.29, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=6, den=7)
    q = p.do_vat('dv_cotden', 386.3, -10.35, xoay=180)
    p.dien_vien('anh_tuan', s=387.36, ngang=-10.35, quay=90)
    c = p.ven_duong(382.93, -3.60, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=7, den=8)
    return p
