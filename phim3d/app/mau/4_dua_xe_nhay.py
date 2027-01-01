"""Mẫu 4, ĐUA XE CÓ PHA NHẢY, 15 giây, khung ngang.
Một câu: Xe Đua Đêm khoe khoang, bị Gió bay qua mặt, nhưng Gió lại chậm lại chờ bạn.
Đáng nhớ nhất: giây 7,1 đến 8,6, Gió bay chậm qua dốc. Nửa giây trước đó không ai nói, không có chữ.
"""
# CÚ 1 | 0-2.2 | toàn thân | xe lao vào máy, máy né | Xe Đua Đêm gầm rú lao tới
# CÚ 2 | 2.2-4 | trung cảnh | gắn trên xe | Xe Đua Đêm liếc lại, thách đố
# CÚ 3 | 4-5.7 | cận mặt | tiến vào | Gió nheo mắt, nhận lời
# CÚ 4 | 5.7-6.9 | toàn thân | thấp sát bánh | Gió phụt lửa bứt lên
# CÚ 5 | 6.9-9.2 | toàn thân | chạy song song bên cạnh | Gió bay chậm qua dốc, vượt mặt bạn
# CÚ 6 | 9.2-12.1 | cận mặt | phóng nhanh vào | Xe Đua Đêm loạng choạng, tròn mắt
# CÚ 7 | 12.1-15 | toàn thân | cả hai cùng khung | Gió đi chậm lại chờ, hai bạn chạy cùng nhau
from phim import Phim


def tao():
    p = Phim('mau_sa_mac', giay=15)
    dua = p.them('mau_xe_dua', s=64, lan=-1.8, toc_do=16)
    gio = p.them('gio', s=54, lan=1.8, toc_do=16)                # lệch làn hẳn: dốc của Gió không chạm xe kia

    dua.cam_xuc(0, 'nham_hiem', trong=.1); gio.cam_xuc(0, 'thuong', trong=.1)
    p.chu(.5, 'ĐUA!', kieu='no', cho='tren_phai', dai=1.2)
    dua.dat(2.2, nhin_x=0); dua.dat(2.5, nhin_x=.7)
    dua.noi(2.6, 'Đuổi kịp không?', toc=5)                       # xong 3,5

    gio.cam_xuc(4.1, 'nham_hiem')
    gio.noi(4.4, 'Chờ đấy nhé!', toc=5)                          # xong 5,3

    gio.tang_toc(5.8, dai=2.9, them=10)                          # còn đà tới khi đáp, không thì xe như treo giữa trời
    gio.nhay(7.1, cao=1.3)                                       # dốc app tự đặt, cần đường trống phía trước
    p.cham_lai(7.3, 1.1, toc=.35)                                # chậm đúng lúc bánh rời dốc
    gio.cam_xuc(7.2, 'cuoi')

    dua.cam_xuc(9.4, 'ngac_nhien')                               # máy tự phóng vào đúng lúc mặt đổi
    dua.truot(9.7, 'phai', dai=1.1)                              # mải nhìn nên loạng choạng: có lý do, không phải cho vui
    dua.noi(10.5, 'Ơ, bay được à?', toc=4.6)                     # xong 11,9
    dua.dat(12.1, nhin_x=.7)

    gio.toc(9.4, 16); gio.toc(10.6, 7)                            # chờ bạn, hai xe ngang nhau từ giây 13
    dua.toc(11.2, 16); dua.toc(12.4, 7)
    gio.dat(12.1, nhin_x=0); gio.dat(12.5, nhin_x=-.7)
    gio.noi(12.7, 'Đi chung cho vui!', toc=4.8)                  # xong 13,8
    dua.cam_xuc(13.7, 'cuoi')

    p.quay('ne_xe', dua, tu=0, den=2.2)
    p.quay('gan_xe', dua, tu=2.2, den=4, co='trung')
    p.quay('day_vao', gio, tu=4, den=5.7, co=('trung', 'can'))
    p.quay('sat_banh', gio, tu=5.7, den=6.9)
    p.quay('bam_ngang', gio, tu=6.9, den=9.2)
    p.quay('zoom_nhanh', dua, tu=9.2, den=12.1, co='can')
    p.quay('hai_nguoi', [dua, gio], tu=12.1, den=15)
    return p
