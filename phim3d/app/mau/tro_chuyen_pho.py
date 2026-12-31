"""Mẫu 2: hai xe trò chuyện trên phố. Lam Lam hỏi đường, Bác Buýt chỉ giúp. 10 giây, 4 cú máy."""
from phim import Phim


def tao():
    p = Phim('pho', giay=10)
    lam = p.them('lam_lam', s=30, lan=-1.9, toc_do=5)     # bên phải đường
    bac = p.them('bac_buyt', s=30, lan=1.9, toc_do=5)     # bên trái Lam Lam

    # Nhìn nhau: xe ở làn trái (+X) thì nhìn sang +1, xe ở làn phải thì nhìn sang -1
    lam.dat(0, nhin_x=.8); bac.dat(0, nhin_x=-.6)

    lam.cam_xuc(0, 'ngac_nhien', trong=.1)
    bac.cam_xuc(0, 'thuong', trong=.1)
    lam.noi(.4, 'Bác ơi, chợ hoa ở đâu ạ?', toc=4.8)       # xong khoảng 2,6
    bac.chop(2.0)

    bac.cam_xuc(2.8, 'cuoi')
    bac.noi(3.2, 'Qua ngã tư, rẽ phải là tới cháu nhé.', toc=4)   # xong khoảng 6,3

    lam.cam_xuc(6.2, 'cuoi')
    lam.noi(6.8, 'Cháu cảm ơn bác!', toc=4.8)
    lam.chop(8.3)
    bac.noi(8.3, 'Đi cẩn thận!', toc=4)

    p.may_theo(lam, lech=(1.9, -11, 2.2), nhin=(1.9, 0, 1.4), tieu_cu=32, tu=0, den=2.9)
    p.may_theo(bac, lech=(-1.8, -9, 1.9), nhin=(0, -2.5, 1.5), tieu_cu=35, tu=2.9, den=6.4)
    p.may_theo(lam, lech=(1.4, -5.8, 1.3), nhin=(0, -.8, 1.05), tieu_cu=35, tu=6.4, den=8.2)
    p.may_theo(lam, lech=(1.9, -11, 2.2), lech2=(1.9, -13, 3), nhin=(1.9, 0, 1.4), tieu_cu=32, tu=8.2, den=10)
    return p
