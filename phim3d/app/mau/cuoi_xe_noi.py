"""Mẫu 3: Sói ngồi trên xe cứu hỏa biết nói. Người cưỡi và xe đối đáp. 9 giây, 4 cú máy."""
from phim import Phim

# CÚ 1 | 0-2.8 | toàn cảnh | từ cao hạ xuống | Sói ngồi trên Lửa Nhỏ chạy giữa phố, giục nhanh lên
# CÚ 2 | 2.8-5.6 | cận mặt | ngang tầm mắt | Lửa Nhỏ hứng chí bảo bám cho chắc
# CÚ 3 | 5.6-6.9 | toàn thân | sát mặt đường | Lửa Nhỏ phóng vọt đi
# CÚ 4 | 6.9-9 | cận mặt | phóng to thật nhanh | Sói hoảng hồn kêu từ từ thôi

def tao():
    p = Phim('pho', giay=9)
    # Một biến giữ cả hai: mặc định điều khiển mặt Sói; _xe=True điều khiển mặt xe Lửa Nhỏ
    doi = p.them(('soi', 'cuu_hoa'), s=20, lan=-1.5, toc_do=11)

    doi.cam_xuc(0, 'nham_hiem', trong=.1)
    doi.cam_xuc(0, 'cuoi', trong=.1, _xe=True)
    doi.dat(0, _xe=True, sang=1)
    doi.noi(.4, 'Nhanh nữa lên, Lửa Nhỏ!')                       # Sói, xong khoảng 2,2

    doi.cam_xuc(2.8, 'gian', _xe=True)
    doi.noi(3.2, 'Bám chắc vào nhé, tớ phóng đây!', _xe=True)    # xe, xong khoảng 5,5
    doi.dat(3, nhin_z=0); doi.dat(3.3, nhin_z=-.8)               # Sói liếc xuống nghe xe nói
    doi.chop(4.4)

    doi.toc(5.5, 11); doi.toc(7, 17)
    doi.dat(5.8, nhin_z=0)
    doi.cam_xuc(5.8, 'so')
    doi.noi(7, 'Ối, từ từ thôi!')
    doi.cam_xuc(6.2, 'cuoi', _xe=True)

    p.quay('cau_xuong', doi, tu=0)                    # biết đang ở phố, rồi hạ xuống cả hai
    p.quay('ngang_mat', doi, tu=2.8, co='can', _xe=True)      # mặt xe nói
    p.quay('sat_banh', doi, tu=5.6)                   # bứt tốc
    p.quay('zoom_nhanh', doi, tu=6.9)                 # Sói hoảng
    return p
