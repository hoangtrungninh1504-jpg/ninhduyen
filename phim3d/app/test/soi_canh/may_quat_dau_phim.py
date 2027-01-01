# CÚ 1 | 0-3 | trung cảnh | tiến vào | Bé Na đứng nhìn lại phía đầu đường
from phim import Phim
def tao():
    p = Phim('rung', giay=3)
    na = p.dien_vien('be_na', s=200, ngang=.8, quay=180)
    na.cam_xuc(0, 'vui')
    p.quay('day_vao', na, tu=0, den=3, co=('trung', 'can'))
    return p
