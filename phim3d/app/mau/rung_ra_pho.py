"""Mẫu 5: hai bối cảnh. Hổ chạy trong rừng, vệt sơn quét qua là đã ở phố; kết bằng vòng tròn khép vào mặt. 9 giây, 2 đoạn, 4 cú máy."""
from phim import Phim, Doan


def tao():
    # Mỗi Doan có giờ riêng, bắt đầu từ 0. Tổng 4 + 5 = 9 giây
    return [Doan('rung', 4, trong_rung), Doan('pho', 5, ra_pho, vao='son')]


def trong_rung(p):
    ho = p.them('ho', s=165, lan=-1.6, toc_do=13)
    ho.cam_xuc(0, 'cuoi', trong=.1)
    ho.noi(.7, 'Ra phố chơi thôi!')                          # xong khoảng 1,9
    ho.chop(2.6)
    p.may_theo(ho, lech=(4.6, -9.4, 2.3), lech2=(4.2, -8.2, 2.1), nhin=(0, -.6, 1.9), tieu_cu=32, tu=0, den=2.2)
    p.may_dung(p.ven_duong(208, 5.5, 1.3), ho, tieu_cu=28, tu=2.2, den=4)      # Hổ vụt qua máy: đà chạy nối vào vệt sơn
    p.chuyen(0, 'den', trong=.4)


def ra_pho(p):
    ho = p.them('ho', s=24, lan=-1.6, toc_do=6)              # chậm lại vì đã vào phố
    lam = p.them('lam_lam', s=26, lan=1.9, toc_do=6)
    ho.cam_xuc(0, 'ngac_nhien', trong=.1); ho.dat(0, nhin_x=.6)
    lam.cam_xuc(0, 'cuoi', trong=.1); lam.dat(0, nhin_x=-.7)
    lam.noi(.8, 'Chào anh Hổ!')                              # xong khoảng 1,7
    ho.dat(2.2, nhin_x=.2); ho.cam_xuc(2.1, 'cuoi')
    ho.noi(2.6, 'Phố đẹp quá!')                              # xong khoảng 3,5, còn chỗ cho vòng tròn khép lại
    p.may_theo(ho, lech=(1.9, -11.5, 2.4), nhin=(1.7, 0, 1.6), tieu_cu=32, tu=0, den=2.3)
    p.may_theo(ho, lech=(2.2, -7.2, 2.5), nhin=(0, -1.2, 2.4), tieu_cu=40, tu=2.3, den=5)
    p.chuyen(5, 'tron')
