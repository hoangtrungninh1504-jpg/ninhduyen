"""Mẫu 5: tám kiểu máy trong một cảnh hành động. Hổ đuổi Đom Đóm trên phố, mất dấu, bị trêu. 12 giây, 8 cú máy."""
from phim import Phim

# CÚ 1 | 0-1.9 | toàn cảnh | bay từ trên cao lượn tới | Hổ đuổi theo Đom Đóm giữa phố
# CÚ 2 | 1.9-3.3 | cận mặt | ngang tầm mắt | Hổ quát đòi bánh mì
# CÚ 3 | 3.3-4.6 | toàn thân | sát mặt đường | Đom Đóm sợ quá nhấn ga
# CÚ 4 | 4.6-6.2 | toàn thân | chạy song song bên cạnh | Đom Đóm lách sang làn trống
# CÚ 5 | 6.2-7.5 | toàn thân | xe lao vào máy, máy né | Hổ hùng hổ lao tới
# CÚ 6 | 7.5-9.1 | cận mặt | phóng to thật nhanh | Hổ phanh gấp, ngơ ngác
# CÚ 7 | 9.1-10.7 | cận mặt | nghiêng máy | Đom Đóm cười trêu
# CÚ 8 | 10.7-12 | toàn cảnh | nâng lên cao | Hổ đứng ngẩn giữa phố


def tao():
    p = Phim('pho', giay=12)
    bo = p.them('dom_dom', s=48, lan=-1.7, toc_do=15)
    ho = p.them('ho', s=35, lan=-1.7, toc_do=15)

    ho.cam_xuc(0, 'gian', trong=.1); bo.cam_xuc(0, 'so', trong=.1)
    ho.noi(1.9, 'Trả bánh mì đây!')                          # xong khoảng 3,1
    bo.chop(3.6)
    bo.doi_lan(4.9, 1.7, trong=1.1)
    bo.toc(4.6, 15); bo.toc(6.2, 21)
    bo.cam_xuc(5.6, 'cuoi')

    ho.toc(7.3, 15); ho.toc(8.2, 0)                          # phanh gấp
    ho.cam_xuc(7.6, 'ngac_nhien', trong=.2); ho.chop(8.7)
    p.rung_may(7.7, manh=.6)
    bo.toc(8.4, 21); bo.toc(9.4, 9)
    bo.cam_xuc(8.9, 'nham_hiem'); bo.noi(9.3, 'Lêu lêu, chậm quá!', toc=5)
    ho.cam_xuc(10.6, 'buon')

    p.quay('bay', ho, tu=0)
    p.quay('ngang_mat', ho, tu=1.9, co='can')
    p.quay('sat_banh', bo, tu=3.3)
    p.quay('bam_ngang', bo, tu=4.6)
    p.quay('ne_xe', ho, tu=6.2)
    p.quay('zoom_nhanh', ho, tu=7.5)
    p.quay('nghieng', bo, tu=9.1, co='trung')
    p.quay('cau_len', ho, tu=10.7)
    return p
