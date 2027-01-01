from phim import Phim
def tao():
    p = Phim('phong', giay=9)
    for i in range(3):
        s=100+i*3.5
        a=p.dien_vien({'mau':'anh_tuan','ten':'A%d'%i},s=s,ngang=1.5,quay=-90); b=p.dien_vien({'mau':'co_lan','ten':'B%d'%i},s=s,ngang=-2.5,quay=90)
        if i==0: p.do_vat('dv_xichdu',s,-.6)
        if i==1: b.lam(.5,'ngồi')
        if i==2: b.lam(.5,'ngồi',den=4.4)
        p.tuong_tac('om',5,a,b)
    p.may_dung(p.ven_duong(94,-5,3), p.ven_duong(103,-.3,.7), 40)
    return p
