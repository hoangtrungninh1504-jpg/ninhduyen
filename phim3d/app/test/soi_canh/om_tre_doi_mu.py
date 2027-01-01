from phim import Phim
def tao():
    p = Phim('phong', giay=8)
    for i, (a, b) in enumerate([('chi_canh_sat_ha', 'be_na'), ('dau_bep_tam', 'cu_ti'), ('anh_tuan', 'be_na')]):
        s = 100+2.6*i; x = p.dien_vien(a, s=s, ngang=.75, quay=-90); y = p.dien_vien(b, s=s, ngang=-.75, quay=90); p.tuong_tac('om', .6, x, y)
    p.may_dung(p.ven_duong(97.3, -4.2, 1.7), p.ven_duong(102.2, .2, .8), 34)
    return p
