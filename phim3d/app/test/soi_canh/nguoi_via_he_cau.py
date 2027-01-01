from phim import Phim
def tao():
    p = Phim('mau_pho_tet', giay=8)
    q = p.ven_duong(490.5, 10.57, .8)
    p.dien_vien('anh_tuan', s=490.5, ngang=10.57, quay=-90)
    c = p.ven_duong(488.81, 7.20, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=0, den=1)
    q = p.ven_duong(412.4, 9.77, .8)
    p.dien_vien('anh_tuan', s=412.4, ngang=9.77, quay=-90)
    c = p.ven_duong(409.02, 3.02, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=1, den=2)
    q = p.ven_duong(474.8, -6.6, .8)
    p.dien_vien('anh_tuan', s=474.8, ngang=-6.6, quay=90)
    c = p.ven_duong(472.10, -1.20, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=2, den=3)
    q = p.ven_duong(472.8, 6.49, .8)
    p.dien_vien('anh_tuan', s=472.8, ngang=6.49, quay=-90)
    c = p.ven_duong(470.26, 1.40, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=3, den=4)
    q = p.ven_duong(446.8, -5.94, .8)
    p.dien_vien('anh_tuan', s=446.8, ngang=-5.94, quay=90)
    c = p.ven_duong(444.99, -2.32, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=4, den=5)
    q = p.ven_duong(501.3, -10.89, .8)
    p.dien_vien('anh_tuan', s=501.3, ngang=-10.89, quay=90)
    c = p.ven_duong(499.86, -8.01, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=5, den=6)
    q = p.ven_duong(492.1, 11.06, .8)
    p.dien_vien('anh_tuan', s=492.1, ngang=11.06, quay=-90)
    c = p.ven_duong(488.46, 3.77, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=6, den=7)
    q = p.ven_duong(79.0, 5.75, .8)
    p.dien_vien('anh_tuan', s=79.0, ngang=5.75, quay=-90)
    c = p.ven_duong(77.45, 2.64, 0); c.z = max(c.z, q.z) + .9
    p.may_dung(c, q, 30, tu=7, den=8)
    return p
