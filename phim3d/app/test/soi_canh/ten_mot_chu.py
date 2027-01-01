from phim import Phim
def tao():
    p = Phim('phong', giay=2)
    a=p.dien_vien({'mau':'anh_tuan','ten':'A'},s=100,ngang=0,quay=0)
    p.may_dung(p.ven_duong(104,-.3,1.6), p.ven_duong(100,0,.8), 34)
    return p
