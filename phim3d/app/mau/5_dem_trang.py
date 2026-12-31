"""Mẫu 5, ĐÊM TRĂNG CẢM ĐỘNG, 16 giây, khung ngang.
Một câu: Cừu Bông nhớ nhà giữa đường đêm, Ông Buýt Già bật đèn soi đường cho cháu.
Đáng nhớ nhất: giây 6,6, đèn của ông bật lên và mắt Cừu ngước nhìn. Ít cú, cú dài, không hiệu ứng lớn.
"""
# CÚ 1 | 0-3.4 | toàn cảnh | từ trên cao hạ xuống | Đêm trăng, Cừu Bông lủi thủi một mình
# CÚ 2 | 3.4-6.2 | cận mặt | tiến vào thật chậm | Cừu Bông nhớ nhà
# CÚ 3 | 6.2-10.4 | trung cảnh | tiến vào | Ông Buýt Già tới bên, bật đèn, dỗ cháu
# CÚ 4 | 10.4-12.8 | cận mặt | ngang tầm mắt | Cừu Bông ngước lên, mỉm cười
# CÚ 5 | 12.8-16 | toàn cảnh | nâng lên cao | Hai ông cháu đi dưới trăng và đèn lồng
from phim import Phim


def tao():
    p = Phim('mau_dem_trang', giay=16)
    cuu = p.them('mau_cuu', s=170, lan=-2, toc_do=3)
    ong = p.them('mau_ong_buyt', s=151, lan=2, toc_do=6)         # vào từ phía sau, lúc đầu người xem chưa để ý
    p.mau_sac(0, 'mat')
    p.hieu_ung(0, 'dom_sang')

    cuu.cam_xuc(0, 'buon', trong=.1); cuu.dat(0, nhin_z=-.7, dau_gat=.8)     # cúi đầu nhìn xuống đường
    ong.dat(0, sang=0); ong.cam_xuc(0, 'thuong', trong=.1)
    cuu.chop(2.6)
    cuu.noi(4.0, 'Cháu nhớ nhà quá…', toc=3.2, luc=.7)           # xong 5,5

    ong.toc(5.4, 6); ong.toc(7, 3)                               # chạy chậm lại cho vừa bước cháu
    ong.dat(6.3, nhin_x=0); ong.dat(6.6, nhin_x=-.7)
    ong.dat(6.5, sang=0); ong.dat(6.9, sang=1)                   # đèn bật: lời an ủi bằng hình, tới trước lời nói
    p.mau_sac(6.5, 'am', trong=1.5)
    ong.cam_xuc(6.7, 'cuoi', trong=.6)
    ong.noi(7.4, 'Ông soi đường, mình cùng về nhé.', toc=3.6)    # xong 9,9

    cuu.dat(6.5, nhin_z=-.7, nhin_x=0); cuu.dat(7.4, nhin_z=.3, nhin_x=.8)
    cuu.dat(7.1, trong=.8, dau_gat=-.3, dau_xoay=.6)             # mắt ngước trước, đầu ngẩng theo thật chậm
    cuu.chop(10.8); cuu.cam_xuc(11.0, 'cuoi', trong=.8)          # nụ cười đến chậm
    cuu.noi(11.7, 'Vâng ạ!', toc=3.4)                            # xong 12,6

    p.quay('cau_xuong', cuu, tu=0, den=3.4, manh=.7)
    p.quay('day_vao', cuu, tu=3.4, den=6.2, co=('trung', 'can'), manh=.6)
    p.quay('day_vao', ong, tu=6.2, den=10.4, co=('toan', 'trung'), manh=.6)
    p.quay('ngang_mat', cuu, tu=10.4, den=12.8, co='can')
    p.quay('cau_len', cuu, tu=12.8, den=16, manh=.7)
    p.chuyen(16, 'den', trong=1)
    return p
