"""Mẫu 1, RƯỢT ĐUỔI, 12 giây, khung ngang.
Một câu: Hổ đuổi xe kem hoảng loạn, hóa ra chỉ để trả lại tiền thừa.
Đáng nhớ nhất: giây 9,6, Hổ nói thật và mặt Xe Kem đổi từ sợ sang ngơ ngác.
"""
# CÚ 1 | 0-2.1 | toàn thân | vượt lên trước đầu xe | Hổ đuổi sát phía sau Xe Kem Dâu qua đồng cỏ
# CÚ 2 | 2.1-4.2 | cận mặt | tiến vào | Hổ ngẩng đầu quát đứng lại
# CÚ 3 | 4.2-6.4 | trung cảnh | cầm tay | Xe Kem vừa chạy vừa van xin
# CÚ 4 | 6.4-8.4 | toàn cảnh | nhìn từ trên cao | Hổ sang làn bên, phụt lửa đuổi kịp trên cầu gỗ
# CÚ 5 | 8.4-10.6 | trung cảnh | tiến vào | Hổ thở phào, chìa tiền thừa
# CÚ 6 | 10.6-12 | cận mặt | phóng nhanh vào | Xe Kem ngơ ngác rồi cười, trái tim bay lên
from phim import Phim


def tao():
    p = Phim('rung', giay=12)
    kem = p.them('mau_xe_kem', s=286, lan=-1.6, toc_do=15)      # qua cầu gỗ ở mét 383 đúng lúc Hổ bứt tốc
    ho = p.them('ho', s=272, lan=-1.6, toc_do=15)

    # Gieo hiểu lầm: người xem cũng phải tin là Hổ dữ
    kem.cam_xuc(0, 'so', trong=.1); kem.dat(0, nhin_x=.5)
    ho.cam_xuc(0, 'gian', trong=.1)
    ho.noi(2.4, 'Đứng lại! Đứng lại mau!', luc=1.3)              # xong 4,0
    ho.dat(2.3, trong=.3, dau_gat=-.6); ho.dat(4, trong=.4, dau_gat=0)   # ngẩng lên quát, quát xong mới hạ
    kem.dat(4.2, nhin_x=.5); kem.dat(4.5, nhin_x=.1)             # mắt đổi trước, lời theo sau
    kem.noi(4.5, 'Tha cho em, hết kem rồi!', toc=5.2)            # xong 6,2
    kem.chop(6.2)

    # Hổ sang làn trống xong rồi mới bứt tốc, nên không quẹt nhau
    ho.doi_lan(4.6, 1.9, trong=1.2)
    ho.tang_toc(6.4, dai=1.4, them=6)                            # thêm chừng 8 mét, dừng sau Xe Kem một chút
    kem.toc(7.6, 15); kem.toc(9.2, 5)
    ho.toc(7.9, 15); ho.toc(9.3, 5)

    # Lật ngược: yên nửa giây, rồi mới nói
    ho.cam_xuc(8.3, 'buon'); ho.dat(8.3, nhin_x=0); ho.dat(8.7, nhin_x=-.7)
    ho.dat(8.8, trong=.4, dau_xoay=-.6, dau_gat=.3)              # mắt sang trước, đầu theo sau, hơi cúi vì ngại
    ho.noi(8.9, 'Cô quên tiền thừa này!', toc=4.6)               # xong 10,3
    kem.cam_xuc(9.6, 'thuong'); kem.dat(9.4, nhin_x=.1); kem.dat(9.7, nhin_x=.8)
    kem.giat_minh(10.7)
    kem.cam_xuc(11.0, 'cuoi'); kem.bieu_tuong(11.1, 'tim')

    p.quay('vuot_dau', ho, tu=0, den=2.1)                        # quay người phía sau để thấy luôn người chạy trước
    p.quay('day_vao', ho, tu=2.1, den=4.2, co=('trung', 'can'))
    p.quay('cam_tay', kem, tu=4.2, den=6.4, co='trung')
    p.quay('tren_cao', ho, tu=6.4, den=8.4)
    p.quay('day_vao', ho, tu=8.4, den=10.6, co=('toan', 'trung'))
    p.quay('zoom_nhanh', kem, tu=10.6, den=12, co='can')
    return p
