from phim import Phim
def tao():
    p = Phim('phong', giay=10)
    a = p.dien_vien({'mau': 'chi_linh', 'ten': 'Linh', 'cam_trai': 'o', 'cam_phai': 'khong'}, s=100, ngang=2.4)
    b = p.dien_vien({'mau': 'dau_bep_tam', 'ten': 'Tam', 'cam_phai': 'o', 'cam_trai': 'khong'}, s=100, ngang=.8)
    c = p.dien_vien({'mau': 'Gấu Nâu Bự', 'gia_tri': {'cam_phai': 'o'}}, s=100, ngang=-.8)
    d = p.dien_vien({'mau': 'be_bong', 'ten': 'Bong', 'cam_phai': 'o'}, s=100, ngang=-2.4)
    for n in (a, b, c, d): n.lam(1, 'vẫy', den=3); n.lam(4, 'chỉ', den=5.5); n.lam(6, 'nhảy lên'); n.quay(8, goc=90)
    p.may_dung(p.ven_duong(106, 1.5, 1.4), p.ven_duong(100, 0, 1.), 32)
    return p
