"""Mẫu 3: Sói ngồi trên xe cứu hỏa biết nói. Người cưỡi và xe đối đáp. 9 giây, 3 cú máy."""
from phim import Phim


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
    doi.noi(6.4, 'Ối, từ từ thôi!')
    doi.cam_xuc(6.2, 'cuoi', _xe=True)

    p.may_theo(doi, lech=(4, -11, 2.8), nhin=(0, -1, 2.5), tieu_cu=32, tu=0, den=3)
    p.may_theo(doi, lech=(-2.5, -9.6, 1.7), nhin=(0, -2.6, 1.9), tieu_cu=32, tu=3, den=5.8)
    p.may_theo(doi, lech=(4.4, -11.5, 2.8), lech2=(3.6, -10.5, 3.2), nhin=(0, -1, 2.6), tieu_cu=32, tu=5.8, den=9)
    return p
