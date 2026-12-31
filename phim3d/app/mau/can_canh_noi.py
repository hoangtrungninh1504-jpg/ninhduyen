"""Mẫu 4: cận cảnh một nhân vật nói. Sấu kể bí mật với khán giả. 8 giây, 2 cú máy."""
from phim import Phim

# CÚ 1 | 0-3.9 | toàn thân tới cận mặt | tiến vào | Sấu liếc quanh rồi thì thầm khoe có bí mật
# CÚ 2 | 3.9-8 | cận mặt | tiến vào, nền giãn ra | Sấu tiết lộ kho kẹo khổng lồ dưới đầm

def tao():
    p = Phim('rung', giay=8)
    sau = p.them('sau', s=180, lan=-1.5, toc_do=6)

    sau.cam_xuc(0, 'nham_hiem', trong=.1)
    sau.dat(0, nhin_x=-.9); sau.dat(.7, nhin_x=-.9); sau.dat(.9, nhin_x=.4)     # liếc quanh rồi nhìn vào máy
    sau.noi(1.2, 'Suỵt, ta biết một bí mật.', toc=3.8)       # xong khoảng 3,5
    sau.chop(3.7)
    sau.cam_xuc(4, 'cuoi')
    sau.noi(4.5, 'Dưới đầm có kho kẹo khổng lồ!', toc=4)     # xong khoảng 6,6
    sau.dat(6.9, nhin_z=0); sau.dat(7.1, nhin_z=.6); sau.chop(7.2)

    p.quay('day_vao', sau, tu=0)                      # lại gần nghe chuyện kín
    p.quay('chong_mat', sau, tu=3.9, goc=-14)         # khoảnh khắc chính: mặt giữ nguyên, nền giãn ra
    return p
