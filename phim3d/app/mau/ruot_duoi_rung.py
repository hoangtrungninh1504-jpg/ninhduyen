"""Mẫu 1: rượt đuổi đường rừng. Đom Đóm chạy trốn Hổ, lách sang làn trống rồi bứt lên. 9 giây, 6 cú máy."""
from phim import Phim

# CÚ 1 | 0-1.3 | toàn thân | sát mặt đường | Hổ gầm rú lao đi trên đường rừng
# CÚ 2 | 1.3-2.9 | cận mặt | ngang tầm mắt | Hổ giận dữ đòi lại bánh
# CÚ 3 | 2.9-4.9 | trung cảnh | máy cầm tay | Đom Đóm chạy trước, trêu Hổ
# CÚ 4 | 4.9-6.3 | toàn thân | đuổi theo phía sau | Đom Đóm lách sang làn trống rồi bứt đi
# CÚ 5 | 6.3-7.9 | cận mặt | phóng to thật nhanh | Hổ ngơ ngác nhìn theo
# CÚ 6 | 7.9-9 | toàn cảnh | nâng lên cao | Hổ bị bỏ lại giữa rừng

def tao():
    p = Phim('rung', giay=9)
    # Cùng tốc độ lúc đầu, cách nhau 13 m tính từ tâm xe
    bo = p.them('dom_dom', s=63, lan=-1.6, toc_do=15)
    ho = p.them('ho', s=50, lan=-1.6, toc_do=15)

    # Nhịp 1 (0-3 giây): Hổ đuổi sát và hét
    ho.cam_xuc(0, 'gian', trong=.1)
    bo.cam_xuc(0, 'so', trong=.1)
    ho.noi(.5, 'Đứng lại! Trả bánh cho ta!')

    # Nhịp 2 (3-6 giây): Đom Đóm đáp lại rồi đổi làn
    bo.cam_xuc(3, 'nham_hiem')
    bo.noi(3.4, 'Đuổi kịp thì trả!')
    bo.doi_lan(4.6, -1.6); bo.doi_lan(6, 1.8)

    # Nhịp 3 (6-9 giây): Đom Đóm bứt lên, Hổ ngơ ngác
    bo.toc(5.5, 15); bo.toc(7, 21)
    bo.cam_xuc(6, 'cuoi')
    ho.cam_xuc(6.4, 'ngac_nhien')
    ho.noi(6.8, 'Ơ, nhanh thế!')
    ho.chop(8.4)

    p.quay('sat_banh', ho, tu=0)                      # vào phim là thấy tốc độ
    p.quay('ngang_mat', ho, tu=1.3, co='can')         # mặt giận, câu quát
    p.quay('cam_tay', bo, tu=2.9)                     # Đom Đóm trêu lại; Hổ cách 13 m nên không gộp chung khung
    p.quay('bam_sau', bo, tu=4.9, manh=.8)            # lách làn, bứt lên
    p.quay('zoom_nhanh', ho, tu=6.3)                  # Hổ ngơ ngác
    p.quay('cau_len', ho, tu=7.9)                     # kết: Hổ bị bỏ lại
    return p
