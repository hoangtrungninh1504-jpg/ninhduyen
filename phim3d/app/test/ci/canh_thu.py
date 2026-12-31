"""Cảnh rất ngắn để thử máy: Hổ Vằn Lửa cười trên đường rừng."""
from phim import Phim


def tao():
    p = Phim('rung', giay=.125)
    ho = p.them('ho', s=156, lan=1.8, toc_do=13)
    ho.cam_xuc(0, 'cuoi')
    p.may_theo(ho, lech=(3.5, -7, 1.8), nhin=(0, -.3, 1.9), tieu_cu=32, tu=0, den=.125)
    return p
