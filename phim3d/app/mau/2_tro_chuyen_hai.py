"""Mẫu 2, TRÒ CHUYỆN HÀI, 15 giây, khung ngang.
Một câu: Vịt con hỏi sao bác Bến Út cau có, hóa ra đó là lúc bác đang cười.
Đáng nhớ nhất: giây 9,6, bác cười toe khi khoe mặt lúc giận. Cái hài nằm ở hai chỗ im lặng, đừng lấp lời vào.
"""
# CÚ 1 | 0-3.2 | toàn thân | tiến gần hai người | Vịt nhún nhảy bên bác Bến Út cau có, hỏi chuyện
# CÚ 2 | 3.2-6 | cận mặt | gần như đứng yên | Bác tỉnh bơ bảo mình đang cười, rồi im
# CÚ 3 | 6-8.8 | trung cảnh | ngang tầm mắt | Vịt chớp mắt, hỏi dè dặt
# CÚ 4 | 8.8-11.6 | cận mặt | tiến vào thật chậm | Bác khoe mặt lúc giận: cười toe toét
# CÚ 5 | 11.6-13.6 | cận mặt | phóng nhanh vào | Vịt giật nảy, vội chào bác
# CÚ 6 | 13.6-15 | toàn thân | lùi ra | Vịt vọt mất, bác vẫn cười một mình
from phim import Phim


def tao():
    p = Phim('pho', giay=15)
    vit = p.them('mau_vit', s=196, lan=-1.9, toc_do=5)           # đại lộ có hàng cây, nền thoáng
    ben = p.them('ben_ut', s=196, lan=2, toc_do=5)

    # Một người động, một người tĩnh: tương phản đã là nửa câu chuyện
    vit.cam_xuc(0, 'cuoi', trong=.1); vit.lac_lu(0, 2.2)
    ben.cam_xuc(0, 'gian', trong=.1)
    vit.dat(0, nhin_x=.8); ben.dat(0, nhin_x=0)
    vit.noi(.8, 'Bác ơi, sao bác cau có thế?', toc=4.8)          # xong 2,8

    ben.dat(3.2, nhin_x=0); ben.dat(3.5, nhin_x=-.8)             # liếc sang trước, thân không động
    ben.noi(3.9, 'Bác đang cười đấy.', toc=4)                    # xong 5,2; nét mặt giữ nguyên
    vit.cam_xuc(5.0, 'thuong')

    vit.dat(6.6, trong=.3, dau_nghieng=.8, dau_xoay=.5); vit.dat(8.7, trong=.3, dau_nghieng=0, dau_xoay=0)   # nghiêng đầu ngẫm nghĩ
    vit.chop(6.3); vit.chop(6.6)                                 # im lặng số một
    vit.noi(7.0, 'Thế lúc giận thì sao ạ?', toc=4.8)             # xong 8,5

    ben.chop(9.1)                                                # im lặng số hai
    ben.cam_xuc(9.5, 'cuoi', trong=.6); ben.dat(9.5, nhin_x=-.8); ben.dat(10, nhin_x=-.3)
    ben.noi(10.2, 'Thì thế này này.', toc=4)                     # xong 11,5

    ben.toc(9, 5); ben.toc(10, 3)                                # bác chạy chậm lại, lọt ra khỏi cú cận mặt của Vịt
    vit.giat_minh(11.8)
    vit.noi(12.3, 'Cháu chào bác ạ!', toc=5)                     # xong 13,4
    vit.tang_toc(13.5, dai=1.4, them=12)

    p.quay('hai_nguoi', [vit, ben], tu=0, den=3.2)
    p.quay('ngang_mat', ben, tu=3.2, den=6, co='can')
    p.quay('ngang_mat', vit, tu=6, den=8.8, co='trung')
    p.quay('day_vao', ben, tu=8.8, den=11.6, co=('trung', 'can'))
    p.quay('zoom_nhanh', vit, tu=11.6, den=13.6, co='can')
    p.quay('keo_ra', ben, tu=13.6, den=15, co=('trung', 'toan'))
    return p
