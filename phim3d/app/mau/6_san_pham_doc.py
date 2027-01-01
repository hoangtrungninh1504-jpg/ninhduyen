"""Mẫu 6, GIỚI THIỆU SẢN PHẨM, 12 giây, KHUNG DỌC 9:16.
Một câu: Heo Hồng nóng muốn xỉu, Xe Kem Dâu tới cứu bằng cây kem mát lạnh.
Đáng nhớ nhất: giây 6,2 đến 8,4, sản phẩm chiếm giữa hình, không ai nói.
Khuôn bán hàng: nỗi khổ (dưới 2 giây) -> cứu tinh -> sản phẩm -> phản ứng -> lời mời.
"""
# CÚ 1 | 0-1.7 | cận mặt | tiến vào | Heo Hồng than nóng
# CÚ 2 | 1.7-3.6 | toàn thân | xe lao vào máy, máy né | Xe Kem Dâu phóng tới, phanh kít
# CÚ 3 | 3.6-6.2 | trung cảnh | tiến vào | Xe Kem khoe kem dâu mới
# CÚ 4 | 6.2-8.4 | toàn thân | chếch bên hông, lùi ra | Ngắm sản phẩm thật rõ
# CÚ 5 | 8.4-10 | cận mặt | phóng nhanh vào | Heo Hồng ăn thử, mắt sáng rỡ
# CÚ 6 | 10-12 | trung cảnh | tiến vào chậm | Xe Kem mời cả nhà ghé
from phim import Phim


def tao():
    p = Phim('mau_pho_bien', giay=12)
    heo = p.them('mau_heo', s=66, lan=-1.8, toc_do=0)
    kem = p.them('mau_xe_kem', s=23, lan=1.8, toc_do=13)

    heo.cam_xuc(0, 'buon', trong=.1); heo.bieu_tuong(.2, 'mo_hoi')
    heo.noi(.3, 'Nóng quá trời ơi!', toc=5)                      # xong 1,4: vào chuyện ngay, không chào hỏi

    kem.cam_xuc(0, 'cuoi', trong=.1)
    kem.phanh(2.6, trong=.8)                                     # dừng chếch sau Heo: khung dọc xếp trước sau, không dàn ngang
    kem.dat(3.5, nhin_x=0); kem.dat(3.8, nhin_x=.2)
    kem.noi(4.2, 'Kem dâu mới về đây!', toc=4.8)                 # xong 5,5
    kem.nhay(5.6, cao=.2, doc=False)

    # Sản phẩm. Có món người dùng chọn thì thay hai dòng dưới bằng mã trong lời nhắc, đặt cạnh xe, cỡ đủ to để đọc được:
    #   p.do_vat('dv_...', s=1.2, ngang=2, cao=0, theo=kem)      hoặc      p.tam_anh('ha_...', s=70, ngang=6.8, rong=3)
    p.hieu_ung(6.3, 'lap_lanh', tai=kem)
    p.chu(6.5, 'KEM DÂU', kieu='ten', cho='tren', mau='hong', to=1, dai=1.8)

    heo.cam_xuc(8.5, 'ngac_nhien'); heo.dat(8.5, ham=0); heo.dat(8.8, ham=.8); heo.dat(9.0, ham=0)
    heo.cam_xuc(9.0, 'cuoi'); heo.noi(9.1, 'Mát rượi!', toc=4.4)   # xong 9,8
    heo.bieu_tuong(9.2, 'tim')

    kem.cam_xuc(10, 'cuoi')
    kem.noi(10.2, 'Ghé tớ nhé!', toc=4.4)                        # xong 11,2
    heo.lac_lu(10, 12)

    p.quay('day_vao', heo, tu=0, den=1.7, co=('trung', 'can'))
    p.quay('ne_xe', kem, tu=1.7, den=3.6)
    p.quay('day_vao', kem, tu=3.6, den=6.2, co=('toan', 'trung'))
    p.quay('nghieng', kem, tu=6.2, den=8.4, co='toan', goc=58)      # vong_quanh sẽ lấy cả Heo vào hình, xe kem thành bé
    p.quay('zoom_nhanh', heo, tu=8.4, den=10, co='can')
    p.quay('day_vao', kem, tu=10, den=12, co=('toan', 'trung'), manh=.5)
    return p
