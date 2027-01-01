"""Mẫu 8, ĐI QUA HAI NƠI, 14 giây, khung ngang, có tiếng.
Một câu: Thỏ Trắng cuống cuồng chạy từ rừng ra phố vì sợ trễ học, hóa ra hôm nay là chủ nhật.
Đáng nhớ nhất: giây 12,2, Thỏ nghe xong thì tròn mắt, im phắc, rồi lăn ra ngủ.
"""
# CÚ 1 | 0-2.6 | toàn thân | thấp sát bánh | Thỏ Trắng chạy như bay giữa rừng hoa, sợ trễ học
# CÚ 2 | 2.6-5 | toàn thân | đuổi theo phía sau | Thỏ phụt lửa, bay qua con dốc
# CÚ 3 | 5-7 | toàn thân | thấp sát đất, trước mũi xe | Phố sáng tưng bừng, Thỏ phanh cháy lốp
# CÚ 4 | 7-9.4 | cận mặt | tiến vào | Thỏ rối rít xin lỗi vì tới trễ
# CÚ 5 | 9.4-12 | trung cảnh | máy cầm tay | Ông Buýt hiền từ bảo hôm nay chủ nhật mà
# CÚ 6 | 12-14 | cận mặt | phóng nhanh vào | Thỏ đứng hình, rồi gục xuống ngủ
from phim import Phim, Doan


def tao():
    # Mỗi Doan có giờ riêng, bắt đầu từ 0; bảng phân cảnh ở trên ghi giờ cả phim. Tổng 5 + 9 = 14 giây
    return [Doan('mau_rung_dao', 5, trong_rung), Doan('pho', 9, ra_pho, vao='lia')]      # 'lia' vì đang chạy gấp


def trong_rung(p):
    p.nhac('nhac_hai_huoc')                                      # đoạn sau gọi lại cùng tên thì nhạc chạy liền
    tho = p.them('mau_tho', s=160, lan=-1.6, toc_do=14)          # trảng thoáng, nhìn được xa
    tho.cam_xuc(0, 'so', trong=.1)
    tho.noi(.5, 'Trễ học rồi, trễ học rồi!', toc=5.2)            # xong 2,2
    tho.tang_toc(2.7, dai=2.4, them=6)
    p.am('tang_toc', 2.7, nv=tho)
    tho.nhay(3.3, cao=1.3)

    p.quay('sat_banh', tho, tu=0, den=2.6)
    p.quay('bam_sau', tho, tu=2.6, den=5)


def ra_pho(p):
    p.nhac('nhac_hai_huoc')
    ong = p.them('mau_ong_buyt', s=146, lan=2.1, toc_do=0)
    tho = p.them('mau_tho', s=127, lan=-1.7, toc_do=14)          # cùng chiều chạy trên màn hình với đoạn trước
    ong.cam_xuc(0, 'cuoi', trong=.1); ong.dat(0, nhin_x=-.6); ong.dat(4.2, nhin_x=-.6); ong.dat(4.5, nhin_x=-.8)
    tho.cam_xuc(0, 'so', trong=.1)
    tho.phanh(1.1, trong=.8)

    tho.dat(1.9, trong=.2, nhin_x=.8); tho.dat(2.05, trong=.3, dau_xoay=.6)      # mắt sang trước, đầu theo sau
    xong = tho.noi(2.3, 'Cháu xin lỗi, cháu tới trễ!', toc=5.2)  # xong 4,0
    tho.dat(2.4, trong=.2, dau_gat=.8); tho.dat(xong, trong=.3, dau_gat=0)
    ong.noi(max(4.8, xong+.5), 'Hôm nay chủ nhật mà cháu!', toc=3.8)            # xong 6,7

    tho.chop(6.2)
    tho.cam_xuc(7.2, 'ngac_nhien', trong=.15); p.am('coc_dau', 7.2)              # im lặng, không ai nói thêm
    tho.dat(7.2, trong=.2, dau_xoay=0, nhin_x=.2)
    tho.cam_xuc(8, 'ngu', trong=.3); tho.dat(8, trong=.35, dau_gat=1, dau_nghieng=.6)

    p.quay('sat_banh', tho, tu=0, den=2)
    p.quay('day_vao', tho, tu=2, den=4.4, co=('trung', 'can'))
    p.quay('cam_tay', ong, tu=4.4, den=7)
    p.quay('zoom_nhanh', tho, tu=7, den=9, co='can')
    p.chuyen(9, 'tron', trong=.6)
