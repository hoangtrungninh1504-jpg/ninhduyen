from phim import Phim
def tao():
    p = Phim('phong', giay=10)
    a = p.dien_vien({'mau': 'chi_linh', 'ten': 'Linh', 'cam_trai': 'o', 'cam_phai': 'khong'}, s=100, ngang=2.1)
    b = p.dien_vien({'mau': 'dau_bep_tam', 'ten': 'Tam', 'cam_phai': 'o', 'cam_trai': 'khong'}, s=100, ngang=.7)
    c = p.dien_vien({'mau': 'anh_tuan', 'ten': 'Tuan', 'cam_trai': 'o', 'cam_phai': 'khong'}, s=100, ngang=-.7)
    d = p.dien_vien({'mau': 'co_lan', 'ten': 'Lan', 'cam_phai': 'o', 'cam_trai': 'khong'}, s=100, ngang=-2.1)
    for n in (a, b): n.lam(3, 'vẫy', den=5)
    c.lam(3,'chỉ',den=5); d.lam(3,'gật',den=5)
    p.may_dung(p.ven_duong(106, 0, 1.4), p.ven_duong(100, 0, 1.1), 36)
    return p
